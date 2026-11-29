"""Pipeline praproses citra Nutrify.

Fungsi yang sama dipakai oleh notebook pelatihan dan oleh worker visi yang berjalan langsung,
sehingga fitur saat pelatihan dan saat dipakai dihitung dengan cara yang persis sama
(docs/ML.md, bagian 3).

Pipeline (satu tanaman per citra):

    1. resize          256 x 256, interpolasi area
    2. gaussian blur   5 x 5, hanya untuk segmentasi
    3. CIELAB          skala 8-bit OpenCV, diubah ke satuan fisik saat mengambil fitur
    4. threshold       Otsu pada satu kanal warna (bawaan: a*, proyek memakai b*)
    5. morfologi       opening lalu closing, elips 5 x 5, lalu pilih blob (lihat component_rule)
    6. segmentasi      mask dikalikan citra hasil resize yang tidak diburamkan
    7. kontur          kontur terbesar dan bounding box (pemeriksaan visual, bukan fitur)
    8. fitur warna     himpunan F0 sampai F4 (lihat FEATURE_SETS), dihitung hanya pada piksel mask
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

import cv2
import numpy as np

CLASS_CODES = ("normal", "n_deficiency", "fe_deficiency")
SEGMENTATION_CHANNELS = ("a", "b", "chroma")
COMPONENT_RULES = ("largest", "relative")

# ---------------------------------------------------------------------------
# Himpunan fitur
# ---------------------------------------------------------------------------
# Setiap himpunan memperluas himpunan sebelumnya dengan satu gagasan baru:
#   F0  rata-rata RGB (model v0.1.0)
#   F1  F0 + rata-rata CIELAB (sama dengan A2 pada versi lama)
#   F2  F0 + warna ternormalisasi dan indeks hijau (tahan perubahan cahaya)
#   F3  F1 + kroma dan sudut hue (koordinat putar yang tidak bisa dibentuk pohon sendiri)
#   F4  F1 + sebaran warna dalam daun dan persentase piksel kuning (menangkap bercak)
FEATURES_F0 = ("Mean_R", "Mean_G", "Mean_B")
FEATURES_F1 = FEATURES_F0 + ("Lab_L", "Lab_a", "Lab_b")
FEATURES_F2 = FEATURES_F0 + ("Norm_R", "Norm_G", "Ratio_GR", "ExGR")
FEATURES_F3 = FEATURES_F1 + ("Lab_C", "Lab_h")
FEATURES_F4 = FEATURES_F1 + ("Lab_a_std", "Lab_b_std", "Yellow_frac")

FEATURE_SETS = {
    "F0": FEATURES_F0,
    "F1": FEATURES_F1,
    "F2": FEATURES_F2,
    "F3": FEATURES_F3,
    "F4": FEATURES_F4,
}

# Nama lama tetap tersedia supaya kode dan notebook yang sudah ada tidak rusak.
FEATURES_A1 = FEATURES_F0
FEATURES_A2 = FEATURES_F1

# Semua fitur yang dihitung, dalam urutan tetap (dipakai sebagai kolom features.csv).
FEATURES_ALL = (
    "Mean_R", "Mean_G", "Mean_B",
    "Lab_L", "Lab_a", "Lab_b",
    "Norm_R", "Norm_G", "Ratio_GR", "ExGR",
    "Lab_C", "Lab_h",
    "Lab_a_std", "Lab_b_std", "Yellow_frac",
)  # fmt: skip

# Jumlah desimal per fitur. Rata-rata warna cukup satu desimal, tetapi rasio dan warna
# ternormalisasi bernilai kecil sehingga butuh ketelitian lebih agar tidak hilang.
FEATURE_DECIMALS = {
    "Mean_R": 1, "Mean_G": 1, "Mean_B": 1,
    "Lab_L": 1, "Lab_a": 1, "Lab_b": 1,
    "Norm_R": 4, "Norm_G": 4, "Ratio_GR": 4, "ExGR": 4,
    "Lab_C": 1, "Lab_h": 1,
    "Lab_a_std": 2, "Lab_b_std": 2, "Yellow_frac": 4,
}  # fmt: skip

# Piksel dihitung "kuning" bila sudut hue Lab-nya di bawah batas ini (hijau daun sehat sekitar
# 120 sampai 135 derajat, kuning sekitar 90 sampai 105, oranye dan coklat di bawah 90) dan
# warnanya cukup pekat sehingga bukan abu-abu atau bayangan gelap.
YELLOW_HUE_MAX = 105.0
YELLOW_MIN_CHROMA = 20.0

# Pencegah pembagian dengan nol pada rasio warna.
EPS = 1e-6

QC_OK = "ok"
QC_INVALID_LEAF = "invalid_leaf"


@dataclass(frozen=True)
class PipelineConfig:
    """Parameter pipeline. Nilainya disimpan di registry model."""

    resize: int = 256
    blur_kernel: int = 5
    morphology_size: int = 5
    segmentation_channel: str = "a"
    component_rule: str = "largest"
    min_component_ratio: float = 0.05
    min_leaf_area_ratio: float = 0.0
    max_leaf_area_ratio: float = 1.0

    def __post_init__(self) -> None:
        if self.segmentation_channel not in SEGMENTATION_CHANNELS:
            raise ValueError(f"segmentation_channel must be one of {SEGMENTATION_CHANNELS}")
        if self.component_rule not in COMPONENT_RULES:
            raise ValueError(f"component_rule must be one of {COMPONENT_RULES}")
        if not 0.0 <= self.min_component_ratio <= 1.0:
            raise ValueError("min_component_ratio must be between 0 and 1")
        if self.blur_kernel % 2 == 0 or self.morphology_size % 2 == 0:
            raise ValueError("blur_kernel and morphology_size must be odd")

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class PipelineResult:
    """Hasil satu kali pipeline."""

    features: dict[str, float]
    mask_area_ratio: float
    threshold: int
    qc_status: str
    steps: dict[str, np.ndarray] | None = None


# ---------------------------------------------------------------------------
# Membaca citra
# ---------------------------------------------------------------------------


def read_image_bgr(path: str | Path) -> np.ndarray:
    """Baca citra sebagai larik BGR uint8. Aman untuk jalur Windows non-ASCII."""
    data = np.fromfile(str(path), dtype=np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"Cannot decode image: {path}")
    return image


# ---------------------------------------------------------------------------
# Tahap 1 sampai 3
# ---------------------------------------------------------------------------


def resize_square(bgr: np.ndarray, size: int) -> np.ndarray:
    """Tahap 1: ubah ukuran ke size x size dengan interpolasi area."""
    return cv2.resize(bgr, (size, size), interpolation=cv2.INTER_AREA)


def gaussian_blur(bgr: np.ndarray, kernel: int) -> np.ndarray:
    """Tahap 2: Gaussian blur. Sigma diturunkan dari ukuran kernel (OpenCV sigma = 0)."""
    return cv2.GaussianBlur(bgr, (kernel, kernel), 0)


def to_lab_uint8(bgr: np.ndarray) -> np.ndarray:
    """Tahap 3: BGR ke CIELAB pada skala 8-bit OpenCV (L*255/100, a+128, b+128)."""
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)


def lab_uint8_to_physical(lab8: np.ndarray) -> np.ndarray:
    """Ubah Lab 8-bit OpenCV ke satuan fisik: L* 0 sampai 100, a* dan b* berpusat di 0."""
    lab = lab8.astype(np.float32)
    lab[..., 0] = lab[..., 0] * 100.0 / 255.0
    lab[..., 1] -= 128.0
    lab[..., 2] -= 128.0
    return lab


# ---------------------------------------------------------------------------
# Tahap 4: threshold Otsu
# ---------------------------------------------------------------------------


def otsu_threshold(channel: np.ndarray) -> int:
    """Ambang Otsu dari kanal 8-bit, dihitung langsung dari histogram.

    Mencari ambang t yang memaksimalkan varians antar-kelas  w0 * w1 * (mu0 - mu1)^2.
    Piksel bernilai <= t masuk kelas 0, sisanya kelas 1.
    """
    if channel.dtype != np.uint8:
        raise ValueError("otsu_threshold expects a uint8 channel")
    histogram = np.bincount(channel.ravel(), minlength=256).astype(np.float64)
    total = histogram.sum()
    levels = np.arange(256, dtype=np.float64)

    weight0 = np.cumsum(histogram) / total
    cumulative_mean = np.cumsum(histogram * levels) / total
    total_mean = cumulative_mean[-1]

    with np.errstate(divide="ignore", invalid="ignore"):
        between = (total_mean * weight0 - cumulative_mean) ** 2 / (weight0 * (1.0 - weight0))

    # Semua piksel bernilai sama: tidak ada ambang yang bermakna.
    if np.all(np.isnan(between)):
        return int(channel.flat[0])
    return int(np.nanargmax(between))


def segmentation_values(lab8: np.ndarray, channel: str) -> tuple[np.ndarray, bool]:
    """Pilih nilai 8-bit yang akan diberi ambang Otsu.

    Mengembalikan nilai kanal dan apakah daun termasuk kelas TINGGI.
    - "a"     : kanal a*; daun hijau bernilai a* rendah, jadi daun adalah kelas rendah.
    - "b"     : kanal b*; daun hijau dan kuning bernilai b* tinggi, latar mendekati nol.
    - "chroma": sqrt(a*^2 + b*^2); daun berwarna tinggi, latar abu-abu atau putih rendah.
    """
    if channel == "a":
        return lab8[..., 1], False
    if channel == "b":
        return lab8[..., 2], True
    if channel == "chroma":
        a = lab8[..., 1].astype(np.float32) - 128.0
        b = lab8[..., 2].astype(np.float32) - 128.0
        chroma = np.clip(np.rint(np.sqrt(a * a + b * b)), 0, 255).astype(np.uint8)
        return chroma, True
    raise ValueError(f"Unknown segmentation channel: {channel}")


def threshold_mask(values: np.ndarray, leaf_is_high: bool) -> tuple[np.ndarray, int]:
    """Tahap 4: mask biner (1 = daun) dari ambang Otsu. Mengembalikan mask dan ambangnya."""
    threshold = otsu_threshold(values)
    leaf = values > threshold if leaf_is_high else values <= threshold
    return leaf.astype(np.uint8), threshold


# ---------------------------------------------------------------------------
# Tahap 5: morfologi
# ---------------------------------------------------------------------------


def _ellipse_kernel(size: int) -> np.ndarray:
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))


def morph_open(mask: np.ndarray, size: int) -> np.ndarray:
    """Tahap 5a: opening (erosi lalu dilasi), menghapus bintik kecil di luar daun."""
    return cv2.morphologyEx(mask, cv2.MORPH_OPEN, _ellipse_kernel(size))


def morph_close(mask: np.ndarray, size: int) -> np.ndarray:
    """Tahap 5b: closing (dilasi lalu erosi), menutup lubang kecil di dalam daun."""
    return cv2.morphologyEx(mask, cv2.MORPH_CLOSE, _ellipse_kernel(size))


def open_close(mask: np.ndarray, size: int) -> np.ndarray:
    """Tahap 5a dan 5b: opening dulu, baru closing, dengan kernel elips."""
    return morph_close(morph_open(mask, size), size)


def select_components(mask: np.ndarray, rule: str = "largest", min_ratio: float = 0.05) -> np.ndarray:
    """Tahap 5c: pilih blob terhubung mana yang dianggap daun.

    - "largest" : hanya blob terbesar yang dipertahankan.
    - "relative": semua blob yang luasnya minimal `min_ratio` kali blob terbesar dipertahankan.
    """
    if rule not in COMPONENT_RULES:
        raise ValueError(f"rule must be one of {COMPONENT_RULES}")
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    if count <= 1:
        return np.zeros_like(mask)
    areas = stats[1:, cv2.CC_STAT_AREA]
    if rule == "largest":
        keep = [1 + int(np.argmax(areas))]
    else:
        keep = [1 + i for i, area in enumerate(areas) if area >= min_ratio * areas.max()]
    return np.isin(labels, keep).astype(np.uint8)


def clean_mask(
    mask: np.ndarray, size: int, rule: str = "largest", min_ratio: float = 0.05
) -> np.ndarray:
    """Tahap 5: opening, closing, lalu pemilihan blob."""
    return select_components(open_close(mask, size), rule, min_ratio)


# ---------------------------------------------------------------------------
# Tahap 6 dan 7
# ---------------------------------------------------------------------------


def apply_mask(bgr: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Tahap 6: pertahankan piksel daun, piksel lain dijadikan hitam."""
    return bgr * mask[..., None]


