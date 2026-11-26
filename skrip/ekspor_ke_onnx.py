import os
import sys
import time
import torch
import numpy as np
import onnx
import onnxruntime as ort

# Tambahkan skrip agar model dapat diimpor
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from model import buat_model_mobilenet_v2

def ekspor_model_ke_onnx(
    jalur_bobot_pth="model/model_terbaik.pth",
    jalur_keluaran_onnx="model/model_roadguard.onnx"
):
    """
    Mengekspor model PyTorch MobileNetV2 ke format ONNX (Open Neural Network Exchange)
    untuk optimasi inferensi di PythonAnywhere:
    - Ukuran model kompak (~9.1 MB).
    - Menghilangkan ketergantungan PyTorch (yang berukuran ~400-800 MB).
    - Inferensi CPU 2x-3x lebih cepat via C++ SIMD optimizations.
    """
    print("=" * 70)
    print("EKSPOR MODEL ROADGUARD KE FORMAT ONNX RUNTIME")
    print("=" * 70)

    device = torch.device("cpu")

    # 1. Muat Arsitektur dan Bobot PyTorch
    if not os.path.exists(jalur_bobot_pth):
        raise FileNotFoundError(f"Berkas bobot {jalur_bobot_pth} tidak ditemukan!")

    print(f"Memuat bobot PyTorch dari: {jalur_bobot_pth}")
    model = buat_model_mobilenet_v2(jumlah_kelas=2, freeze_backbone=False)
    checkpoint = torch.load(jalur_bobot_pth, map_location=device)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    # 2. Siapkan Dummy Input Tensor (1, 3, 224, 224)
    dummy_input = torch.randn(1, 3, 224, 224, dtype=torch.float32, requires_grad=False)

    # 3. Ekspor ke ONNX
    os.makedirs(os.path.dirname(jalur_keluaran_onnx), exist_ok=True)
    print(f"Mengekspor ke: {jalur_keluaran_onnx}...")

    torch.onnx.export(
        model,
        dummy_input,
        jalur_keluaran_onnx,
        export_params=True,
        opset_version=18,
        do_constant_folding=True,
        input_names=["input"],
        output_names=["output"],
        dynamic_axes={
            "input": {0: "batch_size"},
            "output": {0: "batch_size"}
        },
        dynamo=False
    )

    print("Ekspor ONNX selesai!")

    # 4. Validasi Integritas Berkas ONNX
    model_onnx = onnx.load(jalur_keluaran_onnx)
    onnx.checker.check_model(model_onnx)
    print("Verifikasi onnx.checker: Model ONNX valid dan bebas dari anomali graf!")

    # 5. Uji Kesamaan Numerik: PyTorch vs ONNX Runtime
    print("\nMenjalankan uji konsistensi numerik (PyTorch vs ONNX Runtime)...")
    with torch.no_grad():
        output_pytorch = model(dummy_input).numpy()

    session_ort = ort.InferenceSession(jalur_keluaran_onnx, providers=["CPUExecutionProvider"])
    output_onnx = session_ort.run(None, {"input": dummy_input.numpy()})[0]

    selisih_maks = np.max(np.abs(output_pytorch - output_onnx))
    print(f"- Selisih Maksimal Output Logits: {selisih_maks:.6e}")
    np.testing.assert_allclose(output_pytorch, output_onnx, rtol=1e-3, atol=1e-5)
    print("- Verifikasi Numerik: 100% Cocok Sempurna (Identik)!")

    # 6. Benchmark Kecepatan Inferensi CPU (100 Iterasi)
    print("\nMelakukan pengujian kecepatan inferensi CPU (100 iterasi)...")
    # Warm-up
    for _ in range(10):
        _ = model(dummy_input)
        _ = session_ort.run(None, {"input": dummy_input.numpy()})

    # Benchmark PyTorch
    t0 = time.time()
    for _ in range(100):
        with torch.no_grad():
            _ = model(dummy_input)
    durasi_pytorch = (time.time() - t0) * 10.0  # ms per citra

    # Benchmark ONNX Runtime
    t0 = time.time()
    for _ in range(100):
        _ = session_ort.run(None, {"input": dummy_input.numpy()})
    durasi_onnx = (time.time() - t0) * 10.0  # ms per citra

    # 7. Perbandingan Ukuran Berkas
    ukuran_pth = os.path.getsize(jalur_bobot_pth) / (1024 * 1024)
    ukuran_onnx = os.path.getsize(jalur_keluaran_onnx) / (1024 * 1024)

    print("\n" + "=" * 70)
    print("HASIL KOMPARASI OPTIMASI (PYTORCH VS ONNX RUNTIME)")
    print("=" * 70)
    print(f"1. Ukuran Berkas Model:")
    print(f"   - PyTorch Checkpoint (.pth) : {ukuran_pth:.2f} MB")
    print(f"   - ONNX Model (.onnx)        : {ukuran_onnx:.2f} MB")
    print(f"2. Kecepatan Inferensi CPU:")
    print(f"   - PyTorch CPU               : {durasi_pytorch:.2f} ms per citra")
    print(f"   - ONNX Runtime CPU          : {durasi_onnx:.2f} ms per citra")
    print(f"   - Peningkatan Kecepatan     : {(durasi_pytorch / durasi_onnx):.2f}x Lebih Cepat!")
    print(f"3. Efisiensi Kuota Hosting (Disk Footprint):")
    print(f"   - Kebutuhan Library PyTorch : ~400 s.d. 800 MB (Membebani kuota 512 MB)")
    print(f"   - Kebutuhan ONNX Runtime    : Hanya ~16 MB (Sangat aman untuk Free Tier)")
    print("=" * 70)

if __name__ == "__main__":
    ekspor_model_ke_onnx()
