# Camera Settings Reference — Sony ILCE-7RM3 via gphoto2

Single source of truth for every parameter the capture scripts may set.
Machine-readable companion: `reference/settable-params.tsv` (regenerate with
`./scripts/dump-camera-config.sh`). Raw dump: `reference/gphoto2-all-config.txt`.

- Camera: Sony Alpha 7R III (ILCE-7RM3), firmware 3.0, Sony PTP Extensions
- Port: `usb:006,002` (**re-detect every session — the port number changes**)
- 98 settable parameters total; the eclipse-relevant subset is documented below.

## 🔴 Write reliability — read this first

Verified on 2026-08-08 against the real body. Three separate effects, often
mistaken for each other:

**(a) Two controls are genuinely unreachable over PTP** — the ones with dedicated
physical dials. gphoto2 reports success; the camera ignores it.

| Parameter | USB-settable? | Note |
|---|---|---|
| `capturesettings/expprogram` | ❌ **No** | Physical mode dial. **Turn it to M by hand.** |
| `capturesettings/exposurecompensation` | ❌ **No** | Physical exp-comp dial. Currently **-1.3** ⚠️ |
| `capturesettings/shutterspeed` | ⚠️ Only in **M** | Silently ignored while the dial is on A/P |
| `capturemode`, `iso`, `whitebalance`, `focusmode`, `imagequality`, `f-number` | ✅ Yes | Including **bracketing** |

**(b) Read-back is stale for ~1–2 s after a write.** A `--get-config` issued
immediately after `--set-config` returns the *previous* value. **Always `sleep 2`
before verifying** — otherwise a successful write looks like a failure.

**(c) Batching `--set-config` flags silently drops writes.** Five properties set in
one invocation → only four applied. The same write issued alone succeeded.
**Set one property per invocation, settle, verify, retry on mismatch.**

**→ Use `scripts/configure.sh`, which does all three correctly.**

## ⚠️ Three more gotchas that will bite

1. **Choice lists are not static.** `shutterspeed` and `f-number` values depend on
   the mounted lens *and* on `expprogram`. The lists below were read with the
   camera in **A mode**. In **M mode** the shutter list becomes fully settable —
   in A mode, writes to `shutterspeed` are silently ignored.
2. **`/main/other/*` duplicates the named settings.** `d20d` is the same control as
   `capturesettings/shutterspeed`, `d21e` as `imgsettings/iso`, etc., but takes raw
   PTP integers instead of human labels. **Always use the named paths.** The `other/`
   tree is documented here only so you recognise it in logs.
3. **Set values by label, not index.** `--set-config iso=400` is stable;
   `--set-config-index iso=11` breaks the moment a choice list shifts.

## Core exposure triad

### `/main/capturesettings/expprogram` — Exposure Program
Currently `A`. **Must be `M` for the eclipse.**
```
Intelligent Auto | P | A | S | M | Movie (P) | Movie (A) | Movie (S) | Movie (M)
Movie (Scene) | S&Q | Anti Motion Blur
```
```bash
gphoto2 --set-config expprogram=M
```

### `/main/capturesettings/shutterspeed` — Shutter Speed
Currently `1/500`. Fractions are literal strings; sub-second values above 1s use
the `32/10` style (= 3.2 s). **`Bulb` is the last choice** and requires the
separate `/main/actions/bulb` toggle, not a plain capture.
```
30 | 25 | 20 | 15 | 13 | 10 | 8 | 6 | 5 | 4 | 32/10 | 25/10 | 2 | 16/10 | 13/10 | 1
8/10 | 6/10 | 5/10 | 4/10 | 1/3 | 1/4 | 1/5 | 1/6 | 1/8 | 1/10 | 1/13 | 1/15 | 1/20
1/25 | 1/30 | 1/40 | 1/50 | 1/60 | 1/80 | 1/100 | 1/125 | 1/160 | 1/200 | 1/250
1/320 | 1/400 | 1/500 | 1/640 | 1/800 | 1/1000 | 1/1250 | 1/1600 | 1/2000 | 1/2500
1/3200 | 1/4000 | 1/5000 | 1/6400 | 1/8000 | 1/10000 | 1/12500 | 1/16000 | 1/20000
1/25000 | 1/32000 | Bulb
```
> Note: 1/10000 and faster are **electronic-shutter only** — verify they are
> reachable in M mode with mechanical shutter before relying on them.

