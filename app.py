import os
import sys
import time
import io
import base64
from datetime import datetime
from PIL import Image
import numpy as np
import cv2
import csv
from flask import Flask, render_template, request, jsonify, send_from_directory, session, redirect, url_for, Response

# Tambahkan folder skrip agar modul model & database dapat diimpor
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "skrip"))
from ekspor_pdf import buat_pdf_berita_acara, buat_pdf_rekap_bulanan
from database import (
    dapatkan_koneksi,
    inisialisasi_database,
    autentikasi_pengguna,
    daftar_pengguna_baru,
    buat_pengguna_tamu,
    autentikasi_petugas,
    ambil_pengguna_by_id,
    ambil_petugas_by_id,
    ambil_statistik_dashboard,
    ambil_semua_tiket,
    ambil_tiket_by_kode,
    ambil_tiket_by_pengguna,
    simpan_tiket_laporan,
    audit_tiket_laporan,
    update_status_pengerjaan,
    selesaikan_tiket_laporan,
    ambil_data_geospasial_peta,
    catat_kandidat_dataset
)

app = Flask(__name__)
app.secret_key = "roadguard-secret-key-2026-agile-development"
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # Maksimal upload 16 MB

# Inisialisasi Engine Inferensi (Prioritas: ONNX Runtime untuk Kecepatan & Hemat Kuota)
JALUR_ONNX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model", "model_roadguard.onnx")
JALUR_BOBOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model", "model_terbaik.pth")

ORT_SESSION = None
MODEL_PYTORCH = None
ENGINE_AKTIF = "None"

print("=" * 60)
print("MEMUAT ENGINE INFERENSI ROADGUARD AI...")

# 1. Coba Muat ONNX Runtime (Ultra Ringan & 2x Lebih Cepat)
try:
    import onnxruntime as ort
    if os.path.exists(JALUR_ONNX):
        ORT_SESSION = ort.InferenceSession(JALUR_ONNX, providers=["CPUExecutionProvider"])
        ENGINE_AKTIF = "ONNX Runtime (Optimal PythonAnywhere)"
        print(f"Sukses memuat model ONNX dari: {JALUR_ONNX}")
        print(f"Engine Aktif: {ENGINE_AKTIF}")
except Exception as e:
    print(f"ONNX Runtime tidak aktif, mencoba fallback ke PyTorch: {e}")

# 2. Fallback ke PyTorch jika ONNX belum tersedia
TRANSFORMASI = None
if ORT_SESSION is None:
    try:
        import torch
        import torch.nn.functional as F
        from torchvision import transforms
        from model import buat_model_mobilenet_v2

        TRANSFORMASI = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])
        MODEL_PYTORCH = buat_model_mobilenet_v2(jumlah_kelas=2, freeze_backbone=False)
        if os.path.exists(JALUR_BOBOT):
            checkpoint = torch.load(JALUR_BOBOT, map_location=torch.device("cpu"))
            MODEL_PYTORCH.load_state_dict(checkpoint["model_state_dict"])
            print(f"Sukses memuat bobot PyTorch dari: {JALUR_BOBOT}")
        MODEL_PYTORCH.to(torch.device("cpu"))
        MODEL_PYTORCH.eval()
        ENGINE_AKTIF = "PyTorch (CPU)"
        print(f"Engine Aktif: {ENGINE_AKTIF}")
    except Exception as e:
        print(f"Gagal memuat PyTorch: {e}")

print("Engine Inferensi Siap!")
print("=" * 60)

def preprocess_numpy(pil_img):
    """
    Preprocessing citra murni berbasis NumPy & PIL (tanpa dependensi Torch):
    Resize ke 224x224 RGB, normalisasi ImageNet:
    mean = [0.485, 0.456, 0.406], std = [0.229, 0.224, 0.225].
    """
    img_resized = pil_img.resize((224, 224), Image.Resampling.BILINEAR)
    arr = np.array(img_resized, dtype=np.float32) / 255.0
    mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
    std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
    arr = (arr - mean) / std
    # Ubah bentuk dari HWC ke CHW (1, 3, 224, 224)
    arr = np.transpose(arr, (2, 0, 1))
    arr = np.expand_dims(arr, axis=0)
    return arr

