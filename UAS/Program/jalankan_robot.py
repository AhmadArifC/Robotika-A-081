"""Kenali objek dari webcam dan gerakkan robot (firmware: Robot.ino asli).

  python 3_jalankan_robot.py --tanpa-robot   -> uji pengenalan saja, tanpa serial
  python 3_jalankan_robot.py                 -> kirim perintah ke ESP32

Tombol pada jendela kamera:
  SPASI  jeda darurat (robot dipaksa berhenti) / lanjut
  Q      keluar (robot dikirimi '0' sebelum program selesai)

Setiap sesi dicatat di hasil/log_<waktu>.csv untuk dianalisis dengan 4_analisis_log.py.
"""
import argparse
import csv
import time

import cv2
import torch

import config
from kontrol import STOP, Pengirim, Penstabil, SerialPalsu, baca_balasan, cari_port
from umum import DIM_FITUR, ambil_roi, buat_ekstraktor, buka_kamera, ke_tensor, normalisasi


def buka_serial():
    import serial
    port = cari_port(config.PORT)
    try:
        ser = serial.Serial(port, config.BAUD, timeout=0, write_timeout=1)
    except serial.SerialException as e:
        raise SystemExit(f"Port {port} gagal dibuka ({e}). "
                         "Tutup Serial Monitor Arduino IDE, atau cek PORT di config.py.")
    time.sleep(2)  # ESP32 reset saat port dibuka; tunggu setup() selesai
    balasan, _ = baca_balasan(ser)
    print("ESP32:", balasan or "(tidak ada balasan awal, lanjut)")
    ser.write(STOP)
    return ser


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--tanpa-robot", action="store_true")
    p.add_argument("--catatan", default="", help="label skenario uji, ikut tercatat di log")
    args = p.parse_args()

    if not config.MODEL_PATH.exists():
        raise SystemExit("model.pt belum ada. Jalankan 2_latih_model.py dulu.")
    ck = torch.load(config.MODEL_PATH, weights_only=True)
    nama = ck["kelas"]
    if list(nama) != list(config.KELAS):
        raise SystemExit("Daftar kelas di config.py berbeda dengan model. Latih ulang.")
    head = torch.nn.Linear(DIM_FITUR, len(nama))
    head.load_state_dict(ck["head"])
    head.eval()
    ekstraktor = buat_ekstraktor()

    cap = buka_kamera()
    ser = SerialPalsu() if args.tanpa_robot else buka_serial()
    stabil = Penstabil(config.KELAS, config.AMBANG, config.JUMLAH_STABIL)
    kirim = Pengirim(ser, config.ULANG_STOP)

    config.HASIL.mkdir(exist_ok=True)
    log = open(config.HASIL / f"log_{time.strftime('%Y%m%d_%H%M%S')}.csv",
               "w", newline="", encoding="utf-8")
    tulis = csv.writer(log)
    tulis.writerow(["waktu", "kelas", "skor", "perintah", "dikirim", "inferensi_ms",
                    "jeda", "catatan"])
    jeda, sisa, balasan_terakhir = False, "", ""
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                print("Gagal membaca kamera")
                break
            roi, (x, y, s) = ambil_roi(frame)

            t0 = time.perf_counter()
            with torch.inference_mode():
                prob = head(ekstraktor(normalisasi(ke_tensor(roi)).unsqueeze(0))).softmax(1)[0]
            ms = (time.perf_counter() - t0) * 1000
            skor, i = prob.max(0)
            skor, kelas = float(skor), nama[int(i)]

            perintah = stabil.perbarui(kelas, skor)
            if jeda:
                perintah = STOP
            terkirim = kirim.kirim(perintah)
            balasan, sisa = baca_balasan(ser, sisa)
            if balasan:
                balasan_terakhir = balasan

            label = config.NAMA_PERINTAH[perintah]
            tulis.writerow([f"{time.time():.3f}", kelas, f"{skor:.4f}", label,
                            terkirim.decode() if terkirim else "", f"{ms:.1f}",
                            int(jeda), args.catatan])

            warna = (0, 0, 255) if jeda else (0, 255, 0)
            cv2.rectangle(frame, (x, y), (x + s, y + s), warna, 2)
            cv2.putText(frame, f"{kelas} {skor:.2f} -> {'JEDA' if jeda else label}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, warna, 2)
            cv2.putText(frame, f"inferensi {ms:.0f} ms", (10, 58),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2)
            if balasan_terakhir:
                cv2.putText(frame, f"ESP32: {balasan_terakhir}", (10, frame.shape[0] - 12),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
            cv2.imshow("Robot - MobileNetV3 (Q keluar, SPASI jeda)", frame)

            k = cv2.waitKey(1) & 0xFF
            if k == ord("q"):
                break
            if k == ord(" "):
                jeda = not jeda
    finally:
        try:
            ser.write(STOP)
            time.sleep(0.05)
            ser.close()
        finally:
            log.close()
            cap.release()
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
