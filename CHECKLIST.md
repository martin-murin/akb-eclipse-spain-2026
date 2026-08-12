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

## 1b — Camera settings  (ALL set by hand on the camera — no USB)
```
[ ] Mode dial ................... M
[ ] Base shutter ................ 1/60
[ ] Aperture .................... f/8
[ ] ISO ......................... 400
[ ] Quality ..................... RAW
[ ] Exposure comp ............... 0
[ ] White balance ............... Daylight
[ ] Drive mode .................. Cont. Bracket  3.0EV  5 Image
[ ] Bracket order ............... - > 0 > +      (fast rung first, for beads)
[ ] Long Exposure NR ............ OFF     (doubles every >=1 s frame)
[ ] High ISO NR ................. OFF
[ ] Auto power-off / Power Save . OFF     (sleeping loses focus AND Bluetooth)
[ ] Card ........................ formatted IN CAMERA, >=25 GB free
[ ] Battery ..................... fresh, spare in pocket
```
**No cable at any point.** USB/PC-Remote caused nearly every failure in testing.
The camera's own screen is the source of truth.

## 1d — Lens  (invisible to software — check by eye)
```
[ ] VC ........... OFF        (drifts framing between frames = broken HDR)
[ ] AF/MF ........ MF
[ ] Focus limiter  inf-15 m
[ ] Zoom ......... 500 mm, taped if the barrel creeps
[ ] ZOOM CHECK ... try to set aperture WIDER than f/6.7.
                   If f/5 or f/6.3 is selectable you are NOT at 500 mm.
                   At 500 mm the lens stops at f/6.7 (variable-aperture zoom).
```

## 1e — Bluetooth  ⚠️ THE ONE THAT SILENTLY BREAKS
```
[ ] MENU > Network > Bluetooth Rmt Ctrl > ON
        ^ its OWN item under Network, NOT inside Bluetooth Settings
        ^ OFF by default, and "Reset Network Set." turns it back OFF
[ ] conda activate astro
[ ] run/connect        must print CONNECTED — camera accepts commands
```

⚠️ **Once the script has sent any command, the camera's MENU and PLAYBACK
buttons stop responding.** That is normal — control has passed to the remote.
It returns when the script disconnects. To review images mid-session: Ctrl-C,
look, then re-run with `--skip-checks`. **Not a fault. Do not debug it at 20:28.**

⚠️ **The camera must be in SHOOTING MODE for any remote command to work.**
In a menu or in playback, BLE commands are **accepted and silently ignored** —
no error on the laptop, no error on the camera, nothing fires. Half-press the
camera's shutter to return to shooting. Easy to hit on the day, because you
will be checking settings right up to C2.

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
[ ] run/eclipse --duration 30
[ ] LISTEN: 5 shots per burst, the 1s frame audibly longer
[ ] playback: 5 groups of 5 frames, exposures varying
```

## 1h — Re-check late  (~20:10, last calm moment)
```
[ ] focus re-checked  (temperature falls as the Sun sets, focus drifts with it)
[ ] ~20:20: run/eclipse   -> leave ARMED at the FILTER OFF prompt
[ ] camera in SHOOTING mode, NOT in a menu   <-- kills every remote command
[ ] battery %, card space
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
[ ] before ENTER: camera must be in SHOOTING mode, NOT in a menu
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
Nothing fires            ->  camera in a MENU or PLAYBACK? half-press its
                             shutter to return to shooting. Silent failure:
                             commands accepted, nothing happens.

Bluetooth won't connect  ->  run/connect  tells you which layer failed.
                             Move the laptop CLOSER (weak signal = bluez errors).
                             Last resort: USB, ./scripts/eclipse-capture.sh
                             (~5 ladders instead of 16, still fully automatic)

Laptop dead              ->  alpha-Remote on the phone: HOLD the shutter button
                             = one full ladder per hold. Repeat every ~6 s.

Everything dead          ->  HOLD the camera's own shutter button.
                             Cont. Bracket fires all 5 frames per hold.
```
**You are never more than one held button away from a usable dataset.**