### `/main/imgsettings/iso` — ISO Speed
Currently `100`. Native range 100–32000; 50–64 and 40000+ are extended.
```
Auto ISO | 25 | 50 | 64 | 80 | 100 | 125 | 160 | 200 | 250 | 320 | 400 | 500 | 640
800 | 1000 | 1250 | 1600 | 2000 | 2500 | 3200 | 4000 | 5000 | 6400 | 8000 | 10000
12800 | 16000 | 20000 | 25600 | 32000 | 40000 | 51200 | 64000 | 80000 | 102400
128000 | 160000 | 204800 | 256000 | 320000 | 409600
```
> **Never** use the `... Multi Frame Noise Reduction` variants (choices 42–88).
> They composite several frames into one JPEG, destroy RAW output, and add
> unpredictable latency. Fatal during an 85-second totality.

### `/main/capturesettings/f-number` — Aperture
Currently `f/5.6`. The full f/1–f/64 list is advertised but the **Tamron 150-500mm
f/5-6.7 only permits f/5–f/6.7 (at 150mm) to f/6.7–f/22 (at 500mm)**. Writes
outside the lens's real range are clamped silently — always read back.
```
f/1 … f/5 | f/5.6 | f/6.3 | f/7.1 | f/8 | f/9 | f/10 | f/11 | f/13 | f/14 | f/16
f/18 | f/20 | f/22 | f/25 | f/29 | f/32 | f/36 | f/42 | f/45 | f/50 | f/57 | f/64
```

## Bracketing — the key to fitting HDR into 85 seconds

### `/main/capturesettings/capturemode` — Still Capture Mode
Currently `Single Shot`. **`Bracketing C ...` = continuous bracket: one trigger
fires the entire sequence at burst speed with zero USB round-trips between frames.**
This is the primary strategy — see PROJECT.md.
```
Single Shot | Continuous Hi+ Speed | Burst | Continuous Med Speed | Continuous Low Speed
Selftimer 2s/5s/10s | Selftimer 10s 3/5 Pictures | Selftimer 5s 3/5 Pictures
Selftimer 2s 3/5 Pictures

Bracketing C 0.3 Steps 3/5/9 Pictures      <- C = continuous (burst, one trigger)
Bracketing C 0.5 Steps 3/5/9 Pictures
Bracketing C 0.7 Steps 3/5/9 Pictures
Bracketing C 1.0 Steps 3/5/9 Pictures      <- 9 frames, 8 EV range
Bracketing C 2.0 Steps 3/5 Pictures        <- 5 frames, 8 EV range
Bracketing C 3.0 Steps 3/5 Pictures        <- 5 frames, 12 EV range  ** candidate **
Bracketing S 0.3 … 3.0 Steps ...           <- S = single (one press per frame)
Bracketing WB Lo/Hi | Bracketing DRO Lo/Hi <- useless here
```

| Mode | Frames | Total range | Notes |
|---|---|---|---|
| `Bracketing C 1.0 Steps 9 Pictures` | 9 | ±4 EV (8 EV) | Finest usable ladder, best merge quality |
| `Bracketing C 2.0 Steps 5 Pictures` | 5 | ±4 EV (8 EV) | Same range, fewer frames, faster |
| `Bracketing C 3.0 Steps 5 Pictures` | 5 | ±6 EV (12 EV) | Widest span — inner corona to outer in one burst |

> **Must be verified on the bench:** whether the A7R III applies bracket steps to
> *shutter* in M mode (it should) and how long a 9-frame burst actually takes to
> fire and clear the buffer. See `docs/test-plan.md`.

## Focus — set once, then never touch

### `/main/capturesettings/focusmode`
Currently `Automatic`. **Must be `Manual`.** Autofocus will hunt and fail on a
black sky with a faint corona, and any refocus between brackets ruins the merge.
```
Manual | Automatic | AF-C | AF-A | DMF
```

### `/main/actions/manualfocus` — focus nudge (RANGE, -7 … +7, step 1)
Drives the focus motor in relative steps. Useful for remote fine-focus during
setup; **do not call during totality.**

### `/main/actions/focusmagnify` + `focusmagnifyup/down/left/right/exit`
Toggles the magnified live-view focus aid. Use these to nail focus on the solar
limb (through the filter) before C2.

## Image format & storage

### `/main/capturesettings/imagequality`
Currently `Extra Fine` (JPEG only — **change this**). Shoot RAW for HDR merging.
```
Standard | Fine | Extra Fine | RAW | RAW+JPEG (Fine) | RAW+JPEG (X.Fine) | RAW+JPEG (Std)
```
> `RAW` alone is fastest and smallest. `RAW+JPEG (X.Fine)` gives instant previews
> for field verification at the cost of buffer depth. Decide during testing.

