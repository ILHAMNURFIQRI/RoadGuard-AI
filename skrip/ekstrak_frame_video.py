import cv2
import os
import glob

def ekstrak_frame(jalur_video, folder_keluaran, interval_detik=0.5):
    """
    Mengekstrak frame dari file video setiap `interval_detik` detik
    (secara adaptif menyesuaikan FPS video, misal 30 FPS atau 60 FPS).
    """
    os.makedirs(folder_keluaran, exist_ok=True)
    nama_video = os.path.splitext(os.path.basename(jalur_video))[0]
    
    video = cv2.VideoCapture(jalur_video)
    if not video.isOpened():
        print(f"Peringatan: Gagal membuka video {jalur_video}")
        return 0

    fps = video.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        fps = 30.0

    interval_frame = max(1, int(round(fps * interval_detik)))
    total_frame_video = int(video.get(cv2.CAP_PROP_FRAME_COUNT))
    print(f"Mengekstrak {nama_video}.mp4 (Resolusi: {int(video.get(cv2.CAP_PROP_FRAME_WIDTH))}x{int(video.get(cv2.CAP_PROP_FRAME_HEIGHT))}, FPS: {fps:.1f}, Interval: {interval_frame} frame)...")

    indeks_frame = 0
    jumlah_tersimpan = 0

    while True:
        sukses, frame = video.read()
        if not sukses:
            break

        if indeks_frame % interval_frame == 0:
            nama_file = f"{nama_video}_frame_{indeks_frame:05d}.jpg"
            jalur_simpan = os.path.join(folder_keluaran, nama_file)
            cv2.imwrite(jalur_simpan, frame)
            jumlah_tersimpan += 1

        indeks_frame += 1

    video.release()
    print(f"  -> Selesai: {jumlah_tersimpan} frame tersimpan.")
    return jumlah_tersimpan

if __name__ == "__main__":
    folder_video = "Video Mentah"
    folder_tujuan = os.path.join("Data Primer", "frame_mentah")
    
    # Ekstrak video 13 sampai 16 (video 1-12 sudah diekstrak sebelumnya)
    daftar_video = [f"{i}.mp4" for i in range(13, 17)]
    total_ekstraksi = 0
    
    print(f"Memulai ekstraksi frame dari video {daftar_video[0]} s.d. {daftar_video[-1]}...\n")
    for v in daftar_video:
        jalur = os.path.join(folder_video, v)
        if os.path.exists(jalur):
            total_ekstraksi += ekstrak_frame(jalur, folder_tujuan, interval_detik=0.5)
        else:
            print(f"File {jalur} tidak ditemukan.")
            
    print(f"\nTotal frame baru yang berhasil diekstrak: {total_ekstraksi}")
