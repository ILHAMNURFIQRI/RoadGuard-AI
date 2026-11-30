# ==============================================================================
# ROADGUARD AI - MANAJEMEN BASIS DATA (SQLite)
# ==============================================================================
# Modul ini mengelola skema database relasional untuk:
# 1. Tabel 'pengguna': Pelapor warga (akun terdaftar maupun mode tamu)
# 2. Tabel 'petugas': Akun pengawas lapangan / staf Dinas PUPR berbasis NIP
# 3. Tabel 'tiket_laporan': Siklus hidup tiket penanganan kerusakan jalan
# ==============================================================================

import os
import shutil
import sqlite3
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

# Jalur Basis Data
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_DIR = os.path.join(BASE_DIR, "database")
DB_PATH = os.path.join(DB_DIR, "roadguard.db")
UPLOADS_KERUSAKAN = os.path.join(BASE_DIR, "uploads", "kerusakan")
UPLOADS_PERBAIKAN = os.path.join(BASE_DIR, "uploads", "perbaikan")
DATASET_KANDIDAT_DIR = os.path.join(BASE_DIR, "dataset_kandidat")

def dapatkan_koneksi():
    """Membuka koneksi ke database SQLite dengan row_factory dictionary."""
    os.makedirs(DB_DIR, exist_ok=True)
    os.makedirs(UPLOADS_KERUSAKAN, exist_ok=True)
    os.makedirs(UPLOADS_PERBAIKAN, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Memungkinkan akses kolom seperti dictionary
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def inisialisasi_database():
    """Membuat tabel-tabel database jika belum ada dan mengisi data awal (seeding)."""
    conn = dapatkan_koneksi()
    cursor = conn.cursor()

    print("=" * 60)
    print("MENGINISIALISASI BASIS DATA ROADGUARD (SQLite)...")

    # 1. Tabel PENGGUNA (Warga / Pelapor)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS pengguna (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nama TEXT NOT NULL,
        kontak TEXT NOT NULL,
        password_hash TEXT,
        tipe_akun TEXT NOT NULL CHECK(tipe_akun IN ('TERDAFTAR', 'TAMU')),
        waktu_daftar DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # 2. Tabel PETUGAS (Pengawas Dinas PUPR)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS petugas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nip TEXT UNIQUE NOT NULL,
        nama_petugas TEXT NOT NULL,
        jabatan TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        terakhir_login DATETIME
    )
    """)

    # 3. Tabel TIKET_LAPORAN (Siklus Hidup Penanganan Jalan)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS tiket_laporan (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kode_tiket TEXT UNIQUE NOT NULL,
        pengguna_id INTEGER,
        nama_pelapor TEXT NOT NULL,
        kontak_pelapor TEXT NOT NULL,
        
        -- Bukti Visual & Hasil AI (Before)
        foto_kerusakan TEXT NOT NULL,
        prediksi_ai TEXT NOT NULL,
        confidence_ai REAL NOT NULL,
        
        -- Geospasial & Peta Lokasi
        latitude REAL NOT NULL,
        longitude REAL NOT NULL,
        alamat_lokasi TEXT NOT NULL,
        catatan_warga TEXT,
        
        -- Verifikasi & Audit Petugas
        petugas_id INTEGER,
        status TEXT NOT NULL DEFAULT 'MENUNGGU_VERIFIKASI' 
            CHECK(status IN ('MENUNGGU_VERIFIKASI', 'DISETUJUI', 'SEDANG_DIKERJAKAN', 'SELESAI', 'DITOLAK')),
        severity TEXT CHECK(severity IN ('RENDAH', 'SEDANG', 'DARURAT', NULL)),
        target_sla DATE,
        alasan_penolakan TEXT,
        
        -- Bukti Penyelesaian Fisik (After)
        foto_perbaikan TEXT,
        catatan_perbaikan TEXT,
        
        -- Timestamp
        waktu_lapor DATETIME DEFAULT CURRENT_TIMESTAMP,
        waktu_selesai DATETIME,
        
        FOREIGN KEY (pengguna_id) REFERENCES pengguna(id) ON DELETE SET NULL,
        FOREIGN KEY (petugas_id) REFERENCES petugas(id) ON DELETE SET NULL
    )
    """)

    # 4. Tabel KANDIDAT_DATASET (Active Learning / Human-in-the-Loop)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS kandidat_dataset (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kode_tiket TEXT NOT NULL,
        jalur_file TEXT NOT NULL,
        label_verifikasi TEXT NOT NULL CHECK(label_verifikasi IN ('jalan_rusak', 'jalan_tidak_rusak')),
        jenis_bukti TEXT NOT NULL DEFAULT 'BEFORE' CHECK(jenis_bukti IN ('BEFORE', 'AFTER')),
        status_kurasi TEXT NOT NULL DEFAULT 'MENUNGGU_KURASI'
            CHECK(status_kurasi IN ('MENUNGGU_KURASI', 'DISETUJUI', 'DITOLAK', 'DIGABUNG')),
        waktu_dicatat DATETIME DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(kode_tiket, jenis_bukti)
    )
    """)

    conn.commit()

    # --- SEEDING DATA AWAL (DEFAULT ACCOUNTS DEMO) ---

    # 1. Petugas PUPR Demo
    cursor.execute("SELECT id FROM petugas WHERE nip = '12345678'")
    if not cursor.fetchone():
        pwd_hash_petugas = generate_password_hash("admin123")
        cursor.execute("""
        INSERT INTO petugas (nip, nama_petugas, jabatan, password_hash)
        VALUES (?, ?, ?, ?)
        """, (
            "12345678",
            "Petugas Lapangan PUPR",
            "Koordinator Pengawas Lapangan Dinas PUPR",
            pwd_hash_petugas
        ))
        print("✓ Akun Petugas Demo Dibuat:")
        print("  - NIP      : 12345678")
        print("  - Password : admin123")

    # 2. Pengguna Warga Demo
    cursor.execute("SELECT id FROM pengguna WHERE kontak = 'pengguna1'")
    if not cursor.fetchone():
        pwd_hash_warga = generate_password_hash("warga123")
        cursor.execute("""
        INSERT INTO pengguna (nama, kontak, password_hash, tipe_akun)
        VALUES (?, ?, ?, ?)
        """, (
            "Pengguna 1",
            "pengguna1",
            pwd_hash_warga,
            "TERDAFTAR"
        ))
        print("✓ Akun Warga Demo Dibuat:")
        print("  - Username / Kontak : pengguna1")
        print("  - Password          : warga123")

    # 3. Tiket Demo Awal untuk Uji Coba Dashboard
    cursor.execute("SELECT COUNT(*) AS jml FROM tiket_laporan")
    if cursor.fetchone()["jml"] == 0:
        cursor.execute("""
        INSERT INTO tiket_laporan (
            kode_tiket, pengguna_id, nama_pelapor, kontak_pelapor,
            foto_kerusakan, prediksi_ai, confidence_ai,
            latitude, longitude, alamat_lokasi, catatan_warga, status
        ) VALUES (
            '#RG-202611-001', 1, 'Pengguna 1', 'pengguna1',
            '/static/contoh/sampel_rusak.jpg', 'Jalan Rusak', 94.20,
            -6.87321, 107.57582, 'Jl. Sangkuriang No. 14, Dago, Coblong, Kota Bandung',
            'Lubang cukup dalam di lajur kiri dekat tiang listrik, membahayakan pengendara motor saat hujan.',
            'MENUNGGU_VERIFIKASI'
        )
        """)

        cursor.execute("""
        INSERT INTO tiket_laporan (
            kode_tiket, pengguna_id, nama_pelapor, kontak_pelapor,
            foto_kerusakan, prediksi_ai, confidence_ai,
            latitude, longitude, alamat_lokasi, catatan_warga, status,
            severity, target_sla, foto_perbaikan, catatan_perbaikan, waktu_selesai
        ) VALUES (
            '#RG-202611-002', 1, 'Ahmad Fauzi', '08123456789',
            '/static/contoh/sampel_rusak.jpg', 'Jalan Rusak', 89.50,
            -6.90389, 107.61861, 'Jl. Ir. H. Juanda No. 85, Tamansari, Bandung',
            'Retak buaya melebar dan aspal amblas sekitar 5 cm.',
            'SELESAI', 'SEDANG', '2026-11-28',
            '/static/contoh/sampel_mulus.jpg',
            'Penambalan aspal hotmix dan pemadatan roller selesai pada 26 Nov 2026.',
            CURRENT_TIMESTAMP
        )
        """)
        print("✓ Tiket Demo Dibuat: #RG-202611-001 (Pending) & #RG-202611-002 (Selesai)")

    conn.commit()
    conn.close()

    print(f"Basis Data Sukses Disimpan di: {DB_PATH}")
    print("=" * 60)

# ==============================================================================
# FUNGSI-FUNGSI HELPER MANIPULASI DATA (CRUD)
# ==============================================================================

def buat_kode_tiket_baru():
    """Menghasilkan kode tiket terurut bulanan, misal: #RG-202611-001."""
    conn = dapatkan_koneksi()
    cursor = conn.cursor()
    sekarang = datetime.now()
    prefix = f"#RG-{sekarang.strftime('%Y%m')}-"

    cursor.execute("SELECT kode_tiket FROM tiket_laporan WHERE kode_tiket LIKE ? ORDER BY id DESC LIMIT 1", (prefix + "%",))
    terakhir = cursor.fetchone()
    conn.close()

    if terakhir:
        nomor_terakhir = int(terakhir["kode_tiket"].split("-")[-1])
        nomor_baru = nomor_terakhir + 1
    else:
        nomor_baru = 1

    return f"{prefix}{nomor_baru:03d}"

