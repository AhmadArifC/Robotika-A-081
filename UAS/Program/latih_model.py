"""Latih klasifier (transfer learning MobileNetV3-Small) lalu evaluasi pada data uji.

  python 2_latih_model.py

Keluaran:
  model.pt                      bobot lapisan linear + daftar kelas
  hasil/evaluasi.txt            akurasi, presisi, recall, F1, evaluasi keselamatan
  hasil/confusion_matrix.csv    baris = kelas asli, kolom = prediksi
  hasil/loss_latih.csv          loss per epoch
"""
import csv
import time

import cv2
import numpy as np
import torch
from torchvision.transforms import v2

import config
from umum import DIM_FITUR, buat_ekstraktor, ke_tensor, normalisasi

SEED = 42
EPOCH = 200
SALINAN_AUGMENTASI = 6   # tiap foto latih ditambah 6 versi teraugmentasi
MIN_PER_KELAS = 20
torch.manual_seed(SEED)

# Tanpa flip horizontal: hasil webcam tidak dicerminkan saat robot berjalan,
# jadi data latih juga tidak perlu dicerminkan.
augmentasi = v2.Compose([
    v2.RandomAffine(degrees=20, translate=(0.12, 0.12), scale=(0.7, 1.2), fill=0.5),
    v2.RandomPerspective(distortion_scale=0.2, p=0.5, fill=0.5),
    v2.ColorJitter(brightness=0.4, contrast=0.4, saturation=0.3),
])


def muat(akar, nama):
    gambar, label = [], []
    for i, n in enumerate(nama):
        for f in sorted((akar / n).glob("*.jpg")):
            img = cv2.imdecode(np.fromfile(f, np.uint8), cv2.IMREAD_COLOR)
            if img is not None:
                gambar.append(ke_tensor(img))
                label.append(i)
    return gambar, torch.tensor(label, dtype=torch.long)


@torch.inference_mode()
def fitur(model, gambar, aug=False):
    hasil = []
    for i in range(0, len(gambar), 32):
        batch = [augmentasi(g) if aug else g for g in gambar[i:i + 32]]
        hasil.append(model(torch.stack([normalisasi(g) for g in batch])))
    return torch.cat(hasil)


def hitung_metrik(cm, nama):
    baris = [f"{'kelas':12s} presisi  recall  f1     n"]
    f1_semua = []
    for i, n in enumerate(nama):
        pr = cm[i, i] / max(cm[:, i].sum(), 1)
        rc = cm[i, i] / max(cm[i].sum(), 1)
        f1 = 2 * pr * rc / max(pr + rc, 1e-9)
        f1_semua.append(f1)
        baris.append(f"{n:12s} {pr:.3f}    {rc:.3f}   {f1:.3f}  {cm[i].sum()}")
    baris.append(f"Macro-F1: {np.mean(f1_semua):.4f}")
    return baris


def evaluasi_keselamatan(prob, y_uji, nama):
    """Evaluasi dengan ambang skor, sama seperti saat robot berjalan."""
    skor, pred = prob.max(1)
    lolos = skor >= config.AMBANG
    perintah_pred = [config.KELAS[nama[p]] if l else b"0" for p, l in zip(pred.tolist(), lolos.tolist())]
    perintah_asli = [config.KELAS[nama[a]] for a in y_uji.tolist()]
    gerak_salah = sum(pp != b"0" and pp != pa for pp, pa in zip(perintah_pred, perintah_asli))
    benar = sum(pp == pa for pp, pa in zip(perintah_pred, perintah_asli))
    berhenti_ragu = sum(pp == b"0" and pa != b"0" for pp, pa in zip(perintah_pred, perintah_asli))
    i_kosong = nama.index("kosong") if "kosong" in nama else None
    baris = [f"\nEvaluasi per gambar dengan AMBANG = {config.AMBANG}",
             f"Perintah benar          : {benar}/{len(y_uji)} ({benar / len(y_uji):.3f})",
             f"Gerak SALAH (berbahaya) : {gerak_salah}/{len(y_uji)} ({gerak_salah / len(y_uji):.3f})",
             f"Objek ada tapi berhenti : {berhenti_ragu}/{len(y_uji)} (aman, tapi robot tidak merespons)"]
    if i_kosong is not None:
        m = y_uji == i_kosong
        n_kosong = int(m.sum())
        if n_kosong:
            fp = sum(perintah_pred[j] != b"0" for j in torch.nonzero(m).flatten().tolist())
            baris.append(f"Kelas kosong memicu gerak: {fp}/{n_kosong} ({fp / n_kosong:.3f})")
    baris.append("Catatan: ini per gambar. Di robot ada syarat JUMLAH_STABIL frame, "
                 "jadi gerak salah nyata biasanya lebih jarang. Ukur dengan 4_analisis_log.py.")
    return baris


