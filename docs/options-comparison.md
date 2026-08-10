# Every capture option we tested — 2026-08-08 → 08-10

Totality = 85 s. **Plan runs 95 s: C2 → C3 + 10 s**, so the first burst catches the
diamond ring going in and the last catches the beads coming out.
Ladder = 5 frames (`Bracketing 3.0 EV × 5`, base `1/60`) → `1/4000 · 1/500 · 1/60 · 1/8 · 1s`.

**Bold = measured on the real camera. Italic = estimated or unverified.**

## The shortlist

| # | Method | Trigger | per ladder | Ladders in 95 s | Auto? | Frames reach card? | Verdict |
|---|---|---|---|---|---|---|---|
| 0 | **BLE held burst** `eclipse-ble.py` | phone-free, laptop BLE, ENTER once | **~1.7 s** | **16** | ✅ fully | ✅ **verified 80/80 by EXIF** | ⭐⭐ **CHOSEN** |
| 1 | `--capture-image` (tethered) | laptop, ENTER once | 15.2 s | ~5 | ✅ fully | ✅ verified 10/10 | fallback |
| 2 | `--capture-image-and-download` | laptop, ENTER once | **1.3–5.4** | *~4* | ✅ fully | ✅ verified | backup; also copies to laptop |
| 3 | `--trigger-capture` | laptop | **0.15** | — | ✅ | ❌ **0 of 69** | **BROKEN** — libgphoto2 #966 |
| 4 | `--trigger-capture --wait-event=FILEADDED` | laptop | **2.7** | *~5.5* | ✅ | *unverified* | marginal gain, untested |
| 5 | `--set-config` + `--capture-image` per frame | laptop | **4.8** | **~3** | ✅ | ✅ | strictly worse than #1 |
| 6 | α-Remote (Bluetooth), `BRK S` | phone, **1 tap = 1 frame** | n/a | *12 if tapped* | ❌ **60 taps** | ✅ | no intervalometer in app |
| 7 | α-Remote (Bluetooth), `BRK C` | phone, **hold ~2–3 s = 5 frames** | n/a | *~12–30* | ❌ **~12 holds, must watch** | ✅ | fastest, but occupies you + phone |
| 8 | Camera's built-in Interval Shoot | camera | n/a | — | ✅ | ✅ | ❌ **mutually exclusive with bracketing** |
| 9 | Wired timer remote (hardware) | remote | *camera-native* | *~12* | ✅ fully | ✅ | ❌ no time to obtain |
| 10 | Manual shutter presses | finger | n/a | *~12* | ❌ | ✅ | you'd miss the eclipse |

## Things we tried that changed nothing

| Attempt | Result |
|---|---|
| **libgphoto2 2.5.34** (built from source, isolated prefix) | `--capture-image` 3.0–6.0 s (no better); `--trigger-capture` still jams the camera. **Not fixed.** |
| `apt` upgrade | Ubuntu 24.04 frozen at 2.5.31 — candidate == installed. No-op. |
| `--frames N` batching | Reported success, **fired 1 frame of 10.** |
| `--frames 5 --interval 1` | Worked but **3.48 s/frame — slower** than separate calls. |
| Combining set-config + capture in one process | **5.7–7.5 s** — worse. |
| `capturetarget` = card only | **No such option** (`sdram` / `card+sdram` only), already correct. |
| Camera PTP property `0xd222` | Already `17` (card-inclusive); writes ignored. |
| Sony PC Remote `Still Img. Save Dest.` | Already `PC+Camera`; **no "Camera Only" exists** — it's Sony's design |

## Why `--capture-image` costs 3.05 s

```
~2.0 s   camera side: shutter, processing, card write
~1.0 s   transferring the 85 MB RAW over USB
~0.13 s  gphoto2 process + USB init  (so batching cannot help)
```

The transfer is not a download you can skip — **nothing is saved to disk.** The camera
will not finalise its card write until the host collects the image, so
`--capture-image` collects it and discards it. `--trigger-capture` skips the
collection, which is why it takes 0.15 s *and loses the frame*.

Proven by file size: a 10 MB JPEG costs **2.03 s**, an 85 MB RAW costs **3.05 s** —
the 1 s difference is exactly the data.

## Format choice (affects the ~1 s data component only)

| Format | s/frame | Ladders | Note |
|---|---|---|---|
| **Uncompressed RAW (85 MB)** ← chosen | **3.05** | ~5 | no compression artifacts at the limb |
| Compressed RAW (~42 MB) | *~2.55* | *~6* | Sony's lossy RAW rings at high-contrast edges |
| JPEG only (10 MB) | **2.03** | ~7 | destroys HDR merge quality |

## The decision

**Option 0 — Bluetooth held bursts.** One held BLE press fires the whole 5-frame
ladder in ~1.7 s, so a 95 s run yields **16 complete ladders / 80 frames**, verified
against the card. No cable, no PC Remote mode, no libgphoto2 involvement, and the
beads at both contacts come free.

> The earlier conclusion that "BLE cannot burst" was **wrong** — it came from a
> status-notification counter that undercounts during rapid bursts. The camera was
> firing 5 frames while the counter reported 1. Caught by *hearing* five clicks.
> **The card is the only ground truth.**

### Fallback: Option 1 — tethered `--capture-image-and-download`

`./scripts/eclipse-capture.sh`. Also fully automatic and verified to the card, but
~5 ladders instead of 16 because every frame pays a USB transfer it then discards.
Its one advantage: files land on the laptop as well as the card. **Use it only if
Bluetooth will not connect on the day.**

### Second fallback: α-Remote on the phone

Manual. One tap = one frame; hold = one full ladder. No intervalometer, so you would
be standing over the camera — but far better than nothing if both other paths fail.

## Verified rehearsal, 2026-08-10

```
16 bursts · 80 frames · 0 short bursts
every burst:  1/4000 · 1/500 · 1/60 · 1/8 · 1s
spacing:      5-7 s, no drift across the full 95 s
```

## Tuning, all measured

| knob | value | why |
|---|---|---|
| hold | **2.5 s** | 0.6 s truncated the burst and dropped the `1s` rung |
| cadence | **6 s** | 5 × 85 MB = 425 MB to write at ~87 MB/s |
| duration | **95 s** | C2 → C3 + 10 s |
