import os
import sys
import json
import torch
import torch.nn.functional as F
import numpy as np
import matplotlib.pyplot as plt
from sklearn.metrics import (
    confusion_matrix,
    classification_report,
    roc_curve,
    auc,
    accuracy_score,
    precision_recall_fscore_support
)

# Menambahkan folder skrip ke sys.path agar modul lokal dapat diimpor
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from model import buat_model_mobilenet_v2
from muat_dataset import muat_pembagi_data

def muat_model_terlatih(jalur_bobot, device):
    """
    Memuat arsitektur model MobileNetV2 dan mengisi bobot terlatih dari checkpoint terbaik.
    """
    model = buat_model_mobilenet_v2(jumlah_kelas=2, freeze_backbone=False)
    checkpoint = torch.load(jalur_bobot, map_location=device)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.to(device)
    model.eval()
    
    print(f"Model berhasil dimuat dari: {jalur_bobot}")
    print(f"Checkpoint terbaik berasal dari Epoch: {checkpoint.get('epoch', 'N/A')} "
          f"dengan Val Acc: {checkpoint.get('val_acc', 'N/A'):.2f}%")
    return model

def evaluasi_pada_dataset_uji(model, pemuat_uji, device):
    """
    Melakukan inferensi menyeluruh pada seluruh citra di dataset uji (test set)
    dan mengumpulkan label aktual, label prediksi, serta nilai probabilitas.
    """
    semua_label_asli = []
    semua_prediksi = []
    semua_probabilitas = []  # Probabilitas untuk kelas 0 (jalan_rusak)

    with torch.no_grad():
        for citra, label in pemuat_uji:
            citra = citra.to(device)
            output = model(citra)
            
            # Ubah logits menjadi probabilitas menggunakan Softmax
            probabilitas = F.softmax(output, dim=1)
            _, prediksi = torch.max(output, 1)

            semua_label_asli.extend(label.cpu().numpy())
            semua_prediksi.extend(prediksi.cpu().numpy())
            semua_probabilitas.extend(probabilitas.cpu().numpy())

    return (
        np.array(semua_label_asli),
        np.array(semua_prediksi),
        np.array(semua_probabilitas)
    )

def plot_kurva_pelatihan(jalur_riwayat_json, folder_simpan):
    """
    Membuat grafik garis resolusi tinggi untuk memvisualisasikan pergerakan
    Loss dan Akurasi selama Fase Warm-Up dan Fase Fine-Tuning.
    """
    if not os.path.exists(jalur_riwayat_json):
        print(f"Peringatan: File riwayat {jalur_riwayat_json} tidak ditemukan.")
        return

    with open(jalur_riwayat_json, "r") as f:
        riwayat = json.load(f)

    epochs = riwayat["epoch"]
    train_loss = riwayat["train_loss"]
    val_loss = riwayat["val_loss"]
    train_acc = riwayat["train_acc"]
    val_acc = riwayat["val_acc"]

    plt.figure(figsize=(14, 5), dpi=300)

    # 1. Subplot Grafik Loss
    plt.subplot(1, 2, 1)
    plt.plot(epochs, train_loss, "o-", color="#1f77b4", label="Train Loss", linewidth=2)
    plt.plot(epochs, val_loss, "s-", color="#ff7f0e", label="Validation Loss", linewidth=2)
    plt.axvline(x=5.5, color="gray", linestyle="--", alpha=0.7, label="Transisi Fine-Tuning")
    plt.title("Kurva Loss Pelatihan & Validasi", fontsize=13, fontweight="bold")
    plt.xlabel("Epoch", fontsize=11)
    plt.ylabel("Loss (Cross-Entropy)", fontsize=11)
    plt.grid(True, linestyle=":", alpha=0.6)
    plt.legend(fontsize=10)

    # 2. Subplot Grafik Akurasi
    plt.subplot(1, 2, 2)
    plt.plot(epochs, train_acc, "o-", color="#2ca02c", label="Train Accuracy", linewidth=2)
    plt.plot(epochs, val_acc, "s-", color="#d62728", label="Validation Accuracy", linewidth=2)
    plt.axvline(x=5.5, color="gray", linestyle="--", alpha=0.7, label="Transisi Fine-Tuning")
    plt.title("Kurva Akurasi Pelatihan & Validasi (%)", fontsize=13, fontweight="bold")
    plt.xlabel("Epoch", fontsize=11)
    plt.ylabel("Akurasi (%)", fontsize=11)
    plt.grid(True, linestyle=":", alpha=0.6)
    plt.legend(fontsize=10)

    plt.tight_layout()
    jalur_simpan = os.path.join(folder_simpan, "kurva_pelatihan.png")
    plt.savefig(jalur_simpan, dpi=300)
    plt.close()
    print(f"Grafik kurva pelatihan tersimpan di : {jalur_simpan}")

