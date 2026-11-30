# 🚀 RENCANA PENGEMBANGAN SELANJUTNYA: ROADGUARD AI (FASE 2)

Dokumen ini merinci rencana pengembangan fitur lanjutan untuk **RoadGuard AI** guna meningkatkan akurasi model AI secara berkelanjutan, memperkuat akuntabilitas administrasi Dinas PUPR, serta mempercepat pengawasan tenggat waktu perbaikan jalan (*SLA*).

---

## 📌 Ringkasan Fitur Prioritas Fase 2

| No | Fitur | Sasaran Pengguna | Dampak Utama |
|---|---|---|---|
| **1** | **Siklus *Active Learning* (*Human-in-the-Loop*)** | Tim AI & Pengawas PUPR | Model AI terus belajar dari data jalan lokal yang terverifikasi |
| **2** | **Ekspor Laporan PDF Resmi (*Berita Acara*)** | Pengawas Dinas PUPR | Dokumen formal siap cetak/SPJ lengkap dengan bukti foto *Before–After* |
| **3** | **Indikator Peringatan Keterlambatan SLA** | Pengawas Dinas PUPR | Mencegah keterlambatan penanganan tiket prioritas di lapangan |

---

## 1. 🧠 Siklus *Active Learning* (*Human-in-the-Loop*)

### Latar Belakang & Tujuan
Setiap hari, warga mengunggah foto kondisi jalan lokal dengan pencahayaan, sudut kamera, dan jenis aspal yang beragam. Keputusan audit pengawas PUPR pada endpoint `/api/pengawas/tiket/<kode_tiket>/audit` merupakan label terverifikasi (*ground truth*) yang sangat bernilai untuk menyempurnakan model **MobileNetV2**.

### Alur Kerja yang Dirancang
1. **Pengumpulan Otomatis Pasca-Audit (`app.py` & `skrip/database.py`):**
   * Saat pengawas memilih **Setujui (`SETUJUI`)** pada laporan kerusakan jalan $\rightarrow$ salinan foto kerusakan (`foto_kerusakan`) ditandai/disalin sebagai kandidat kelas **`jalan_rusak`**.
   * Saat pengawas memilih **Tolak (`TOLAK`)** dengan alasan bukan kerusakan jalan (misalnya jalan baik/mulus yang salah deteksi) atau saat pengawas **Menyelesaikan Tiket (`SELESAI`)** dengan mengunggah foto hasil pengaspalan (`foto_perbaikan`) $\rightarrow$ foto perbaikan yang mulus dapat ditandai sebagai kandidat kelas **`jalan_tidak_rusak`**.
2. **Kurasi & Penyimpanan Terstruktur:**
   * Simpan kandidat citra pada direktori terpisah agar tidak mencemari folder `uploads/` maupun `dataset/` utama secara langsung:
     ```text
     dataset_kandidat/
     ├── jalan_rusak/
     └── jalan_tidak_rusak/
     ```
   * Tambahkan tabel atau kolom pelacakan di `database/roadguard.db` (misalnya `kandidat_dataset` dengan kolom `id`, `kode_tiket`, `jalur_file`, `label_verifikasi`, `status_kurasi`, `waktu_dicatat`) agar foto yang sama tidak masuk dua kali.
3. **Pipeline Pelatihan Ulang & Ekspor ONNX:**
   * Jalankan kurasi berkala oleh tim AI sebelum menggabungkan `dataset_kandidat/` ke `dataset/`.
   * Latih ulang model menggunakan `skrip/pelatihan_model.py` dan evaluasi metrik (`skrip/evaluasi_model.py`).
   * Ekspor bobot terbaik ke format ringan menggunakan `skrip/ekspor_ke_onnx.py` untuk memperbarui `model/model_roadguard.onnx`.

### Kriteria Keberhasilan (*Acceptance Criteria*)
* Foto hasil audit pengawas tersalin/tercatat otomatis tanpa memperlambat respons API audit.
* Terdapat mekanisme cegah duplikasi agar satu tiket hanya menghasilkan maksimal satu entri kandidat per jenis bukti.
* Model baru hasil *retraining* dapat langsung diuji melalui `skrip/uji_web.py` tanpa mengubah alur inferensi di `app.py`.

---

## 2. 📄 Ekspor Laporan PDF Resmi (*Berita Acara*)

### Latar Belakang & Tujuan
Selain rekapitulasi tabel CSV (`/pengawas/ekspor-csv`), Dinas PUPR membutuhkan dokumen resmi berbentuk **PDF (*Berita Acara Penanganan*)** yang siap dicetak atau dilampirkan sebagai bukti pertanggungjawaban administrasi lapangan.

### Spesifikasi Teknis & Desain Dokumen
1. **Pemilihan Library Ringan:**
   * Gunakan **`fpdf2`** (`pip install fpdf2`) karena ukurannya sangat ringan (< 1 MB), murni Python, dan **tidak memerlukan dependensi sistem OS** sehingga tetap aman terhadap batas kuota disk **512 MB** di PythonAnywhere.
