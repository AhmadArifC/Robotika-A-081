"""Ambil foto dataset dari webcam (hanya isi kotak tengah yang disimpan).

  python 1_ambil_dataset.py          -> dataset/latih
  python 1_ambil_dataset.py --uji    -> dataset/uji  (ambil di SESI LAIN: hari/cahaya/latar berbeda)

Tombol:
  1..5   pilih kelas (urutan sama dengan KELAS di config.py)
  SPASI  mulai / berhenti merekam (1 foto tiap JEDA_SIMPAN detik)
  Q      keluar
"""
import argparse
import time

import cv2

import config
from umum import ambil_roi, buka_kamera

p = argparse.ArgumentParser()
p.add_argument("--uji", action="store_true", help="simpan ke dataset/uji")
args = p.parse_args()

akar = config.DATA_UJI if args.uji else config.DATA_LATIH
nama = list(config.KELAS)[:9]
for n in nama:
    (akar / n).mkdir(parents=True, exist_ok=True)
sesi = time.strftime("%Y%m%d_%H%M%S")  # dicatat di nama file agar sesi bisa dilacak

cap = buka_kamera()
aktif, rekam, t_simpan = 0, False, 0.0
jumlah = {n: len(list((akar / n).glob("*.jpg"))) for n in nama}
try:
    while True:
        ok, frame = cap.read()
        if not ok:
            print("Gagal membaca kamera")
            break
        roi, (x, y, s) = ambil_roi(frame)
        kelas = nama[aktif]
        if rekam and time.time() - t_simpan >= config.JEDA_SIMPAN:
            t_simpan = time.time()
            berhasil, buf = cv2.imencode(".jpg", roi)
            if berhasil:
                f = akar / kelas / f"{sesi}_{time.time_ns()}.jpg"
                f.write_bytes(buf.tobytes())  # aman untuk path Windows berspasi
                jumlah[kelas] += 1

        warna = (0, 0, 255) if rekam else (0, 255, 0)
        cv2.rectangle(frame, (x, y), (x + s, y + s), warna, 2)
        status = "REKAM" if rekam else "siap"
        cv2.putText(frame, f"{'UJI' if args.uji else 'LATIH'} | [{aktif + 1}] {kelas} : "
                    f"{jumlah[kelas]} | {status}", (10, 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, warna, 2)
        ringkas = "  ".join(f"{i + 1}:{n}={jumlah[n]}" for i, n in enumerate(nama))
        cv2.putText(frame, ringkas, (10, frame.shape[0] - 12),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
        cv2.imshow("Ambil dataset", frame)

        k = cv2.waitKey(1) & 0xFF
        if k == ord("q"):
            break
        if k == ord(" "):
            rekam = not rekam
        if ord("1") <= k < ord("1") + len(nama):
            aktif, rekam = k - ord("1"), False
finally:
    cap.release()
    cv2.destroyAllWindows()
    print("Jumlah foto:", jumlah)
