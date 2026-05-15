# Penjelasan Folder Data

## Struktur
```
data/
├── db/
│   └── xstream.db          ← SQLite database (auto-created saat pertama upload)
├── uploads/
│   └── dataset_performance.xlsx   ← Dataset asli / file upload mingguan
└── templates/
    └── template_weekly.xlsx       ← Template Excel yang bisa didownload user
```

## Cara Kerja

### `data/uploads/`
- Tempat penyimpanan sementara file Excel yang diupload user lewat dashboard
- File di sini bisa dihapus kapan saja, karena data sudah masuk ke database
- **File pertama kali:** Taruh `dataset_performance.xlsx` di sini

### `data/templates/`
- Berisi template Excel bersih yang bisa didownload user dari halaman Upload
- Sudah ada sheet: PETUNJUK, By Genre, By Channel, By Inhouse, TVN Impact
- Jangan ubah file ini kecuali ingin mengubah format template

### `data/db/xstream.db`
- Database SQLite yang menyimpan semua data historis
- **Auto-created** saat pertama kali upload file
- Backup file ini secara berkala untuk keamanan data
- Boleh dihapus jika ingin reset semua data dari awal

## Upload Data Pertama Kali (Inisialisasi)

Setelah `python app.py`, buka browser → Upload Data → upload file `dataset_performance.xlsx`
Database akan langsung terisi dengan data historis yang ada.

## Format Kolom Wajib

Setiap file Excel yang diupload **wajib** punya sheet berikut:
| Sheet | Kolom Wajib |
|---|---|
| By Genre | GENRE, Tanggal, Tahun, Watch Hour |
| By Channel | GENRE, Channel Name, Tanggal, Tahun, Rank, Watch Hour, Share (%), Weekly Growth, Growth (CAGR) |
| By Inhouse | Genre, Channel Name, Tanggal, Tahun, Rank, % Share, Watch Hour, View Count |
| TVN Impact | Chanel, Tanggal, Tahun, Watch Hour |
