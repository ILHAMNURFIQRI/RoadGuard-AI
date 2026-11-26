import os
import torch
from torchvision import datasets, transforms
from torch.utils.data import DataLoader

def dapatkan_transformasi(ukuran_citra=224):
    """
    Pipeline Augmentasi dan Normalisasi Data:
    - Random Horizontal Flip (Pembalikan horizontal acak)
    - Random Rotation (+-15 derajat rotasi)
    - Random Resized Crop / Zoom (skala 0.85 - 1.0)
    - Color Jitter (Penyesuaian kecerahan dan kontras)
    - Normalisasi z-score standar ImageNet
    """
    transformasi_latih = transforms.Compose([
        transforms.Resize((ukuran_citra, ukuran_citra)),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomRotation(degrees=15),
        transforms.RandomResizedCrop(ukuran_citra, scale=(0.85, 1.0)),
        transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.1),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406],
                             std=[0.229, 0.224, 0.225])
    ])

    # Untuk evaluasi (validasi & pengujian): hanya resize dan normalisasi tanpa augmentasi acak
    transformasi_evaluasi = transforms.Compose([
        transforms.Resize((ukuran_citra, ukuran_citra)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406],
                             std=[0.229, 0.224, 0.225])
    ])

    return transformasi_latih, transformasi_evaluasi

def muat_pembagi_data(folder_dataset="dataset", ukuran_batch=32, jumlah_pekerja=2):
    """
    Menyiapkan PyTorch DataLoader untuk data latih, validasi, dan uji.
    """
    trans_latih, trans_eval = dapatkan_transformasi()

    folder_latih = os.path.join(folder_dataset, "latih")
    folder_val = os.path.join(folder_dataset, "validasi")
    folder_uji = os.path.join(folder_dataset, "uji")

    dataset_latih = datasets.ImageFolder(folder_latih, transform=trans_latih)
    dataset_val = datasets.ImageFolder(folder_val, transform=trans_eval)
    dataset_uji = datasets.ImageFolder(folder_uji, transform=trans_eval)

    pemuat_latih = DataLoader(dataset_latih, batch_size=ukuran_batch, shuffle=True, num_workers=jumlah_pekerja)
    pemuat_val = DataLoader(dataset_val, batch_size=ukuran_batch, shuffle=False, num_workers=jumlah_pekerja)
    pemuat_uji = DataLoader(dataset_uji, batch_size=ukuran_batch, shuffle=False, num_workers=jumlah_pekerja)

    return {
        "pemuat_latih": pemuat_latih,
        "pemuat_val": pemuat_val,
        "pemuat_uji": pemuat_uji,
        "nama_kelas": dataset_latih.classes,
        "pemetaan_kelas": dataset_latih.class_to_idx,
        "jumlah_data": {
            "latih": len(dataset_latih),
            "validasi": len(dataset_val),
            "uji": len(dataset_uji)
        }
    }

if __name__ == "__main__":
    if os.path.exists("dataset/latih"):
        pemuat = muat_pembagi_data(ukuran_batch=16, jumlah_pekerja=0)
        print("DataLoader Siap:")
        print("Daftar Kelas :", pemuat["nama_kelas"])
        print("Pemetaan     :", pemuat["pemetaan_kelas"])
        print("Jumlah Sampel:", pemuat["jumlah_data"])
        
        # Uji coba 1 batch
        citra, label = next(iter(pemuat["pemuat_latih"]))
        print(f"Bentuk Tensor Batch: Citra {citra.shape}, Label {label.shape}")
    else:
        print("Folder dataset/latih belum ditemukan.")