def plot_confusion_matrix(cm, nama_kelas, folder_simpan):
    """
    Membuat visualisasi heatmap Confusion Matrix beranotasi lengkap (jumlah & persentase).
    """
    plt.figure(figsize=(7, 6), dpi=300)
    plt.imshow(cm, interpolation="nearest", cmap=plt.cm.Blues)
    plt.title("Confusion Matrix (Dataset Uji Independen)", fontsize=13, fontweight="bold")
    plt.colorbar()

    tanda_posisi = np.arange(len(nama_kelas))
    plt.xticks(tanda_posisi, [k.replace("_", " ").title() for k in nama_kelas], fontsize=10)
    plt.yticks(tanda_posisi, [k.replace("_", " ").title() for k in nama_kelas], fontsize=10)

    total_sampel = np.sum(cm)
    ambang_warna = cm.max() / 2.0

    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            nilai = cm[i, j]
            persen = (nilai / total_sampel) * 100.0
            warna_teks = "white" if nilai > ambang_warna else "black"
            plt.text(
                j, i, f"{nilai}\n({persen:.1f}%)",
                horizontalalignment="center",
                verticalalignment="center",
                color=warna_teks,
                fontsize=11,
                fontweight="bold"
            )

    plt.ylabel("Label Sebenarnya (Ground Truth)", fontsize=11)
    plt.xlabel("Label Prediksi Model", fontsize=11)
    plt.tight_layout()

    jalur_simpan = os.path.join(folder_simpan, "confusion_matrix.png")
    plt.savefig(jalur_simpan, dpi=300)
    plt.close()
    print(f"Grafik Confusion Matrix tersimpan di : {jalur_simpan}")

def plot_kurva_roc(fpr, tpr, skor_auc, folder_simpan):
    """
    Membuat visualisasi kurva ROC (Receiver Operating Characteristic) dan skor AUC.
    """
    plt.figure(figsize=(7, 6), dpi=300)
    plt.plot(fpr, tpr, color="#1f77b4", lw=2.5, label=f"ROC Curve (AUC = {skor_auc:.4f})")
    plt.plot([0, 1], [0, 1], color="grey", lw=1.5, linestyle="--", label="Tebakan Acak (AUC = 0.50)")
    
    plt.xlim([-0.02, 1.0])
    plt.ylim([0.0, 1.05])
    plt.xlabel("False Positive Rate (FPR)", fontsize=11)
    plt.ylabel("True Positive Rate (Sensitivity / Recall)", fontsize=11)
    plt.title("Kurva ROC - Deteksi Kerusakan Jalan", fontsize=13, fontweight="bold")
    plt.legend(loc="lower right", fontsize=11)
    plt.grid(True, linestyle=":", alpha=0.6)
    plt.tight_layout()

    jalur_simpan = os.path.join(folder_simpan, "kurva_roc.png")
    plt.savefig(jalur_simpan, dpi=300)
    plt.close()
    print(f"Grafik Kurva ROC tersimpan di        : {jalur_simpan}")