def simpan_tiket_laporan(data):
    """
    Menyimpan laporan tiket baru dari warga.
    data: dict memuat pengguna_id, nama_pelapor, kontak_pelapor, foto_kerusakan,
          prediksi_ai, confidence_ai, latitude, longitude, alamat_lokasi, catatan_warga.
    """
    conn = dapatkan_koneksi()
    cursor = conn.cursor()

    kode_tiket = buat_kode_tiket_baru()
    cursor.execute("""
    INSERT INTO tiket_laporan (
        kode_tiket, pengguna_id, nama_pelapor, kontak_pelapor,
        foto_kerusakan, prediksi_ai, confidence_ai,
        latitude, longitude, alamat_lokasi, catatan_warga, status
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'MENUNGGU_VERIFIKASI')
    """, (
        kode_tiket,
        data.get("pengguna_id"),
        data["nama_pelapor"],
        data["kontak_pelapor"],
        data["foto_kerusakan"],
        data["prediksi_ai"],
        data["confidence_ai"],
        data["latitude"],
        data["longitude"],
        data["alamat_lokasi"],
        data.get("catatan_warga", "")
    ))

    conn.commit()
    conn.close()
    return kode_tiket

def hitung_status_sla(tiket_dict):
    """
    Menghitung status SLA ('OVERDUE', 'DUE_SOON', 'ON_TRACK', 'NONE')
    dan selisih hari (target_sla - hari_ini) untuk tiket aktif.
    """
    status = tiket_dict.get("status")
    target_sla = tiket_dict.get("target_sla")
    if status not in ("DISETUJUI", "SEDANG_DIKERJAKAN") or not target_sla:
        return "NONE", None

    try:
        tgl_sla = datetime.strptime(str(target_sla).strip()[:10], "%Y-%m-%d").date()
    except ValueError:
        return "NONE", None

    selisih = (tgl_sla - datetime.now().date()).days
    if selisih < 0:
        return "OVERDUE", selisih
    elif selisih <= 2:
        return "DUE_SOON", selisih
    return "ON_TRACK", selisih

