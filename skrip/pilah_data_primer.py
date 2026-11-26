import os
import glob
import cv2
import numpy as np
import shutil

def hitung_skor_kerusakan_permukaan(jalur_citra):
    """
    Menghitung skor komposit kerusakan permukaan jalan:
    - Kerapatan tepi halus Canny (30, 90) pada ROI jalan
    - Deviasi standar intensitas (kontras tambalan/cacat aspal)
    - Rasio penyimpangan warna dari median aspal (patch gelap lubang / patch terang semen & kerikil)
    - Varians Laplacian (kekasaran permukaan)
    """
    citra = cv2.imread(jalur_citra)
    if citra is None:
        return 0.0

    tinggi, lebar = citra.shape[:2]
    # Ambil ROI jalan raya (area bawah 55%-95%, lebar tengah 15%-85%)
    roi = citra[int(0.55 * tinggi):int(0.95 * tinggi), int(0.15 * lebar):int(0.85 * lebar)]
    kelabu = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    
    # 1. Kerapatan tepi
    tepi = cv2.Canny(kelabu, 30, 90)
    densitas_tepi = np.sum(tepi > 0) / tepi.size
    
    # 2. Kontras / deviasi standar
    std_dev = np.std(kelabu)
    
    # 3. Patchiness (perbedaan dari warna median aspal)
    median_aspal = np.median(kelabu)
    patch_gelap = np.sum(kelabu < (median_aspal - 25))
    patch_terang = np.sum(kelabu > (median_aspal + 25))
    rasio_patch = (patch_gelap + patch_terang) / kelabu.size
    
    # 4. Kekasaran tekstur (Laplacian variance)
    var_laplacian = cv2.Laplacian(kelabu, cv2.CV_64F).var()
    
    # Skor gabungan berbobot
    skor = (densitas_tepi * 100) * 1.5 + (std_dev / 5.0) + (rasio_patch * 20.0) + (min(var_laplacian, 500) / 50.0)
    return skor

def bersihkan_dan_pilah_data_primer(folder_asal, folder_tujuan, ambang_skor=11.0):
    """
    Memilah seluruh frame primer (Video 1-16) dengan ambang batas ketat (skor 11.0):
    - Video 1, 2, 3: Otomatis masuk jalan_rusak (rekaman khusus jalan rusak/retak/bertambal).
    - Video 4 s.d. 16: 
      * Skor >= 11.0 -> jalan_rusak (ada lubang, tambalan, retakan, atau aspal mengelupas).
      * Skor < 11.0  -> jalan_tidak_rusak (murni aspal mulus sempurna).
    """
    folder_rusak = os.path.join(folder_tujuan, "jalan_rusak")
    folder_normal = os.path.join(folder_tujuan, "jalan_tidak_rusak")

    # Bersihkan folder tujuan terlebih dahulu
    for fld in [folder_rusak, folder_normal]:
        if os.path.exists(fld):
            shutil.rmtree(fld)
        os.makedirs(fld, exist_ok=True)

    daftar_frame = sorted(glob.glob(os.path.join(folder_asal, "*.jpg")))
    video_rusak_penuh = {"1", "2", "3"}

    jumlah_rusak_v123 = 0
    jumlah_rusak_v416 = 0
    jumlah_normal = 0

    for jalur_file in daftar_frame:
        nama_file = os.path.basename(jalur_file)
        id_video = nama_file.split("_")[0]

        if id_video in video_rusak_penuh:
            shutil.copy2(jalur_file, os.path.join(folder_rusak, nama_file))
            jumlah_rusak_v123 += 1
        else:
            skor = hitung_skor_kerusakan_permukaan(jalur_file)
            if skor >= ambang_skor:
                shutil.copy2(jalur_file, os.path.join(folder_rusak, nama_file))
                jumlah_rusak_v416 += 1
            else:
                shutil.copy2(jalur_file, os.path.join(folder_normal, nama_file))
                jumlah_normal += 1

    total_rusak = jumlah_rusak_v123 + jumlah_rusak_v416
    print("=== HASIL PEMILAHAN DATA PRIMER KETAT (SKOR 11.0) ===")
    print(f"1. Jalan Rusak dari Video 1, 2, 3       : {jumlah_rusak_v123} frame")
    print(f"2. Jalan Rusak dari Video 4 s.d. 16     : {jumlah_rusak_v416} frame")
    print(f"   -> Total Keseluruhan Jalan Rusak     : {total_rusak} frame")
    print(f"3. Jalan Tidak Rusak (Mulus Murni)      : {jumlah_normal} frame")
    print(f"Total Frame Primer Diproses             : {total_rusak + jumlah_normal} frame")
    
    return total_rusak, jumlah_normal

if __name__ == "__main__":
    asal = os.path.join("Data Primer", "frame_mentah")
    tujuan = "Data Primer"
    bersihkan_dan_pilah_data_primer(asal, tujuan, ambang_skor=11.0)