def softmax_numpy(logits):
    """Kalkulasi probabilitas Softmax menggunakan NumPy."""
    exp_logits = np.exp(logits - np.max(logits))
    return exp_logits / np.sum(exp_logits)

NAMA_KELAS = ["Jalan Rusak", "Jalan Tidak Rusak"]

def validasi_karakteristik_aspal(bgr_img, sumber="upload"):
    """
    Smart Gatekeeper Cerdas & Adaptif:
    - Mode 'kamera': Filter ketat untuk live stream (mencegah wajah, dinding, atau ruangan).
    - Mode 'upload': Filter fleksibel untuk berkas citra (mengizinkan pemandangan jalan, tanah tepi jalan, pohon).
    """
    if bgr_img is None or bgr_img.size == 0:
        return False, "Citra kosong atau tidak terbaca."

    hsv = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2GRAY)

    sat = hsv[:, :, 1]
    val = hsv[:, :, 2]
    rata_kecerahan = float(np.mean(val))
    rata_saturasi = float(np.mean(sat))
    tekstur_laplacian = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    # 1. Cek Pencahayaan Ekstrem
    if rata_kecerahan < 15.0 or rata_kecerahan > 235.0:
        return False, f"Pencahayaan ekstrem ({rata_kecerahan:.1f}). Butuh pencahayaan memadai."

    # 2. Cek Tekstur Sangat Rata (Kertas kosong / Dinding polos tanpa tekstur)
    if tekstur_laplacian < 8.0:
        return False, f"Tekstur terlalu rata/halus (Variansi: {tekstur_laplacian:.1f}). Bukan permukaan jalan."

    # 3. Cek Saturasi Warna Adaptif
    # Pada mode 'upload', foto jalan sering memuat langit biru, pepohonan hijau, genangan air, atau tone warna.
    # Evaluasi difokuskan pada area jalan (bagian bawah-tengah) agar foto jalan outdoor tidak tertolak.
    if sumber == "kamera":
        if rata_saturasi > 85.0:
            return False, f"Bukan warna aspal (Saturasi warna: {rata_saturasi:.1f} terlalu tinggi untuk aspal)."
    else:
        tinggi, lebar = sat.shape[:2]
        sat_jalan = sat[int(0.45 * tinggi):, int(0.10 * lebar):int(0.90 * lebar)]
        if sat_jalan.size > 0:
            median_sat_jalan = float(np.median(sat_jalan))
            rasio_netral = float(np.mean(sat_jalan < 110))
            if rata_saturasi > 130.0 and (median_sat_jalan > 115.0 or rasio_netral < 0.20):
                return False, f"Bukan warna aspal (Saturasi area jalan: {median_sat_jalan:.1f} terlalu mencolok untuk aspal)."

    # 4. Filter Khusus Mode Kamera Langsung (Mencegah Wajah / Ruangan Masuk)
    if sumber == "kamera":
        # Deteksi Wajah Manusia Halus via YCrCb + Variansi Tekstur
        # (Wajah manusia memiliki tekstur kulit halus < 280, sedangkan tanah/bebatuan > 450)
        ycrcb = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2YCrCb)
        cr = ycrcb[:, :, 1]
        cb = ycrcb[:, :, 2]
        skin_mask = (cr >= 135) & (cr <= 180) & (cb >= 85) & (cb <= 135)
        rasio_kulit = float(np.mean(skin_mask))
        if rasio_kulit > 0.12:
            lap = cv2.Laplacian(gray, cv2.CV_64F)
            var_kulit = float(np.var(lap[skin_mask])) if np.sum(skin_mask) > 50 else 0
            if var_kulit < 280.0:
                return False, f"Terdeteksi wajah atau orang di depan kamera ({rasio_kulit*100:.1f}%). Kamera tidak mendeteksi jalan."

        if tekstur_laplacian < 14.0:
            return False, f"Tekstur terlalu halus (Variansi: {tekstur_laplacian:.1f}) menyerupai dinding/plafon."

    return True, "Valid Permukaan Jalan"

def ekstrak_area_aspal_fokus(bgr_img):
    """
    Memfokuskan ekstraksi pada area permukaan jalan (menghilangkan langit/pepohonan di atas)
    dengan tetap mempertahankan perspektif jalan.
    """
    tinggi, lebar = bgr_img.shape[:2]
    y1, y2 = int(0.20 * tinggi), int(0.98 * tinggi)
    x1, x2 = int(0.08 * lebar), int(0.92 * lebar)
    return bgr_img[y1:y2, x1:x2]