def perkaya_info_sla(tiket_dict):
    """Menambahkan field sla_status dan sisa_hari_sla ke dictionary tiket."""
    sla_status, sisa_hari = hitung_status_sla(tiket_dict)
    tiket_dict["sla_status"] = sla_status
    tiket_dict["sisa_hari_sla"] = sisa_hari
    return tiket_dict

def ambil_statistik_dashboard():
    """Mengambil ringkasan metrik untuk dashboard eksekutif pengawas."""
    conn = dapatkan_koneksi()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) AS total FROM tiket_laporan")
    total = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS pending FROM tiket_laporan WHERE status = 'MENUNGGU_VERIFIKASI'")
    pending = cursor.fetchone()["pending"]

    cursor.execute("SELECT COUNT(*) AS pengerjaan FROM tiket_laporan WHERE status IN ('DISETUJUI', 'SEDANG_DIKERJAKAN')")
    pengerjaan = cursor.fetchone()["pengerjaan"]

    cursor.execute("SELECT COUNT(*) AS selesai FROM tiket_laporan WHERE status = 'SELESAI'")
    selesai = cursor.fetchone()["selesai"]

    cursor.execute("""
    SELECT status, target_sla
    FROM tiket_laporan
    WHERE status IN ('DISETUJUI', 'SEDANG_DIKERJAKAN') AND target_sla IS NOT NULL
    """)
    sla_terlambat = 0
    sla_mendekati = 0
    for row in cursor.fetchall():
        sla_status, _ = hitung_status_sla(dict(row))
        if sla_status == "OVERDUE":
            sla_terlambat += 1
        elif sla_status == "DUE_SOON":
            sla_mendekati += 1

    conn.close()
    return {
        "total": total,
        "pending": pending,
        "pengerjaan": pengerjaan,
        "selesai": selesai,
        "sla_terlambat": sla_terlambat,
        "sla_mendekati": sla_mendekati
    }