def find_leaf_contour(mask: np.ndarray):
    """Tahap 7: kontur luar terbesar dan bounding box-nya (x, y, w, h)."""
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None, None
    contour = max(contours, key=cv2.contourArea)
    return contour, cv2.boundingRect(contour)


def draw_contour_overlay(bgr: np.ndarray, contour, box) -> np.ndarray:
    """Gambar kontur (merah) dan bounding box (biru) pada salinan citra."""
    overlay = bgr.copy()
    if contour is not None:
        cv2.drawContours(overlay, [contour], -1, (0, 0, 255), 2)
        x, y, w, h = box
        cv2.rectangle(overlay, (x, y), (x + w, y + h), (255, 0, 0), 2)
    return overlay


# ---------------------------------------------------------------------------
# Tahap 8: fitur warna
# ---------------------------------------------------------------------------


def hue_chroma(a: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Sudut hue (derajat, 0 sampai 360) dan kroma dari koordinat a* dan b*."""
    hue = np.degrees(np.arctan2(b, a)) % 360.0
    chroma = np.hypot(a, b)
    return hue, chroma


def extract_features(bgr: np.ndarray, lab8: np.ndarray, mask: np.ndarray) -> dict[str, float]:
    """Tahap 8: semua fitur warna (FEATURES_ALL) dari piksel mask saja.

    `bgr` dan `lab8` harus berasal dari citra hasil resize yang TIDAK diburamkan.
    Nilai dibulatkan sesuai FEATURE_DECIMALS.
    """
    leaf = mask.astype(bool)
    if not leaf.any():
        return {name: float("nan") for name in FEATURES_ALL}

    # Rata-rata RGB dan Lab pada piksel daun.
    mean_bgr = bgr[leaf].mean(axis=0)
    lab_leaf = lab_uint8_to_physical(lab8)[leaf]
    mean_lab = lab_leaf.mean(axis=0)
    red, green, blue = float(mean_bgr[2]), float(mean_bgr[1]), float(mean_bgr[0])

    # Warna ternormalisasi: porsi tiap kanal terhadap jumlah RGB. Tidak terpengaruh terang-gelap.
    total = max(red + green + blue, EPS)
    norm_r, norm_g = red / total, green / total
    norm_b = blue / total

    # Indeks ExG - ExR (Meyer dan Neto, 2008) pada warna ternormalisasi: 2g - r - b - (1,4 r - g).
    # ExG saja sama dengan 3g - 1 sehingga hanya menggandakan Norm_G, karena itu dipakai ExGR.
    exgr = (2.0 * norm_g - norm_r - norm_b) - (1.4 * norm_r - norm_g)

    # Kroma dan sudut hue dari rata-rata a* dan b* daun.
    hue, chroma = hue_chroma(np.array(mean_lab[1]), np.array(mean_lab[2]))

    # Sebaran warna dalam daun dan persentase piksel kuning (bercak menaikkan keduanya).
    pixel_hue, pixel_chroma = hue_chroma(lab_leaf[:, 1], lab_leaf[:, 2])
    yellow = (pixel_hue <= YELLOW_HUE_MAX) & (pixel_chroma >= YELLOW_MIN_CHROMA)

    values = {
        "Mean_R": red,
        "Mean_G": green,
        "Mean_B": blue,
        "Lab_L": mean_lab[0],
        "Lab_a": mean_lab[1],
        "Lab_b": mean_lab[2],
        "Norm_R": norm_r,
        "Norm_G": norm_g,
        "Ratio_GR": green / max(red, EPS),
        "ExGR": exgr,
        "Lab_C": float(chroma),
        "Lab_h": float(hue),
        "Lab_a_std": lab_leaf[:, 1].std(),
        "Lab_b_std": lab_leaf[:, 2].std(),
        "Yellow_frac": yellow.mean(),
    }
    return {name: round(float(values[name]), FEATURE_DECIMALS[name]) for name in FEATURES_ALL}


# ---------------------------------------------------------------------------
# Kontrol kualitas dan pipeline lengkap
# ---------------------------------------------------------------------------


def qc_status(mask_area_ratio: float, config: PipelineConfig) -> str:
    """`invalid_leaf` bila rasio luas daun berada di luar batas yang dikonfigurasi."""
    if not np.isfinite(mask_area_ratio) or mask_area_ratio <= 0.0:
        return QC_INVALID_LEAF
    if mask_area_ratio < config.min_leaf_area_ratio or mask_area_ratio > config.max_leaf_area_ratio:
        return QC_INVALID_LEAF
    return QC_OK


def segment(
    resized: np.ndarray, config: PipelineConfig
) -> tuple[np.ndarray, int, dict[str, np.ndarray]]:
    """Tahap 2 sampai 5: blur, Lab, Otsu, morfologi. Mengembalikan mask bersih, ambang, dan
    citra antara."""
    blurred = gaussian_blur(resized, config.blur_kernel)
    lab_blurred = to_lab_uint8(blurred)
    values, leaf_is_high = segmentation_values(lab_blurred, config.segmentation_channel)
    raw_mask, threshold = threshold_mask(values, leaf_is_high)
    mask = clean_mask(
        raw_mask, config.morphology_size, config.component_rule, config.min_component_ratio
    )
    steps = {
        "blurred": blurred,
        "lab_blurred": lab_blurred,
        "segmentation_values": values,
        "raw_mask": raw_mask,
        "mask": mask,
    }
    return mask, threshold, steps


def process_image(
    bgr: np.ndarray, config: PipelineConfig, keep_steps: bool = False
) -> PipelineResult:
    """Jalankan seluruh pipeline pada satu citra tanaman (BGR, uint8)."""
    resized = resize_square(bgr, config.resize)
    mask, threshold, steps = segment(resized, config)

    # Fitur diambil dari citra yang tidak diburamkan, blur hanya dipakai untuk segmentasi.
    lab_sharp = to_lab_uint8(resized)
    features = extract_features(resized, lab_sharp, mask)
    ratio = float(mask.mean())
    status = qc_status(ratio, config)

    kept = None
    if keep_steps:
        contour, box = find_leaf_contour(mask)
        kept = {
            "resized": resized,
            "segmented": apply_mask(resized, mask),
            "overlay": draw_contour_overlay(resized, contour, box),
            "box": box,
            **steps,
        }
    return PipelineResult(
        features=features,
        mask_area_ratio=round(ratio, 4),
        threshold=threshold,
        qc_status=status,
        steps=kept,
    )