@app.route("/")
def beranda():
    """Halaman utama aplikasi web RoadGuard."""
    return render_template("index.html", user_session=dict(session))

@app.route("/coba-ai")
@app.route("/deteksi-ai")
def halaman_coba_ai():
    """Halaman khusus uji coba deteksi AI (Upload Gambar & Kamera Real-Time)."""
    return render_template("coba_ai.html", user_session=dict(session))

@app.route("/login")
def halaman_login():
    """Halaman portal autentikasi terpadu (Warga & Petugas PUPR)."""
    if session.get("role") == "pengawas":
        return redirect(url_for("dashboard_pengawas"))
    tab = request.args.get("tab", "warga")
    return render_template("login.html", active_tab=tab)

@app.route("/logout")
def proses_logout():
    """Mengakhiri sesi pengguna atau petugas."""
    session.clear()
    return redirect(url_for("beranda"))

@app.route("/api/auth/login-warga", methods=["POST"])
def api_login_warga():
    """Endpoint verifikasi login warga terdaftar."""
    data = request.get_json() or {}
    kontak = data.get("kontak", "").strip()
    password = data.get("password", "")

    if not kontak or not password:
        return jsonify({"status": "error", "pesan": "Username/kontak dan password wajib diisi."}), 400

    user = autentikasi_pengguna(kontak, password)
    if not user:
        return jsonify({"status": "error", "pesan": "Username/kontak atau password salah."}), 401

    session["user_id"] = user["id"]
    session["user_nama"] = user["nama"]
    session["user_kontak"] = user["kontak"]
    session["role"] = "warga"
    session["tipe_akun"] = user["tipe_akun"]
    return jsonify({"status": "success", "pesan": f"Selamat datang, {user['nama']}!", "redirect": "/"})

@app.route("/api/auth/tamu", methods=["POST"])
def api_lapor_tamu():
    """Endpoint aktivasi mode lapor cepat (tamu tanpa password)."""
    data = request.get_json() or {}
    nama = data.get("nama", "").strip()
    kontak = data.get("kontak", "").strip()

    if not nama or not kontak:
        return jsonify({"status": "error", "pesan": "Nama lengkap dan nomor kontak wajib diisi."}), 400

    user_id = buat_pengguna_tamu(nama, kontak)
    session["user_id"] = user_id
    session["user_nama"] = nama
    session["user_kontak"] = kontak
    session["role"] = "warga"
    session["tipe_akun"] = "TAMU"
    return jsonify({"status": "success", "pesan": f"Mode Lapor Cepat aktif untuk {nama}.", "redirect": "/"})

@app.route("/api/auth/daftar-warga", methods=["POST"])
def api_daftar_warga():
    """Endpoint pendaftaran akun warga baru."""
    data = request.get_json() or {}
    nama = data.get("nama", "").strip()
    kontak = data.get("kontak", "").strip()
    password = data.get("password", "")

    if not nama or not kontak or not password:
        return jsonify({"status": "error", "pesan": "Semua field wajib diisi."}), 400

    if len(password) < 6:
        return jsonify({"status": "error", "pesan": "Password minimal 6 karakter."}), 400

    sukses, hasil = daftar_pengguna_baru(nama, kontak, password)
    if not sukses:
        return jsonify({"status": "error", "pesan": hasil}), 400

    session["user_id"] = hasil
    session["user_nama"] = nama
    session["user_kontak"] = kontak
    session["role"] = "warga"
    session["tipe_akun"] = "TERDAFTAR"
    return jsonify({"status": "success", "pesan": "Pendaftaran akun warga berhasil!", "redirect": "/"})

@app.route("/api/auth/login-petugas", methods=["POST"])
def api_login_petugas():
    """Endpoint login petugas pengawas dinas PUPR berbasis NIP."""
    data = request.get_json() or {}
    nip = data.get("nip", "").strip()
    password = data.get("password", "")

    if not nip or not password:
        return jsonify({"status": "error", "pesan": "NIP dan kata sandi wajib diisi."}), 400

    petugas = autentikasi_petugas(nip, password)
    if not petugas:
        return jsonify({"status": "error", "pesan": "NIP atau kata sandi dinas salah."}), 401

    session["petugas_id"] = petugas["id"]
    session["petugas_nama"] = petugas["nama_petugas"]
    session["petugas_nip"] = petugas["nip"]
    session["petugas_jabatan"] = petugas["jabatan"]
    session["role"] = "pengawas"
    return jsonify({"status": "success", "pesan": f"Selamat bertugas, {petugas['nama_petugas']}!", "redirect": "/pengawas/dashboard"})