def main():
    nama = list(config.KELAS)
    gambar, y = muat(config.DATA_LATIH, nama)
    for i, n in enumerate(nama):
        jumlah = int((y == i).sum())
        print(f"latih {n:10s}: {jumlah}")
        if jumlah < MIN_PER_KELAS:
            raise SystemExit(f"Kelas '{n}' kurang dari {MIN_PER_KELAS} gambar. Ambil data lagi.")
    gambar_uji, y_uji = muat(config.DATA_UJI, nama)
    for i, n in enumerate(nama):
        print(f"uji   {n:10s}: {int((y_uji == i).sum())}")

    t0 = time.time()
    ekstraktor = buat_ekstraktor()
    print("Mengekstrak fitur (bisa beberapa menit di CPU)...")
    X = torch.cat([fitur(ekstraktor, gambar)] +
                  [fitur(ekstraktor, gambar, aug=True) for _ in range(SALINAN_AUGMENTASI)])
    Y = y.repeat(SALINAN_AUGMENTASI + 1)

    head = torch.nn.Linear(DIM_FITUR, len(nama))
    opt = torch.optim.AdamW(head.parameters(), lr=1e-3, weight_decay=1e-2)
    # bobot kelas: kelas dengan data lebih sedikit diberi bobot loss lebih besar
    bobot = len(Y) / (len(nama) * torch.bincount(Y, minlength=len(nama)).float())
    rugi = torch.nn.CrossEntropyLoss(weight=bobot)
    riwayat = []
    for ep in range(EPOCH):
        total = 0.0
        for idx in torch.randperm(len(Y)).split(64):
            opt.zero_grad()
            loss = rugi(head(X[idx]), Y[idx])
            loss.backward()
            opt.step()
            total += loss.item() * len(idx)
        riwayat.append(total / len(Y))
        if (ep + 1) % 20 == 0:
            print(f"epoch {ep + 1}: loss {riwayat[-1]:.4f}")
    durasi = time.time() - t0

    torch.save({"head": head.state_dict(), "kelas": nama}, config.MODEL_PATH)
    print("Model disimpan:", config.MODEL_PATH)
    config.HASIL.mkdir(exist_ok=True)
    with open(config.HASIL / "loss_latih.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["epoch", "loss"])
        w.writerows([[i + 1, f"{v:.6f}"] for i, v in enumerate(riwayat)])

    if len(y_uji) == 0:
        print("Data uji kosong, evaluasi dilewati. Jalankan: python 1_ambil_dataset.py --uji")
        return
    with torch.inference_mode():
        prob = head(fitur(ekstraktor, gambar_uji)).softmax(1)
    pred = prob.argmax(1)
    cm = np.zeros((len(nama), len(nama)), int)
    for a, b in zip(y_uji.tolist(), pred.tolist()):
        cm[a, b] += 1

    baris = [f"Data latih: {len(y)} foto (+{SALINAN_AUGMENTASI}x augmentasi), "
             f"data uji: {len(y_uji)} foto",
             f"Waktu ekstraksi fitur + pelatihan: {durasi:.1f} detik",
             f"Akurasi (tanpa ambang): {np.trace(cm) / cm.sum():.4f}"]
    baris += hitung_metrik(cm, nama)
    baris += evaluasi_keselamatan(prob, y_uji, nama)
    (config.HASIL / "evaluasi.txt").write_text("\n".join(baris), encoding="utf-8")
    with open(config.HASIL / "confusion_matrix.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["asli\\prediksi"] + nama)
        w.writerows([[n] + cm[i].tolist() for i, n in enumerate(nama)])
    print("\n".join(baris))
    print("\nConfusion matrix (baris = asli, kolom = prediksi):")
    print(" " * 12 + "".join(f"{n[:9]:>10s}" for n in nama))
    for i, n in enumerate(nama):
        print(f"{n:12s}" + "".join(f"{v:10d}" for v in cm[i]))


if __name__ == "__main__":
    main()
