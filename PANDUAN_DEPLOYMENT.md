# 🚀 PANDUAN LENGKAP DEPLOYMENT ROADGUARD KE PYTHONANYWHERE.COM

Panduan ini disusun untuk **Anggota 3 (Fullstack & Deployment Lead)** dan seluruh tim untuk mempublikasikan aplikasi web **RoadGuard** ke hosting publik gratis [PythonAnywhere.com](https://www.pythonanywhere.com/).

---

## ⚡ STRATEGI OPTIMASI RESOURCE PYTHONANYWHERE
Akun gratis PythonAnywhere memiliki kuota disk terbatas sebesar **512 MB** dan CPU bersama (*shared CPU*).
Jika kita menginstal framework PyTorch standar (`torch` + `torchvision`), ukuran instalasinya dapat mencapai **> 600 MB - 1 GB**, yang akan langsung menyebabkan error **"Disk Quota Exceeded"**.

### Solusi RoadGuard AI: Model ONNX Runtime
Kami telah mengoptimasi arsitektur inferensi:
1. **Model ONNX Ringan:** Bobot MobileNetV2 diekspor ke format ONNX (`model/model_roadguard.onnx`) dengan ukuran hanya **9.08 MB**.
2. **Library ONNX Runtime:** Hanya membutuhkan modul `onnxruntime` (~16 MB) + `numpy` + `pillow` + `flask`, tanpa perlu menginstal PyTorch sama sekali di server.
3. **Penghematan Kuota:** Total pemakaian disk virtual environment hanya **~65 - 75 MB** (hanya memakai ~14% dari batas kuota 512 MB).
4. **Kecepatan Inferensi CPU:** Eksekusi ONNX Runtime di CPU sekitar **2.17x lebih cepat** (~23 ms vs ~50 ms PyTorch).

---

## 📋 Daftar Berkas yang Diunggah
Untuk menjaga kuota disk tetap hemat, **JANGAN** unggah folder `Video Mentah/`, `Data Kotor/`, atau `dataset/`.

Cukup unggah berkas-berkas esensial aplikasi web:
* `app.py`
* `requirements.txt`
* `wsgi_pythonanywhere.py`
* Folder `model/` (khususnya `model_roadguard.onnx` [9.08 MB], `model_terbaik.pth` opsional)
* Folder `templates/` (berisi `index.html`)
* Folder `static/` (berisi `js/` dan `contoh/`)
* Folder `skrip/` (berisi `model.py` untuk fallback)

---

## 🛠️ Langkah-Langkah Deployment (Step-by-Step)

### Langkah 1: Pendaftaran Akun PythonAnywhere
1. Kunjungi situs resmi: [https://www.pythonanywhere.com/](https://www.pythonanywhere.com/).
2. Buat akun gratis (*Beginner Account*).
3. Catat **username** Anda (misalnya: `kelompokroadguard`). Domain publik Anda nantinya adalah:  
   `https://<username>.pythonanywhere.com`

---

### Langkah 2: Mengunggah Berkas Proyek ke PythonAnywhere
Tersedia 2 cara mudah:

#### Cara A: Menggunakan GitHub (Paling Cepat & Rapi - Sangat Disarankan)
1. Push proyek RoadGuard ke repositori GitHub Anda.
2. Di Dashboard PythonAnywhere, buka menu **Consoles** $\rightarrow$ klik **Bash**.
3. Di terminal Bash PythonAnywhere, clone repositori:
   ```bash
   git clone https://github.com/<username_github>/RoadGuard.git
   ```

#### Cara B: Mengunggah Manual via Web Files
1. Di Dashboard PythonAnywhere, buka menu **Files**.
2. Buat direktori baru bernama `RoadGuard`.
3. Kompres proyek Anda di laptop menjadi file `.zip` (abaikan folder video/dataset besar), unggah file `.zip` tersebut, lalu ekstrak melalui konsol Bash:
   ```bash
   unzip RoadGuard.zip
   ```

---

### Langkah 3: Setup Virtual Environment & Dependensi Ringan
Di terminal **Bash** PythonAnywhere, jalankan perintah berikut secara berurutan:

```bash
# 1. Masuk ke direktori proyek
cd ~/RoadGuard

# 2. Buat virtual environment menggunakan Python 3.10
python3.10 -m venv venv

# 3. Aktifkan virtual environment
source venv/bin/activate

# 4. Perbarui pip
pip install --upgrade pip

# 5. Pasang dependensi ringan (HANYA butuh ~70 MB disk!)
pip install -r requirements.txt
```

> **Catatan Teknis:** Perintah di atas akan menginstal `flask`, `pillow`, `numpy`, `opencv-python-headless`, dan `onnxruntime`. Proses instalasi selesai hanya dalam 1 - 2 menit dan tidak akan menghabiskan kuota disk.

---

### Langkah 4: Konfigurasi Web App di PythonAnywhere
1. Di dashboard utama PythonAnywhere, klik tab menu **Web**.
2. Klik tombol **Add a new web app**.
3. Jika muncul pilihan domain, klik Next (gunakan domain default `<username>.pythonanywhere.com`).
4. Pada pilihan framework, pilih **Manual configuration (not Django)** $\rightarrow$ Pilih **Python 3.10**.
5. Setelah web app dibuat, lakukan konfigurasi path berikut di halaman tab **Web**:

   * **Bagian Virtualenv:**
     Klik path virtualenv dan isi:
     ```
     /home/<username>/RoadGuard/venv
     ```
     *(Ganti `<username>` dengan nama akun PythonAnywhere Anda)*.

   * **Bagian Code:**
     * **Source code:** `/home/<username>/RoadGuard`
     * **Working directory:** `/home/<username>/RoadGuard`

   * **Bagian WSGI configuration file:**
     1. Klik link file WSGI (misalnya: `/var/www/<username>_pythonanywhere_com_wsgi.py`).
     2. Hapus seluruh isi default file tersebut.
     3. Salin dan tempel kode berikut:
        ```python
        import sys
        import os

        # Ganti dengan username PythonAnywhere Anda
        USERNAME = "<username>"

        project_home = f"/home/{USERNAME}/RoadGuard"
        if project_home not in sys.path:
            sys.path.insert(0, project_home)

        from app import app as application
        ```
     4. Klik tombol hijau **Save** di pojok kanan atas.

---

### Langkah 5: Reload dan Uji Coba Web Online!
1. Kembali ke tab **Web**.
2. Klik tombol hijau besar: **Reload `<username>.pythonanywhere.com`**.
3. Buka alamat web Anda di browser:  
   `https://<username>.pythonanywhere.com`
4. Selamat! Aplikasi web **RoadGuard** telah live di internet dan siap diuji coba oleh penguji, dosen, atau audiens dengan inferensi cepat berbasis ONNX Runtime.
