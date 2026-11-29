"""Fungsi bantu notebook 02 (pembagian dataset berdasarkan foto sumber)."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from .workshop import CLASSES


def class_share(frame: pd.DataFrame) -> pd.Series:
    """Proporsi berkas tiap kelas, p_c = n_c / n."""
    return frame["label"].value_counts(normalize=True).reindex(CLASSES).fillna(0.0)


def holdout_candidates(
    pool: pd.DataFrame, n_folds: int, seed: int, min_test_groups: int
) -> tuple[pd.DataFrame, list[tuple[np.ndarray, np.ndarray]]]:
    """Bagi data menjadi `n_folds` lipatan berkelompok bertingkat; setiap lipatan = satu kandidat uji.

    Mengembalikan tabel penilaian kandidat dan indeks (latih, uji) tiap lipatan.
    D_k = max_c |p_c(lipatan k) - p_c(seluruh data)| mengukur seberapa mirip komposisi kelas
    lipatan itu dengan data penuh.
    """
    overall = class_share(pool)
    splitter = StratifiedGroupKFold(n_splits=n_folds, shuffle=True, random_state=seed)
    rows, indices = [], []
    for k, (train_idx, test_idx) in enumerate(
        splitter.split(pool, pool["label"], pool["source_group"])
    ):
        part = pool.iloc[test_idx]
        share = class_share(part)
        groups = part.groupby("label")["source_group"].nunique().reindex(CLASSES).fillna(0).astype(int)
        indices.append((train_idx, test_idx))
        rows.append(
            {
                "lipatan": k,
                "berkas_uji": len(part),
                "porsi_uji": round(len(part) / len(pool), 4),
                **{f"foto_{c}": int(groups[c]) for c in CLASSES},
                **{f"selisih_{c}": round(float(abs(share[c] - overall[c])), 4) for c in CLASSES},
                "D_k": round(float((share - overall).abs().max()), 4),
                "memenuhi_minimum": bool((groups >= min_test_groups).all()),
            }
        )
    return pd.DataFrame(rows).set_index("lipatan"), indices


def assign_cv_folds(
    train: pd.DataFrame, n_folds: int, seeds: tuple[int, ...], columns: list[str]
) -> pd.DataFrame:
    """Beri nomor lipatan validasi silang pada data latih, satu kolom per benih pengulangan."""
    train = train.copy()
    for column, seed in zip(columns, seeds):
        cv = StratifiedGroupKFold(n_splits=n_folds, shuffle=True, random_state=seed)
        fold_of_row = np.full(len(train), -1, dtype=int)
        for fold, (_, validation_idx) in enumerate(
            cv.split(train, train["label"], train["source_group"])
        ):
            fold_of_row[validation_idx] = fold
        assert (fold_of_row >= 0).all()
        train[column] = fold_of_row
    return train


def check_cv_folds(train: pd.DataFrame, n_folds: int, seeds: tuple[int, ...],
                   columns: list[str]) -> pd.DataFrame:
    """Periksa: satu lipatan per foto sumber, semua lipatan terisi, tiap kelas ada di tiap lipatan."""
    rows = []
    for column, seed in zip(columns, seeds):
        one_fold = bool((train.groupby("source_group")[column].nunique() == 1).all())
        all_present = sorted(train[column].unique().tolist()) == list(range(n_folds))
        per_fold = (
            train.groupby([column, "label"])["source_group"].nunique().unstack()
            .reindex(columns=list(CLASSES)).fillna(0)
        )
        every_class = bool((per_fold >= 1).all().all())
        rows.append(
            {
                "pengulangan": column,
                "seed": seed,
                "satu_lipatan_per_foto_sumber": one_fold,
                "lima_lipatan_terisi": all_present,
                "setiap_kelas_ada_di_setiap_lipatan": every_class,
                "min_foto_sumber_per_kelas_lipatan": int(per_fold.min().min()),
            }
        )
        assert one_fold and all_present and every_class, f"Lipatan {column} tidak valid"
    return pd.DataFrame(rows).set_index("pengulangan")


def standardizer(train: pd.DataFrame, features: list[str]):
    """Fungsi pembakuan z-score dengan rata-rata dan simpangan baku data latih."""
    mean = train[features].mean()
    scale = train[features].std(ddof=0).replace(0, 1.0)

    def apply(frame: pd.DataFrame) -> np.ndarray:
        return ((frame[features] - mean) / scale).to_numpy(dtype=float)

    return apply


def pairwise_distance(first: np.ndarray, second: np.ndarray) -> np.ndarray:
    """Jarak Euclid semua pasangan baris dari dua larik."""
    diff = first[:, None, :] - second[None, :, :]
    return np.sqrt((diff**2).sum(axis=2))


def nearest_distances(train_z: np.ndarray, train_groups: np.ndarray, test_z: np.ndarray) -> dict:
    """Tiga jarak terdekat: ke salinan foto sumber yang sama, ke foto sumber lain, uji ke latih."""
    distance = pairwise_distance(train_z, train_z)
    np.fill_diagonal(distance, np.inf)
    same = train_groups[:, None] == train_groups[None, :]
    same_group = np.where(same, distance, np.inf).min(axis=1)
    other_group = np.where(~same, distance, np.inf).min(axis=1)
    return {
        "same_group": same_group[np.isfinite(same_group)],
        "other_group": other_group,
        "test_to_train": pairwise_distance(test_z, train_z).min(axis=1),
    }
