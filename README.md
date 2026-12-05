# Farming Google AI Pro Trials

## What it does

Scans all free Pro trials that can still be used on the target account, sorts them by duration (shortest first, longest last), then enters them all into **one** Play checkout at once.

**Today's bill: US$0.00**

## How to use

1. Run the MuMu emulator > Select Android 12
2. Enable Root + ADB > Device Settings > Developer Options > Enable Root > ADB debug > Enable Local connection
3. Log in to the Play Store using the Google email (target) > install Google One
4. Double-click **`run_trial_pro.bat`**
5. **The script displays all online devices — paste the serial of the device you want to use** (example `127.0.0.1:16416`)
   ⚠ If there is more than one online device, the serial **must** be filled in; otherwise, the script refuses to run so it does not use the wrong account
6. Check the scan results, make sure today's bill is US$0.00
7. Press **[Subscribe]** in the emulator
8. The final confirmation page appears → press **[Subscribe]** once more
9. Wait for "processing" to finish (**do not disconnect the network during these 15 seconds**)

If you only want to see which trials are available, double-click `scan_only.bat`.

The script **never** presses the subscribe button by itself — those two presses are yours.

CLI flags: `--serial`, `--scan`, `--list-devices`, `--skus`.

## Test results

### 2026-12-04, US account (initial note)

```
g1.play.2tb.ai.student   cancel before 2027-12-04   12 months
g1.2tb.ai.6months_eft    cancel before 2027-06-04    6 months
g1.2tb.ai.4months_eft    cancel before 2027-04-04    4 months
g1.play.2tb.ai           cancel before 2027-03-04    3 months
g1.2tb.ai.2months_eft    cancel before 2027-02-04    2 months
────────────────────────────────────────────────────
today's bill             US$0.00
active Google One plan   Google AI Pro (5 TB)
storage                  5 TB (from 15 GB)
```

### 2026-12-04 14:46 WIB — after fixing the Java bridge (`127.0.0.1:16416`)

19 candidate SKUs → 23 offers → **9 free trial packages** today:

```
g1.2tb.ai.18months_eft    18 months
g1.2tb.ai.15months_eft    15 months
g1.2tb.ai.12months_eft    12 months
g1.2tb.ai.subs_variant    12 months   (offer: 12months-eft)
g1.2tb.ai.6months_eft      6 months
g1.2tb.ai.4months_eft      4 months
g1.2tb.ai.3months_eft      3 months
g1.play.2tb.ai             3 months   (offer: eft-3mo)
g1.2tb.ai.2months_eft      2 months
────────────────────────────────────────────────────
access lasts about 18 months (take the longest, not the sum)
```

### 2026-12-04 15:23 WIB — recheck on the same device

```
19 candidate SKUs → 16 offers → 2 free trial packages
  g1.play.2tb.ai          3 months    (Free/P3M  → Rp 309.000/P1M)
  g1.2tb.ai.subs_variant  12 months   (Free/P1Y  → Rp 309.000/P1M)
active subscriptions detected: 0
```

The trial set **depends on account status & region**, not on the script:

- The 7 `*_eft` SKUs (18/15/12/6/4/3/2 months) now only offer the paid phase
  `Rp 309.000/P1M` — the free promo is no longer available for this account
- `g1.play.2tb.ai.student` and `g1.play.ai` also no longer have a free phase
- the recurring price in this account is in rupiah (not US$19.99) → this account/device region is Indonesia
- the original code (before all changes) run against the same device produced
  **identical** numbers: 16 offers / 2 packages → this is an effect of account state, not code changes

A single product can only be purchased once, so if Google returns multiple free offers
for the same product (e.g. `subs_variant`: 12 months, 6 months, 6 months-2,
6 months-ss-2026), the script deterministically picks **the longest one**.

## How it works

`BillingFlowParams.setProductDetailsParamsList()` accepts **many** ProductDetailsParams
at once.

Put all free trial SKUs into one list, Play accepts all of them, the total is
US$0.00, and all trials activate at the same time.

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

## How to filter the correct trials

A trial offer has **two phases** (free period + paid period after it), not one:

```python
phases = row.get("phases")
if phases and int(phases[0].get("micros") or -1) == 0:
    # phases[0] is the free period, phases[1] is the Rp 309.000/… price
    found.append(...)
```

If written as `len(phases) == 1`, the result is zero packages — this has happened before.

## Directory structure

```
Gemini-Pro\
  run_trial_pro.bat        main program
  scan_only.bat            view trials only, do not open checkout
  trial_pro.py             scanning logic + opening checkout
  GUIDE.md                 this file
  _lib\
    billing_bridge.py      Frida bridge + Billing 9.1.0 module
    device.py              adb, root, network, Play, frida-server
    bridges\java.js        Java bridge for Frida 17 (required)
    modules\module_910.apk Billing 9.1.0 (required)
  multiline-ultra-report\  order status + copy of library.db (created automatically)
```

## Filename map