@app.route("/api/auth/status")
def api_status_auth():
    """Mengembalikan status autentikasi aktif pengguna/petugas."""
    return jsonify({
        "is_authenticated": bool(session.get("user_id") or session.get("petugas_id")),
        "role": session.get("role", "guest"),
        "nama": session.get("user_nama") or session.get("petugas_nama", ""),
        "tipe_akun": session.get("tipe_akun", "")
    })

@app.route("/pengawas/dashboard")
def dashboard_pengawas():
    """Halaman Dashboard Eksekutif Pengawas Dinas PUPR."""
    if session.get("role") != "pengawas":
        return redirect(url_for("halaman_login"))
    stats = ambil_statistik_dashboard()
    tiket_list = ambil_semua_tiket()
    return render_template("dashboard_pengawas.html", stats=stats, tiket_list=tiket_list, petugas=dict(session))

@app.route("/lapor")
@app.route("/pengguna/lapor")
def halaman_lapor():
    """Halaman formulir pelaporan kerusakan jalan warga berbasis AI & Peta GPS."""
    return render_template("lapor.html", user_session=dict(session))

@app.route("/uploads/<path:filename>")
def sajikan_upload(filename):
    """Menyajikan gambar bukti laporan kerusakan jalan atau foto perbaikan."""
    return send_from_directory("uploads", filename)

@app.route("/api/lapor", methods=["POST"])
def api_kirim_laporan():
    """Menerima dan memproses pengiriman laporan tiket kerusakan jalan baru."""
    if "foto" not in request.files:
        return jsonify({"status": "error", "pesan": "Foto bukti kerusakan wajib diunggah."}), 400

    file_foto = request.files["foto"]
    if file_foto.filename == "":
        return jsonify({"status": "error", "pesan": "Berkas foto kosong."}), 400

    nama_pelapor = request.form.get("nama_pelapor", "").strip() or session.get("user_nama", "Warga Masyarakat")
    kontak_pelapor = request.form.get("kontak_pelapor", "").strip() or session.get("user_kontak", "-")
    
    try:
        latitude = float(request.form.get("latitude", 0.0))
        longitude = float(request.form.get("longitude", 0.0))
    except (TypeError, ValueError):
        latitude, longitude = -6.90389, 107.61861

    alamat_lokasi = request.form.get("alamat_lokasi", "").strip()
    catatan_warga = request.form.get("catatan_warga", "").strip()
    prediksi_ai = request.form.get("prediksi_ai", "Jalan Rusak").strip()
    
    try:
        confidence_ai = float(request.form.get("confidence_ai", 90.0))
    except (TypeError, ValueError):
        confidence_ai = 90.0

    if not alamat_lokasi:
        alamat_lokasi = f"Koordinat GPS: {latitude:.5f}, {longitude:.5f}"

    # Kompresi gambar dan simpan ke uploads/kerusakan
    folder_tujuan = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads", "kerusakan")
    os.makedirs(folder_tujuan, exist_ok=True)
    
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    nama_file_simpan = f"kerusakan_{timestamp_str}_{os.urandom(4).hex()}.jpg"
    jalur_simpan = os.path.join(folder_tujuan, nama_file_simpan)

    try:
        # Buka gambar dengan PIL dan kompres
        img = Image.open(file_foto)
        if img.mode != "RGB":
            img = img.convert("RGB")
        # Resize jika terlalu besar (maksimal dimensi 1600px)
        img.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
        img.save(jalur_simpan, "JPEG", quality=85, optimize=True)
    except Exception as e:
        return jsonify({"status": "error", "pesan": f"Gagal memproses gambar: {e}"}), 500

    url_foto = f"/uploads/kerusakan/{nama_file_simpan}"

    data_tiket = {
        "pengguna_id": session.get("user_id"),
        "nama_pelapor": nama_pelapor,
        "kontak_pelapor": kontak_pelapor,
        "foto_kerusakan": url_foto,
        "prediksi_ai": prediksi_ai,
        "confidence_ai": round(confidence_ai, 2),
        "latitude": latitude,
        "longitude": longitude,
        "alamat_lokasi": alamat_lokasi,
        "catatan_warga": catatan_warga
    }

    kode_tiket = simpan_tiket_laporan(data_tiket)

    return jsonify({
        "status": "success",
        "kode_tiket": kode_tiket,
        "pesan": f"Laporan berhasil dikirim dengan nomor tiket {kode_tiket}!",
        "redirect": "/riwayat-laporan"
    })

