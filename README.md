# Tumpukan trial Google AI Pro

> **Konvensi:** nama berkas, nama fungsi, dan bendera CLI memakai bahasa Inggris
> (biar tidak aneh waktu dipanggil dari terminal). Komentar, pesan, dan dokumen ini
> memakai bahasa Indonesia.

## Apa yang dikerjakan

Memindai semua trial Pro gratis yang masih bisa dipakai di akun target, mengurutkannya
menurut durasi (pendek dulu, panjang terakhir), lalu memasukkan semuanya ke **satu** kasir
Play sekaligus.

**Tagihan hari ini: US$0.00**

## Cara pakai

1. Jalankan emulator (sudah ROOT, Google One terpasang)
2. Login ke akun Google target
3. Dobel-klik **`run_trial_pro.bat`**
4. **Skrip menampilkan semua perangkat yang online — tempel serial perangkat yang mau
   dipakai** (contoh `127.0.0.1:16416`)
   ⚠ Kalau ada lebih dari satu perangkat online, serial **wajib** diisi; kalau tidak,
   skrip menolak jalan supaya tidak salah akun
5. Periksa hasil pemindaian, pastikan tagihan hari ini US$0.00
6. Tekan **[Langganan]** di emulator
7. Muncul halaman konfirmasi akhir → tekan **[Langganan]** sekali lagi
8. Tunggu "sedang diproses" selesai (**15 detik ini jangan putus jaringan**)

Kalau cuma mau lihat trial apa saja yang tersedia, dobel-klik `scan_only.bat`.

Skrip **tidak pernah** menekan tombol langganan sendiri — dua kali tekan itu memang tugas Tuan.

Bendera CLI: `--serial`, `--scan`, `--list-devices`, `--skus`.

## Hasil uji

### 2026-12-04, akun US (catatan awal)

```
g1.play.2tb.ai.student   batalkan sebelum 2027-12-04   12 bulan
g1.2tb.ai.6months_eft    batalkan sebelum 2027-06-04    6 bulan
g1.2tb.ai.4months_eft    batalkan sebelum 2027-04-04    4 bulan
g1.play.2tb.ai           batalkan sebelum 2027-03-04    3 bulan
g1.2tb.ai.2months_eft    batalkan sebelum 2027-02-04    2 bulan
────────────────────────────────────────────────────
tagihan hari ini         US$0.00
paket Google One aktif   Google AI Pro (5 TB)
penyimpanan              5 TB (dari 15 GB)
```

### 2026-12-04 14:46 WIB — setelah perbaikan jembatan Java (`127.0.0.1:16416`)

19 SKU kandidat → 23 offer → **9 paket** trial gratis hari ini:

```
g1.2tb.ai.18months_eft    18 bulan
g1.2tb.ai.15months_eft    15 bulan
g1.2tb.ai.12months_eft    12 bulan
g1.2tb.ai.subs_variant    12 bulan   (offer: 12months-eft)
g1.2tb.ai.6months_eft      6 bulan
g1.2tb.ai.4months_eft      4 bulan
g1.2tb.ai.3months_eft      3 bulan
g1.play.2tb.ai             3 bulan   (offer: eft-3mo)
g1.2tb.ai.2months_eft      2 bulan
────────────────────────────────────────────────────
hak akses bertahan sekitar 18 bulan (ambil yang terpanjang, bukan dijumlah)
```

### 2026-12-04 15:23 WIB — pemeriksaan ulang di perangkat yang sama

```
19 SKU kandidat → 16 offer → 2 paket trial gratis
  g1.play.2tb.ai          3 bulan    (Free/P3M  → Rp 309.000/P1M)
  g1.2tb.ai.subs_variant  12 bulan   (Free/P1Y  → Rp 309.000/P1M)
langganan aktif terdeteksi: 0
```

Set trial **bergantung pada status akun & region**, bukan pada skrip:

- 7 SKU `*_eft` (18/15/12/6/4/3/2 bulan) sekarang cuma menawarkan fase berbayar
  `Rp 309.000/P1M` — promo gratisnya sudah tidak tersedia untuk akun ini
- `g1.play.2tb.ai.student` dan `g1.play.ai` juga tidak lagi punya fase gratis
- harga berulang di akun ini rupiah (bukan US$19.99) → region akun/perangkat ini Indonesia
- kode asli (sebelum semua perubahan) dijalankan ke perangkat yang sama menghasilkan angka
  **identik**: 16 offer / 2 paket → ini efek keadaan akun, bukan efek perubahan kode

