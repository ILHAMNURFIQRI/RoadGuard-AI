# ==============================================================================
# ROADGUARD AI - UJI OTOMASI DASHBOARD & AKSI PENGAWAS PUPR (LANGKAH 4 & 5)
# ==============================================================================

import os
import sys
import unittest
import io
from PIL import Image

# Tambahkan root directory
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)

from urllib.parse import quote
from app import app
from skrip.database import dapatkan_koneksi, inisialisasi_database, ambil_tiket_by_kode

class UjiAksiPengawasPUPR(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        """Inisialisasi database dan sesi pengawas."""
        inisialisasi_database()
        cls.client = app.test_client()
        app.config["TESTING"] = True

        # Login sebagai pengawas PUPR
        res_login = cls.client.post("/api/auth/login-petugas", json={
            "nip": "12345678",
            "password": "admin123"
        })
        assert res_login.status_code == 200

    def test_01_audit_setujui_tiket(self):
        """Memastikan pengawas dapat menyetujui tiket dan menetapkan urgensi & target SLA."""
        kode_url = quote("#RG-202611-001")
        payload = {
            "aksi": "SETUJUI",
            "severity": "DARURAT",
            "target_sla": "2026-11-29"
        }
        res = self.client.post(f"/api/pengawas/tiket/{kode_url}/audit", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data.get("status"), "success")

        # Cek database
        tiket = ambil_tiket_by_kode("#RG-202611-001")
        self.assertEqual(tiket["status"], "DISETUJUI")
        self.assertEqual(tiket["severity"], "DARURAT")
        self.assertEqual(tiket["target_sla"], "2026-11-29")
        print("✓ Test 1: Audit Setujui Tiket Sukses (Status: DISETUJUI, Severity: DARURAT, SLA: 2026-11-29).")

    def test_02_disposisi_tim_lapangan(self):
        """Memastikan pengawas dapat memperbarui status menjadi 'SEDANG_DIKERJAKAN'."""
        kode_url = quote("#RG-202611-001")
        payload = { "status": "SEDANG_DIKERJAKAN" }
        res = self.client.post(f"/api/pengawas/tiket/{kode_url}/status", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data.get("status"), "success")

        tiket = ambil_tiket_by_kode("#RG-202611-001")
        self.assertEqual(tiket["status"], "SEDANG_DIKERJAKAN")
        print("✓ Test 2: Disposisi Tim Lapangan Berhasil (Status: SEDANG_DIKERJAKAN).")

    def test_03_selesaikan_tiket_dengan_foto_after(self):
        """Memastikan pengawas dapat menutup tiket dengan bukti foto penambalan fisik (After)."""
        kode_url = quote("#RG-202611-001")
        img = Image.new("RGB", (250, 250), color=(40, 40, 45))
        img_bytes = io.BytesIO()
        img.save(img_bytes, format="JPEG")
        img_bytes.seek(0)

        data = {
            "foto": (img_bytes, "bukti_selesai_hotmix.jpg"),
            "catatan_perbaikan": "Penambalan aspal hotmix dan pemadatan selesai pada 26 Nov 2026. Jalan mulus kembali."
        }

        res = self.client.post(f"/api/pengawas/tiket/{kode_url}/selesai",
                               data=data,
                               content_type="multipart/form-data")
        self.assertEqual(res.status_code, 200)
        json_data = res.get_json()
        self.assertEqual(json_data.get("status"), "success")

        tiket = ambil_tiket_by_kode("#RG-202611-001")
        self.assertEqual(tiket["status"], "SELESAI")
        self.assertIsNotNone(tiket["foto_perbaikan"])
        self.assertIn("hotmix", tiket["catatan_perbaikan"].lower())
        print(f"✓ Test 3: Tiket Berhasil Ditutup (Status: SELESAI, Foto Perbaikan: {tiket['foto_perbaikan']}).")

    def test_04_api_peta_sebaran_geospasial(self):
        """Memastikan endpoint peta sebaran mengembalikan titik koordinat GPS."""
        res = self.client.get("/api/pengawas/peta-sebaran")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data.get("status"), "success")
        self.assertGreaterEqual(len(data.get("data", [])), 1)
        titik_pertama = data["data"][0]
        self.assertIn("latitude", titik_pertama)
        self.assertIn("longitude", titik_pertama)
        print(f"✓ Test 4: Endpoint Peta Spasial Aktif (Memuat {len(data['data'])} titik kerusakan jalan).")

    def test_05_ekspor_csv_rekap_bulanan(self):
        """Memastikan pengawas dapat mengunduh berkas CSV rekapitulasi dinas."""
        res = self.client.get("/pengawas/ekspor-csv")
        self.assertEqual(res.status_code, 200)
        self.assertIn("text/csv", res.headers.get("Content-Type", ""))
        self.assertIn("attachment", res.headers.get("Content-Disposition", ""))
        self.assertIn(b"Kode Tiket;Waktu Lapor", res.data)
        self.assertIn(b"#RG-202611-001", res.data)
        print("✓ Test 5: Ekspor Laporan Bulanan Dinas PUPR (CSV Format) Berhasil Diunduh.")

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("MENJALANKAN SUITE UJI MANAJEMEN PENGAWAS ROADGUARD (LANGKAH 4 & 5)...")
    print("=" * 60)
    unittest.main(verbosity=2)
