# 🛣️ RoadGuard AI
### Sistem Klasifikasi & Pelaporan Terpadu Kerusakan Permukaan Jalan Berbasis MobileNetV2 ONNX & GIS

[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.0+-EE4C2C.svg?logo=pytorch&logoColor=white)](https://pytorch.org/)
[![ONNX Runtime](https://img.shields.io/badge/ONNX-Runtime-005CED.svg?logo=onnx&logoColor=white)](https://onnxruntime.ai/)
[![Flask](https://img.shields.io/badge/Flask-Web%20App-black.svg?logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![Leaflet.js](https://img.shields.io/badge/Leaflet-GIS%20Mapping-199900.svg?logo=leaflet&logoColor=white)](https://leafletjs.com/)
[![TailwindCSS](https://img.shields.io/badge/Tailwind-CSS-38B2AC.svg?logo=tailwind-css&logoColor=white)](https://tailwindcss.com/)

---

## 📌 Ringkasan Proyek
**RoadGuard** adalah sistem pemantauan dan pelaporan kerusakan jalan cerdas yang menggabungkan teknologi *Deep Learning Transfer Learning* (**MobileNetV2**) yang diekspor ke **ONNX Runtime** dengan sistem informasi geospasial (**Leaflet.js & OpenStreetMap**). Sistem ini menghubungkan partisipasi aktif warga (pelapor) dengan alur kerja operasional dinas terkait (Dinas PUPR / Bina Marga) secara transparan dan akuntabel.

---

## ✨ Fitur Utama

### 1. 👥 Multi-Role & Dual Workspace
- **Warga / Pelapor:** 
  - Login akun terdaftar untuk menyimpan riwayat tiket.
  - Opsi **Lapor Cepat (Mode Tamu)** cukup menggunakan Nama & WhatsApp/Email tanpa registrasi kata sandi.
  - Linimasa pelacakan tiket (*4-Stage Lifecycle Tracker*): `Laporan Masuk` $\rightarrow$ `Disetujui` $\rightarrow$ `Pengerjaan Fisik` $\rightarrow$ `Tuntas`.
  - Komparasi bukti fisik **Before vs After** (foto kerusakan awal vs foto hasil penambalan hotmix).
- **Pengawas (Dinas PUPR / Bina Marga):**
  - Autentikasi staf dinas berbasis **NIP**.
  - **Executive Dashboard:** Ringkasan metrik KPI (*Total Tiket, Pending, Pengerjaan, Tuntas*).
  - **Triase & Audit Tiket:** Setujui laporan (*Urgensi: Darurat/Sedang/Rendah & Target SLA*) atau Tolak (*Alasan: Spam/Duplikat/Buram*).
  - **Disposisi Tim Lapangan:** Pembaruan status ke *Sedang Dikerjakan*.
  - **Penutupan Tiket (*Closing*):** Pengunggahan foto hasil pengaspalan (*After*) dan catatan teknis lapangan.
  - **Peta Sebaran & Heatmap Kepadatan:** Visualisasi spasial kluster titik jalan berlubang menggunakan `leaflet.heat` untuk perencanaan anggaran pengaspalan skala besar.
  - **Ekspor Laporan Resmi (CSV):** Unduhan rekapitulasi penanganan jalan berstandar *UTF-8 BOM* (Excel-ready).

### 2. 🧠 Pipeline AI Cepat & Andal
- **Arsitektur Model:** MobileNetV2 (Transfer Learning dengan *Fine-Tuning* lapisan atas).
- **Format Inferensi:** ONNX Runtime (~23 ms per citra pada CPU biasa).
- **Smart Gatekeeper:** Deteksi penyaringan objek non-jalan (muka, kulit manusia, atau dinding) untuk mencegah *false positive* pada kamera webcam/langsung.
- **Decision Thresholding:** Ambang sensitivitas kerusakan diatur pada $P(\text{rusak}) \ge 40\%$ guna meminimalkan *False Negative* (lubang jalan tidak terlewat).

---

## 📊 Performa Model AI
- **Total Dataset:** 1.408 citra seimbang (*Jalan Rusak* vs *Jalan Mulus*).
- **Akurasi Validasi:** **94.29%**
- **Akurasi Data Uji:** **88.03%**
- **Skor ROC-AUC:** **0.9504**
- **Recall Kerusakan:** **84.51%**
- **Ukuran Model ONNX:** **9.08 MB**

---

## 🚀 Panduan Instalasi & Menjalankan Lokal

### 1. Kloning Repositori
```bash
git clone https://github.com/USERNAME_ANDA/NAMA_REPO.git
cd NAMA_REPO
```

### 2. Siapkan Virtual Environment (Disarankan)
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux / MacOS
python3 -m venv venv
source venv/bin/activate
```

### 3. Pasang Dependensi
```bash
pip install -r requirements.txt
```

### 4. Jalankan Aplikasi
```bash
python app.py
```
Akses sistem di browser melalui tautan: **`http://127.0.0.1:5000`**

---

## 🔑 Akun Bawaan (Demo Testing)

| Peran | Kredensial Akses | Kata Sandi | Tujuan |
|---|---|---|---|
| **Pengawas Dinas PUPR** | NIP: `12345678` | `admin123` | Executive Dashboard, Audit, Heatmap, Ekspor CSV |
| **Pengguna (Warga Terdaftar)** | Kontak: `pengguna1` | `warga123` | Form Lapor, Pelacakan Riwayat Tiket |
| **Warga (Mode Tamu / Cepat)** | Nama & No. WhatsApp | *(Tanpa Password)* | Pelaporan instan tanpa akun |

---

## 📁 Struktur Direktori
```text
RoadGuard/
├── app.py                     # Entry point server web Flask & REST API
├── requirements.txt           # Daftar dependensi Python
├── wsgi_pythonanywhere.py     # Konfigurasi deployment server cloud
├── database/
│   └── roadguard.db           # Basis data SQLite relasional
├── model/
│   ├── model_roadguard.onnx   # Bobot inferensi ONNX runtime
│   └── model_terbaik.pth      # Checkpoint PyTorch MobileNetV2
├── dataset/                   # Dataset latih, validasi, dan uji (1.408 citra)
├── skrip/
│   ├── database.py            # Skema dan operasi CRUD data
│   ├── model.py               # Definisi arsitektur MobileNetV2
│   ├── uji_auth.py            # Suite uji otomatis autentikasi
│   ├── uji_lapor.py           # Suite uji otomatis form pelaporan
│   └── uji_pengawas.py        # Suite uji otomatis audit & disposisi
├── static/                    # Berkas CSS, JS kustom, dan ikon
├── templates/
│   ├── index.html             # Halaman portal beranda & deteksi AI
│   ├── login.html             # Portal autentikasi terpadu multi-role
│   ├── lapor.html             # Formulir pelaporan wizard 3 tahap & Leaflet
│   ├── riwayat_laporan.html   # Pelacakan tiket & komparasi Before vs After
│   └── dashboard_pengawas.html# Dashboard eksekutif triase & heatmap PUPR
└── uploads/                   # Penyimpanan citra kerusakan & perbaikan
```

---

## 🧪 Menjalankan Pengujian Otomasi
Proyek ini dilengkapi dengan unit test lengkap untuk memastikan stabilitas kode:
```bash
# Uji Autentikasi
python skrip/uji_auth.py

# Uji Form Pelaporan & Leaflet
python skrip/uji_lapor.py

# Uji Dashboard & Aksi Pengawas
python skrip/uji_pengawas.py
```

---

## 👨‍💻 Kontributor
Dikembangkan sebagai proyek riset cerdas & rekayasa perangkat lunak untuk pemantauan infrastruktur jalan berbasis AI.
