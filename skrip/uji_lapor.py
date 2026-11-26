# ==============================================================================
# ROADGUARD AI - UJI OTOMASI FORM PELAPORAN WARGA (LANGKAH 3)
# ==============================================================================

import os
import sys
import unittest
import io
from PIL import Image

# Tambahkan root directory
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)

from app import app
from skrip.database import dapatkan_koneksi, inisialisasi_database

class UjiPelaporanWarga(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        """Siapkan test client dan database."""
        inisialisasi_database()
        cls.client = app.test_client()
        app.config["TESTING"] = True

    def test_01_halaman_lapor_dapat_diakses(self):
        """Memastikan halaman /lapor dan /pengguna/lapor aktif memuat form wizard & peta."""
        res = self.client.get("/lapor")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Formulir Pelaporan Kerusakan Jalan", res.data)
        self.assertIn(b"peta-leaflet", res.data)
        self.assertIn(b"Deteksi GPS Saya", res.data)

        res_alias = self.client.get("/pengguna/lapor")
        self.assertEqual(res_alias.status_code, 200)
        print("✓ Test 1: Halaman /lapor dan /pengguna/lapor aktif 200 OK dengan Peta Leaflet & Stepper.")

    def test_02_kirim_laporan_tiket_sukses(self):
        """Memastikan pengiriman laporan warga berhasil menyimpan foto, geolokasi, dan menerbitkan tiket."""
        # Buat gambar dummy JPG untuk simulasi foto jalan
        img = Image.new("RGB", (300, 300), color=(60, 60, 65))
        img_bytes = io.BytesIO()
        img.save(img_bytes, format="JPEG")
        img_bytes.seek(0)

        data = {
            "foto": (img_bytes, "jalan_berlubang_test.jpg"),
            "nama_pelapor": "Rian Hidayat",
            "kontak_pelapor": "081399887766",
            "latitude": "-6.89123",
            "longitude": "107.61456",
            "alamat_lokasi": "Jl. Dipati Ukur No. 35, Lebakgede, Coblong, Kota Bandung",
            "catatan_warga": "Lubang aspal berdiameter 30 cm cukup berbahaya bagi pemotor.",
            "prediksi_ai": "Jalan Rusak",
            "confidence_ai": "93.50"
        }

        res = self.client.post("/api/lapor",
                               data=data,
                               content_type="multipart/form-data")
        self.assertEqual(res.status_code, 200)
        json_data = res.get_json()
        self.assertEqual(json_data.get("status"), "success")
        
        kode_tiket = json_data.get("kode_tiket")
        self.assertTrue(kode_tiket.startswith("#RG-"))
        print(f"✓ Test 2: Pengiriman Laporan Sukses! Kode Tiket Diterbitkan: {kode_tiket}")

        # Periksa apakah tiket tersimpan di database SQLite
        conn = dapatkan_koneksi()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tiket_laporan WHERE kode_tiket = ?", (kode_tiket,))
        row = cursor.fetchone()
        conn.close()

        self.assertIsNotNone(row)
        self.assertEqual(row["nama_pelapor"], "Rian Hidayat")
        self.assertEqual(row["status"], "MENUNGGU_VERIFIKASI")
        self.assertAlmostEqual(row["latitude"], -6.89123, places=4)
        print("✓ Test 3: Verifikasi data tersimpan di SQLite dengan status 'MENUNGGU_VERIFIKASI'.")

        # Periksa file foto tersimpan dan dapat disajikan via /uploads
        url_foto = row["foto_kerusakan"]
        res_foto = self.client.get(url_foto)
        self.assertEqual(res_foto.status_code, 200)
        print(f"✓ Test 4: Foto bukti tersimpan di storage dan dapat diakses via: {url_foto}")

    def test_05_riwayat_laporan_dapat_diakses(self):
        """Memastikan halaman pelacakan /riwayat-laporan menampilkan tiket dengan 4-stage timeline."""
        res = self.client.get("/riwayat-laporan")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Riwayat Tiket Laporan Saya", res.data)
        self.assertIn(b"Menunggu Verifikasi", res.data)
        print("✓ Test 5: Halaman /riwayat-laporan aktif dan menampilkan tiket.")

    def test_06_dashboard_pengawas_memuat_laporan_baru(self):
        """Memastikan laporan baru masuk ke antrean dashboard pengawas PUPR."""
        client_petugas = app.test_client()
        # Login petugas
        client_petugas.post("/api/auth/login-petugas",
                            json={"nip": "12345678", "password": "admin123"})
        
        # Buka dashboard
        res = client_petugas.get("/pengawas/dashboard")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Rian Hidayat", res.data)
        self.assertIn(b"Dipati Ukur", res.data)
        print("✓ Test 6: Laporan baru otomatis masuk ke antrean triase di Dashboard Pengawas PUPR.")

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("MENJALANKAN SUITE UJI FORM PELAPORAN WARGA ROADGUARD (LANGKAH 3)...")
    print("=" * 60)
    unittest.main(verbosity=2)