2. **Dua Mode Ekspor PDF:**
   * **Berita Acara Per Tiket** (`GET /pengawas/tiket/<kode_tiket>/ekspor-pdf`):
     * **Kop Surat Resmi:** Identitas RoadGuard & Dinas PUPR / Bina Marga.
     * **Metadata Tiket:** Kode tiket (`#RG-...`), waktu lapor, waktu selesai, status penanganan, tingkat urgensi (`severity`), dan target SLA.
     * **Informasi Lokasi & Pelapor:** Nama pelapor, alamat lokasi, serta koordinat GPS (`latitude`, `longitude`) lengkap dengan tautan langsung ke Google Maps / OpenStreetMap.
     * **Komparasi Visual *Before vs After*:** Menampilkan foto kerusakan awal (`foto_kerusakan`) berdampingan dengan foto hasil perbaikan (`foto_perbaikan`) beserta catatan teknis lapangan (`catatan_perbaikan`).
     * **Pengesahan Petugas:** Nama lengkap dan NIP petugas pengawas penanggung jawab (`petugas_id`).
   * **Rekapitulasi Laporan Bulanan PDF** (`GET /pengawas/ekspor-pdf`):
     * Ringkasan KPI (Total Laporan, Selesai, Dalam Pengerjaan, Menunggu Verifikasi) dan daftar tabel tiket sesuai periode/filter aktif.
3. **Integrasi Antarmuka (`templates/dashboard_pengawas.html`):**
   * Tambahkan tombol **"Unduh Berita Acara (PDF)"** di dalam modal detail/penutupan tiket dan tombol **"Ekspor PDF"** di samping tombol Ekspor CSV pada header/toolbar dashboard.

### Kriteria Keberhasilan (*Acceptance Criteria*)
* Dokumen PDF dapat diunduh langsung dari dashboard pengawas dengan ukuran file yang ringkas dan tata letak rapi (tidak terpotong).
* Gambar *Before* dan *After* tampil proporsional, dan jika tiket belum memiliki foto *After*, PDF tetap tergenerate dengan keterangan status terkini.

---

## 3. ⏰ Indikator Peringatan Keterlambatan SLA

### Latar Belakang & Tujuan
Pada tabel `tiket_laporan`, setiap tiket yang disetujui memiliki `target_sla` (tanggal tenggat perbaikan). Tanpa penanda visual otomatis, pengawas berisiko melewatkan tiket yang sudah mendekati atau melewati batas waktu perbaikan.

### Logika Status SLA
Evaluasi dilakukan secara otomatis untuk tiket dengan status aktif **`DISETUJUI`** dan **`SEDANG_DIKERJAKAN`** (tidak berlaku untuk tiket `SELESAI`, `DITOLAK`, atau `MENUNGGU_VERIFIKASI`):

| Kondisi Selisih Hari (`target_sla - hari_ini`) | Status SLA | Tampilan Visual di Dashboard |
|---|---|---|
| `< 0 hari` (Melewati `target_sla`) | **TERLAMBAT (*Overdue*)** | Badge merah tegas bertuliskan `Terlambat X Hari` + aksen pinggiran kartu/baris merah |
| `0` s.d. `2 hari` (Mendekati `target_sla`) | **MENDEKATI TENGGAT (*Due Soon*)** | Badge kuning/oranye peringatan (`Tenggat Hari Ini` / `Sisa X Hari`) |
| `> 2 hari` | **AMAN (*On Track*)** | Badge netral/hijau muda bertuliskan `Sisa X Hari` |

### Rencana Implementasi
1. **Backend (`skrip/database.py`):**
   * Tambahkan kalkulasi `sla_status` (`OVERDUE`, `DUE_SOON`, `ON_TRACK`, `NONE`) dan `sisa_hari_sla` pada hasil fungsi `ambil_semua_tiket()` dan `ambil_tiket_by_kode()`.
   * Tambahkan jumlah tiket `sla_terlambat` dan `sla_mendekati` pada `ambil_statistik_dashboard()`.
2. **Frontend (`templates/dashboard_pengawas.html`):**
   * Tampilkan **Banner / Pill Peringatan SLA** di bagian atas Executive Dashboard jika terdapat tiket terlambat atau mendekati tenggat.
   * Tambahkan **Filter Cepat "Prioritas / Terlambat SLA"** pada daftar tiket agar pengawas dapat langsung memfokuskan disposisi tim ke titik yang paling mendesak.
   * Tampilkan badge status SLA pada setiap baris tabel/kartu tiket dan di *popup* peta sebaran.

### Kriteria Keberhasilan (*Acceptance Criteria*)
* Tiket dengan `target_sla` di masa lalu otomatis memunculkan indikator **Terlambat** dengan jumlah hari keterlambatan yang akurat.
* Tiket yang sudah berstatus `SELESAI` tidak lagi memunculkan peringatan keterlambatan SLA.

---

## 📋 Urutan Eksekusi yang Disarankan

1. **Tahap 1 — Indikator Peringatan SLA** *(Estimasi paling cepat, perubahan terfokus pada `skrip/database.py` & `templates/dashboard_pengawas.html`)*
2. **Tahap 2 — Ekspor Laporan PDF Resmi (*Berita Acara*)** *(Menambah `fpdf2` ke `requirements.txt`, rute ekspor PDF di `app.py`, dan tombol di dashboard pengawas)*
3. **Tahap 3 — Siklus *Active Learning* (*Human-in-the-Loop*)** *(Menambah penyimpanan kandidat dataset pada proses audit/penutupan tiket dan skrip kurasi/retraining)*

Pengambangan selanjutnya mengembangakan menggunakan hardware yang akan di implentasikan kedalam kendaraan umum untuk mendeteksi jalanan yang rusak dan mengirimkan data secara realtime dan nanti akan otomatis di laporkan ke pengawas untuk verifikasi dan penanganan.