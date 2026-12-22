"""Logika keputusan dan pengiriman perintah ke Robot.ino asli (tidak bergantung pada AI)."""
import time

STOP = b"0"


class Penstabil:
    """Ubah (kelas, skor) per frame menjadi perintah yang aman.

    - Skor di bawah ambang       -> berhenti.
    - Prediksi berganti          -> berhenti dulu.
    - Perintah gerak baru berlaku setelah n frame berturut-turut sepakat.
    """

    def __init__(self, peta, ambang, n):
        self.peta, self.ambang, self.n = peta, ambang, n
        self.kandidat, self.hitung, self.aktif = STOP, 0, STOP

    def perbarui(self, kelas, skor):
        perintah = self.peta.get(kelas, STOP) if skor >= self.ambang else STOP
        if perintah == self.kandidat:
            self.hitung += 1
        else:
            self.kandidat, self.hitung = perintah, 1
        if perintah == STOP:
            self.aktif = STOP
        elif self.hitung >= self.n:
            self.aktif = perintah
        elif perintah != self.aktif:
            self.aktif = STOP
        return self.aktif


class Pengirim:
    """Kirim perintah ke ESP32 hanya saat perintah berubah.

    Robot.ino asli tidak punya watchdog: motor terus berputar sampai menerima '0'.
    Karena itu, selama robot diam, '0' dikirim ulang tiap `ulang_stop` detik
    supaya robot tetap berhenti walaupun ada satu byte yang hilang.
    Perintah gerak tidak diulang, karena '2' dan '3' memanggil delay(200) di ESP32.
    """

    def __init__(self, ser, ulang_stop):
        self.ser, self.ulang_stop = ser, ulang_stop
        self.terakhir = None
        self.t_kirim = 0.0

    def kirim(self, perintah, sekarang=None):
        sekarang = time.monotonic() if sekarang is None else sekarang
        berubah = perintah != self.terakhir
        ulang = perintah == STOP and sekarang - self.t_kirim >= self.ulang_stop
        if not (berubah or ulang):
            return None
        self.ser.write(perintah)
        self.terakhir, self.t_kirim = perintah, sekarang
        return perintah


class SerialPalsu:
    """Pengganti port serial untuk mode --tanpa-robot."""

    in_waiting = 0

    def write(self, data):
        return len(data)

    def read(self, n=1):
        return b""

    def close(self):
        pass


# (VID, PID) chip USB-serial yang umum dipakai board ESP32
CHIP_ESP32 = {
    (0x10C4, 0xEA60): "CP210x",
    (0x1A86, 0x7523): "CH340",
    (0x1A86, 0x55D4): "CH9102",
    (0x0403, 0x6001): "FTDI",
}
VID_ESPRESSIF = 0x303A  # USB bawaan ESP32-S2/S3/C3
KATA_KUNCI = ("cp210", "ch340", "ch910", "usb-serial", "uart", "esp32")


def cari_port(port_config):
    """Kembalikan nama port ESP32.

    port_config selain "AUTO" dipakai apa adanya. Untuk "AUTO", port dikenali dari
    VID/PID chip USB-serial; kalau tidak ada yang cocok, dari teks deskripsinya.
    """
    if str(port_config).upper() != "AUTO":
        return port_config
    from serial.tools import list_ports

    semua = list(list_ports.comports())
    cocok = [p for p in semua
             if (p.vid, p.pid) in CHIP_ESP32 or p.vid == VID_ESPRESSIF]
    if not cocok:
        cocok = [p for p in semua
                 if any(k in (p.description or "").lower() for k in KATA_KUNCI)]
    daftar = "\n".join(f"  {p.device}: {p.description}" for p in semua) or "  (tidak ada port)"
    if len(cocok) == 1:
        p = cocok[0]
        print(f"Port ESP32 ditemukan: {p.device} ({p.description})")
        return p.device
    if not cocok:
        raise SystemExit("ESP32 tidak ditemukan. Cek kabel data dan driver CP210x/CH340.\n"
                         f"Port yang terdeteksi:\n{daftar}")
    raise SystemExit("Ada lebih dari satu port yang mirip ESP32. Isi PORT manual di config.py.\n"
                     f"Port yang terdeteksi:\n{daftar}")


def baca_balasan(ser, sisa=""):
    """Ambil teks balasan ESP32 (mis. 'Robot Maju !!!') tanpa menunggu.

    Kembalikan (baris_lengkap_terakhir_atau_None, sisa_teks_belum_lengkap).
    """
    n = getattr(ser, "in_waiting", 0)
    if not n:
        return None, sisa
    teks = sisa + ser.read(n).decode("utf-8", errors="ignore")
    baris = teks.replace("\r", "").split("\n")
    lengkap = [b.strip() for b in baris[:-1] if b.strip()]
    return (lengkap[-1] if lengkap else None), baris[-1][-200:]