@app.route("/riwayat-laporan")
def riwayat_laporan_warga():
    """Halaman pemantauan riwayat status tiket laporan warga."""
    pengguna_id = session.get("user_id")
    kontak = session.get("user_kontak")
    tiket_list = ambil_tiket_by_pengguna(pengguna_id, kontak)
    return render_template("riwayat_laporan.html", tiket_list=tiket_list, user_session=dict(session))

def normalisasi_kode_tiket(kode):
    """Menormalisasi kode tiket agar menerima format dengan atau tanpa tanda # maupun URL encode."""
    from urllib.parse import unquote
    if not kode:
        return ""
    kode = unquote(kode).strip()
    if not kode.startswith("#"):
        kode = "#" + kode
    return kode

@app.route("/api/pengawas/tiket/<path:kode_tiket>")
def api_detail_tiket(kode_tiket):
    """Mengambil rincian data lengkap satu tiket laporan."""
    if session.get("role") != "pengawas":
        return jsonify({"status": "error", "pesan": "Akses ditolak."}), 403
    kode_bersih = normalisasi_kode_tiket(kode_tiket)
    tiket = ambil_tiket_by_kode(kode_bersih)
    if not tiket:
        return jsonify({"status": "error", "pesan": "Tiket tidak ditemukan."}), 404
    return jsonify({"status": "success", "tiket": tiket})

@app.route("/api/pengawas/tiket/<path:kode_tiket>/audit", methods=["POST"])
def api_audit_tiket(kode_tiket):
    """Menerima keputusan audit pengawas (Setujui dengan Severity & SLA atau Tolak dengan alasan)."""
    if session.get("role") != "pengawas":
        return jsonify({"status": "error", "pesan": "Akses ditolak."}), 403

    kode_bersih = normalisasi_kode_tiket(kode_tiket)
    petugas_id = session.get("petugas_id")
    data = request.get_json() or {}
    aksi = data.get("aksi")  # 'SETUJUI' atau 'TOLAK'

    if aksi == "SETUJUI":
        severity = data.get("severity", "SEDANG")
        target_sla = data.get("target_sla")
        audit_tiket_laporan(kode_bersih, petugas_id, "SETUJUI", severity=severity, target_sla=target_sla)
        tiket = ambil_tiket_by_kode(kode_bersih)
        if tiket:
            try:
                catat_kandidat_dataset(kode_bersih, tiket.get("foto_kerusakan"), "jalan_rusak", jenis_bukti="BEFORE")
            except Exception:
                pass
        pesan = f"Tiket {kode_bersih} berhasil disetujui dengan tingkat urgensi {severity}."
    elif aksi == "TOLAK":
        alasan = data.get("alasan_penolakan", "Bukan merupakan kerusakan jalan.")
        audit_tiket_laporan(kode_bersih, petugas_id, "TOLAK", alasan_penolakan=alasan)
        if "bukan" in alasan.lower() and "kerusakan jalan" in alasan.lower():
            tiket = ambil_tiket_by_kode(kode_bersih)
            if tiket:
                try:
                    catat_kandidat_dataset(kode_bersih, tiket.get("foto_kerusakan"), "jalan_tidak_rusak", jenis_bukti="BEFORE")
                except Exception:
                    pass
        pesan = f"Tiket {kode_bersih} telah ditolak."
    else:
        return jsonify({"status": "error", "pesan": "Aksi audit tidak valid."}), 400

    return jsonify({"status": "success", "pesan": pesan})

