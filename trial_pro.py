# -*- coding: utf-8 -*-
"""
Alat buka tumpukan trial Pro (Google AI Pro)
--------------------------------------------------
1. pindai semua SKU trial Pro gratis yang dikenal
2. saring hanya paket trial yang hari ini benar-benar $0.00
3. urutkan menurut durasi (pendek dulu, panjang terakhir)
4. masukkan semuanya ke SATU kasir Play, lalu tinggal tekan langganan

Pemakaian:
    python trial_pro.py                      # pindai + buka kasir
    python trial_pro.py --scan               # hanya pindai, tidak buka kasir
    python trial_pro.py --serial 127.0.0.1:16416 --scan
    python trial_pro.py --list-devices       # tampilkan perangkat yang online
"""

import argparse
import os
import re
import subprocess
import sys


# ---------------------------------------------------------------------------
# Daftar kandidat SKU
# ---------------------------------------------------------------------------
CANDIDATE_SKUS = [
    "g1.2tb.ai.18months_eft",
    "g1.2tb.ai.15months_eft",
    "g1.2tb.ai.12months_eft",
    "g1.2tb.ai.9months_eft",
    "g1.2tb.ai.6months_eft",
    "g1.2tb.ai.4months_eft",
    "g1.2tb.ai.3months_eft",
    "g1.2tb.ai.2months_eft",
    "g1.2tb.ai.1month_eft",
    "g1.2tb.ai.subs_variant",
    "g1.5tb.ai.12months_eft",
    "g1.5tb.ai.6months_eft",
    "g1.30tb.ai.12months_eft",
    "g1.play.2tb.ai",
    "g1.play.2tb.ai.student",
    "g1.play.ai",
    "g1.ai.2tb.12months_eft",
    "g1.ai.5tb.12months_eft",
    "g1.gemini.2tb.12months_eft",
]


# ---------------------------------------------------------------------------
# Periode -> jumlah bulan
# ---------------------------------------------------------------------------
_PERIOD_RE = re.compile(r"P(?:(\d+)Y)?(?:(\d+)M)?(?:(\d+)W)?(?:(\d+)D)?")


def period_to_months(period):
    if not period:
        return 0.0
    match = _PERIOD_RE.fullmatch(str(period).strip())
    if not match:
        return 0.0
    years = int(match.group(1) or 0)
    months = int(match.group(2) or 0)
    weeks = int(match.group(3) or 0)
    days = int(match.group(4) or 0)
    return years * 12 + months + weeks * 7 / 30.0 + days / 30.0


