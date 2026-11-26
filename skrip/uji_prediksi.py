import os
import sys
import argparse
import torch
import torch.nn.functional as F
from PIL import Image
from torchvision import transforms
import cv2
import numpy as np

# Pastikan modul model dapat diimpor
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from model import buat_model_mobilenet_v2

# Definisi nama kelas (sesuai urutan folder dataset)
NAMA_KELAS = ["Jalan Rusak", "Jalan Tidak Rusak"]

def muat_model(jalur_bobot="model/model_terbaik.pth", device=None):
    """
    Memuat model MobileNetV2 yang telah terlatih dari file checkpoint.
    """
    if device is None:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    
    if not os.path.exists(jalur_bobot):
        raise FileNotFoundError(f"File bobot model tidak ditemukan di: {jalur_bobot}")

    model = buat_model_mobilenet_v2(jumlah_kelas=2, freeze_backbone=False)
    checkpoint = torch.load(jalur_bobot, map_location=device)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.to(device)
    model.eval()
    return model, device

def dapatkan_transformasi():
    """
    Transformasi standar untuk inferensi citra (Resize 224x224 & Normalisasi ImageNet).
    """
    return transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406],
                             std=[0.229, 0.224, 0.225])
    ])

def validasi_karakteristik_aspal(bgr_roi):
    """
    Gatekeeper Cerdas & Adaptif:
    - Filter Rona Kulit Manusia (Wajah / Tangan) via ruang warna YCrCb.
    - Filter Saturasi Warna (Aspal netral/abu-abu, toleransi layar HP hingga 48.0).
    - Filter Tekstur Agregat Jalan via Variansi Laplacian.
    """
    if bgr_roi is None or bgr_roi.size == 0:
        return False, "Area Kosong"

    hsv = cv2.cvtColor(bgr_roi, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(bgr_roi, cv2.COLOR_BGR2GRAY)
    ycrcb = cv2.cvtColor(bgr_roi, cv2.COLOR_BGR2YCrCb)

    sat = hsv[:, :, 1]
    val = hsv[:, :, 2]
    cr = ycrcb[:, :, 1]
    cb = ycrcb[:, :, 2]

    # 1. Deteksi Rona Kulit Manusia (Wajah / Tangan)
    skin_mask = (cr >= 135) & (cr <= 180) & (cb >= 85) & (cb <= 135)
    rasio_kulit = float(np.mean(skin_mask))
    if rasio_kulit > 0.12:
        return False, f"Terdeteksi Kulit/Wajah ({rasio_kulit*100:.1f}%)"

    # 2. Rata-rata Saturasi Warna
    rata_saturasi = float(np.mean(sat))
    if rata_saturasi > 48.0:
        return False, f"Bukan Warna Aspal (Saturasi: {rata_saturasi:.1f})"

    # 3. Kecerahan
    rata_kecerahan = float(np.mean(val))
    if rata_kecerahan < 20.0 or rata_kecerahan > 225.0:
        return False, f"Pencahayaan Ekstrem ({rata_kecerahan:.1f})"

    # 4. Tekstur Variansi Laplacian
    tekstur_laplacian = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    if tekstur_laplacian < 14.0:
        return False, f"Tekstur Halus ({tekstur_laplacian:.1f}) - Dinding/Kertas"

    return True, "Valid Permukaan Jalan"

def ekstrak_area_aspal_fokus(bgr_img):
    """
    Jika sebuah citra adalah foto pemandangan jalan lengkap (terdapat langit, pohon, danau),
    fungsi ini otomatis memfokuskan ekstraksi pada area permukaan aspal jalan (area tengah-bawah)
    sebagaimana metodologi ekstraksi di skrip/pilah_data_primer.py.
    """
    tinggi, lebar = bgr_img.shape[:2]
    # Ambil 55% s.d. 95% tinggi, dan 25% s.d. 75% lebar (fokus aspal murni)
    y1, y2 = int(0.55 * tinggi), int(0.95 * tinggi)
    x1, x2 = int(0.25 * lebar), int(0.75 * lebar)
    return bgr_img[y1:y2, x1:x2]

def prediksi_citra(model, jalur_citra_atau_cv, device, fokus_aspal_otomatis=False, cek_karakteristik_aspal=True):
    """
    Melakukan prediksi cerdas pada citra:
    1. Memfokuskan ke area aspal jalan jika fokus_aspal_otomatis=True.
    2. Validasi karakteristik fisik aspal via Gatekeeper.
    3. Inferensi klasifikasi (Jalan Rusak vs Jalan Tidak Rusak) via MobileNetV2.
    """
    transformasi = dapatkan_transformasi()

    if isinstance(jalur_citra_atau_cv, str):
        if not os.path.exists(jalur_citra_atau_cv):
            raise FileNotFoundError(f"Citra tidak ditemukan di: {jalur_citra_atau_cv}")
        bgr_cv = cv2.imread(jalur_citra_atau_cv)
    elif isinstance(jalur_citra_atau_cv, Image.Image):
        bgr_cv = cv2.cvtColor(np.array(jalur_citra_atau_cv), cv2.COLOR_RGB2BGR)
    else:
        bgr_cv = jalur_citra_atau_cv

    # Jika citra adalah pemandangan jalan utuh dan diminta fokus aspal
    if fokus_aspal_otomatis:
        bgr_evaluasi = ekstrak_area_aspal_fokus(bgr_cv)
    else:
        bgr_evaluasi = bgr_cv

    # Validasi Gatekeeper
    if cek_karakteristik_aspal:
        valid, pesan = validasi_karakteristik_aspal(bgr_evaluasi)
        if not valid:
            return "Bukan Permukaan Jalan", 0.0, {
                "Jalan Rusak": 0.0,
                "Jalan Tidak Rusak": 0.0,
                "Catatan": pesan
            }

    # Konversi ke PIL Image RGB untuk diproses model
    rgb_evaluasi = cv2.cvtColor(bgr_evaluasi, cv2.COLOR_BGR2RGB)
    pil_citra = Image.fromarray(rgb_evaluasi)
    tensor_citra = transformasi(pil_citra).unsqueeze(0).to(device)

    with torch.no_grad():
        output = model(tensor_citra)
        probabilitas = F.softmax(output, dim=1)[0].cpu().numpy()
        indeks_prediksi = int(torch.argmax(output, dim=1).item())

    label = NAMA_KELAS[indeks_prediksi]
    confidence = probabilitas[indeks_prediksi] * 100.0

    return label, confidence, {
        "Jalan Rusak": probabilitas[0] * 100.0,
        "Jalan Tidak Rusak": probabilitas[1] * 100.0,
        "Catatan": "Valid Permukaan Jalan"
    }

def uji_kamera_langsung(indeks_kamera=0):
    """
    Membuka feed webcam langsung dengan:
    1. Kotak Target (ROI) horizontal khusus permukaan aspal.
    2. Panduan visual agar pengguna memposisikan aspal di dalam kotak (menghindari langit/pepohonan).
    3. Gatekeeper otomatis dan inferensi real-time.
    """
    print("=" * 70)
    print(f"MEMBUKA WEBCAM REAL-TIME ROADGUARD (Indeks: {indeks_kamera})...")
    print("PANDUAN:")
    print("1. Dekatkan kamera sehingga permukaan aspal memenuhi kotak target.")
    print("2. Hindari memasukkan langit, pohon, atau latar belakang ke dalam kotak.")
    print("3. Tekan 'q' untuk keluar.")
    print("=" * 70)

    model, device = muat_model()
    cap = cv2.VideoCapture(indeks_kamera)

    if not cap.isOpened():
        print(f"\n[INFO]: Tidak dapat membuka kamera dengan indeks {indeks_kamera}.")
        return

    while True:
        sukses, frame = cap.read()
        if not sukses:
            break

        tinggi, lebar = frame.shape[:2]

        # Buat Kotak Target Aspal proporsional (lebar 320px, tinggi 180px)
        roi_lebar = 320
        roi_tinggi = 180
        x1 = max(0, (lebar - roi_lebar) // 2)
        y1 = max(0, int(tinggi * 0.45))  # Posisikan sedikit ke bawah (posisi jalan)
        x2 = min(lebar, x1 + roi_lebar)
        y2 = min(tinggi, y1 + roi_tinggi)

        roi_bgr = frame[y1:y2, x1:x2]

        # 1. Validasi karakteristik aspal
        valid_jalan, alasan = validasi_karakteristik_aspal(roi_bgr)

        if not valid_jalan:
            label = "BUKAN PERMUKAAN JALAN"
            conf = 0.0
            warna_status = (0, 165, 255)  # Oranye
            sub_pesan = "Dekatkan & penuhi kotak dengan aspal!"
        else:
            # 2. Prediksi kondisi permukaan aspal di dalam ROI
            label_pred, conf_pred, _ = prediksi_citra(model, roi_bgr, device, fokus_aspal_otomatis=False, cek_karakteristik_aspal=False)
            label = label_pred.upper()
            conf = conf_pred
            
            # Penentuan warna yang tepat:
            if label == "JALAN TIDAK RUSAK":
                warna_status = (0, 255, 0)    # Hijau (Jalan Mulus / Bagus)
            elif label == "JALAN RUSAK":
                warna_status = (0, 0, 255)    # Merah (Jalan Rusak / Berlubang)
            else:
                warna_status = (0, 165, 255)  # Oranye (Status Lainnya)
                
            sub_pesan = f"Keyakinan Model: {conf:.1f}%"

        # Gambar Kotak Target ROI
        cv2.rectangle(frame, (x1, y1), (x2, y2), warna_status, 2)
        cv2.putText(frame, "TARGET ASPAL JALAN", (x1 + 10, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, warna_status, 2)

        # Gambar Banner Status
        cv2.rectangle(frame, (10, 10), (520, 95), (20, 20, 20), -1)
        cv2.rectangle(frame, (10, 10), (520, 95), warna_status, 2)

        cv2.putText(frame, f"STATUS: {label}", (25, 45),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.75, warna_status, 2, cv2.LINE_AA)
        cv2.putText(frame, sub_pesan, (25, 80),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.65, (220, 220, 220), 1, cv2.LINE_AA)

        cv2.imshow("RoadGuard AI - Real-time Intelligent Inference", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    print("Kamera ditutup.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Uji Prediksi RoadGuard AI")
    parser.add_argument("--citra", type=str, default=None, help="Jalur file gambar foto jalan")
    parser.add_argument("--kamera", action="store_true", help="Aktifkan mode webcam langsung")
    parser.add_argument("--indeks_kamera", type=int, default=0, help="Indeks webcam (default: 0)")
    parser.add_argument("--fokus_aspal", action="store_true", help="Aktifkan ekstraksi fokus aspal otomatis untuk foto pemandangan luas")
    args = parser.parse_args()

    if args.kamera:
        uji_kamera_langsung(args.indeks_kamera)
    elif args.citra:
        model, device = muat_model()
        label, conf, rincian = prediksi_citra(
            model,
            args.citra,
            device,
            fokus_aspal_otomatis=args.fokus_aspal,
            cek_karakteristik_aspal=True
        )
        print("=" * 60)
        print(f"HASIL PREDIKSI CITRA: {args.citra}")
        print("=" * 60)
        print(f"Hasil Klasifikasi : {label}")
        if conf > 0:
            print(f"Tingkat Keyakinan : {conf:.2f}%")
            print(f"- Probabilitas Jalan Rusak       : {rincian['Jalan Rusak']:.2f}%")
            print(f"- Probabilitas Jalan Tidak Rusak : {rincian['Jalan Tidak Rusak']:.2f}%")
        else:
            print(f"Peringatan Gatekeeper : {rincian['Catatan']}")
        print("=" * 60)

        # Tampilkan Jendela Visual Hasil Prediksi
        bgr_tampil = cv2.imread(args.citra)
        if bgr_tampil is not None:
            # Resize proporsional jika citra terlalu besar untuk layar
            max_lebar = 800
            h_asli, w_asli = bgr_tampil.shape[:2]
            if w_asli > max_lebar:
                skala = max_lebar / w_asli
                bgr_tampil = cv2.resize(bgr_tampil, (max_lebar, int(h_asli * skala)))

            # Warna badge status
            if label == "Jalan Tidak Rusak":
                warna_badge = (0, 255, 0)      # Hijau
            elif label == "Jalan Rusak":
                warna_badge = (0, 0, 255)      # Merah
            else:
                warna_badge = (0, 165, 255)    # Oranye

            # Banner info di atas citra
            cv2.rectangle(bgr_tampil, (10, 10), (480, 85), (20, 20, 20), -1)
            cv2.rectangle(bgr_tampil, (10, 10), (480, 85), warna_badge, 2)
            cv2.putText(bgr_tampil, f"STATUS: {label.upper()}", (20, 42),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, warna_badge, 2, cv2.LINE_AA)
            sub_teks = f"Keyakinan: {conf:.1f}%" if conf > 0 else rincian['Catatan']
            cv2.putText(bgr_tampil, sub_teks, (20, 72),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (220, 220, 220), 1, cv2.LINE_AA)

            print("\nMenampilkan jendela visual citra. Tekan tombol apa saja pada jendela untuk menutup...")
            cv2.imshow("RoadGuard AI - Hasil Prediksi Citra", bgr_tampil)
            cv2.waitKey(0)
            cv2.destroyAllWindows()
    else:
        print("Gunakan flag --citra <path_file> atau --kamera untuk memulai pengujian.")
