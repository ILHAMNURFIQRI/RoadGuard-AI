# ==============================================================================
# ROADGUARD AI - KURASI & PENGGABUNGAN ACTIVE LEARNING (HUMAN-IN-THE-LOOP)
# ==============================================================================
# Mengelola kandidat citra hasil verifikasi pengawas PUPR pada folder
# dataset_kandidat/ sebelum digabungkan ke dataset/latih/ untuk retraining.
#
# Penggunaan:
#   python skrip/kurasi_active_learning.py --status
#   python skrip/kurasi_active_learning.py --setujui-semua
#   python skrip/kurasi_active_learning.py --gabung
# ==============================================================================

import argparse
import os
import shutil
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from database import (
    BASE_DIR,
    ambil_daftar_kandidat,
    update_status_kurasi_kandidat,
)


def tampilkan_status():
    """Menampilkan ringkasan jumlah kandidat dataset berdasarkan status kurasi."""
    semua = ambil_daftar_kandidat()
    ringkasan = {}
    for item in semua:
        st = item["status_kurasi"]
        ringkasan[st] = ringkasan.get(st, 0) + 1

    print("=" * 60)
    print("RINGKASAN KANDIDAT DATASET ACTIVE LEARNING")
    print("=" * 60)
    print(f"Total Kandidat Tercatat : {len(semua)}")
    for st in ("MENUNGGU_KURASI", "DISETUJUI", "DITOLAK", "DIGABUNG"):
        print(f"  - {st:<18}: {ringkasan.get(st, 0)}")
    print("=" * 60)


def setujui_semua_pending():
    """Menandai seluruh kandidat MENUNGGU_KURASI menjadi DISETUJUI."""
    pending = ambil_daftar_kandidat(status_kurasi="MENUNGGU_KURASI")
    for item in pending:
        update_status_kurasi_kandidat(item["id"], "DISETUJUI")
    print(f"Berhasil menyetujui {len(pending)} kandidat untuk siap digabung.")


def gabung_ke_dataset_latih():
    """Menyalin kandidat DISETUJUI ke dataset/latih/<label>/ dan menandai DIGABUNG."""
    siap = ambil_daftar_kandidat(status_kurasi="DISETUJUI")
    if not siap:
        print("Tidak ada kandidat berstatus DISETUJUI untuk digabung.")
        return 0

    jumlah_digabung = 0
    for item in siap:
        sumber = os.path.join(BASE_DIR, item["jalur_file"].replace("/", os.sep))
        if not os.path.isfile(sumber):
            print(f"[Lewati] Berkas tidak ditemukan: {sumber}")
            continue

        folder_tujuan = os.path.join(BASE_DIR, "dataset", "latih", item["label_verifikasi"])
        os.makedirs(folder_tujuan, exist_ok=True)
        nama_file = f"al_{os.path.basename(sumber)}"
        tujuan = os.path.join(folder_tujuan, nama_file)
        shutil.copy2(sumber, tujuan)

        update_status_kurasi_kandidat(item["id"], "DIGABUNG")
        jumlah_digabung += 1

    print(f"Berhasil menggabungkan {jumlah_digabung} citra terverifikasi ke dataset/latih/.")
    print("Langkah berikutnya untuk pembaruan model:")
    print("  1. python skrip/pelatihan_model.py")
    print("  2. python skrip/evaluasi_model.py")
    print("  3. python skrip/ekspor_ke_onnx.py")
    return jumlah_digabung


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Kurasi kandidat dataset Active Learning RoadGuard AI")
    parser.add_argument("--status", action="store_true", help="Tampilkan ringkasan kandidat")
    parser.add_argument("--setujui-semua", action="store_true", help="Setujui semua kandidat menunggu kurasi")
    parser.add_argument("--gabung", action="store_true", help="Gabungkan kandidat disetujui ke dataset/latih")
    args = parser.parse_args()

    if args.setujui_semua:
        setujui_semua_pending()
    if args.gabung:
        gabung_ke_dataset_latih()
    if args.status or (not args.setujui_semua and not args.gabung):
        tampilkan_status()
