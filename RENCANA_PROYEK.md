# 📋 ROADMAP & RENCANA PROYEK: ROADGUARD
**Sistem Klasifikasi Kerusakan Permukaan Jalan Berbasis AI (Transfer Learning) dan Web**  
*Mata Kuliah: Pengembangan Aplikasi Berbasis AI | Batas Akhir: Kamis, 03 Desember 2026, 16.00 WIB*

---

## 📌 Ringkasan Eksekutif & Identitas Proyek
* **Nama Aplikasi:** RoadGuard
* **Topik:** Klasifikasi Biner Citra Permukaan Jalan (*Jalan Rusak* vs *Jalan Tidak Rusak*)
* **Metodologi Pengembangan:** Agile Scrum (4 Sprint terstruktur)
* **Hosting Target:** [PythonAnywhere.com](https://www.pythonanywhere.com/) (Free Tier, WSGI Flask)
* **Dataset:** Kombinasi Data Sekunder Resmi (RDDC 2024 berlabel kerusakan: 319 citra) dan Data Primer Lapangan (12 Video Mentah: 1.233 frame) menghasilkan 1.552 citra bersih murni (50:50) untuk klasifikasi biner tanpa kontaminasi.
  * Kelas `jalan_tidak_rusak`: 776 citra (100% Data Primer aspal mulus murni).
  * Kelas `jalan_rusak`: 776 citra (457 Data Primer rusak terverifikasi + 319 RDDC berlabel resmi rusak).
* **Arsitektur Model:** Transfer Learning (MobileNetV2 / EfficientNet-B0) agar performa akurat, hemat RAM, dan responsif di CPU PythonAnywhere

---

## 👥 Struktur Kolaborasi Tim & Pembagian Tugas (Trello)

Semua anggota tim (3 orang) **wajib** berkontribusi dalam pemrograman dan model AI:

| Anggota | Peran Utama | Kontribusi AI & Koding | Kontribusi Non-Teknis |
| :--- | :--- | :--- | :--- |
| **Anggota 1** | *Data Engineer & Pipeline Lead* | Ekstraksi frame video mentah, pembersihan dataset RDDC 2024, pembuatan pipeline augmentasi citra | Pengelolaan Trello, penyusunan bab Dataset & Metodologi Laporan |
| **Anggota 2** | *AI / Deep Learning Specialist* | Perancangan arsitektur Transfer Learning, training, hyperparameter tuning, dan evaluasi matriks | Literatur review jurnal acuan, penulisan bab Hasil & Pembahasan Paper |
| **Anggota 3** | *Fullstack & Deployment Lead* | Pengembangan Web App (Flask), integrasi inferensi model, deployment ke PythonAnywhere | Perancangan UI/UX, penyusunan Slide Presentasi (PPT) & Laporan Akhir |

### Struktur Board Trello yang Dibuat:
1. **List Deskripsi:**
   * Card *Deskripsi Aplikasi*: Ringkasan tujuan, fungsi, dan arsitektur RoadGuard.
   * Card *Identitas Tim*: Nama, NIM, peran tiap anggota.
   * Card *Pembagian Tugas*: Rincian pembagian kerja koding & laporan.
2. **List Rencana Fix:**
   * Seluruh backlog pekerjaan dari Sprint 1 sampai Sprint 4.
3. **List Rencana Berjalan:**
   * Salinan backlog dari Rencana Fix yang dipindahkan per Sprint aktif.
4. **List Progress:**
   * Task yang sedang aktif dikerjakan oleh anggota tim.
5. **List Selesai:**
   * Task yang sudah melalui pengujian / review dan tuntas.

---

## 🔄 Rencana Tahapan Pengembangan (Agile Scrum Sprints)

```
[Sprint 1: 24 - 25 Nov] ──> [Sprint 2: 26 - 27 Nov] ──> [Sprint 3: 28 - 29 Nov] ──> [Sprint 4: 30 Nov - 02 Des] ──> [03 Des: Submit GCR]
  - Board Trello              - Transfer Learning         - Web UI (Flask)            - Penulisan Paper
  - Ekstraksi Data Primer     - Model Training            - Integrasi Model           - Laporan Lengkap
  - Filtering RDDC 2024       - Evaluasi Matriks          - Deploy PythonAnywhere     - Slide PPT & Demo
  - Literatur Review (3 Jurnal)
```

---

### SPRINT 1: Setup Kolaborasi, Literatur Review, dan Rekayasa Dataset
**Periode:** 24 – 25 November 2026

#### 1. Setup Board Trello & Git
* Inisialisasi Trello dengan 5 list wajib.
* Setup repository Git lokal dan GitHub untuk kolaborasi kode.

#### 2. Studi Literatur (Minimal 3 Jurnal Bereputasi 2021–2026)
* Menyeleksi minimal 3 artikel jurnal internasional/nasional terakreditasi (IEEE/Elsevier/Springer/SINTA) mengenai:
  1. *Transfer Learning for Road Surface Damage Classification*.
  2. *Automated Pothole and Crack Detection Using Deep CNN*.
  3. *Lightweight Deep Learning Deployment on Cloud/Edge Devices*.
* Merangkum metode, metrik, dan *benchmark* performa sebagai pembanding karya ilmiah kita.

#### 3. Kurasi Dataset (Primer & Sekunder)
* **Data Primer (dari folder `Video Mentah`):**
  * Script Python (OpenCV) untuk mengekstrak frame dari `1.mp4`, `2.mp4`, dan `3.mp4` (misal 1 frame tiap 15–30 frame untuk menghindari duplikasi).
  * Pemilahan manual/semi-otomatis menjadi citra `jalan_rusak` (pothole/crack lokal) dan `jalan_tidak_rusak` (aspal mulus).
* **Data Sekunder (dari folder `Data Kotor`):**
  * Memanfaatkan dataset RDDC 2024 (`RDDC 2024_image` & `RDDC 2024_label`).
  * Citra dengan anotasi bounding box diklasifikasikan sebagai `jalan_rusak`.
  * Citra tanpa anotasi (atau cropping area bebas kerusakan) diklasifikasikan sebagai `jalan_tidak_rusak`.
* **Standardisasi & Preprocessing:**
  * Resize citra seragam ke ukuran `224x224` piksel (RGB).
  * Normalisasi nilai piksel `[0, 1]` atau standardisasi z-score.
  * Splitting data: **80% Train**, **10% Validation**, **10% Test**.
  * Teknik Augmentasi Data: Random Horizontal Flip, Random Rotation (±15°), Zoom, dan penyesuaian kontras/pencahayaan (simulasi variasi cuaca).

---

### SPRINT 2: Pembangunan Model AI (Transfer Learning) & Pengujian
**Periode:** 26 – 27 November 2026

#### 1. Pemilihan Arsitektur Transfer Learning
* Menggunakan arsitektur backbone yang telah terbukti kuat pada data citra namun hemat komputasi:
  * **Opsi Utama:** **MobileNetV2** atau **MobileNetV3-Small** (sangat ideal untuk hosting gratis PythonAnywhere karena model berukuran < 15 MB dan cepat saat inferensi di CPU).
  * **Opsi Alternatif:** **EfficientNet-B0** atau **ResNet-18**.
* Skema Transfer Learning:
  1. Memuat bobot dasar *pre-trained* ImageNet (*freeze base layers*).
  2. Menambahkan *Custom Classification Head*:
     * `GlobalAveragePooling2D`
     * `Dense(128, activation='relu')`
     * `Dropout(0.3)`
     * `Dense(1, activation='sigmoid')` (Klasifikasi Biner: 0 = Jalan Tidak Rusak, 1 = Jalan Rusak).
  3. Melakukan *fine-tuning* pada beberapa layer teratas setelah konvergensi awal.

#### 2. Training & Hyperparameter Tuning
* Optimizer: Adam / AdamW dengan *Learning Rate Scheduling* (e.g. `1e-4` awal, `ReduceLROnPlateau`).
* Loss Function: *Binary Cross-Entropy*.
* Callbacks: `EarlyStopping` (monitoring `val_loss`) dan `ModelCheckpoint` untuk menyimpan bobot terbaik.

#### 3. Pengujian Komprehensif (Matriks Evaluasi)
* Menguji model pada dataset Test independen (termasuk subset data primer dari video lapangan).
* Mengkalkulasi metrik evaluasi:
  * **Confusion Matrix** (True Positive, False Positive, True Negative, False Negative).
  * **Accuracy, Precision, Recall, F1-Score**.
  * **ROC Curve & AUC Score**.
* Menyimpan grafik evaluasi (*Loss/Accuracy Curves*, *Confusion Matrix Plot*, *ROC Plot*) untuk dimasukkan ke laporan dan paper.

---

### SPRINT 3: Pembuatan Aplikasi Web & Deployment ke PythonAnywhere
**Periode:** 28 – 29 November 2026

#### 1. Arsitektur Aplikasi Web
* **Backend:** **Flask** (Python) — ringan, stabil, dan merupakan standar integrasi WSGI di PythonAnywhere.
* **Frontend:** HTML5, CSS3 modern (TailwindCSS / Bootstrap 5 via CDN), dan JavaScript sederhana:
  * Area drag-and-drop / upload file gambar jalan.
  * Preview citra yang diunggah.
  * Panel hasil prediksi: Label (`Jalan Rusak` / `Jalan Tidak Rusak`), tingkat keyakinan (*confidence score* %), dan indikator visual (badge warna hijau/merah).
  * Informasi edukatif seputar aplikasi dan tim.

#### 2. Optimasi Model untuk PythonAnywhere
* Akun gratis PythonAnywhere memiliki kuota disk ~512 MB dan CPU terbatas.
* Strategi optimasi:
  * Simpan model dalam format bobot teringan (e.g., PyTorch state_dict, TensorFlow Keras `.keras` / `.h5`, atau diekspor ke **ONNX Runtime**).
  * Penggunaan ONNX Runtime memungkinkan inferensi cepat tanpa perlu menginstal dependensi berat seperti TensorFlow GPU di server.

#### 3. Deployment ke PythonAnywhere.com
1. Mendaftar akun di PythonAnywhere.
2. Mengunggah source code web dan bobot model terlatih via Git atau web console.
3. Konfigurasi virtual environment Python (`python3 -m venv venv`) dan instal dependensi (`flask`, `pillow`, `numpy`, `onnxruntime` / `torch-cpu`).
4. Konfigurasi file WSGI PythonAnywhere agar mengarah ke aplikasi Flask (`app.py`).
5. Uji coba live URL (misal: `https://kelompokroadguard.pythonanywhere.com`).

---

### SPRINT 4: Penyusunan Paper Ilmiah, Laporan Lengkap, dan Slide Presentasi
**Periode:** 30 November – 02 Desember 2026

#### 1. Penyusunan Artikel Ilmiah (Jurnal)
* Format naskah mengikuti format IMRAD (*Introduction, Method, Result, Discussion, Conclusion*):
  * **Judul:** Inovatif dan spesifik (misal: *"Klasifikasi Kerusakan Permukaan Jalan Menggunakan Transfer Learning Berbasis MobileNetV2 Terintegrasi Sistem Web"*).
  * **Abstrak & Kata Kunci.**
  * **Pendahuluan:** Urgensi pemeliharaan jalan, bahaya jalan berlubang/rusak, perbandingan 3 jurnal acuan.
  * **Metodologi:** Pengumpulan data primer & sekunder, preprocessing, arsitektur Transfer Learning, metrik evaluasi.
  * **Hasil dan Pembahasan:** Tabel matriks performa, visualisasi kurva loss/akurasi, analisis kesalahan prediksi (*error analysis*).
  * **Kesimpulan & Daftar Pustaka.**

#### 2. Penyusunan Laporan Lengkap Tugas Besar
* Menyusun dokumen laporan sesuai struktur wajib pada ketentuan:
  * Cover Laporan
  * Identitas Kelompok & Rincian Pembagian Tugas
  * Daftar Isi, Daftar Tabel, Daftar Gambar
  * Bab I: Latar Belakang & Tujuan
  * Bab II: Deskripsi Aplikasi, Fitur, dan Dataset (Primer & Sekunder)
  * Bab III: Perancangan Sistem (Arsitektur Model AI & Desain Antarmuka UI)
  * Bab IV: Implementasi & Screenshot Tampilan Web
  * Bab V: Pengujian & Analisis Hasil (Matriks Pengujian)
  * Bab VI: Penutup (Kesimpulan & Saran Pengembangan)
  * Daftar Pustaka (termasuk 3 jurnal acuan)
  * Lampiran: Potongan Kode Kunci, Link Trello, Link Aplikasi Web PythonAnywhere yang aktif.

#### 3. Penyusunan Slide Presentasi (PPT) & Latihan
* Slide presentasi ringkas dan visual (10–15 slide):
  * Latar Belakang Masalah & Solusi RoadGuard
  * Dataset & Metodologi Transfer Learning
  * Demo Singkat Tampilan Web
  * Hasil Pengujian & Matriks Evaluasi
  * Kesimpulan & Pembagian Kontribusi Anggota Tim
* Latihan presentasi untuk memastikan kesiapan saat sesi presentasi sepekan sebelum UAS / pekan UAS.

---

## 🎯 Final Milestone & Checklist Pengumpulan (03 Desember 2026, 16.00 WIB)

| No | Berkas / Komponen | Format | Status Checklist |
| :---: | :--- | :---: | :---: |
| 1 | Source Code Lengkap + Model AI Terlatih | ZIP / Repo Link | 🔲 Siap |
| 2 | Aplikasi Web Online Aktif di PythonAnywhere | URL Publik | 🔲 Siap |
| 3 | Minimal 3 PDF Jurnal Acuan Bereputasi (2021–2026) | PDF | 🔲 Siap |
| 4 | Naskah Artikel Ilmiah yang Dibuat | DOCX / PDF | 🔲 Siap |
| 5 | Laporan Lengkap Tugas Besar (Beserta Link Trello & Web) | PDF | 🔲 Siap |
| 6 | Berkas Slide Presentasi | PPTX / PDF | 🔲 Siap |
| 7 | Trello Board terstruktur (Deskripsi, Rencana, Progress, Selesai) | Link Publik Trello | 🔲 Siap |

---
*Dokumen ini merupakan panduan kerja resmi proyek RoadGuard. Setiap tahapan dapat disesuaikan secara lincah (Agile) sesuai hasil pengujian tiap sprint.*
