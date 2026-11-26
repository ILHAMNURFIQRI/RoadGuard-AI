import os
import glob

def periksa_anotasi_rddc(folder_gambar, folder_label):
    """
    Memetakan gambar RDDC 2024 ke kelas jalan_rusak vs jalan_tidak_rusak
    berdasarkan ketersediaan dan isi file label teks (anotasi YOLO).
    """
    daftar_gambar = glob.glob(os.path.join(folder_gambar, "*.*"))
    gambar_rusak = []
    gambar_normal = []

    for jalur_img in daftar_gambar:
        nama_dasar = os.path.splitext(os.path.basename(jalur_img))[0]
        jalur_label = os.path.join(folder_label, f"{nama_dasar}.txt")

        # Jika memiliki file label dan ukurannya > 0, berarti terdapat anotasi kerusakan jalan
        if os.path.exists(jalur_label) and os.path.getsize(jalur_label) > 0:
            gambar_rusak.append(jalur_img)
        else:
            gambar_normal.append(jalur_img)

    return gambar_rusak, gambar_normal

if __name__ == "__main__":
    folder_gambar = os.path.join("Data Kotor", "RDDC 2024_image")
    folder_label = os.path.join("Data Kotor", "RDDC 2024_label")

    rusak, normal = periksa_anotasi_rddc(folder_gambar, folder_label)
    print(f"Total Citra RDDC 2024: {len(rusak) + len(normal)}")
    print(f"- Jalan Rusak (Memiliki anotasi kerusakan) : {len(rusak)}")
    print(f"- Jalan Tidak Rusak (Tanpa anotasi)         : {len(normal)}")
