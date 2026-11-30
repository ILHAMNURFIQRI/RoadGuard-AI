# ==============================================================================
# ROADGUARD AI - SUITE UJI OTOMASI FASE 2
# ==============================================================================
# Menguji 3 fitur prioritas pada PENGEMBANGAN_SELANJUTNYA.md:
# 1. Indikator Peringatan Keterlambatan SLA
# 2. Ekspor Laporan PDF Resmi (Berita Acara & Rekap Bulanan)
# 3. Siklus Active Learning (Human-in-the-Loop) & Deduplikasi
# ==============================================================================

import io
import os
import sys
import unittest
from datetime import datetime, timedelta
from PIL import Image

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import app
from skrip.database import (
    BASE_DIR,
    inisialisasi_database,
    dapatkan_koneksi,
    hitung_status_sla,
    simpan_tiket_laporan,
    audit_tiket_laporan,
    catat_kandidat_dataset,
)


def buat_gambar_dummy_bytes(warna=(120, 120, 120)):
    """Membuat berkas JPEG dummy di memori untuk keperluan pengujian."""
    buf = io.BytesIO()
    img = Image.new("RGB", (320, 240), color=warna)
    img.save(buf, format="JPEG")
    buf.seek(0)
    return buf


class UjiFase2RoadGuard(unittest.TestCase):
    """Suite uji verifikasi implementasi Fase 2 RoadGuard AI."""

    @classmethod
    def setUpClass(cls):
        inisialisasi_database()
        app.config["TESTING"] = True
        cls.client = app.test_client()

        # Login sebagai pengawas PUPR
        res = cls.client.post(
            "/api/auth/login-petugas",
            json={"nip": "12345678", "password": "admin123"}
        )
        assert res.status_code == 200, "Gagal login pengawas untuk setup uji Fase 2"

    def test_01_logika_kalkulasi_sla(self):
        """Memastikan hitung_status_sla mengembalikan OVERDUE, DUE_SOON, ON_TRACK, dan NONE secara akurat."""
        hari_ini = datetime.now().date()
        kemarin_2 = (hari_ini - timedelta(days=2)).strftime("%Y-%m-%d")
        besok_1 = (hari_ini + timedelta(days=1)).strftime("%Y-%m-%d")
        lusa_5 = (hari_ini + timedelta(days=5)).strftime("%Y-%m-%d")

        self.assertEqual(
            hitung_status_sla({"status": "DISETUJUI", "target_sla": kemarin_2}),
            ("OVERDUE", -2)
        )
        self.assertEqual(
            hitung_status_sla({"status": "SEDANG_DIKERJAKAN", "target_sla": besok_1}),
            ("DUE_SOON", 1)
        )
        self.assertEqual(
            hitung_status_sla({"status": "DISETUJUI", "target_sla": lusa_5}),
            ("ON_TRACK", 5)
        )
        # Tiket SELESAI tidak boleh memunculkan status terlambat meski target_sla lampau
        self.assertEqual(
            hitung_status_sla({"status": "SELESAI", "target_sla": kemarin_2}),
            ("NONE", None)
        )
        self.assertEqual(
            hitung_status_sla({"status": "MENUNGGU_VERIFIKASI", "target_sla": kemarin_2}),
            ("NONE", None)
        )
        print("✓ Test 1: Logika kalkulasi SLA (OVERDUE, DUE_SOON, ON_TRACK, NONE) akurat.")

    def test_02_indikator_sla_pada_dashboard_dan_peta(self):
        """Memastikan banner peringatan SLA, badge terlambat, dan API peta sebaran tampil."""
        # Buat tiket baru dan setujui dengan target_sla masa lalu
        kode = simpan_tiket_laporan({
            "pengguna_id": 1,
            "nama_pelapor": "Uji SLA Overdue",
            "kontak_pelapor": "08111111111",
            "foto_kerusakan": "/static/contoh/sampel_rusak.jpg",
            "prediksi_ai": "Jalan Rusak",
            "confidence_ai": 91.0,
            "latitude": -6.9000,
            "longitude": 107.6100,
            "alamat_lokasi": "Jl. Uji SLA Overdue No. 1",
            "catatan_warga": "Uji keterlambatan SLA"
        })
        tgl_lampau = (datetime.now().date() - timedelta(days=3)).strftime("%Y-%m-%d")
        audit_tiket_laporan(kode, 1, "SETUJUI", severity="DARURAT", target_sla=tgl_lampau)

        res_dash = self.client.get("/pengawas/dashboard")
        self.assertEqual(res_dash.status_code, 200)
        html = res_dash.get_data(as_text=True)
        self.assertIn("Peringatan Tenggat Waktu SLA", html)
        self.assertIn("Terlambat 3 Hari", html)
        self.assertIn("SLA_PRIORITAS", html)

        res_peta = self.client.get("/api/pengawas/peta-sebaran")
        self.assertEqual(res_peta.status_code, 200)
        data_peta = res_peta.get_json()["data"]
        cocok = [p for p in data_peta if p["kode_tiket"] == kode]
        self.assertTrue(len(cocok) == 1)
        self.assertEqual(cocok[0]["sla_status"], "OVERDUE")
        self.assertEqual(cocok[0]["sisa_hari_sla"], -3)
        print(f"✓ Test 2: Dashboard & Peta menampilkan indikator OVERDUE untuk tiket {kode}.")

    def test_03_ekspor_pdf_berita_acara_dan_rekap(self):
        """Memastikan PDF Berita Acara per tiket (dengan/tanpa foto After) dan Rekap PDF valid."""
        # 1. Tiket selesai (#RG-202611-002 memiliki foto Before & After)
        res_selesai = self.client.get("/pengawas/tiket/%23RG-202611-002/ekspor-pdf")
        self.assertEqual(res_selesai.status_code, 200)
        self.assertEqual(res_selesai.mimetype, "application/pdf")
        self.assertTrue(res_selesai.data.startswith(b"%PDF"))

        # 2. Tiket pending (#RG-202611-001 belum memiliki foto After)
        res_pending = self.client.get("/pengawas/tiket/%23RG-202611-001/ekspor-pdf")
        self.assertEqual(res_pending.status_code, 200)
        self.assertEqual(res_pending.mimetype, "application/pdf")
        self.assertTrue(res_pending.data.startswith(b"%PDF"))

        # 3. Rekap Bulanan PDF & Rekap Filter SLA_PRIORITAS
        res_rekap = self.client.get("/pengawas/ekspor-pdf")
        self.assertEqual(res_rekap.status_code, 200)
        self.assertEqual(res_rekap.mimetype, "application/pdf")
        self.assertTrue(res_rekap.data.startswith(b"%PDF"))

        res_rekap_sla = self.client.get("/pengawas/ekspor-pdf?status=SLA_PRIORITAS")
        self.assertEqual(res_rekap_sla.status_code, 200)
        self.assertTrue(res_rekap_sla.data.startswith(b"%PDF"))
        print("✓ Test 3: Ekspor PDF Berita Acara (Before-After & Pending) dan Rekap Bulanan valid.")

    def test_04_active_learning_audit_dan_deduplikasi(self):
        """Memastikan audit SETUJUI, TOLAK (Bukan Kerusakan Jalan), dan SELESAI mencatat kandidat tanpa duplikasi."""
        # A. Tiket untuk SETUJUI -> jalan_rusak (BEFORE) & SELESAI -> jalan_tidak_rusak (AFTER)
        kode_a = simpan_tiket_laporan({
            "pengguna_id": 1,
            "nama_pelapor": "Uji AL Setujui",
            "kontak_pelapor": "08222222222",
            "foto_kerusakan": "/static/contoh/sampel_rusak.jpg",
            "prediksi_ai": "Jalan Rusak",
            "confidence_ai": 93.5,
            "latitude": -6.9100,
            "longitude": 107.6200,
            "alamat_lokasi": "Jl. Active Learning 1",
            "catatan_warga": "Uji AL"
        })
        url_a = kode_a.replace("#", "%23")
        res_audit = self.client.post(
            f"/api/pengawas/tiket/{url_a}/audit",
            json={"aksi": "SETUJUI", "severity": "SEDANG", "target_sla": "2026-12-05"}
        )
        self.assertEqual(res_audit.status_code, 200)

        # Selesaikan tiket A dengan foto perbaikan
        res_selesai = self.client.post(
            f"/api/pengawas/tiket/{url_a}/selesai",
            data={
                "foto": (buat_gambar_dummy_bytes((50, 50, 50)), "after_al.jpg"),
                "catatan_perbaikan": "Hotmix mulus selesai"
            },
            content_type="multipart/form-data"
        )
        self.assertEqual(res_selesai.status_code, 200)

        # B. Tiket untuk TOLAK ("Bukan Kerusakan Jalan") -> jalan_tidak_rusak (BEFORE)
        kode_b = simpan_tiket_laporan({
            "pengguna_id": 1,
            "nama_pelapor": "Uji AL Tolak",
            "kontak_pelapor": "08333333333",
            "foto_kerusakan": "/static/contoh/sampel_mulus.jpg",
            "prediksi_ai": "Jalan Rusak",
            "confidence_ai": 55.0,
            "latitude": -6.9200,
            "longitude": 107.6300,
            "alamat_lokasi": "Jl. Active Learning 2",
            "catatan_warga": "Bukan jalan"
        })
        url_b = kode_b.replace("#", "%23")
        res_tolak = self.client.post(
            f"/api/pengawas/tiket/{url_b}/audit",
            json={"aksi": "TOLAK", "alasan_penolakan": "Bukan Kerusakan Jalan"}
        )
        self.assertEqual(res_tolak.status_code, 200)

        # Verifikasi database kandidat_dataset & keberadaan file fisik di dataset_kandidat/
        conn = dapatkan_koneksi()
        rows_a = conn.execute(
            "SELECT * FROM kandidat_dataset WHERE kode_tiket = ?", (kode_a,)
        ).fetchall()
        rows_b = conn.execute(
            "SELECT * FROM kandidat_dataset WHERE kode_tiket = ?", (kode_b,)
        ).fetchall()
        conn.close()

        self.assertEqual(len(rows_a), 2)
        labels_a = {r["jenis_bukti"]: r["label_verifikasi"] for r in rows_a}
        self.assertEqual(labels_a.get("BEFORE"), "jalan_rusak")
        self.assertEqual(labels_a.get("AFTER"), "jalan_tidak_rusak")

        self.assertEqual(len(rows_b), 1)
        self.assertEqual(rows_b[0]["label_verifikasi"], "jalan_tidak_rusak")

        for r in list(rows_a) + list(rows_b):
            jalur_fisik = os.path.join(BASE_DIR, r["jalur_file"].replace("/", os.sep))
            self.assertTrue(os.path.isfile(jalur_fisik), f"Berkas kandidat tidak ada: {jalur_fisik}")

        # Uji anti-duplikasi
        ok_dup, _ = catat_kandidat_dataset(kode_a, "/static/contoh/sampel_rusak.jpg", "jalan_rusak", "BEFORE")
        self.assertFalse(ok_dup)
        print(f"✓ Test 4: Active Learning mencatat kandidat dari {kode_a} & {kode_b} serta mencegah duplikasi.")


if __name__ == "__main__":
    print("=" * 60)
    print("MENJALANKAN SUITE UJI FASE 2 ROADGUARD AI...")
    print("=" * 60)
    unittest.main(verbosity=2)
