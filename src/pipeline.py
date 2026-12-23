"""Pipeline ETL dataset otomotif: Extract -> Transform -> Load."""
from pathlib import Path

import numpy as np
import pandas as pd

# Path dihitung dari lokasi file ini, jadi script bisa dijalankan dari folder mana pun.
ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "automobileEDA_dirty_training.csv"
OUTPUT_PATH = ROOT / "data" / "processed" / "automobileEDA_processed.csv"

CATEGORY_COLS = ["make", "aspiration", "num-of-doors", "body-style", "drive-wheels",
                 "engine-location", "engine-type", "num-of-cylinders", "fuel-system",
                 "horsepower-binned"]
# Format tanggal yang ditemukan pada data mentah
DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y", "%d-%b-%Y"]
WORD_TO_NUMBER = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
                  "eight": 8, "twelve": 12}
SCALE_COLS = ["curb-weight", "engine-size", "horsepower"]
ONE_HOT_COLS = ["aspiration", "body-style", "drive-wheels", "engine-location",
                "engine-type", "fuel-system"]


def load_data(path):
    """Extract: membaca CSV mentah."""
    return pd.read_csv(path)


def inspect_data(df):
    """Menampilkan kondisi awal dataset di terminal."""
    print("\n=== PEMERIKSAAN AWAL ===")
    print("\n5 baris pertama:\n", df.head().to_string())
    print(f"\nJumlah baris: {df.shape[0]}, jumlah kolom: {df.shape[1]}")
    print("\nNama kolom:", list(df.columns))
    print("\nTipe data:\n", df.dtypes.to_string())
    print("\nMissing values per kolom:\n", df.isna().sum().to_string())
    print("\nJumlah baris duplikat:", df.duplicated().sum())
    print("\nNilai unik kolom kategorikal:")
    for col in CATEGORY_COLS:
        print(f"- {col}: {df[col].dropna().unique().tolist()}")


def parse_dates(series):
    """Mencoba tiap format satu per satu supaya hari dan bulan tidak tertukar."""
    result = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    for fmt in DATE_FORMATS:
        result = result.fillna(pd.to_datetime(series, format=fmt, errors="coerce"))
    return result


def clean_data(df):
    """Transform (1): membersihkan data. DataFrame asli tidak diubah."""
    before = df.copy()
    n_duplicates = int(df.duplicated().sum())
    df = df.drop_duplicates().reset_index(drop=True)

    # Seragamkan teks: buang spasi berlebih dan jadikan huruf kecil
    for col in CATEGORY_COLS:
        df[col] = df[col].str.strip().str.lower()
    # AWD (all-wheel drive) digabung ke 4wd karena artinya sejenis
    df["drive-wheels"] = df["drive-wheels"].replace({"awd": "4wd"})

    df["transaction_date"] = parse_dates(df["transaction_date"])

    # Kategori kosong
    df["make"] = df["make"].fillna("unknown")
    doors_mode = df.groupby("body-style")["num-of-doors"].agg(lambda s: s.mode().iat[0])
    df["num-of-doors"] = df["num-of-doors"].fillna(df["body-style"].map(doors_mode))

    # Kata -> angka
    for col in ["num-of-doors", "num-of-cylinders"]:
        df[col] = df[col].map(WORD_TO_NUMBER).astype(int)

    # Angka kosong: diberi penanda dulu, lalu diisi median
    for col in ["price", "stroke", "horsepower"]:
        df[f"{col}_was_missing"] = df[col].isna().astype(int)
    df["price"] = df["price"].fillna(df["price"].median())
    df["stroke"] = df["stroke"].fillna(df["stroke"].median())
    hp_by_group = df.groupby("horsepower-binned")["horsepower"].transform("median")
    df["horsepower"] = df["horsepower"].fillna(hp_by_group).fillna(df["horsepower"].median())

    # Label horsepower yang kosong diturunkan dari nilai horsepower
    derived = pd.cut(df["horsepower"], bins=[0, 101, 155, np.inf],
                     labels=["low", "medium", "high"]).astype(str)
    df["horsepower-binned"] = df["horsepower-binned"].fillna(derived)

    report_cleaning(before, df, n_duplicates)
    return df


def report_cleaning(before, after, n_duplicates):
    """Ringkasan sebelum vs sesudah cleaning."""
    original = before.drop_duplicates().reset_index(drop=True)
    changed = []
    for col in original.columns:
        same = (original[col].astype(str) == after[col].astype(str)) | (
            original[col].isna() & after[col].isna())
        if not same.all() or original[col].dtype != after[col].dtype:
            changed.append(col)
    print("\n=== HASIL CLEANING ===")
    print(f"Jumlah baris: {len(before)} -> {len(after)}")
    print(f"Missing values: {int(before.isna().sum().sum())} -> "
          f"{int(after[before.columns].isna().sum().sum())}")
    print("Baris duplikat dihapus:", n_duplicates)
    print("Kolom yang berubah:", changed)


def min_max_scale(series):
    """Min-Max Scaling: (x - min) / (max - min), hasil 0 sampai 1."""
    return (series - series.min()) / (series.max() - series.min())


def transform_data(df):
    """Transform (2): normalisasi dan encoding. Kolom asli tetap disimpan."""
    df = df.copy()
    for col in SCALE_COLS:
        df[f"{col}_scaled"] = min_max_scale(df[col])

    # Ordinal encoding: kategorinya punya urutan
    df["horsepower_ordinal"] = df["horsepower-binned"].map({"low": 0, "medium": 1, "high": 2})
    # Frequency encoding: merek terlalu banyak untuk one-hot
    df["make_freq"] = df["make"].map(df["make"].value_counts(normalize=True))
    # One-hot encoding: kategori tanpa urutan
    dummies = pd.get_dummies(df[ONE_HOT_COLS], prefix=ONE_HOT_COLS, dtype=int)
    df = pd.concat([df, dummies], axis=1)

    print("\n=== HASIL TRANSFORMASI (3 baris pertama) ===")
    cols = SCALE_COLS + [f"{c}_scaled" for c in SCALE_COLS]
    print(df[cols].head(3).round(3).to_string())
    print("Jumlah kolom setelah transformasi:", df.shape[1])
    return df


def save_data(df, path):
    """Load: menyimpan hasil sebagai file baru."""
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    print(f"\nTersimpan: {path.relative_to(ROOT)} ({df.shape[0]} baris, {df.shape[1]} kolom)")


def main():
    raw = load_data(RAW_PATH)
    inspect_data(raw)
    cleaned = clean_data(raw)
    processed = transform_data(cleaned)
    save_data(processed, OUTPUT_PATH)


if __name__ == "__main__":
    main()