def ambil_semua_tiket(status=None, limit=50):
    """Mengambil daftar tiket laporan dengan filter status opsional."""
    conn = dapatkan_koneksi()
    cursor = conn.cursor()
    if status and status != 'SEMUA':
        cursor.execute("""
        SELECT t.*, p.nama_petugas
        FROM tiket_laporan t
        LEFT JOIN petugas p ON t.petugas_id = p.id
        WHERE t.status = ?
        ORDER BY t.id DESC LIMIT ?
        """, (status, limit))
    else:
        cursor.execute("""
        SELECT t.*, p.nama_petugas
        FROM tiket_laporan t
        LEFT JOIN petugas p ON t.petugas_id = p.id
        ORDER BY t.id DESC LIMIT ?
        """, (limit,))
    
    baris = cursor.fetchall()
    conn.close()
    return [perkaya_info_sla(dict(b)) for b in baris]

def ambil_tiket_by_kode(kode_tiket):
    """Mengambil detail satu tiket laporan berdasarkan kode tiket."""
    kode_tiket = kode_tiket.strip()
    if not kode_tiket.startswith("#"):
        kode_tiket = "#" + kode_tiket
    conn = dapatkan_koneksi()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT t.*, p.nama_petugas, p.nip, p.jabatan
    FROM tiket_laporan t
    LEFT JOIN petugas p ON t.petugas_id = p.id
    WHERE t.kode_tiket = ?
    """, (kode_tiket,))
    tiket = cursor.fetchone()
    conn.close()
    return perkaya_info_sla(dict(tiket)) if tiket else None

def ambil_tiket_by_pengguna(pengguna_id=None, kontak=None):
    """Mengambil daftar tiket laporan milik seorang pengguna/pelapor."""
    conn = dapatkan_koneksi()
    cursor = conn.cursor()
    if pengguna_id:
        cursor.execute("SELECT * FROM tiket_laporan WHERE pengguna_id = ? ORDER BY id DESC", (pengguna_id,))
    elif kontak:
        cursor.execute("SELECT * FROM tiket_laporan WHERE kontak_pelapor = ? ORDER BY id DESC", (kontak,))
    else:
        cursor.execute("SELECT * FROM tiket_laporan ORDER BY id DESC LIMIT 20")
    baris = cursor.fetchall()
    conn.close()
    return [dict(b) for b in baris]

def audit_tiket_laporan(kode_tiket, petugas_id, aksi, severity=None, target_sla=None, alasan_penolakan=None):
    """
    Memproses audit pengawas PUPR:
    - aksi = 'SETUJUI': ubah status jadi DISETUJUI, tetapkan severity & target_sla.
    - aksi = 'TOLAK': ubah status jadi DITOLAK, tetapkan alasan_penolakan.
    """
    conn = dapatkan_koneksi()
    cursor = conn.cursor()

    if aksi == 'SETUJUI':
        cursor.execute("""
        UPDATE tiket_laporan
        SET status = 'DISETUJUI',
            petugas_id = ?,
            severity = ?,
            target_sla = ?,
            alasan_penolakan = NULL
        WHERE kode_tiket = ?
        """, (petugas_id, severity, target_sla, kode_tiket))
    elif aksi == 'TOLAK':
        cursor.execute("""
        UPDATE tiket_laporan
        SET status = 'DITOLAK',
            petugas_id = ?,
            alasan_penolakan = ?
        WHERE kode_tiket = ?
        """, (petugas_id, alasan_penolakan, kode_tiket))

    conn.commit()
    conn.close()
    return True

def update_status_pengerjaan(kode_tiket, petugas_id, status_baru):
    """Memperbarui status pengerjaan tiket (misal: 'SEDANG_DIKERJAKAN')."""
    conn = dapatkan_koneksi()
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE tiket_laporan
    SET status = ?,
        petugas_id = ?
    WHERE kode_tiket = ?
    """, (status_baru, petugas_id, kode_tiket))
    conn.commit()
    conn.close()
    return True

