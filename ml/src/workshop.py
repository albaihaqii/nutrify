"""Fungsi bantu notebook 01 (praproses): inventaris dataset, pipeline massal, dan gambar.

Semua perhitungan citra tetap ada di `preprocessing.py`. Berkas ini hanya mengurus
pembacaan folder, penyimpanan hasil, dan penyajian agar sel notebook tetap pendek.
"""

from __future__ import annotations

import hashlib
import re
import time
from pathlib import Path

import cv2
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image

from . import preprocessing as pp

RAW_FOLDERS = ("normal", "n_deficiency", "fe_deficiency", "primary")
CLASSES = pp.CLASS_CODES
CLASS_LABEL_ID = {"normal": "Normal", "n_deficiency": "Defisiensi N", "fe_deficiency": "Defisiensi Fe"}
CLASS_COLORS = {"normal": "#009E73", "n_deficiency": "#E69F00", "fe_deficiency": "#CC79A7"}
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}

# Nama berkas Roboflow: <foto_asli>_jpg.rf.<hash>. Bagian <foto_asli> menjadi kelompok sumber,
# sehingga semua hasil augmentasi satu foto selalu berada di sisi yang sama saat pembagian data.
GROUP_PATTERN = re.compile(r"^(?P<prefix>.+?)_(?:png|jpg|jpeg)\.rf\.[0-9a-fA-F]+$")


# ---------------------------------------------------------------------------
# Folder dan berkas
# ---------------------------------------------------------------------------


def find_ml_dir(start: Path) -> Path:
    """Cari folder ml/ dari lokasi notebook."""
    for folder in [start, *start.parents]:
        if (folder / "src" / "preprocessing.py").exists():
            return folder
        if (folder / "ml" / "src" / "preprocessing.py").exists():
            return folder / "ml"
    raise FileNotFoundError("Folder ml/ tidak ditemukan. Buka notebook ini dari dalam repo Nutrify.")


