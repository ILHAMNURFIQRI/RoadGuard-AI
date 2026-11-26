import os
import sys
import time
import json
import torch
import torch.nn as nn
from torch.optim import AdamW
from torch.optim.lr_scheduler import ReduceLROnPlateau

# Pastikan modul dari folder skrip dapat diimpor
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from model import buat_model_mobilenet_v2, buka_kunci_finetuning, ringkasan_parameter
from muat_dataset import muat_pembagi_data

class PenghentiDini:
    """
    Early Stopping callback untuk menghentikan pelatihan jika val_loss
    tidak mengalami penurunan setelah sejumlah 'patience' epoch tertentu.
    Ini mencegah overfitting pada dataset latih.
    """
    def __init__(self, patience=5, min_delta=0.001):
        self.patience = patience
        self.min_delta = min_delta
        self.counter = 0
        self.loss_terbaik = float("inf")
        self.berhenti_lebih_awal = False

    def evaluasi(self, val_loss):
        if val_loss < (self.loss_terbaik - self.min_delta):
            self.loss_terbaik = val_loss
            self.counter = 0
            return True  # Ada perbaikan
        else:
            self.counter += 1
            if self.counter >= self.patience:
                self.berhenti_lebih_awal = True
            return False  # Tidak ada perbaikan

def simpan_checkpoint(model, optimizer, epoch, val_loss, val_acc, jalur_simpan):
    """
    Menyimpan bobot terbaik model (ModelCheckpoint) beserta metadata metriknya.
    """
    checkpoint = {
        "epoch": epoch,
        "model_state_dict": model.state_dict(),
        "optimizer_state_dict": optimizer.state_dict(),
        "val_loss": val_loss,
        "val_acc": val_acc
    }
    torch.save(checkpoint, jalur_simpan)

def latih_satu_epoch(model, pemuat_data, kriteria_loss, optimizer, device):
    """
    Menjalankan 1 epoch proses pelatihan pada data latih.
    """
    model.train()
    total_loss = 0.0
    total_benar = 0
    total_sampel = 0

    for citra, label in pemuat_data:
        citra = citra.to(device)
        label = label.to(device)

        optimizer.zero_grad()
        output = model(citra)
        loss = kriteria_loss(output, label)
        loss.backward()
        optimizer.step()

        total_loss += loss.item() * citra.size(0)
        _, prediksi = torch.max(output, 1)
        total_benar += (prediksi == label).sum().item()
        total_sampel += citra.size(0)

    loss_rata = total_loss / total_sampel
    akurasi = (total_benar / total_sampel) * 100.0
    return loss_rata, akurasi

def validasi_model(model, pemuat_data, kriteria_loss, device):
    """
    Mengevaluasi performa model pada data validasi.
    """
    model.eval()
    total_loss = 0.0
    total_benar = 0
    total_sampel = 0

    with torch.no_grad():
        for citra, label in pemuat_data:
            citra = citra.to(device)
            label = label.to(device)

            output = model(citra)
            loss = kriteria_loss(output, label)

            total_loss += loss.item() * citra.size(0)
            _, prediksi = torch.max(output, 1)
            total_benar += (prediksi == label).sum().item()
            total_sampel += citra.size(0)

    loss_rata = total_loss / total_sampel
    akurasi = (total_benar / total_sampel) * 100.0
    return loss_rata, akurasi

