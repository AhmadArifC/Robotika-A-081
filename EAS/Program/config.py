"""Semua pengaturan ada di sini. Ubah file ini, bukan program lainnya."""
from pathlib import Path

DIR = Path(__file__).resolve().parent
DATA_LATIH = DIR / "dataset" / "latih"
DATA_UJI = DIR / "dataset" / "uji"
MODEL_PATH = DIR / "model.pt"
HASIL = DIR / "hasil"

# nama kelas -> perintah ke ESP32 (sesuai Robot.ino asli)
# '1'=maju  '2'=belok kiri  '3'=belok kanan  '4'=mundur  '0'=berhenti
# '5'=berhenti 0,2 detik lalu belok kiri
# Urutan di sini = tombol 1..9 saat mengambil dataset (maksimal 9 kelas).
# Kalau nama/jumlah kelas diubah, WAJIB ambil data dan latih ulang.
# Panduan lengkap: CARA_UBAH_KELAS.md
KELAS = {
    "mouse": b"1",     # mouse komputer -> maju
    "kacamata": b"2",  # kacamata       -> belok kiri
    "sepatu": b"3",    # sepatu         -> belok kanan
    "hp": b"4",        # smartphone     -> mundur
    "kosong": b"0",    # tidak ada objek: latar, TANGAN KOSONG, wajah, benda lain
}
NAMA_PERINTAH = {b"1": "MAJU", b"2": "KIRI", b"3": "KANAN",
                 b"4": "MUNDUR", b"5": "STOP_KIRI", b"0": "BERHENTI"}

# Serial ke ESP32
PORT = "AUTO"          # "AUTO" = cari ESP32 otomatis; atau isi manual, mis. "COM9"
BAUD = 115200          # sama dengan Serial.begin(115200) di Robot.ino
KAMERA = 0             # 0 = webcam bawaan laptop

# Pengenalan
UKURAN_ROI = 300       # sisi kotak pengenalan di tengah frame (piksel)
AMBANG = 0.80          # skor di bawah ini -> robot berhenti
JUMLAH_STABIL = 5      # frame berurutan yang harus sepakat sebelum bergerak
ULANG_STOP = 0.5       # detik; perintah berhenti dikirim ulang selama robot diam

# Pengambilan dataset
JEDA_SIMPAN = 0.25     # detik antar foto saat merekam
