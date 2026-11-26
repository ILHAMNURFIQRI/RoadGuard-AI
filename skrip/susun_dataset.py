import os
import glob
import random
import shutil
from PIL import Image

def kumpulkan_daftar_citra_bersih():
    """
    Mengumpulkan citra secara bersih murni 100%:
    - Kelas Jalan Tidak Rusak: 100% dari Data Primer mulus murni (776 frame terverifikasi).
      TIDAK MENGGUNAKAN citra tanpa label dari RDDC yang terbukti terkontaminasi test set rusak.
    - Kelas Jalan Rusak: Gabungan 457 frame rusak Data Primer + 319 citra rusak berlabel resmi RDDC
      sehingga jumlah kedua kelas seimbang sempurna (776 vs 776).
    """
    # 1. Data Primer Mulus Murni
    primer_normal = glob.glob(os.path.join("Data Primer", "jalan_tidak_rusak", "*.jpg"))
    primer_rusak = glob.glob(os.path.join("Data Primer", "jalan_rusak", "*.jpg"))

    # 2. Data Sekunder RDDC Resmi Rusak (HANYA yang memiliki anotasi label kotak pembatas)
    rddc_folder_gambar = os.path.join("Data Kotor", "RDDC 2024_image")
    rddc_folder_label = os.path.join("Data Kotor", "RDDC 2024_label")
    rddc_semua_gambar = glob.glob(os.path.join(rddc_folder_gambar, "*.*"))

    rddc_resmi_rusak = []
    for jalur_img in rddc_semua_gambar:
        nama_dasar = os.path.splitext(os.path.basename(jalur_img))[0]
        jalur_label = os.path.join(rddc_folder_label, f"{nama_dasar}.txt")
        if os.path.exists(jalur_label) and os.path.getsize(jalur_label) > 0:
            rddc_resmi_rusak.append(jalur_img)

    target_jumlah = len(primer_normal)  # 776 citra

    print("=== PENGUMPULAN DATASET BERSIH TANPA KONTAMINASI ===")
    print(f"- Data Primer Mulus Murni (Jalan Tidak Rusak) : {len(primer_normal)} citra")
    print(f"- Data Primer Rusak Terverifikasi             : {len(primer_rusak)} citra")
    print(f"- Total RDDC Berlabel Resmi Rusak Tersedia    : {len(rddc_resmi_rusak)} citra")

    # Ambil sampel dari RDDC resmi rusak untuk menggenapi kelas rusak menjadi target_jumlah
    kebutuhan_rddc_rusak = max(0, target_jumlah - len(primer_rusak))
    random.seed(42)
    if kebutuhan_rddc_rusak > 0:
        sampel_rddc_rusak = random.sample(rddc_resmi_rusak, kebutuhan_rddc_rusak)
        total_rusak = primer_rusak + sampel_rddc_rusak
    else:
        sampel_rddc_rusak = []
        total_rusak = primer_rusak[:target_jumlah]

    random.shuffle(total_rusak)
    random.shuffle(primer_normal)

    print(f"\nKomposisi Kelas Final Seimbang:")
    print(f"- Total Jalan Rusak        : {len(total_rusak)} ({len(primer_rusak)} Primer + {len(sampel_rddc_rusak)} RDDC)")
    print(f"- Total Jalan Tidak Rusak  : {len(primer_normal)} (100% Primer Mulus Murni)")

    return total_rusak, primer_normal

def proses_dan_simpan(daftar_jalur, folder_keluaran, ukuran_target=(224, 224)):
    """
    Mengubah ukuran citra menjadi 224x224 RGB dan menyimpannya ke folder tujuan.
    """
    os.makedirs(folder_keluaran, exist_ok=True)
    berhasil = 0
    for jalur in daftar_jalur:
        try:
            with Image.open(jalur) as img:
                img_rgb = img.convert("RGB")
                img_resized = img_rgb.resize(ukuran_target, Image.Resampling.BICUBIC)
                
                awalan = "primer" if "Data Primer" in jalur else "rddc"
                nama_file = f"{awalan}_{os.path.splitext(os.path.basename(jalur))[0]}.jpg"
                jalur_simpan = os.path.join(folder_keluaran, nama_file)
                img_resized.save(jalur_simpan, "JPEG", quality=95)
                berhasil += 1
        except Exception as e:
            print(f"Gagal memproses {jalur}: {e}")
    return berhasil

def bagi_dan_susun_dataset(ukuran_target=(224, 224), rasio_latih=0.8, rasio_validasi=0.1, rasio_uji=0.1):
    """
    Membagi dataset menjadi 80% Latih, 10% Validasi, dan 10% Uji.
    """
    daftar_rusak, daftar_normal = kumpulkan_daftar_citra_bersih()
    
    kategori_kelas = {
        "jalan_rusak": daftar_rusak,
        "jalan_tidak_rusak": daftar_normal
    }

    folder_dataset_utama = "dataset"

    # Bersihkan folder dataset lama sebelum membuat ulang
    if os.path.exists(folder_dataset_utama):
        shutil.rmtree(folder_dataset_utama)
    os.makedirs(folder_dataset_utama, exist_ok=True)

    for nama_kelas, daftar_file in kategori_kelas.items():
        total = len(daftar_file)
        n_latih = int(total * rasio_latih)
        n_val = int(total * rasio_validasi)
        
        file_latih = daftar_file[:n_latih]
        file_val = daftar_file[n_latih:n_latih + n_val]
        file_uji = daftar_file[n_latih + n_val:]

        print(f"\nMemproses kelas '{nama_kelas}' (Total: {total}):")
        print(f"  - Data Latih    : {len(file_latih)}")
        print(f"  - Data Validasi : {len(file_val)}")
        print(f"  - Data Uji      : {len(file_uji)}")

        folder_latih = os.path.join(folder_dataset_utama, "latih", nama_kelas)
        folder_val = os.path.join(folder_dataset_utama, "validasi", nama_kelas)
        folder_uji = os.path.join(folder_dataset_utama, "uji", nama_kelas)

        proses_dan_simpan(file_latih, folder_latih, ukuran_target)
        proses_dan_simpan(file_val, folder_val, ukuran_target)
        proses_dan_simpan(file_uji, folder_uji, ukuran_target)

    print(f"\nDataset BERSIH 100% berhasil disusun ({ukuran_target[0]}x{ukuran_target[1]} RGB) di folder '{folder_dataset_utama}'!")

if __name__ == "__main__":
    bagi_dan_susun_dataset()