Satu produk hanya bisa dibeli sekali, jadi kalau Google mengembalikan beberapa offer
gratis untuk produk yang sama (contoh `subs_variant`: 12 bulan, 6 bulan, 6 bulan-2,
6 bulan-ss-2026), skrip mengambil **yang paling panjang** secara pasti.

## Cara kerjanya

`BillingFlowParams.setProductDetailsParamsList()` menerima **banyak** ProductDetailsParams
sekaligus.

Masukkan semua SKU trial gratis ke dalam satu daftar, Play menerima semuanya, total
US$0.00, dan semua trial aktif bersamaan.

```python
items = [
    {"product": "g1.2tb.ai.2months_eft",  "offerToken": T1, "keep": False},
    {"product": "g1.play.2tb.ai",         "offerToken": T2, "keep": False},
    {"product": "g1.2tb.ai.4months_eft",  "offerToken": T3, "keep": False},
    {"product": "g1.2tb.ai.6months_eft",  "offerToken": T4, "keep": False},
    {"product": "g1.play.2tb.ai.student", "offerToken": T5, "keep": False},
]
bridge.launch({"action": "launch", "items": items, ...})
```

## Cara menyaring trial yang benar

Offer trial punya **dua fase** (masa gratis + masa berbayar setelahnya), bukan satu:

```python
phases = row.get("phases")
if phases and int(phases[0].get("micros") or -1) == 0:
    # phases[0] adalah masa gratis, phases[1] baru harga Rp 309.000/…
    found.append(...)
```

Kalau ditulis `len(phases) == 1`, hasilnya nol paket — sudah pernah kejadian.

## Struktur direktori

```
免费区\
  run_trial_pro.bat        program utama
  scan_only.bat            lihat trial saja, tidak buka kasir
  trial_pro.py             logika pemindaian + pembukaan kasir
  GUIDE.md                 berkas ini
  _lib\
    billing_bridge.py      jembatan Frida + modul Billing 9.1.0
    device.py              adb, root, jaringan, Play, frida-server
    bridges\java.js        jembatan Java untuk Frida 17 (wajib)
    modules\module_910.apk Billing 9.1.0 (wajib)
  multiline-ultra-report\  status pesanan + salinan library.db (dibuat otomatis)
```

## Peta nama berkas

| Nama sebelumnya | Nama sekarang |
|---|---|
| `开通Pro试用叠加.bat` (Cina) | `run_trial_pro.bat` |
| `只扫描_不开单.bat` (Cina) | `scan_only.bat` |
| `使用说明.md` (Cina) | `GUIDE.md` |
| `pro_trials.py` | `trial_pro.py` |
| `_plan_a_lib\` | `_lib\` |
| `_plan_a_lib\multiline_ultra.py` | `_lib\billing_bridge.py` |
| `_plan_a_lib\plan_a_device.py` | `_lib\device.py` |
| `_plan_a_lib\bridges\` | `_lib\bridges\` |
| `_plan_a_lib\modules\module_910.apk` | `_lib\modules\module_910.apk` |

Bendera CLI lama tetap sama: `--serial`, `--scan`, `--list-devices`, `--skus`.

## Kalau ada masalah

| Gejala | Sebab | Tindakan |
|---|---|---|
| Kasir menampilkan "dan N lainnya" | normal, hanya 3 item yang dibentangkan | abaikan, semuanya sudah terpilih |
| Setelah tekan langganan muncul "Langganan" lagi | itu halaman konfirmasi akhir | tekan sekali lagi |
| "sedang diproses" → "tidak tersambung ke internet" | jaringan putus saat transaksi → pesanan batal | ulangi, pastikan 15 detik itu stabil |
| "kami mengalami masalah" | sisa popup dari percobaan gagal sebelumnya | tekan tombol kembali, lalu coba lagi |
| Langganan menulis "batalkan sebelum 2027-02-04" | dihitung dari paket **terpendek** | normal |
| Beranda One masih "15 GB" | cache aplikasi | force stop lalu buka lagi |
| `… "ReferenceError: 'Java' is not defined"` | jembatan Java Frida 17 ketinggalan versi | lihat bagian di bawah |

## Frida 17 dan jembatan Java

Kalau muncul galat seperti:

```
[X] Terjadi galat saat jalan: StateError: frida: {'type': 'error',
    'description': "ReferenceError: 'Java' is not defined",
    'stack': "... at boot (/script1.js:195:3)"}