def save_figure(fig, folder: Path, name: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    fig.savefig(folder / name, bbox_inches="tight")


def build_manifest(raw_dir: Path) -> tuple[pd.DataFrame, list[str]]:
    """Daftar semua citra di data/raw beserta label, kelompok sumber, ukuran, dan SHA-1.

    Foto di folder `primary` diberi label normal dan kelompok sumber "primary"; foto itu tidak
    dipakai untuk latih atau uji, hanya sebagai pembanding eksternal.
    """
    records, skipped = [], []
    for folder_name in RAW_FOLDERS:
        folder = raw_dir / folder_name
        if not folder.is_dir():
            continue
        for path in sorted(folder.iterdir()):
            if path.suffix.lower() not in IMAGE_SUFFIXES:
                skipped.append(str(path.relative_to(raw_dir)))
                continue
            is_primary = folder_name == "primary"
            label = "normal" if is_primary else folder_name
            match = GROUP_PATTERN.match(path.stem)
            prefix = match.group("prefix") if match else path.stem
            with Image.open(path) as image:
                width, height = image.size
            records.append(
                {
                    "image_id": path.name,
                    "folder": folder_name,
                    "label": label,
                    "origin": "primary" if is_primary else "roboflow",
                    "prefix": prefix,
                    "name_matches_pattern": bool(match) or is_primary,
                    "source_group": "primary" if is_primary else f"{label}:{prefix}",
                    "width": width,
                    "height": height,
                    "sha1": hashlib.sha1(path.read_bytes()).hexdigest(),
                }
            )
    return pd.DataFrame.from_records(records), skipped


def manifest_sha1(manifest: pd.DataFrame) -> str:
    """Sidik jari seluruh dataset: SHA-1 dari gabungan SHA-1 berkas yang sudah diurutkan."""
    return hashlib.sha1("".join(sorted(manifest["sha1"])).encode()).hexdigest()


def load_resized(raw_dir: Path, folder: str, image_id: str, size: int = 256) -> np.ndarray:
    return pp.resize_square(pp.read_image_bgr(raw_dir / folder / image_id), size)


def to_rgb(bgr: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def mask_path(mask_dir: Path, folder: str, image_id: str) -> Path:
    return mask_dir / folder / (Path(image_id).stem + ".png")


def save_mask(mask: np.ndarray, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, encoded = cv2.imencode(".png", mask * 255)
    if ok:
        encoded.tofile(str(path))


def load_mask(path: Path) -> np.ndarray:
    data = np.fromfile(str(path), dtype=np.uint8)
    return (cv2.imdecode(data, cv2.IMREAD_GRAYSCALE) > 0).astype(np.uint8)


# ---------------------------------------------------------------------------
# Pipeline massal
# ---------------------------------------------------------------------------


def run_pipeline(
    manifest: pd.DataFrame, raw_dir: Path, mask_dir: Path, config: pp.PipelineConfig
) -> pd.DataFrame:
    """Jalankan pipeline pada semua citra, simpan mask, kembalikan tabel fitur."""
    rows = []
    for position, row in enumerate(manifest.itertuples(), start=1):
        started = time.perf_counter()
        bgr = pp.read_image_bgr(raw_dir / row.folder / row.image_id)
        result = pp.process_image(bgr, config, keep_steps=True)
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        save_mask(result.steps["mask"], mask_path(mask_dir, row.folder, row.image_id))
        rows.append(
            {
                "image_id": row.image_id,
                "source_group": row.source_group,
                "label": row.label,
                "origin": row.origin,
                "folder": row.folder,
                "mask_area_ratio": result.mask_area_ratio,
                "otsu_threshold": result.threshold,
                **result.features,
                "time_ms": elapsed_ms,
            }
        )
        if position % 100 == 0 or position == len(manifest):
            print(f"  {position}/{len(manifest)} citra selesai")
    return pd.DataFrame(rows)


def area_fences(ratios: pd.Series, k: float) -> tuple[float, float]:
    """Pagar Tukey untuk rasio luas daun: Q1 - k*IQR dan Q3 + k*IQR, dibatasi 0,02 dan 0,98."""
    q1, q3 = (float(v) for v in ratios.quantile([0.25, 0.75]))
    iqr = q3 - q1
    return round(max(0.02, q1 - k * iqr), 4), round(min(0.98, q3 + k * iqr), 4)


def dice(first: np.ndarray, second: np.ndarray) -> float:
    """Koefisien Dice dua mask biner: 2|A and B| / (|A| + |B|)."""
    total = first.sum() + second.sum()
    return 1.0 if total == 0 else float(2.0 * np.logical_and(first, second).sum() / total)


# ---------------------------------------------------------------------------
# Penyajian
# ---------------------------------------------------------------------------


def pick_samples(manifest: pd.DataFrame, per_class: int = 1, seed: int = 42) -> pd.DataFrame:
    """Contoh citra tetap (acak dengan benih) dari setiap kelas Roboflow."""
    roboflow = manifest[manifest["origin"] == "roboflow"]
    parts = [
        roboflow[roboflow["label"] == c].sample(n=per_class, random_state=seed) for c in CLASSES
    ]
    return pd.concat(parts, ignore_index=True)


def tint_overlay(bgr: np.ndarray, mask: np.ndarray, alpha: float = 0.45) -> np.ndarray:
    """RGB citra dengan area daun diwarnai hijau, untuk memeriksa mask secara visual."""
    rgb = to_rgb(bgr).astype(np.float32)
    tint = np.array([0, 200, 80], dtype=np.float32)
    leaf = mask.astype(bool)
    rgb[leaf] = (1 - alpha) * rgb[leaf] + alpha * tint
    return rgb.astype(np.uint8)


def show_grid(columns: list[list[np.ndarray]], row_titles: list[str], column_titles: list[str],
              gray: set[int] | None = None, suptitle: str = "", size: float = 2.6):
    """Tampilkan kisi gambar: satu baris per contoh, satu kolom per tahap."""
    gray = gray or set()
    rows, cols = len(row_titles), len(column_titles)
    fig, axes = plt.subplots(rows, cols, figsize=(size * cols, size * rows), squeeze=False)
    for r in range(rows):
        for c in range(cols):
            ax = axes[r, c]
            ax.imshow(columns[c][r], cmap="gray" if c in gray else None, vmin=0, vmax=255)
            ax.set_xticks([])
            ax.set_yticks([])
            for spine in ax.spines.values():
                spine.set_visible(False)
            if r == 0:
                ax.set_title(column_titles[c], fontsize=9)
            if c == 0:
                ax.set_ylabel(row_titles[r], fontsize=9)
    if suptitle:
        fig.suptitle(suptitle, fontsize=12)
    fig.tight_layout()
    return fig
