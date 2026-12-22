"""Fungsi bersama: kamera, ROI, praproses, dan ekstraktor fitur."""
import cv2
import torch
from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small

import config

# Normalisasi ImageNet, wajib sama dengan saat MobileNetV3 dilatih
MEAN = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)
DIM_FITUR = 576  # panjang vektor fitur MobileNetV3-Small sebelum classifier


def buka_kamera():
    cap = cv2.VideoCapture(config.KAMERA)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    if not cap.isOpened():
        raise SystemExit("Kamera tidak dapat dibuka. Cek nilai KAMERA di config.py.")
    return cap


def ambil_roi(frame):
    """Potong kotak persegi di tengah frame. Kembalikan (roi, (x, y, sisi))."""
    t, l = frame.shape[:2]
    s = min(config.UKURAN_ROI, t, l)
    x, y = (l - s) // 2, (t - s) // 2
    return frame[y:y + s, x:x + s].copy(), (x, y, s)


def ke_tensor(bgr):
    """Gambar BGR (OpenCV) -> tensor RGB 3x224x224 bernilai 0..1 (belum dinormalisasi)."""
    rgb = cv2.cvtColor(cv2.resize(bgr, (224, 224)), cv2.COLOR_BGR2RGB)
    return torch.from_numpy(rgb).permute(2, 0, 1).float() / 255.0


def normalisasi(x):
    return (x - MEAN) / STD


def buat_ekstraktor():
    """MobileNetV3-Small pretrained ImageNet, dibekukan, tanpa lapisan klasifikasi.

    Pertama kali dipanggil, bobot diunduh dari internet lalu disimpan di cache torch.
    """
    m = mobilenet_v3_small(weights=MobileNet_V3_Small_Weights.IMAGENET1K_V1)
    m.classifier = torch.nn.Identity()
    for p in m.parameters():
        p.requires_grad = False
    return m.eval()
