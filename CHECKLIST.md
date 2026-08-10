# ECLIPSE CHECKLIST — 12 Aug 2026 · Zaragoza

**PRINT THIS.** Reasoning lives in `docs/eclipse-day-runsheet.md`; this is the card.

```
C1 19:34:40    C2 20:29:02    MAX 20:29:44    C3 20:30:27    C4 21:07:33
                    |<--------- 85 s --------->|
```

---

# 1 · PRE-FLIGHT

## 1a — Site & mount  (T-3 h, ~17:30)
```
[ ] western horizon clear down to ~4 deg   (scout it, don't assume)
[ ] tripod level, mount polar-aligned      (align night before if possible)
[ ] solar filter ON before pointing anywhere near the Sun
```

## 1b — Camera settings  (tethered, then UNPLUG)
```
[ ] USB in, MENU > Setup > USB > USB Connection > PC Remote
[ ] ./scripts/configure.sh          all green
[ ] ./scripts/preflight.sh          all green
[ ] UNPLUG THE CABLE                (PC Remote + BLE conflict)
```
Expected: `M` · `f/8` · `ISO 400` · base `1/60` · `RAW` · Manual focus · Daylight WB

## 1c — Camera menu  (cannot be checked over USB)
```
[ ] Long Exposure NR ............ OFF     (doubles every >=1 s frame)
[ ] High ISO NR ................. OFF
[ ] Auto power-off / Power Save .. OFF    (sleeping loses focus AND Bluetooth)
[ ] Drive mode .................. Cont. Bracket  3.0EV  5 Image
[ ] Bracket order ............... - > 0 > +      (fast rung first, for beads)
[ ] Card ........................ formatted IN CAMERA, >=25 GB free
[ ] Battery ..................... fresh, spare in pocket
```

## 1d — Lens  (invisible to software — check by eye)
```
[ ] VC ........... OFF        (drifts framing between frames = broken HDR)
[ ] AF/MF ........ MF
[ ] Focus limiter  inf-15 m
[ ] Zoom ......... 500 mm, taped if the barrel creeps
```

## 1e — Bluetooth  ⚠️ THE ONE THAT SILENTLY BREAKS
```
[ ] MENU > Network > Bluetooth Rmt Ctrl > ON
        ^ its OWN item under Network, NOT inside Bluetooth Settings
        ^ OFF by default, and "Reset Network Set." turns it back OFF
[ ] conda activate astro
[ ] python scripts/ble-doctor.py --fire     must print CAMERA RESPONDED
```

## 1f — Focus  (T-1 h, ~19:20)
```
[ ] focus on the SOLAR LIMB, magnified live view, filter ON
        infinity is NOT at the hard stop -- racking to the end = soft
[ ] TAPE the focus ring
[ ] frame Sun off-centre, room for corona; it drifts down+right as it sets
[ ] do NOT touch zoom / focus / aperture again  (flats depend on it)
```

## 1g — Dress rehearsal  (do this, don't skip)
```
[ ] python scripts/eclipse-ble.py --duration 30
[ ] playback: 5 groups of 5 frames, exposures varying
```

## 1h — Re-check late  (~20:10, last calm moment)
```
[ ] focus re-checked  (temperature falls as the Sun sets, focus drifts with it)
[ ] ~20:20: python scripts/eclipse-ble.py   -> leave ARMED at the FILTER OFF prompt
[ ] USB unplugged, battery %, card space
```

---

# 2 · FLIGHT

## C2 — 20:29:02
```
        1.  FILTER OFF
        2.  PRESS ENTER
        3.  LOOK UP
```
The script runs 95 s. Every burst = one full ladder
`1/4000 · 1/500 · 1/60 · 1/8 · 1s`. First burst catches the diamond ring.

## During totality
```
[ ] DO NOTHING. Do not stop the script. Do not touch the camera.
[ ] Watch the eclipse. At most ONE extra task (phone panorama / wide shot).
```

## C3 — 20:30:27  → the script keeps running on purpose
```
[ ] let it run to C3 + 10 s   (catches the exit beads)
[ ] at C3 + 10 s:  FILTER BACK ON  -- regardless of what the script is doing
```
The last `1s` frame after C3 will be saturated. Expected. Ignore it.

---

# 3 · POST-FLIGHT

## 3a — DARKS  — immediately, before the sensor cools
```
[ ] lens cap ON (truly dark)
[ ] same ISO 400, same settings, bracket still armed
[ ] fire ~15 bursts with the cap on   (gives darks at all 5 exposures)
```
Dark current is temperature-dependent — darks taken at home will NOT match.
Takes ~2 minutes. Do it first.

## 3b — FLATS  — twilight sky, ~21:15-21:45
```
[ ] do NOT change focus / zoom / aperture   (else flats are worthless)
[ ] filter OFF, point at blank sky 30-60 deg up, away from sunset glow
[ ] set shutter so histogram peaks ~1/2 to 2/3 scale (bright, not clipped)
[ ] ~20 frames, slewing slightly between them
```
**Flats matter more than darks here:** lens vignetting is a smooth radial falloff —
so is the corona. Uncorrected, it becomes a fake gradient you cannot remove later.

## 3c — BIAS  (optional, 30 s)
```
[ ] cap on, 1/8000, ISO 400, ~20 frames
```

## 3d — Before leaving the site
```
[ ] offload the card with a CARD READER   (BLE saves to card only, no laptop copy)
[ ] ./scripts/exif-summary.sh <dir>
        expect ~16 groups of 5: 1/4000 · 1/500 · 1/60 · 1/8 · 1s
[ ] verify on TWO disks before you even think about formatting
[ ] DO NOT FORMAT THE CARD
```

---

# SAFETY — non-negotiable

The Sun is safe to view or image unfiltered **only between C2 and C3**.
Before C2 and after C3 the filter must be on and eyes protected. An unfiltered
500 mm lens on even a sliver of photosphere destroys a sensor in seconds and
causes permanent eye injury through a viewfinder.
**Use live view, never the optical path, during filter changes.**

---

# IF SOMETHING BREAKS AT C2

```
Bluetooth won't connect  ->  plug USB, PC Remote, ./scripts/eclipse-capture.sh
                             (~5 ladders instead of 16, still fully automatic)

Laptop dead              ->  alpha-Remote on the phone: HOLD the shutter button
                             = one full ladder per hold. Repeat every ~6 s.

Everything dead          ->  HOLD the camera's own shutter button.
                             Cont. Bracket fires all 5 frames per hold.
```
**You are never more than one held button away from a usable dataset.**