```

penyebabnya bukan perangkat, bukan root, bukan versi tidak cocok:

- frida-server 17.x **jalan normal** (skrip sendiri mencetak
  `[OK] frida-server 17.28.1 sudah listen di port 27042`)
- sejak Frida 17, jembatan `Java`/`ObjC` **tidak lagi menempel di runtime**; skrip yang
  menyentuh `Java` akan meminta sumber jembatan ke host lewat protokol `frida:load-bridge`
- protokol itu hanya dijawab oleh CLI/REPL frida-tools. Skrip ini memakai API Python
  `session.create_script()`, jadi host sendiri yang harus menyuntikkan jembatan
- kalau tidak ada yang menjawab, `Java` tetap undefined dan `Java.perform` langsung gagal

Perbaikannya sudah terpasang di `_lib\billing_bridge.py`:

- `embed_java_bridge()` menempelkan `_lib\bridges\java.js` ke paling atas skrip
- `_on_message()` juga menjawab permintaan `frida:load-bridge` sebagai cadangan

`java.js` ikut versi frida-tools. Kalau nanti `pip install -U frida frida-tools` lalu galat
`'Java' is not defined` muncul lagi, cukup timpa satu berkas itu:

```bash
python -c "import frida_tools,os;print(os.path.dirname(frida_tools.__file__))"
# salin bridges\java.js dari folder itu ke _lib\bridges\java.js
```

Turun ke frida 16.x juga bisa menyelesaikan (runtime 16.x masih membawa jembatannya),
tapi itu mengunci semua alat frida lain di komputer ini ke versi lama — tidak disarankan.

## Mengelola setelah aktif

Setiap paket trial **berjalan sendiri-sendiri**, tanggal berakhirnya berbeda:

```
2027-02-04  g1.2tb.ai.2months_eft     → mulai ditagih harga berulang
2027-03-04  g1.play.2tb.ai            → mulai ditagih
2027-04-04  g1.2tb.ai.4months_eft     → mulai ditagih
2027-06-04  g1.2tb.ai.6months_eft     → mulai ditagih
2027-12-04  g1.play.2tb.ai.student    → mulai ditagih
```

Supaya tidak tertagih: batalkan paket satu per satu di
`Play → Pembayaran dan langganan → Langganan` sebelum tanggal berakhirnya.

**Membatalkan langganan ≠ langsung kehilangan hak akses** — tetap bisa dipakai sampai
tanggal berakhir paket itu.

## Prasyarat

```
Windows + Python 3.9+
Emulator Android (MuMu/LDPlayer) dengan ROOT
Google One + Play Store terpasang di perangkat
Jaringan stabil ke Google (terutama 15 detik saat transaksi)
Akun target TIDAK punya langganan Google One yang aktif
```

## Daftar SKU trial yang sudah terverifikasi

```
g1.2tb.ai.18months_eft      18 bulan
g1.2tb.ai.15months_eft      15 bulan
g1.2tb.ai.12months_eft      12 bulan
g1.2tb.ai.6months_eft        6 bulan
g1.2tb.ai.4months_eft        4 bulan
g1.2tb.ai.3months_eft        3 bulan
g1.2tb.ai.2months_eft        2 bulan
g1.2tb.ai.1month_eft         1 bulan
g1.2tb.ai.subs_variant      12 bulan
g1.play.2tb.ai               3 bulan
g1.play.2tb.ai.student      12 bulan
```

Kombinasi yang didapat tiap akun berbeda-beda — yang sudah terpakai tidak muncul lagi dan
skrip melewatinya sendiri.

## Catatan teknis

- Kunci protokol antara skrip JS dan host (`ev`, `where`, `message`, `code`, `items`,
  `product`, `token`, `phases`, `micros`, `period`, `rows`, `action`) tetap ASCII karena itu
  format kabel antar proses, bukan teks untuk dibaca.
- Nama kelas/metode Java yang di-hook (`com.android.billingclient.api.*`,
  `android.app.ActivityThread`, dan lain-lain) memang harus tetap apa adanya.
- Path di perangkat juga tetap (`/data/local/tmp/module_910.apk`,
  `/data/local/tmp/frida-server-<versi>`).
