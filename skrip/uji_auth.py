# ==============================================================================
# ROADGUARD AI - PENGUJIAN OTOMASI AUTENTIKASI MULTI-ROLE (LANGKAH 2)
# ==============================================================================

import os
import sys
import unittest
import json

# Tambahkan jalur root proyek
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)

from app import app
from skrip.database import inisialisasi_database

class UjiAutentikasiRoadGuard(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        """Inisialisasi database dan siapkan test client Flask."""
        inisialisasi_database()
        cls.client = app.test_client()
        app.config["TESTING"] = True

    def test_01_halaman_login_tersedia(self):
        """Memastikan halaman /login dapat diakses secara normal (200 OK)."""
        response = self.client.get("/login")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Portal Akses RoadGuard", response.data)
        self.assertIn(b"Pengguna (Warga)", response.data)
        self.assertIn(b"Pengawas (PUPR)", response.data)
        print("✓ Test 1: Halaman /login aktif dan memuat tab multi-role.")

    def test_02_login_warga_demo_berhasil(self):
        """Memastikan akun warga demo (pengguna1 / warga123) dapat login."""
        payload = {"kontak": "pengguna1", "password": "warga123"}
        response = self.client.post("/api/auth/login-warga",
                                    data=json.dumps(payload),
                                    content_type="application/json")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data.get("status"), "success")
        self.assertIn("Selamat datang", data.get("pesan", ""))
        print("✓ Test 2: Login Warga Terdaftar (pengguna1/warga123) Berhasil.")

    def test_03_login_warga_password_salah(self):
        """Memastikan validasi keamanan menolak password warga yang keliru."""
        payload = {"kontak": "pengguna1", "password": "passwordsalah"}
        response = self.client.post("/api/auth/login-warga",
                                    data=json.dumps(payload),
                                    content_type="application/json")
        self.assertEqual(response.status_code, 401)
        data = response.get_json()
        self.assertEqual(data.get("status"), "error")
        print("✓ Test 3: Password warga yang salah ditolak sistem (401 Unauthorized).")

    def test_04_lapor_cepat_mode_tamu(self):
        """Memastikan warga dapat menggunakan mode Lapor Cepat / Tamu tanpa password."""
        payload = {"nama": "Asep Sunandar", "kontak": "081298765432"}
        response = self.client.post("/api/auth/tamu",
                                    data=json.dumps(payload),
                                    content_type="application/json")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data.get("status"), "success")
        print("✓ Test 4: Mode Lapor Cepat (Tamu) aktif tanpa hambatan password.")

    def test_05_login_petugas_pupr_demo_berhasil(self):
        """Memastikan login pengawas PUPR dengan NIP 12345678 / admin123 sukses."""
        payload = {"nip": "12345678", "password": "admin123"}
        response = self.client.post("/api/auth/login-petugas",
                                    data=json.dumps(payload),
                                    content_type="application/json")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data.get("status"), "success")
        self.assertEqual(data.get("redirect"), "/pengawas/dashboard")
        print("✓ Test 5: Login Petugas Pengawas PUPR (NIP 12345678/admin123) Berhasil.")

    def test_06_login_petugas_nip_salah(self):
        """Memastikan NIP petugas yang tidak terdaftar ditolak sistem."""
        payload = {"nip": "99999999", "password": "admin"}
        response = self.client.post("/api/auth/login-petugas",
                                    data=json.dumps(payload),
                                    content_type="application/json")
        self.assertEqual(response.status_code, 401)
        data = response.get_json()
        self.assertEqual(data.get("status"), "error")
        print("✓ Test 6: NIP fiktif ditolak sistem (401 Unauthorized).")

    def test_07_akses_dashboard_pengawas_terlindungi(self):
        """Memastikan /pengawas/dashboard hanya dapat dibuka setelah login petugas."""
        client_bebas = app.test_client()
        # Akses tanpa login harus diarahkan ke /login
        res_unauth = client_bebas.get("/pengawas/dashboard")
        self.assertEqual(res_unauth.status_code, 302)

        # Login sebagai petugas
        payload = {"nip": "12345678", "password": "admin123"}
        client_bebas.post("/api/auth/login-petugas",
                          data=json.dumps(payload),
                          content_type="application/json")

        # Akses setelah login petugas
        res_auth = client_bebas.get("/pengawas/dashboard")
        self.assertEqual(res_auth.status_code, 200)
        self.assertIn(b"Executive Dashboard Pengawas", res_auth.data)
        self.assertIn(b"Antrean Triase", res_auth.data)
        print("✓ Test 7: Route /pengawas/dashboard terproteksi & sukses dibuka setelah otentikasi NIP.")

    def test_08_logout_membersihkan_sesi(self):
        """Memastikan endpoint /logout menghapus session secara bersih."""
        client = app.test_client()
        client.post("/api/auth/login-petugas",
                    data=json.dumps({"nip": "12345678", "password": "admin123"}),
                    content_type="application/json")
        
        # Cek status sebelum logout
        res_status = client.get("/api/auth/status")
        self.assertTrue(res_status.get_json().get("is_authenticated"))

        # Logout
        client.get("/logout")

        # Cek status sesudah logout
        res_status_after = client.get("/api/auth/status")
        self.assertFalse(res_status_after.get_json().get("is_authenticated"))
        print("✓ Test 8: Logout berhasil membersihkan session.")

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("MENJALANKAN SUITE UJI OTOMASI AUTENTIKASI ROADGUARD...")
    print("=" * 60)
    unittest.main(verbosity=2)