def mulai_pelatihan(
    folder_dataset="dataset",
    folder_keluaran_model="model",
    ukuran_batch=32,
    epoch_fase1=5,
    epoch_fase2=10,
    lr_fase1=1e-4,
    lr_fase2=2e-5,
    patience=4
):
    """
    Pipeline Utama Pelatihan Transfer Learning RoadGuard (2 Fase):
    - Fase 1 (Warm-Up): Melatih hanya Custom Classification Head dengan backbone beku.
    - Fase 2 (Fine-Tuning): Membuka 3 blok teratas MobileNetV2 dengan learning rate rendah.
    """
    os.makedirs(folder_keluaran_model, exist_ok=True)
    jalur_model_terbaik = os.path.join(folder_keluaran_model, "model_terbaik.pth")
    jalur_riwayat = os.path.join(folder_keluaran_model, "riwayat_pelatihan.json")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("=" * 70)
    print("PELATIHAN MODEL TRANSFER LEARNING ROADGUARD (MOBILENETV2)")
    print("=" * 70)
    print(f"Perangkat Komputasi : {device}")
    
    # 1. Muat DataLoader
    print("Memuat dataset...")
    data = muat_pembagi_data(folder_dataset=folder_dataset, ukuran_batch=ukuran_batch, jumlah_pekerja=0)
    pemuat_latih = data["pemuat_latih"]
    pemuat_val = data["pemuat_val"]
    print(f"Jumlah Data: Latih = {data['jumlah_data']['latih']}, Validasi = {data['jumlah_data']['validasi']}")
    print(f"Pemetaan Kelas: {data['pemetaan_kelas']}\n")

    # 2. Inisialisasi Model
    model = buat_model_mobilenet_v2(jumlah_kelas=2, freeze_backbone=True, dropout_rate=0.3)
    model.to(device)

    # 3. Kriteria Loss
    kriteria_loss = nn.CrossEntropyLoss()

    # Struktur pencatat riwayat
    riwayat = {
        "epoch": [],
        "train_loss": [],
        "train_acc": [],
        "val_loss": [],
        "val_acc": [],
        "lr": [],
        "fase": []
    }

    penghenti = PenghentiDini(patience=patience, min_delta=0.001)
    akurasi_terbaik = 0.0

    # -------------------------------------------------------------
    # FASE 1: WARM-UP (Pelatihan Custom Head dengan Backbone Beku)
    # -------------------------------------------------------------
    print("=" * 70)
    print(f"MULAI FASE 1: WARM-UP ({epoch_fase1} Epoch, LR = {lr_fase1})")
    print("Backbone dibekukan, hanya melatih Custom Classification Head.")
    print("=" * 70)

    optimizer_fase1 = AdamW(filter(lambda p: p.requires_grad, model.parameters()), lr=lr_fase1, weight_decay=1e-2)
    scheduler_fase1 = ReduceLROnPlateau(optimizer_fase1, mode="min", factor=0.5, patience=2)

    epoch_global = 0
    for ep in range(1, epoch_fase1 + 1):
        epoch_global += 1
        mulai = time.time()
        
        loss_latih, acc_latih = latih_satu_epoch(model, pemuat_latih, kriteria_loss, optimizer_fase1, device)
        loss_val, acc_val = validasi_model(model, pemuat_val, kriteria_loss, device)
        durasi = time.time() - mulai

        lr_sekarang = optimizer_fase1.param_groups[0]["lr"]
        scheduler_fase1.step(loss_val)

        riwayat["epoch"].append(epoch_global)
        riwayat["train_loss"].append(round(loss_latih, 4))
        riwayat["train_acc"].append(round(acc_latih, 2))
        riwayat["val_loss"].append(round(loss_val, 4))
        riwayat["val_acc"].append(round(acc_val, 2))
        riwayat["lr"].append(lr_sekarang)
        riwayat["fase"].append("Warm-Up")

        tanda_simpan = ""
        if penghenti.evaluasi(loss_val):
            simpan_checkpoint(model, optimizer_fase1, epoch_global, loss_val, acc_val, jalur_model_terbaik)
            akurasi_terbaik = acc_val
            tanda_simpan = " [Checkpoint Disimpan!]"

        print(f"Epoch {epoch_global:02d}/{epoch_fase1:02d} ({durasi:.1f}s) | "
              f"Train Loss: {loss_latih:.4f} - Acc: {acc_latih:.2f}% | "
              f"Val Loss: {loss_val:.4f} - Acc: {acc_val:.2f}% | "
              f"LR: {lr_sekarang:.2e}{tanda_simpan}")

    # -------------------------------------------------------------
    # FASE 2: FINE-TUNING (Membuka 3 Blok Teratas Backbone)
    # -------------------------------------------------------------
    print("\n" + "=" * 70)
    print(f"MULAI FASE 2: FINE-TUNING ({epoch_fase2} Epoch Maksimal, LR = {lr_fase2})")
    print("Membuka 3 blok konvolusi teratas backbone untuk adaptasi fitur jalan.")
    print("=" * 70)

    # Muat bobot terbaik hasil Fase 1
    if os.path.exists(jalur_model_terbaik):
        print("Memuat bobot terbaik dari Fase 1 sebelum memulai Fine-Tuning...")
        ckpt = torch.load(jalur_model_terbaik, map_location=device)
        model.load_state_dict(ckpt["model_state_dict"])

    # Buka kunci layer atas
    buka_kunci_finetuning(model, jumlah_blok_atas=3)
    ringkasan_parameter(model)

    # Optimizer baru dengan learning rate yang lebih halus
    optimizer_fase2 = AdamW(filter(lambda p: p.requires_grad, model.parameters()), lr=lr_fase2, weight_decay=1e-2)
    scheduler_fase2 = ReduceLROnPlateau(optimizer_fase2, mode="min", factor=0.5, patience=2)
    penghenti_fase2 = PenghentiDini(patience=patience, min_delta=0.001)

    for ep in range(1, epoch_fase2 + 1):
        epoch_global += 1
        mulai = time.time()

        loss_latih, acc_latih = latih_satu_epoch(model, pemuat_latih, kriteria_loss, optimizer_fase2, device)
        loss_val, acc_val = validasi_model(model, pemuat_val, kriteria_loss, device)
        durasi = time.time() - mulai

        lr_sekarang = optimizer_fase2.param_groups[0]["lr"]
        scheduler_fase2.step(loss_val)

        riwayat["epoch"].append(epoch_global)
        riwayat["train_loss"].append(round(loss_latih, 4))
        riwayat["train_acc"].append(round(acc_latih, 2))
        riwayat["val_loss"].append(round(loss_val, 4))
        riwayat["val_acc"].append(round(acc_val, 2))
        riwayat["lr"].append(lr_sekarang)
        riwayat["fase"].append("Fine-Tuning")

        tanda_simpan = ""
        if penghenti_fase2.evaluasi(loss_val):
            simpan_checkpoint(model, optimizer_fase2, epoch_global, loss_val, acc_val, jalur_model_terbaik)
            akurasi_terbaik = max(akurasi_terbaik, acc_val)
            tanda_simpan = " [Checkpoint Disimpan!]"

        print(f"Epoch {epoch_global:02d} ({durasi:.1f}s) | "
              f"Train Loss: {loss_latih:.4f} - Acc: {acc_latih:.2f}% | "
              f"Val Loss: {loss_val:.4f} - Acc: {acc_val:.2f}% | "
              f"LR: {lr_sekarang:.2e}{tanda_simpan}")

        if penghenti_fase2.berhenti_lebih_awal:
            print(f"\nEarlyStopping aktif: val_loss tidak mengalami penurunan selama {patience} epoch berturut-turut.")
            print("Pelatihan dihentikan lebih awal untuk menghindari overfitting.")
            break

    # Simpan riwayat pelatihan ke JSON untuk pembuatan grafik di tahap evaluasi
    with open(jalur_riwayat, "w") as f:
        json.dump(riwayat, f, indent=4)

    print("\n" + "=" * 70)
    print("PELATIHAN SELESAI DENGAN SUKSES!")
    print(f"- Bobot model terbaik disimpan di : {jalur_model_terbaik}")
    print(f"- Riwayat metrik disimpan di     : {jalur_riwayat}")
    print(f"- Akurasi Validasi Terbaik       : {akurasi_terbaik:.2f}%")
    print("=" * 70)

if __name__ == "__main__":
    mulai_pelatihan(
        folder_dataset="dataset",
        folder_keluaran_model="model",
        ukuran_batch=32,
        epoch_fase1=5,
        epoch_fase2=10,
        lr_fase1=1e-4,
        lr_fase2=2e-5,
        patience=4
    )
