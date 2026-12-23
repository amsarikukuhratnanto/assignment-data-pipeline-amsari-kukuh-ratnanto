# Data Preparation & Pipeline Project: Dataset Otomotif

## Deskripsi dataset
Data spesifikasi dan harga mobil (merek, bodi, mesin, tenaga, konsumsi BBM, harga). File input: `automobileEDA_dirty_training.csv`.

## Sumber dataset
`Dataset_Sesi_3.zip` dari mentor, AI Engineering Bootcamp Sesi 3.

## Struktur folder
```
data-pipeline-assignment/
├── data/
│   ├── raw/automobileEDA_dirty_training.csv
│   └── processed/automobileEDA_processed.csv
├── src/pipeline.py
├── documentation/data-flow-diagram.png
├── README.md
└── requirements.txt
```

## Instalasi dan cara menjalankan
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python src/pipeline.py
```

## Alur ETL
| Tahap | Proses |
|---|---|
| Extract | `load_data` membaca CSV dari `data/raw/` |
| Transform | `inspect_data`, `clean_data`, `transform_data` |
| Load | `save_data` menyimpan ke `data/processed/` |

Hasil: `data/processed/automobileEDA_processed.csv`. File mentah tidak pernah ditulis ulang.

## Kondisi awal dataset
- Ukuran: 205 baris, 30 kolom
- Baris duplikat: 4
- Missing values: 17 sel

| Kolom kosong | Jumlah (data mentah) |
|---|---|
| stroke | 4 |
| horsepower | 3 |
| price | 3 |
| transaction_date | 2 |
| make | 2 |
| num-of-doors | 2 |
| horsepower-binned | 1 |

## Permasalahan yang ditemukan
- **Tipe data belum sesuai:** `transaction_date` berupa teks; `num-of-doors` dan `num-of-cylinders` berupa angka yang ditulis dengan kata.
- **Format tanggal campur:** `2025-01-01`, `02/01/2025` (hari/bulan), `01-03-2025` (bulan-hari), `04-Jan-2025`.
- **Penulisan kategori tidak konsisten:** `make` (`ALFA-ROMERO`, `Audi`, `BMW`, spasi berlebih), `body-style` (`SEDAN`, `Sedan`), `drive-wheels` (`RWD`, `AWD`), `fuel-system` (`MPFI`, `Mpfi`).
- **Skala angka berbeda jauh:** misalnya `curb-weight` ribuan, sedangkan `bore` satuan.
- **Nilai tidak wajar:** tidak ditemukan nilai negatif atau mustahil pada kolom angka. Harga dan tenaga yang tinggi dipertahankan karena masuk akal untuk mobil mewah.

## Cleaning dan alasannya
| Kolom | Metode | Alasan |
|---|---|---|
| semua | `drop_duplicates` | Baris kembar membuat statistik bias |
| kolom kategori | `strip` dan `lower` | Nilai yang sama harus ditulis sama |
| drive-wheels | `awd` digabung ke `4wd` | Sama-sama penggerak semua roda |
| transaction_date | dibaca per format | Mencegah hari dan bulan tertukar |
| transaction_date kosong | dibiarkan kosong | Tanggal tidak boleh dikarang |
| make kosong | diisi `unknown` | Merek tidak bisa ditebak dengan pasti |
| num-of-doors kosong | modus per `body-style` | Jumlah pintu erat dengan jenis bodi |
| num-of-doors, num-of-cylinders | kata menjadi angka | Bisa dihitung oleh model |
| price kosong | median | Median tidak mudah terpengaruh harga ekstrem |
| stroke kosong | median | Hanya 4 baris (mesin rotary) |
| horsepower kosong | median per `horsepower-binned` | Lebih dekat daripada median semua mobil |
| horsepower-binned kosong | dihitung dari horsepower (low ≤101, medium ≤155, high >155) | Batas mengikuti kelompok pada data |

Kolom `price_was_missing`, `stroke_was_missing`, dan `horsepower_was_missing` menandai nilai hasil isian.

## Jumlah data sebelum dan sesudah
| | Sebelum | Sesudah |
|---|---|---|
| Baris | 205 | 201 |
| Kolom | 30 | 64 |
| Missing values | 17 | 2 (tanggal) |

## Transformasi
| Kolom | Metode | Alasan | Kolom baru |
|---|---|---|---|
| curb-weight, engine-size, horsepower | Min-Max Scaling | Rentangnya besar, disetarakan ke 0–1 | `*_scaled` |
| horsepower-binned | Ordinal (low=0, medium=1, high=2) | Ada urutan | `horsepower_ordinal` |
| make | Frequency encoding | Terlalu banyak merek untuk one-hot | `make_freq` |
| aspiration, body-style, drive-wheels, engine-location, engine-type, fuel-system | One-hot | Tidak ada urutan | `<kolom>_<kategori>` |

### Contoh sebelum dan sesudah
| Kolom | Sebelum | Sesudah |
|---|---|---|
| curb-weight | 2548 | 0.411 |
| engine-size | 130 | 0.260 |
| horsepower | 111 | 0.294 |
| horsepower-binned | Medium | 1 |
| body-style | convertible | body-style_convertible = 1 |
| make | ALFA-ROMERO | alfa-romero, make_freq = 0.015 |
| transaction_date | 02/01/2025 | 2025-01-02 |

## Catatan dan keterbatasan
- Jika `price` dipakai sebagai target prediksi, buang baris dengan `price_was_missing = 1`.
- Untuk pemodelan, hitung median, frekuensi, dan min-max hanya dari data latih agar tidak terjadi *data leakage*.
- Dibandingkan file referensi, ada beberapa nilai yang berbeda bukan hanya karena penulisan (contoh: merek `Audi` pada baris yang di referensi adalah `honda`). Kesalahan seperti ini tidak bisa dipastikan dari data mentah saja, jadi tidak diubah.