@app.route("/api/pengawas/tiket/<path:kode_tiket>/status", methods=["POST"])
def api_update_status_tiket(kode_tiket):
    """Memperbarui status pengerjaan tiket ke 'SEDANG_DIKERJAKAN'."""
    if session.get("role") != "pengawas":
        return jsonify({"status": "error", "pesan": "Akses ditolak."}), 403

    kode_bersih = normalisasi_kode_tiket(kode_tiket)
    petugas_id = session.get("petugas_id")
    data = request.get_json() or {}
    status_baru = data.get("status", "SEDANG_DIKERJAKAN")
    update_status_pengerjaan(kode_bersih, petugas_id, status_baru)
    return jsonify({"status": "success", "pesan": f"Status tiket {kode_bersih} diperbarui menjadi {status_baru}."})

@app.route("/api/pengawas/tiket/<path:kode_tiket>/selesai", methods=["POST"])
def api_selesaikan_tiket(kode_tiket):
    """Menutup tiket laporan dengan mengunggah foto perbaikan fisik jalan (After) dan catatan."""
    if session.get("role") != "pengawas":
        return jsonify({"status": "error", "pesan": "Akses ditolak."}), 403

    kode_bersih = normalisasi_kode_tiket(kode_tiket)
    petugas_id = session.get("petugas_id")
    
    if "foto" not in request.files:
        return jsonify({"status": "error", "pesan": "Foto bukti perbaikan fisik wajib diunggah."}), 400

    file_foto = request.files["foto"]
    catatan_perbaikan = request.form.get("catatan_perbaikan", "").strip() or "Pekerjaan penambalan jalan telah rampung dikerjakan."

    folder_perbaikan = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads", "perbaikan")
    os.makedirs(folder_perbaikan, exist_ok=True)
    
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    nama_file = f"perbaikan_{timestamp_str}_{os.urandom(4).hex()}.jpg"
    jalur_simpan = os.path.join(folder_perbaikan, nama_file)

    try:
        img = Image.open(file_foto)
        if img.mode != "RGB":
            img = img.convert("RGB")
        img.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
        img.save(jalur_simpan, "JPEG", quality=85, optimize=True)
    except Exception as e:
        return jsonify({"status": "error", "pesan": f"Gagal memproses gambar perbaikan: {e}"}), 500

    url_foto_perbaikan = f"/uploads/perbaikan/{nama_file}"
    selesaikan_tiket_laporan(kode_bersih, petugas_id, url_foto_perbaikan, catatan_perbaikan)
    try:
        catat_kandidat_dataset(kode_bersih, url_foto_perbaikan, "jalan_tidak_rusak", jenis_bukti="AFTER")
    except Exception:
        pass

    return jsonify({
        "status": "success",
        "pesan": f"Tiket {kode_bersih} resmi diselesaikan! Bukti foto perbaikan telah tersimpan.",
        "foto_perbaikan": url_foto_perbaikan
    })

@app.route("/api/pengawas/peta-sebaran")
def api_peta_sebaran():
    """Mengembalikan data geospasial semua tiket untuk visualisasi peta & heatmap."""
    if session.get("role") != "pengawas":
        return jsonify({"status": "error", "pesan": "Akses ditolak."}), 403
    titik_list = ambil_data_geospasial_peta()
    return jsonify({"status": "success", "data": titik_list})

@app.route("/pengawas/ekspor-csv")
def ekspor_laporan_csv():
    """Mengunduh rekapitulasi data laporan penanganan jalan dalam format CSV resmi."""
    if session.get("role") != "pengawas":
        return redirect(url_for("halaman_login"))

    tiket_list = ambil_semua_tiket(limit=1000)
    
    output = io.StringIO()
    # Tambahkan UTF-8 BOM agar terbaca sempurna di Microsoft Excel
    output.write('\ufeff')
    writer = csv.writer(output, delimiter=';')
    
    # Header Kolom
    writer.writerow([
        "Kode Tiket", "Waktu Lapor", "Nama Pelapor", "Kontak Pelapor",
        "Prediksi AI", "Confidence AI (%)", "Latitude", "Longitude",
        "Alamat Lokasi", "Catatan Warga", "Status Penanganan",
        "Tingkat Urgensi", "Target SLA", "Waktu Selesai", "Catatan Perbaikan"
    ])
    
    for t in tiket_list:
        writer.writerow([
            t.get("kode_tiket", ""),
            t.get("waktu_lapor", ""),
            t.get("nama_pelapor", ""),
            t.get("kontak_pelapor", ""),
            t.get("prediksi_ai", ""),
            t.get("confidence_ai", ""),
            t.get("latitude", ""),
            t.get("longitude", ""),
            t.get("alamat_lokasi", ""),
            t.get("catatan_warga", ""),
            t.get("status", ""),
            t.get("severity", ""),
            t.get("target_sla", ""),
            t.get("waktu_selesai", ""),
            t.get("catatan_perbaikan", "")
        ])

    csv_data = output.getvalue()
    nama_file_unduh = f"rekap_roadguard_pupr_{datetime.now().strftime('%Y%m%d')}.csv"
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={nama_file_unduh}"}
    )