def months_label(months):
    if months <= 0:
        return "?"
    if abs(months - round(months)) < 0.01:
        total = int(round(months))
        if total % 12 == 0 and total >= 12:
            return "%d bulan (%d tahun)" % (total, total // 12)
        return "%d bulan" % total
    return "%.1f bulan" % months


# ---------------------------------------------------------------------------
# Perangkat adb
# ---------------------------------------------------------------------------
def adb_path():
    for candidate in ("C:\\Users\\%s\\AppData\\Local\\Android\\Sdk\\platform-tools\\adb.exe"
                      % os.environ.get("USERNAME", ""),
                      "adb.exe", "adb"):
        if candidate.startswith("C:") and not os.path.exists(candidate):
            continue
        try:
            subprocess.run([candidate, "version"], capture_output=True, timeout=8, check=True)
            return candidate
        except Exception:
            continue
    return "adb"


def list_devices():
    """Kembalikan daftar perangkat yang online."""
    adb = adb_path()
    # sambungkan dulu ke port emulator yang umum
    try:
        for port in ("16384", "16416", "16448", "7555", "62001", "21503"):
            subprocess.run([adb, "connect", "127.0.0.1:%s" % port],
                           capture_output=True, timeout=8)
    except Exception:
        pass
    try:
        output = subprocess.run([adb, "devices"], capture_output=True, text=True,
                                timeout=15, encoding="utf-8", errors="replace").stdout
    except Exception:
        return []
    devices = []
    for line in output.splitlines()[1:]:
        line = line.strip()
        if not line or "\t" not in line:
            continue
        serial, state = line.split("\t", 1)
        if state.strip() == "device":
            devices.append(serial.strip())
    return devices


def choose_serial(explicit):
    """Tentukan perangkat yang dipakai. `explicit` menang; kalau kosong dan hanya satu
    perangkat online pakai itu; kalau lebih dari satu, menolak (biar tidak salah akun)."""
    devices = list_devices()
    if explicit:
        if explicit not in devices:
            print("[!] Perangkat %s tidak online; yang online: %s"
                  % (explicit, devices or "(tidak ada)"))
            # coba sambungkan langsung sekali
            adb = adb_path()
            subprocess.run([adb, "connect", explicit], capture_output=True, timeout=10)
            devices = list_devices()
            if explicit not in devices:
                return None, devices
        return explicit, devices
    if len(devices) == 1:
        return devices[0], devices
    if not devices:
        return None, devices
    return None, devices          # lebih dari satu: jangan tebak akun


# ---------------------------------------------------------------------------
# Muat pustaka jembatan (sekaligus paksa perangkat yang dipilih, menambal bug
# pustaka yang mengabaikan --serial)
# ---------------------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
LIB_DIRS = [os.path.join(HERE, "_lib"), HERE]


def load_bridge(serial):
    for path in LIB_DIRS:
        if os.path.isdir(path) and path not in sys.path:
            sys.path.insert(0, path)

    try:
        import device
        import billing_bridge as bridge
    except Exception as exc:
        print("[X] Gagal mengimpor pustaka jembatan billing: %s" % exc)
        print("    Pastikan direktori _lib ada di sebelah skrip ini.")
        raise SystemExit(1)

    # Perbaikan penting: pick_device() milik pustaka menimpa SERIAL,
    # jadi ganti dengan fungsi kosong lalu tulis SERIAL sendiri.
    device.SERIAL = serial
    device.pick_device = lambda: None
    return bridge


# ---------------------------------------------------------------------------
# Pindai
# ---------------------------------------------------------------------------
def scan_trials(bridge, candidates):
    print("[1/3] Menanyakan %d SKU kandidat ..." % len(candidates))
    try:
        offers = bridge.query(candidates)
    except Exception as exc:
        print("      ❌ Gagal menanyakan produk: %s" % exc)
        print("         Penyebab umum: jaringan putus, Play belum siap, frida mati")
        return None
    print("      %d offer dikembalikan" % len(offers))

    found = []
    for row in offers:
        product = row.get("product")
        token = row.get("token")
        if not product or not token:
            continue
        phases = row.get("phases")
        if not isinstance(phases, list) or not phases:
            continue
        first_phase = phases[0]
        try:
            micros = int(first_phase.get("micros") or -1)
        except (TypeError, ValueError):
            continue
        if micros != 0:
            continue
        period = first_phase.get("period")
        months = period_to_months(period)
        if months <= 0:
            continue
        found.append({
            "product": product,
            "offerId": row.get("id") or "(dasar)",
            "token": token,
            "period": period,
            "months": months,
        })

    # Satu produk hanya bisa dibeli sekali; kalau Google memberi beberapa offer
    # gratis untuk produk yang sama, ambil yang paling panjang (deterministik,
    # bukan bergantung urutan balasan).
    found.sort(key=lambda item: item["months"])
    trials = []
    seen = set()
    for item in reversed(found):
        if item["product"] in seen:
            continue
        seen.add(item["product"])
        trials.append(item)
    trials.sort(key=lambda item: item["months"])
    return trials


def print_trials(trials):
    if not trials:
        print("      ❌ Tidak ada trial gratis yang bisa dipakai")
        return
    print("\n[2/3] Trial gratis yang tersedia (sudah diurut, yang panjang di akhir):")
    print("      %-3s %-32s %-16s %s" % ("#", "SKU", "Offer", "Durasi"))
    print("      " + "-" * 70)
    for number, item in enumerate(trials, 1):
        print("      %-3d %-32s %-16s %s"
              % (number, item["product"], item["offerId"], months_label(item["months"])))
    print("      " + "-" * 70)
    longest = trials[-1]["months"]
    print("      Total %d paket, terpanjang %s, terpendek %s"
          % (len(trials), months_label(longest), months_label(trials[0]["months"])))
    print("      Hak akses bertahan sekitar %s (ambil yang terpanjang, bukan dijumlah)"
          % months_label(longest))


# ---------------------------------------------------------------------------
# Buka kasir
# ---------------------------------------------------------------------------
def launch_stack(bridge, trials):
    if not trials:
        print("[X] Tidak ada trial yang bisa dibuka")
        return False
    items = [{"product": row["product"], "offerToken": row["token"], "keep": False}
             for row in trials]
    message = {
        "action": "launch",
        "stage": "stack-trials",
        "oldToken": "",
        "items": items,
        "expectedProducts": [row["product"] for row in trials],
    }
    print("\n[3/3] Membuka kasir, %d paket trial ..." % len(items))
    try:
        result = bridge.launch(message)
    except Exception as exc:
        print("      ❌ Gagal membuka kasir: %s" % exc)
        print("         Penyebab umum: jaringan putus, pesanan sebelumnya masih diproses,"
              " cache Play rusak")
        return False
    code = result.get("code")
    if code not in (0, None):
        print("      ⚠️  Kasir merespons kode %s: %s"
              % (code, result.get("message") or "(tanpa pesan)"))
        return False
    print("      ✅ Kasir sudah terbuka")
    return True


# ---------------------------------------------------------------------------
# Titik masuk
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Buka tumpukan trial Pro")
    parser.add_argument("--serial", default=None,
                        help="serial perangkat adb, contoh 127.0.0.1:16416")
    parser.add_argument("--scan", action="store_true",
                        help="hanya pindai, tidak membuka kasir")
    parser.add_argument("--list-devices", action="store_true",
                        help="tampilkan perangkat yang online")
    parser.add_argument("--skus", default=None,
                        help="daftar SKU sendiri, dipisah koma")
    args = parser.parse_args()

    if args.list_devices:
        devices = list_devices()
        if devices:
            print("Perangkat online:")
            for one in devices:
                print("  " + one)
        else:
            print("Tidak ada perangkat online")
        return 0

    serial, devices = choose_serial(args.serial)
    if not serial:
        if not devices:
            print("[X] Tidak ada perangkat online. Jalankan emulator dan aktifkan ADB debugging.")
        else:
            print("[X] Terdeteksi beberapa perangkat; wajib pakai --serial untuk memilih satu,"
                  " supaya tidak salah akun:")
            for one in devices:
                print("      " + one)
            print("    Contoh: python trial_pro.py --serial %s" % devices[0])
        return 1

    print("Perangkat: %s\n" % serial)

    candidates = CANDIDATE_SKUS
    if args.skus:
        candidates = [one.strip() for one in args.skus.split(",") if one.strip()]

    bridge = load_bridge(serial)
    try:
        with bridge.FridaBridge() as session:
            trials = scan_trials(session, candidates)
            if trials is None:
                return 1
            print_trials(trials)
            if args.scan:
                print("\n(mode --scan, kasir tidak dibuka)")
                return 0
            if not trials:
                return 1
            ok = launch_stack(session, trials)
            if ok:
                print("""
---------------------------------------------------------------
Cek kasirnya di emulator:

  • Judulnya "Google AI Pro (5 TB) + N item lainnya"
  • Tagihan hari ini wajib US$0.00
  • Tulisan "dan N lainnya" itu hanya terlipat, bukan item hilang

Kalau sudah benar:
  1. Tekan [Langganan]
  2. Muncul halaman konfirmasi final (durasi tiap paket + "batalkan sebelum XX")
  3. Tekan [Langganan] sekali lagi
  4. Tunggu "sedang diproses" selesai — 15 detik ini jangan putus jaringan

⚠ Putus jaringan di 15 detik itu membuat pesanan batal, harus ulang dari awal.
---------------------------------------------------------------""")
            return 0 if ok else 1
    except Exception as exc:
        print("\n[X] Terjadi galat saat jalan: %s" % exc)
        print("    Kalau masalahnya koneksi frida, tutup lalu buka lagi Google One di emulator.")
        return 1


if __name__ == "__main__":
    sys.exit(main())