### `/main/settings/capturetarget` — where the image lands
Currently `card+sdram`.
```
sdram | card+sdram
```
> **Critical:** `sdram` means the image exists only in camera RAM until downloaded —
> a USB hiccup loses the frame permanently. Use **`card+sdram`** so every frame is
> written to the SD card regardless of what the laptop does. There is no
> "card only" option, but you can simply *not download* during totality.

### `/main/imgsettings/imagesize` — `Large` | `Medium` | `Small`
Keep `Large` (42 MP, 7952×5304).

### `/main/capturesettings/sensorcrop` — `On` | `Off`
Keep `Off`. `On` = APS-C crop (1.5×, 18 MP) — trades resolution for reach; only
worth it if the corona overflows the frame, which it will not at 500 mm.

### `/main/capturesettings/aspectratio` — `3:2` | `16:9`
Keep `3:2` (16:9 just throws away sensor rows).

## White balance — lock it

### `/main/imgsettings/whitebalance`
Currently `Automatic`. **Set to `Daylight`** (or `Choose Color Temperature`).
Auto WB will drift frame to frame and wreck the HDR merge's colour consistency.
RAW makes this recoverable, but consistent metadata saves hours in post.
```
Automatic | Daylight | Shade | Cloudy | Tungsten | Fluorescent: Warm White
Fluorescent: Cold White | Fluorescent: Day White | Fluorescent: Daylight | Flash
Underwater: Auto | Choose Color Temperature | Preset 1 | Preset 2 | Preset 3
```

### `/main/imgsettings/colortemperature` — RANGE 2500–9900, step 100
Only active when `whitebalance=Choose Color Temperature`. Suggested: `5600`.

## Settings to explicitly neutralise

| Path | Current | Set to | Why |
|---|---|---|---|
| `capturesettings/exposurecompensation` | **`-1.3`** | `0` — **by hand, physical dial** | Left over from a previous shoot. No effect in M with fixed ISO, but zero it anyway |
| `capturesettings/flashmode` | `Flash off` | `Flash off` ✓ | Already correct |
| `capturesettings/exposuremetermode` | `Multi` | `Spot Standard` | Irrelevant in M mode, but Spot helps meter the partial phase |
| `capturesettings/focusarea` | `Center` | — | Irrelevant once focus is Manual |
| `capturesettings/liveviewsettingeffect` | `On` | `Off` | `Off` keeps live view visible during dark/underexposed setups |
| `other/d201` DRangeOptimize | `31` (Auto) | off | DRO alters JPEG tone curves; harmless to RAW but adds processing time |

> **Long Exposure NR and High-ISO NR are not exposed over PTP.** Both must be
> turned **off in the camera menu by hand** — Long Exposure NR doubles every
> exposure ≥1 s with a dark frame, which would eat a third of totality.

## Actions

| Path | Type | Notes |
|---|---|---|
| `/main/actions/capture` | TOGGLE | Fire the shutter (this is what `--trigger-capture` uses) |
| `/main/actions/bulb` | TOGGLE | Hold shutter open; toggle on, wait, toggle off. Needed only for >30 s |
| `/main/actions/autofocus` | TOGGLE | Do not use during the eclipse |
| `/main/actions/opcode` | TEXT | Raw PTP escape hatch: `0x1001,0xparam1,0xparam2`. Last resort |

## Status (read-only)

`/main/status/batterylevel` is **writable-flagged but effectively read-only** —
poll it, never set it. Currently **62%**. Log it before and after every run.

```bash
gphoto2 --get-config batterylevel
```

## Command patterns

```bash
# Detect (port changes between sessions!)
gphoto2 --auto-detect

# Read one value
gphoto2 --get-config shutterspeed

# Set several at once — order matters: expprogram FIRST, it gates the others
gphoto2 --set-config expprogram=M \
        --set-config imagequality=RAW \
        --set-config focusmode=Manual \
        --set-config whitebalance=Daylight \
        --set-config exposurecompensation=0 \
        --set-config iso=400 \
        --set-config f-number=f/8 \
        --set-config shutterspeed=1/500

# Fire without downloading (fast — image stays on card)
gphoto2 --trigger-capture

# Capture and download (slow — ~42 MP RAW over USB; NOT during totality)
gphoto2 --capture-image-and-download --filename 'captures/raw/%Y%m%d-%H%M%S.%C'
```
