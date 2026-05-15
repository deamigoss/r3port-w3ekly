# Xstream Weekly Dashboard

Dashboard web untuk laporan channel performance mingguan Xstream & CubMu — berbasis **Plotly Dash** (Python).

---

## Cara Pakai

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Jalankan di lokal
```bash
python app.py
```
Buka browser: `http://localhost:8050`

### 3. Alur upload data mingguan
1. Masuk ke menu **Upload Data**
2. Upload file Excel dengan sheet: `By Genre`, `By Channel`, `By Inhouse`, `TVN Impact`
3. Setiap sheet wajib punya kolom `tanggal` dan `tahun`
4. Dashboard otomatis terupdate setelah upload

---

## Struktur Kolom Excel

### Sheet: By Genre
| Kolom | Keterangan |
|---|---|
| Genre | Nama genre |
| Tanggal | Label periode (misal: "22 - 28 Mar") |
| Tahun | Tahun angka (misal: 2026) |
| Watch Hour | Total watch hour genre tersebut |

### Sheet: By Channel
| Kolom | Keterangan |
|---|---|
| Genre | Nama genre channel |
| Channel Name | Nama channel |
| Tanggal | Label periode |
| Tahun | Tahun |
| Rank | Peringkat channel |
| Watch Hour | Total watch hour |
| Share (%) | % share watch hour |
| Weekly Growth | % perubahan vs minggu lalu (desimal, misal -0.113) |
| Growth CAGR | CAGR (desimal) |

### Sheet: By Inhouse
| Kolom | Keterangan |
|---|---|
| Channel Name | Nama channel in-house |
| Genre | Genre |
| Tanggal | Label periode |
| Tahun | Tahun |
| Rank | Peringkat |
| Watch Hour | Total watch hour |
| View Count | Jumlah view |
| Share (%) | % share |

### Sheet: TVN Impact
| Kolom | Keterangan |
|---|---|
| Channel | Nama channel Korea |
| Tanggal | Label periode |
| Tahun | Tahun |
| Watch Hour | Total watch hour |

---

## Deploy ke Railway (gratis)

1. Push project ke GitHub
2. Login ke [railway.app](https://railway.app)
3. New Project → Deploy from GitHub repo
4. Set start command: `gunicorn app:server -b 0.0.0.0:$PORT`
5. Railway otomatis kasih URL publik

---

## Struktur File

```
xstream_dashboard/
├── app.py                    ← entry point, jalankan ini
├── config.py                 ← semua konfigurasi
├── requirements.txt
├── assets/
│   ├── custom.css            ← styling Transvision brand
│   └── logo_transvision.png
├── data/
│   ├── db/xstream.db         ← SQLite (auto-created)
│   └── uploads/              ← temp storage
├── layouts/
│   ├── sidebar.py
│   ├── overview.py
│   ├── upload.py
│   └── historical.py
├── callbacks/
│   ├── upload_cb.py
│   ├── overview_cb.py
│   ├── genre_cb.py
│   ├── channel_cb.py
│   ├── inhouse_cb.py
│   └── historical_cb.py
└── utils/
    ├── db.py                 ← SQLite helper
    ├── parser.py             ← Excel parser
    └── pdf_export.py         ← PDF generator
```