| Current name |
|---|
| `run_trial_pro.bat` |
| `scan_only.bat` |
| `GUIDE.md` |
| `trial_pro.py` |
| `_plan_a_lib\` | `_lib\` |
| `_plan_a_lib\multiline_ultra.py` | `_lib\billing_bridge.py` |
| `_plan_a_lib\plan_a_device.py` | `_lib\device.py` |
| `_plan_a_lib\bridges\` | `_lib\bridges\` |
| `_plan_a_lib\modules\module_910.apk` | `_lib\modules\module_910.apk` |

The old CLI flags remain the same: `--serial`, `--scan`, `--list-devices`, `--skus`.

## Troubleshooting

| Symptom | Cause | Action |
|---|---|---|
| Checkout shows "and N more" | normal, only 3 items are expanded | ignore it, all of them are already selected |
| After pressing subscribe, "Subscribe" appears again | that is the final confirmation page | press it once more |
| "processing" → "not connected to the internet" | network dropped during the transaction → order canceled | retry, make sure those 15 seconds are stable |
| "we encountered a problem" | leftover popup from a previous failed attempt | press the back button, then try again |
| Subscription says "cancel before 2027-02-04" | calculated from the **shortest** package | normal |
| One home still says "15 GB" | app cache | force stop then reopen |
| `… "ReferenceError: 'Java' is not defined"` | Frida 17 Java bridge is outdated | see the section below |

## Frida 17 and the Java bridge

If an error like this appears:

```
[X] Terjadi error saat jalan: StateError: frida: {'type': 'error',
    'description': "ReferenceError: 'Java' is not defined",
    'stack': "... at boot (/script1.js:195:3)"}
```

the cause is not the device, not root, and not a version mismatch:

- frida-server 17.x **runs normally** (the script itself prints
  `[OK] frida-server 17.28.1 sudah listen di port 27042`)
- since Frida 17, the `Java`/`ObjC` bridges are **no longer attached to the runtime**; scripts that
  touch `Java` will request the bridge source from the host via the `frida:load-bridge` protocol
- that protocol is only answered by the frida-tools CLI/REPL. This script uses the Python API
  `session.create_script()`, so the host itself must inject the bridge
- if nothing answers, `Java` remains undefined and `Java.perform` fails immediately

The fix is already in place in `_lib\billing_bridge.py`:

- `embed_java_bridge()` prepends `_lib\bridges\java.js` to the very top of the script
- `_on_message()` also answers `frida:load-bridge` requests as a fallback

`java.js` follows the frida-tools version. If later `pip install -U frida frida-tools` and the
`'Java' is not defined` error appears again, just overwrite that one file:

```bash
python -c "import frida_tools,os;print(os.path.dirname(frida_tools.__file__))"
# copy bridges\java.js from that folder to _lib\bridges\java.js
```

Downgrading to frida 16.x can also solve it (the 16.x runtime still carries the bridge),
but that locks all other frida tools on this computer to an old version — not recommended.

## Managing after activation

Each trial package **runs independently**, with different end dates:

```
2027-02-04  g1.2tb.ai.2months_eft     → starts being charged the recurring price
2027-03-04  g1.play.2tb.ai            → starts being charged
2027-04-04  g1.2tb.ai.4months_eft     → starts being charged
2027-06-04  g1.2tb.ai.6months_eft     → starts being charged
2027-12-04  g1.play.2tb.ai.student    → starts being charged
```

To avoid being charged: cancel the packages one by one in
`Play → Payments and subscriptions → Subscriptions` before their end dates.

**Canceling a subscription ≠ immediately losing access** — it can still be used until
that package's end date.

## Prerequisites

```
Windows + Python 3.9+
Android emulator (MuMu/LDPlayer) with ROOT
Google One + Play Store installed on the device
Stable network to Google (especially the 15 seconds during the transaction)
Target account does NOT have an active Google One subscription
```

## List of verified trial SKUs

```
g1.2tb.ai.18months_eft      18 months
g1.2tb.ai.15months_eft      15 months
g1.2tb.ai.12months_eft      12 months
g1.2tb.ai.6months_eft        6 months
g1.2tb.ai.4months_eft        4 months
g1.2tb.ai.3months_eft        3 months
g1.2tb.ai.2months_eft        2 months
g1.2tb.ai.1month_eft         1 month
g1.2tb.ai.subs_variant      12 months
g1.play.2tb.ai               3 months
g1.play.2tb.ai.student      12 months
```

The combination obtained by each account varies — ones already used no longer appear and
the script skips them automatically.

## Technical notes

- The protocol keys between the JS script and the host (`ev`, `where`, `message`, `code`, `items`,
  `product`, `token`, `phases`, `micros`, `period`, `rows`, `action`) remain ASCII because they are the
  wire format between processes, not text meant to be read.
- Hooked Java class/method names (`com.android.billingclient.api.*`,
  `android.app.ActivityThread`, etc.) must indeed remain as-is.
- Device paths also remain (`/data/local/tmp/module_910.apk`,
  `/data/local/tmp/frida-server-<version>`).

  ### Big thanks to : BanXian