def selesaikan_tiket_laporan(kode_tiket, petugas_id, foto_perbaikan, catatan_perbaikan):
    """
    Menutup tiket laporan dengan bukti penyelesaian fisik (After)
    dan mengubah status menjadi 'SELESAI'.
    """
    conn = dapatkan_koneksi()
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE tiket_laporan
    SET status = 'SELESAI',
        petugas_id = ?,
        foto_perbaikan = ?,
        catatan_perbaikan = ?,
        waktu_selesai = CURRENT_TIMESTAMP
    WHERE kode_tiket = ?
    """, (petugas_id, foto_perbaikan, catatan_perbaikan, kode_tiket))
    conn.commit()
    conn.close()
    return True

def ambil_data_geospasial_peta():
    """Mengambil titik-titik koordinat laporan untuk peta sebaran & heatmap dinas PUPR."""
    conn = dapatkan_koneksi()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT kode_tiket, latitude, longitude, status, severity, target_sla,
           alamat_lokasi, foto_kerusakan, prediksi_ai, confidence_ai, waktu_lapor
    FROM tiket_laporan
    ORDER BY id DESC
    """)
    baris = cursor.fetchall()
    conn.close()
    return [perkaya_info_sla(dict(b)) for b in baris]

def autentikasi_pengguna(kontak, password):
    """Memvalidasi login warga terdaftar."""
    conn = dapatkan_koneksi()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM pengguna WHERE kontak = ? AND tipe_akun = 'TERDAFTAR'", (kontak.strip(),))
    user = cursor.fetchone()
    conn.close()

    if user and user["password_hash"] and check_password_hash(user["password_hash"], password):
        return dict(user)
    return None

def daftar_pengguna_baru(nama, kontak, password):
    """Mendaftarkan akun warga baru ke database."""
    conn = dapatkan_koneksi()
    cursor = conn.cursor()
    
    # Cek apakah kontak sudah ada
    cursor.execute("SELECT id FROM pengguna WHERE kontak = ?", (kontak.strip(),))
    if cursor.fetchone():
        conn.close()
        return False, "Nomor WhatsApp atau Email sudah terdaftar."

    pwd_hash = generate_password_hash(password)
    cursor.execute("""
    INSERT INTO pengguna (nama, kontak, password_hash, tipe_akun)
    VALUES (?, ?, ?, 'TERDAFTAR')
    """, (nama.strip(), kontak.strip(), pwd_hash))
    
    user_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return True, user_id

def buat_pengguna_tamu(nama, kontak):
    """Membuat atau mengambil data warga pelapor mode tamu (lapor cepat)."""
    conn = dapatkan_koneksi()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM pengguna WHERE kontak = ? AND tipe_akun = 'TAMU'", (kontak.strip(),))
    ada = cursor.fetchone()
    if ada:
        # Perbarui nama jika berubah
        cursor.execute("UPDATE pengguna SET nama = ? WHERE id = ?", (nama.strip(), ada["id"]))
        conn.commit()
        user_id = ada["id"]
    else:
        cursor.execute("""
        INSERT INTO pengguna (nama, kontak, tipe_akun)
        VALUES (?, ?, 'TAMU')
        """, (nama.strip(), kontak.strip()))
        user_id = cursor.lastrowid
        conn.commit()

    conn.close()
    return user_id

def autentikasi_petugas(nip, password):
    """Memvalidasi login petugas dinas PUPR menggunakan NIP."""
    conn = dapatkan_koneksi()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM petugas WHERE nip = ?", (nip.strip(),))
    petugas = cursor.fetchone()

    if petugas and check_password_hash(petugas["password_hash"], password):
        # Update waktu terakhir login
        cursor.execute("UPDATE petugas SET terakhir_login = CURRENT_TIMESTAMP WHERE id = ?", (petugas["id"],))
        conn.commit()
        conn.close()
        return dict(petugas)

    conn.close()
    return None