@app.route("/pengawas/tiket/<path:kode_tiket>/ekspor-pdf")
def ekspor_tiket_pdf(kode_tiket):
    """Mengunduh Berita Acara Penanganan resmi (PDF) untuk satu tiket laporan."""
    if session.get("role") != "pengawas":
        return redirect(url_for("halaman_login"))

    kode_bersih = normalisasi_kode_tiket(kode_tiket)
    tiket = ambil_tiket_by_kode(kode_bersih)
    if not tiket:
        return jsonify({"status": "error", "pesan": "Tiket tidak ditemukan."}), 404

    pdf_bytes = buat_pdf_berita_acara(tiket, petugas_sesi=dict(session))
    kode_aman = kode_bersih.lstrip("#").replace("/", "_")
    nama_file_unduh = f"berita_acara_{kode_aman}.pdf"
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={nama_file_unduh}"}
    )

@app.route("/pengawas/ekspor-pdf")
def ekspor_rekap_pdf():
    """Mengunduh Rekapitulasi Laporan Penanganan Jalan resmi dalam format PDF."""
    if session.get("role") != "pengawas":
        return redirect(url_for("halaman_login"))

    filter_status = request.args.get("status", "SEMUA").strip().upper()
    stats = ambil_statistik_dashboard()

    if filter_status == "SLA_PRIORITAS":
        semua = ambil_semua_tiket(limit=1000)
        tiket_list = [t for t in semua if t.get("sla_status") in ("OVERDUE", "DUE_SOON")]
    elif filter_status and filter_status != "SEMUA":
        tiket_list = ambil_semua_tiket(status=filter_status, limit=1000)
    else:
        filter_status = "SEMUA"
        tiket_list = ambil_semua_tiket(limit=1000)

    pdf_bytes = buat_pdf_rekap_bulanan(tiket_list, stats, filter_status=filter_status)
    nama_file_unduh = f"rekap_roadguard_pupr_{datetime.now().strftime('%Y%m%d')}.pdf"
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={nama_file_unduh}"}
    )