def jalankan_evaluasi_lengkap(
    jalur_bobot="model/model_terbaik.pth",
    jalur_riwayat="model/riwayat_pelatihan.json",
    folder_dataset="dataset",
    folder_keluaran="hasil_evaluasi"
):
    """
    Fungsi utama untuk menjalankan seluruh pengujian komprehensif Sprint 2 Bagian 3.
    """
    os.makedirs(folder_keluaran, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    print("=" * 70)
    print("PENGUJIAN KOMPREHENSIF MODEL ROADGUARD (DATASET UJI)")
    print("=" * 70)

    # 1. Muat DataLoader Uji
    data = muat_pembagi_data(folder_dataset=folder_dataset, ukuran_batch=16, jumlah_pekerja=0)
    pemuat_uji = data["pemuat_uji"]
    nama_kelas = data["nama_kelas"]  # ['jalan_rusak', 'jalan_tidak_rusak']
    print(f"Total Sampel Dataset Uji: {len(pemuat_uji.dataset)} citra")
    print(f"Daftar Kelas             : {nama_kelas}\n")

    # 2. Muat Model
    model = muat_model_terlatih(jalur_bobot, device)

    # 3. Inferensi Dataset Uji
    print("\nMenjalankan inferensi pada seluruh sampel uji...")
    y_asli, y_pred, y_prob = evaluasi_pada_dataset_uji(model, pemuat_uji, device)

    # 4. Kalkulasi Metrik Utama
    akurasi = accuracy_score(y_asli, y_pred) * 100.0
    cm = confusion_matrix(y_asli, y_pred)
    laporan_klasifikasi = classification_report(y_asli, y_pred, target_names=nama_kelas, digits=4, output_dict=True)

    # Untuk ROC-AUC: Deteksi jalan_rusak (kelas 0). 
    # Label biner: 1 jika jalan_rusak, 0 jika jalan_tidak_rusak
    y_biner_rusak = (y_asli == 0).astype(int)
    prob_rusak = y_prob[:, 0]
    fpr, tpr, _ = roc_curve(y_biner_rusak, prob_rusak)
    skor_auc = auc(fpr, tpr)

    # Rincian Confusion Matrix:
    # Baris 0 = Asli Rusak, Kolom 0 = Prediksi Rusak (TP_rusak)
    # Baris 0 = Asli Rusak, Kolom 1 = Prediksi Mulus (FN_rusak)
    # Baris 1 = Asli Mulus, Kolom 0 = Prediksi Rusak (FP_rusak)
    # Baris 1 = Asli Mulus, Kolom 1 = Prediksi Mulus (TN_rusak)
    tp_rusak = int(cm[0, 0])
    fn_rusak = int(cm[0, 1])
    fp_rusak = int(cm[1, 0])
    tn_rusak = int(cm[1, 1])

    prec_rusak = laporan_klasifikasi["jalan_rusak"]["precision"] * 100.0
    rec_rusak = laporan_klasifikasi["jalan_rusak"]["recall"] * 100.0
    f1_rusak = laporan_klasifikasi["jalan_rusak"]["f1-score"] * 100.0

    prec_normal = laporan_klasifikasi["jalan_tidak_rusak"]["precision"] * 100.0
    rec_normal = laporan_klasifikasi["jalan_tidak_rusak"]["recall"] * 100.0
    f1_normal = laporan_klasifikasi["jalan_tidak_rusak"]["f1-score"] * 100.0

    # 5. Tampilkan Hasil di Terminal
    print("\n" + "=" * 70)
    print("HASIL METRIK EVALUASI MODEL ROADGUARD")
    print("=" * 70)
    print(f"Akurasi Keseluruhan (Accuracy) : {akurasi:.2f}%")
    print(f"Area Under Curve (ROC-AUC)     : {skor_auc:.4f}")
    print("-" * 70)
    print("DETAIL PER KELAS:")
    print(f"1. Kelas 'Jalan Rusak':")
    print(f"   - Precision : {prec_rusak:.2f}%")
    print(f"   - Recall    : {rec_rusak:.2f}%")
    print(f"   - F1-Score  : {f1_rusak:.2f}%")
    print(f"2. Kelas 'Jalan Tidak Rusak':")
    print(f"   - Precision : {prec_normal:.2f}%")
    print(f"   - Recall    : {rec_normal:.2f}%")
    print(f"   - F1-Score  : {f1_normal:.2f}%")
    print("-" * 70)
    print("CONFUSION MATRIX BREAKDOWN (Deteksi Jalan Rusak):")
    print(f"- True Positive  (TP) : {tp_rusak} (Kerusakan jalan berhasil terdeteksi)")
    print(f"- False Negative (FN) : {fn_rusak} (Jalan rusak disangka mulus)")
    print(f"- False Positive (FP) : {fp_rusak} (Jalan mulus disangka rusak)")
    print(f"- True Negative  (TN) : {tn_rusak} (Jalan mulus tepat terdeteksi)")
    print("=" * 70 + "\n")

    # 6. Buat Visualisasi Grafik untuk Paper/Laporan
    print("Menghasilkan grafik visualisasi ilmiah...")
    plot_kurva_pelatihan(jalur_riwayat, folder_keluaran)
    plot_confusion_matrix(cm, nama_kelas, folder_keluaran)
    plot_kurva_roc(fpr, tpr, skor_auc, folder_keluaran)

    # 7. Simpan Dokumen Rekapitulasi Metrik
    rekapitulasi = {
        "metrik_utama": {
            "akurasi_persen": round(akurasi, 2),
            "roc_auc": round(skor_auc, 4),
            "total_sampel_uji": len(y_asli)
        },
        "confusion_matrix": {
            "tp_rusak": tp_rusak,
            "fn_rusak": fn_rusak,
            "fp_rusak": fp_rusak,
            "tn_rusak": tn_rusak
        },
        "detail_kelas": {
            "jalan_rusak": {
                "precision": round(prec_rusak, 2),
                "recall": round(rec_rusak, 2),
                "f1_score": round(f1_rusak, 2),
                "support": int(laporan_klasifikasi["jalan_rusak"]["support"])
            },
            "jalan_tidak_rusak": {
                "precision": round(prec_normal, 2),
                "recall": round(rec_normal, 2),
                "f1_score": round(f1_normal, 2),
                "support": int(laporan_klasifikasi["jalan_tidak_rusak"]["support"])
            }
        }
    }

    jalur_json_rekap = os.path.join(folder_keluaran, "laporan_evaluasi.json")
    with open(jalur_json_rekap, "w") as f:
        json.dump(rekapitulasi, f, indent=4)

    # Simpan dalam format teks siap salin untuk laporan
    jalur_txt_rekap = os.path.join(folder_keluaran, "ringkasan_evaluasi.txt")
    with open(jalur_txt_rekap, "w") as f:
        f.write("REKAPITULASI METRIK EVALUASI MODEL ROADGUARD (TEST SET INDEPENDEN)\n")
        f.write("=" * 70 + "\n")
        f.write(f"Total Sampel Uji : {len(y_asli)} citra (50:50 seimbang)\n")
        f.write(f"Akurasi Total    : {akurasi:.2f}%\n")
        f.write(f"ROC-AUC Score    : {skor_auc:.4f}\n\n")
        f.write("Tabel Evaluasi:\n")
        f.write(f"{'Kelas':<20} {'Precision (%)':<15} {'Recall (%)':<15} {'F1-Score (%)':<15}\n")
        f.write("-" * 65 + "\n")
        f.write(f"{'Jalan Rusak':<20} {prec_rusak:<15.2f} {rec_rusak:<15.2f} {f1_rusak:<15.2f}\n")
        f.write(f"{'Jalan Tidak Rusak':<20} {prec_normal:<15.2f} {rec_normal:<15.2f} {f1_normal:<15.2f}\n")
        f.write("-" * 65 + "\n")
        f.write(f"\nConfusion Matrix:\n")
        f.write(f"TP: {tp_rusak} | FN: {fn_rusak}\n")
        f.write(f"FP: {fp_rusak} | TN: {tn_rusak}\n")

    print(f"\nLaporan JSON tersimpan di            : {jalur_json_rekap}")
    print(f"Ringkasan teks tersimpan di          : {jalur_txt_rekap}")
    print("=" * 70)

if __name__ == "__main__":
    jalankan_evaluasi_lengkap(
        jalur_bobot="model/model_terbaik.pth",
        jalur_riwayat="model/riwayat_pelatihan.json",
        folder_dataset="dataset",
        folder_keluaran="hasil_evaluasi"
    )
