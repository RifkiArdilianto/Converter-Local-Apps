# ARDTZYY CONVERTER — Offline Document & Image Suite

Aplikasi konverter dokumen dan foto **100% lokal & offline** untuk Windows (berjalan di komputer sendiri tanpa mengirim file ke server internet mana pun). Dibuat dengan tema hitam-putih luar angkasa, background galaksi parallax, meteoroid mengambang, dan animasi kursor meteor merah.

---

## Fitur Utama

### 1. Foto → Foto (Matriks Penuh + Utility)
- Konversi bolak-balik antar **7 format**: `JPG`, `JPEG`, `PNG`, `WebP`, `BMP`, `TIFF`, `GIF` + `ICO`.
- **HD-in Foto (2x–4x + Pertajam):** Upscale resolusi, kurangi noise, dan pertajam detail gambar secara offline.
- **Kompres Foto (Skala)**, **Resize (%)**, **Foto Hitam Putih**, **Putar & Flip**.

### 2. Foto → Dokumen
- **Foto → PDF** & **Gabung Banyak Foto → PDF** (mendukung ukuran asli atau otomatis Fit A4).
- **Foto → DOCX** & **Gabung Banyak Foto → DOCX**.

### 3. Dokumen → Foto
- Render halaman `PDF`, `DOCX`, `PPTX`, `XLSX`, `TXT`, `HTML`, `MD`, `RTF` menjadi `JPG`, `JPEG`, `PNG`, atau `WebP` (otomatis terkemas `.zip` jika lebih dari 1 halaman).

### 4. Dokumen → Dokumen & PDF Tools
- **Kompres PDF (Skala 10%–95%):** Atur tingkat kompresi dari ekstrem hingga ringan.
- **HD-in PDF / Scan (Pertajam):** Bersihkan dan pertajam halaman PDF hasil scan/buram.
- **PDF Tools:** Gabungkan PDF (*Merge*), Pisahkan PDF (*Split* / ekstrak rentang halaman), Putar Halaman, Hapus Halaman, Watermark Teks, Kunci Password (AES-256), Buka Kunci PDF.
- **Konversi Silang 8 Format Dokumen:** `PDF`, `DOCX`, `PPTX`, `XLSX`, `TXT`, `HTML`, `MD`, `RTF` saling mengonversi satu sama lain.

---

## Cara Pakai untuk User Biasa (Non-IT / Tanpa Python)

1. Unduh file **`ARDTZYY-Converter.exe`** dari halaman **Releases** https://github.com/RifkiArdilianto/Converter-Local-Apps/releases/tag/v1.0.0 (atau folder `dist/`).
2. Jalankan file `.exe` tersebut (tunggu 3–5 detik hingga browser otomatis terbuka).
3. **Ganti Nama, Logo & Pasang ke Start Menu Windows:**
   - Klik ikon **`✎`** di sebelah nama aplikasi pada bagian atas halaman.
   - Ubah **Nama Aplikasi**, **Subjudul**, dan pilih **Logo Baru** (`.png`/`.jpg`/`.webp`).
   - Klik **SIMPAN PERMANEN** (tersimpan di folder sistem `%APPDATA%\DocumentConverter\`, tidak hilang walau cache browser dihapus).
   - Klik **PASANG KE START MENU** agar aplikasi muncul di **Windows Search** dengan nama dan logo baru pilihanmu!
   - Untuk menempelkan ke taskbar bawah, cari nama aplikasi di Windows Search → klik kanan → **Pin to taskbar**.

---

## Cara Install & Build untuk Developer (`git clone`)

### Prasyarat
- **Windows 10 / 11**
- **Python 3.11+** terpasang di PATH

### Langkah Setup 1 Perintah
1. Clone repositori:
   ```powershell
   git clone <URL_REPO_KAMU>
   cd "Dokumen Converter"
   ```
2. *(Opsional)* Ubah pengaturan default di `app.config.json`.
3. Jalankan script setup otomatis di terminal:
   ```powershell
   python setup_app.py
   ```
   Script ini otomatis membuat `.venv`, menginstal semua library di `requirements.txt` + PyInstaller, mem-build file `.exe` di folder `dist/`, dan mendaftarkan shortcut ke Windows Start Menu.

### Menjalankan Mode Development (Tanpa Build EXE)
```powershell
.venv\Scripts\python.exe run_app.py
```

---

## Struktur Proyek
```text
Dokumen Converter/
├── app/
│   ├── main.py                 # Server FastAPI & API Branding/Start Menu
│   ├── converters/
│   │   ├── image_tools.py      # Engine konversi & HD foto (Pillow + OpenCV)
│   │   ├── pdf_tools.py        # Engine kompresi, edit, & HD PDF (PyMuPDF)
│   │   └── doc_tools.py        # Engine konversi 8 format dokumen
│   └── static/                 # UI Hitam-Putih Galaxy, Meteor Cursor, & Logo
├── app.config.json             # Konfigurasi default nama & logo
├── run_app.py                  # Launcher standalone untuk .exe
├── setup_app.py                # Installer & builder 1-perintah untuk developer
├── requirements.txt            # Daftar dependensi Python
└── README.md                   # Panduan ini
```