def ambil_pengguna_by_id(user_id):
    """Mengambil profil pengguna berdasarkan ID."""
    conn = dapatkan_koneksi()
    cursor = conn.cursor()
    cursor.execute("SELECT id, nama, kontak, tipe_akun, waktu_daftar FROM pengguna WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    conn.close()
    return dict(user) if user else None

def ambil_petugas_by_id(petugas_id):
    """Mengambil profil petugas berdasarkan ID."""
    conn = dapatkan_koneksi()
    cursor = conn.cursor()
    cursor.execute("SELECT id, nip, nama_petugas, jabatan, terakhir_login FROM petugas WHERE id = ?", (petugas_id,))
    petugas = cursor.fetchone()
    conn.close()
    return dict(petugas) if petugas else None

def catat_kandidat_dataset(kode_tiket, sumber_foto_url, label_verifikasi, jenis_bukti="BEFORE"):
    """
    Menyalin citra bukti terverifikasi pengawas ke folder dataset_kandidat/
    dan mencatatnya ke tabel kandidat_dataset (mencegah duplikasi per tiket & jenis bukti).
    """
    if label_verifikasi not in ("jalan_rusak", "jalan_tidak_rusak"):
        return False, "Label verifikasi tidak valid."
    if jenis_bukti not in ("BEFORE", "AFTER"):
        return False, "Jenis bukti tidak valid."
    if not sumber_foto_url:
        return False, "Jalur foto sumber kosong."

    rel_sumber = str(sumber_foto_url).strip().lstrip("/\\")
    jalur_sumber = os.path.join(BASE_DIR, rel_sumber.replace("/", os.sep))
    if not os.path.isfile(jalur_sumber):
        return False, f"Berkas sumber tidak ditemukan: {jalur_sumber}"

    conn = dapatkan_koneksi()
    cursor = conn.cursor()

    # Pastikan tabel tersedia jika DB lama belum di-reinit
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS kandidat_dataset (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kode_tiket TEXT NOT NULL,
        jalur_file TEXT NOT NULL,
        label_verifikasi TEXT NOT NULL CHECK(label_verifikasi IN ('jalan_rusak', 'jalan_tidak_rusak')),
        jenis_bukti TEXT NOT NULL DEFAULT 'BEFORE' CHECK(jenis_bukti IN ('BEFORE', 'AFTER')),
        status_kurasi TEXT NOT NULL DEFAULT 'MENUNGGU_KURASI'
            CHECK(status_kurasi IN ('MENUNGGU_KURASI', 'DISETUJUI', 'DITOLAK', 'DIGABUNG')),
        waktu_dicatat DATETIME DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(kode_tiket, jenis_bukti)
    )
    """)

    cursor.execute(
        "SELECT id FROM kandidat_dataset WHERE kode_tiket = ? AND jenis_bukti = ?",
        (kode_tiket, jenis_bukti)
    )
    if cursor.fetchone():
        conn.close()
        return False, "Kandidat untuk tiket dan jenis bukti ini sudah tercatat."

    folder_kelas = os.path.join(DATASET_KANDIDAT_DIR, label_verifikasi)
    os.makedirs(folder_kelas, exist_ok=True)

    _, ext = os.path.splitext(jalur_sumber)
    ext = ext or ".jpg"
    kode_aman = kode_tiket.lstrip("#").replace("/", "_")
    nama_file_tujuan = f"{kode_aman}_{jenis_bukti.lower()}{ext}"
    jalur_tujuan = os.path.join(folder_kelas, nama_file_tujuan)

    shutil.copy2(jalur_sumber, jalur_tujuan)
    jalur_relatif = os.path.relpath(jalur_tujuan, BASE_DIR).replace("\\", "/")

    cursor.execute("""
    INSERT INTO kandidat_dataset (kode_tiket, jalur_file, label_verifikasi, jenis_bukti, status_kurasi)
    VALUES (?, ?, ?, ?, 'MENUNGGU_KURASI')
    """, (kode_tiket, jalur_relatif, label_verifikasi, jenis_bukti))
    conn.commit()
    conn.close()
    return True, jalur_relatif

def ambil_daftar_kandidat(status_kurasi=None):
    """Mengambil daftar kandidat dataset Active Learning."""
    conn = dapatkan_koneksi()
    cursor = conn.cursor()
    if status_kurasi:
        cursor.execute("SELECT * FROM kandidat_dataset WHERE status_kurasi = ? ORDER BY id DESC", (status_kurasi,))
    else:
        cursor.execute("SELECT * FROM kandidat_dataset ORDER BY id DESC")
    baris = cursor.fetchall()
    conn.close()
    return [dict(b) for b in baris]

def update_status_kurasi_kandidat(kandidat_id, status_baru):
    """Memperbarui status kurasi kandidat dataset."""
    conn = dapatkan_koneksi()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE kandidat_dataset SET status_kurasi = ? WHERE id = ?",
        (status_baru, kandidat_id)
    )
    conn.commit()
    conn.close()
    return True

if __name__ == "__main__":
    inisialisasi_database()
