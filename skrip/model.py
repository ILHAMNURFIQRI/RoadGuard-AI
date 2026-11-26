import torch
import torch.nn as nn
from torchvision import models
from torchvision.models import MobileNet_V2_Weights

def buat_model_mobilenet_v2(jumlah_kelas=2, freeze_backbone=True, dropout_rate=0.3):
    """
    Membangun model Transfer Learning MobileNetV2 untuk klasifikasi citra permukaan jalan.
    
    Parameter:
    - jumlah_kelas (int): 2 untuk klasifikasi biner (0: jalan_rusak, 1: jalan_tidak_rusak)
    - freeze_backbone (bool): Jika True, membekukan seluruh layer ekstraksi fitur ImageNet
    - dropout_rate (float): Rasio dropout untuk mencegah overfitting (default: 0.3)
    
    Arsitektur:
    1. Backbone: MobileNetV2 pre-trained pada ImageNet (features)
    2. Pooling: Adaptive Average Pooling (bawaan MobileNetV2 forward)
    3. Custom Classification Head:
       - Dropout(0.3)
       - Linear(1280 -> 128)
       - ReLU()
       - Dropout(0.3)
       - Linear(128 -> jumlah_kelas)
    """
    # 1. Memuat model MobileNetV2 dengan bobot pre-trained ImageNet terbaik
    weights = MobileNet_V2_Weights.DEFAULT
    model = models.mobilenet_v2(weights=weights)

    # 2. Bekukan feature extractor (backbone) jika freeze_backbone bernilai True
    if freeze_backbone:
        for param in model.features.parameters():
            param.requires_grad = False

    # 3. Ganti Kepala Klasifikasi (Classifier Head) bawaan 1000 kelas ImageNet
    in_features = model.classifier[1].in_features  # 1280
    model.classifier = nn.Sequential(
        nn.Dropout(p=dropout_rate),
        nn.Linear(in_features, 128),
        nn.ReLU(inplace=True),
        nn.Dropout(p=dropout_rate),
        nn.Linear(128, jumlah_kelas)
    )

    return model

def buka_kunci_finetuning(model, jumlah_blok_atas=3):
    """
    Membuka kunci (unfreeze) sejumlah blok konvolusi teratas pada backbone MobileNetV2
    agar dapat disesuaikan (fine-tuned) dengan karakteristik citra jalan.
    
    MobileNetV2 memiliki 19 layer/blok di dalam `model.features` (indeks 0 sampai 18).
    Contoh: Jika jumlah_blok_atas=3, maka blok indeks 16, 17, 18 akan diaktifkan kembali gradiennya.
    """
    total_blok = len(model.features)
    indeks_mulai_unfreeze = max(0, total_blok - jumlah_blok_atas)

    for i in range(indeks_mulai_unfreeze, total_blok):
        for param in model.features[i].parameters():
            param.requires_grad = True

    print(f"Fine-tuning diaktifkan: Membuka kunci blok {indeks_mulai_unfreeze} s.d. {total_blok - 1} dari total {total_blok} blok backbone.")

def ringkasan_parameter(model):
    """
    Menghitung dan menampilkan total parameter, parameter yang dapat dilatih,
    dan parameter yang dibekukan.
    """
    total_param = sum(p.numel() for p in model.parameters())
    trainable_param = sum(p.numel() for p in model.parameters() if p.requires_grad)
    frozen_param = total_param - trainable_param
    
    ukuran_mb = total_param * 4 / (1024 * 1024)  # Estimasi ukuran float32 dalam MB

    print("=" * 60)
    print("RINGKASAN PARAMETER MODEL MOBILENETV2 ROADGUARD")
    print("=" * 60)
    print(f"Total Parameter            : {total_param:,} ({ukuran_mb:.2f} MB)")
    print(f"Parameter Dapat Dilatih    : {trainable_param:,}")
    print(f"Parameter Dibekukan        : {frozen_param:,}")
    print("=" * 60)
    
    return {
        "total": total_param,
        "trainable": trainable_param,
        "frozen": frozen_param,
        "ukuran_mb": ukuran_mb
    }

if __name__ == "__main__":
    print("Membangun model MobileNetV2 untuk RoadGuard...\n")
    model = buat_model_mobilenet_v2(jumlah_kelas=2, freeze_backbone=True, dropout_rate=0.3)
    
    # Cetak struktur Classification Head baru
    print("Custom Classification Head:")
    print(model.classifier)
    print()
    
    # Ringkasan Parameter saat Backbone Beku
    print("[FASE 1: WARM-UP (Backbone Dibekukan)]")
    ringkasan_parameter(model)
    print()

    # Uji inferensi dummy input (batch=2, RGB, 224x224)
    dummy_input = torch.randn(2, 3, 224, 224)
    output = model(dummy_input)
    print(f"Uji forward pass berhasil!")
    print(f"- Bentuk input : {dummy_input.shape}")
    print(f"- Bentuk output: {output.shape} (2 logits per sampel)")
    print(f"- Nilai output : \n{output.detach().numpy()}")
    print()

    # Simulasi aktivasi Fine-tuning
    print("[FASE 2: FINE-TUNING]")
    buka_kunci_finetuning(model, jumlah_blok_atas=3)
    ringkasan_parameter(model)
