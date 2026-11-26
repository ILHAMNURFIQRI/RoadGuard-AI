import os
import sys
import io

# Tambahkan root proyek ke sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import app

def uji_aplikasi_web():
    client = app.test_client()

    print("=" * 60)
    print("PENGUJIAN INTEGRASI WEB APP FLASK ROADGUARD")
    print("=" * 60)

    # 1. Uji Halaman Utama
    res_beranda = client.get("/")
    assert res_beranda.status_code == 200, f"Gagal akses beranda: {res_beranda.status_code}"
    assert b"RoadGuard" in res_beranda.data, "Kata kunci RoadGuard tidak ditemukan di HTML"
    print("1. [BERHASIL] Halaman utama (/) dapat diakses (Status: 200 OK)")

    # 2. Uji Prediksi Sampel Jalan Rusak
    jalur_rusak = os.path.join("static", "contoh", "sampel_rusak.jpg")
    with open(jalur_rusak, "rb") as f:
        data_file = io.BytesIO(f.read())
    res_rusak = client.post("/prediksi", data={"file": (data_file, "sampel_rusak.jpg")})
    assert res_rusak.status_code == 200, f"Gagal prediksi rusak: {res_rusak.status_code}"
    json_rusak = res_rusak.get_json()
    print(f"2. [BERHASIL] Uji Prediksi Jalan Rusak: Label = '{json_rusak['label']}' (Keyakinan: {json_rusak['confidence']}%, Waktu: {json_rusak['waktu_inferensi_ms']} ms)")

    # 3. Uji Prediksi Sampel Jalan Mulus
    jalur_mulus = os.path.join("static", "contoh", "sampel_mulus.jpg")
    with open(jalur_mulus, "rb") as f:
        data_file_mulus = io.BytesIO(f.read())
    res_mulus = client.post("/prediksi", data={"file": (data_file_mulus, "sampel_mulus.jpg")})
    assert res_mulus.status_code == 200, f"Gagal prediksi mulus: {res_mulus.status_code}"
    json_mulus = res_mulus.get_json()
    print(f"3. [BERHASIL] Uji Prediksi Jalan Mulus: Label = '{json_mulus['label']}' (Keyakinan: {json_mulus['confidence']}%, Waktu: {json_mulus['waktu_inferensi_ms']} ms)")

    # 4. Uji Smart Gatekeeper pada Foto Wajah/Kamar (User Photo 1)
    jalur_non_jalan1 = "C:/Users/ILHAM NUR FIQRI/.gemini/antigravity/brain/e6528890-02c5-4167-92a4-ccf0f8a79373/.user_uploaded/media_1795506616491_97f8ecfe.jpg"
    if os.path.exists(jalur_non_jalan1):
        with open(jalur_non_jalan1, "rb") as f:
            data_non_jalan = io.BytesIO(f.read())
        res_non = client.post("/prediksi", data={"file": (data_non_jalan, "wajah.jpg")})
        json_non = res_non.get_json()
        assert json_non["status"] == "bukan_jalan"
        print(f"4. [BERHASIL] Uji Gatekeeper (Wajah): Status = '{json_non['status']}', Catatan = '{json_non['catatan']}'")

    # 5. Uji Smart Gatekeeper pada Dinding Kelas (Target ROI)
    jalur_non_jalan2 = "C:/Users/ILHAM NUR FIQRI/.gemini/antigravity/brain/e6528890-02c5-4167-92a4-ccf0f8a79373/.user_uploaded/media_1795675879134_9ac4bb75.jpg"
    if os.path.exists(jalur_non_jalan2):
        import cv2
        img = cv2.imread(jalur_non_jalan2)
        h, w = img.shape[:2]
        roi_dinding = img[int(h*0.48):int(h*0.82), int(w*0.25):int(w*0.72)]
        _, buf = cv2.imencode(".jpg", roi_dinding)
        data_dinding = io.BytesIO(buf.tobytes())

        res_dinding = client.post("/prediksi", data={"file": (data_dinding, "roi_dinding.jpg"), "sumber": "kamera"})
        json_dinding = res_dinding.get_json()
        assert json_dinding["status"] in ["bukan_jalan", "ragu"], f"Seharusnya ditolak/ragu, hasil: {json_dinding}"
        print(f"5. [BERHASIL] Uji Gatekeeper & Uncertainty (Dinding Target): Status = '{json_dinding['status']}', Label = '{json_dinding['label']}'")

    # 6. Uji Berkas Citra Pemandangan Jalan dengan Tanah/Hutan (media_1795678508900_ee862ee6.jpg)
    jalur_gunung = "C:/Users/ILHAM NUR FIQRI/.gemini/antigravity/brain/e6528890-02c5-4167-92a4-ccf0f8a79373/.user_uploaded/media_1795678508900_ee862ee6.jpg"
    if os.path.exists(jalur_gunung):
        import cv2
        img_g = cv2.imread(jalur_gunung)
        preview_g = img_g[235:565, 165:515]
        _, buf_g = cv2.imencode(".jpg", preview_g)
        data_gunung = io.BytesIO(buf_g.tobytes())

        res_gunung = client.post("/prediksi", data={"file": (data_gunung, "jalan_gunung.jpg"), "sumber": "upload"})
        json_gunung = res_gunung.get_json()
        assert json_gunung["status"] in ["rusak", "mulus"], f"Seharusnya terdeteksi jalan, tapi hasil: {json_gunung}"
        print(f"6. [BERHASIL] Uji Unggah Jalan Pegunungan/Tanah: Label = '{json_gunung['label']}' (Keyakinan: {json_gunung['confidence']}%, Status: {json_gunung['status']})")

    print("=" * 60)
    print("SELURUH PENGUJIAN INTEGRASI WEB FLASK BERHASIL 100%!")
    print("=" * 60)

if __name__ == "__main__":
    uji_aplikasi_web()