@app.route("/api/predict", methods=["POST"])
@app.route("/prediksi", methods=["POST"])
def proses_prediksi():
    """API Endpoint untuk memproses citra yang diunggah dan mengembalikan hasil prediksi."""
    if ORT_SESSION is None and MODEL_PYTORCH is None:
        return jsonify({"status": "error", "pesan": "Model AI belum siap di server."}), 500

    if "file" not in request.files:
        return jsonify({"status": "error", "pesan": "Tidak ada berkas yang diunggah."}), 400

    file_unggah = request.files["file"]
    if file_unggah.filename == "":
        return jsonify({"status": "error", "pesan": "Nama berkas kosong."}), 400

    fokus_aspal = request.form.get("fokus_aspal", "false").lower() == "true"
    sumber = request.form.get("sumber", "upload").lower()

    try:
        waktu_mulai = time.time()

        # Baca citra ke dalam memori
        data_bytes = file_unggah.read()
        np_arr = np.frombuffer(data_bytes, np.uint8)
        bgr_cv = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

        if bgr_cv is None:
            return jsonify({"status": "error", "pesan": "Berkas bukan format gambar yang valid."}), 400

        # Jika opsi fokus aspal diaktifkan
        if fokus_aspal:
            bgr_evaluasi = ekstrak_area_aspal_fokus(bgr_cv)
        else:
            bgr_evaluasi = bgr_cv

        # 1. Validasi Smart Gatekeeper (Kontekstual sesuai sumber input)
        valid_jalan, alasan = validasi_karakteristik_aspal(bgr_evaluasi, sumber=sumber)
        if not valid_jalan:
            durasi_ms = int((time.time() - waktu_mulai) * 1000)
            return jsonify({
                "status": "bukan_jalan",
                "label": "Tidak Mendeteksi Jalan",
                "confidence": 0.0,
                "prob_rusak": 0.0,
                "prob_mulus": 0.0,
                "catatan": alasan,
                "waktu_inferensi_ms": durasi_ms,
                "engine": ENGINE_AKTIF
            })

        # 2. Proses Klasifikasi Deep Learning (Prioritas ONNX Runtime)
        rgb_cv = cv2.cvtColor(bgr_evaluasi, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(rgb_cv)

        if ORT_SESSION is not None:
            # Inferensi Berbasis ONNX Runtime (Tanpa Overhead PyTorch)
            arr_input = preprocess_numpy(pil_img)
            nama_input = ORT_SESSION.get_inputs()[0].name
            ort_output = ORT_SESSION.run(None, {nama_input: arr_input})[0]
            probabilitas = softmax_numpy(ort_output[0])
            indeks_kelas = int(np.argmax(probabilitas))
        else:
            # Fallback ke PyTorch jika ONNX Runtime tidak aktif
            tensor_input = TRANSFORMASI(pil_img).unsqueeze(0).to(torch.device("cpu"))
            with torch.no_grad():
                output = MODEL_PYTORCH(tensor_input)
                probabilitas = F.softmax(output, dim=1)[0].cpu().numpy()
                indeks_kelas = int(torch.argmax(output, dim=1).item())

        prob_rusak = float(probabilitas[0] * 100.0)
        prob_mulus = float(probabilitas[1] * 100.0)
        max_prob = max(prob_rusak, prob_mulus)

        durasi_ms = int((time.time() - waktu_mulai) * 1000)

        # 3. Filter Ketidakyakinan Khusus Mode Kamera Langsung
        if sumber == "kamera" and max_prob < 60.0:
            return jsonify({
                "status": "bukan_jalan",
                "label": "Tidak Mendeteksi Jalan",
                "confidence": 0.0,
                "prob_rusak": 0.0,
                "prob_mulus": 0.0,
                "catatan": f"Karakteristik tekstur aspal tidak ditemukan (Keyakinan rendah {max_prob:.1f}%).",
                "waktu_inferensi_ms": durasi_ms,
                "engine": ENGINE_AKTIF
            })

        # 4. Ambang Sensitivitas Deteksi Kerusakan (Optimal Threshold 40%)
        # Mengurangi False Negative (mencegah jalan rusak terlewat sebagai jalan mulus)
        if prob_rusak >= 40.0:
            status_kode = "rusak"
            label_hasil = "Jalan Rusak"
            skor_keyakinan = prob_rusak
        else:
            status_kode = "mulus"
            label_hasil = "Jalan Tidak Rusak"
            skor_keyakinan = prob_mulus

        return jsonify({
            "status": status_kode,
            "label": label_hasil,
            "confidence": round(skor_keyakinan, 2),
            "prob_rusak": round(prob_rusak, 2),
            "prob_mulus": round(prob_mulus, 2),
            "catatan": "Karakteristik permukaan aspal terverifikasi.",
            "waktu_inferensi_ms": durasi_ms,
            "engine": ENGINE_AKTIF
        })

    except Exception as e:
        return jsonify({"status": "error", "pesan": f"Terjadi kesalahan pemrosesan: {str(e)}"}), 500

@app.route("/favicon.ico")
def sajikan_favicon():
    """Menyajikan favicon website."""
    return send_from_directory("static", "favicon.ico", mimetype="image/vnd.microsoft.icon")

@app.route("/static/contoh/<path:filename>")
def sajikan_sampel(filename):
    """Menyajikan gambar sampel uji."""
    return send_from_directory(os.path.join("static", "contoh"), filename)

if __name__ == "__main__":
    # Menjalankan server lokal Flask di port 5000
    print("\n" + "=" * 60)
    print("SERVER FLASK ROADGUARD AKTIF!")
    print("Akses melalui browser di: http://127.0.0.1:5000")
    print("=" * 60 + "\n")
    app.run(host="0.0.0.0", port=5000, debug=True)
