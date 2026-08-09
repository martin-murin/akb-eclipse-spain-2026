# Eclipse 2026 — Automated Corona HDR Capture

**Target event:** Total solar eclipse, **12 August 2026**, Ebro valley (Zaragoza)
**Status as of 2026-08-09:** 🔴 **3 DAYS OUT** — blocked, see §0
**Rig:** Tethered to laptop, Sony A7R III + Tamron 150-500 mm on tracked EQ mount
**Objective:** Fully automated bracketed HDR capture of the solar corona during
totality, on a tracked EQ mount, with zero manual intervention between C2 and C3.
Frames are merged in post into a single high-dynamic-range corona image.


---

## 📌 State when we stopped — 2026-08-09, 01:45

**⚠️ The camera is NOT in eclipse config.** It was disconnected mid-restore, so it
is still set up for last night's long-exposure test:

| | Left at | Should be |
|---|---|---|
| `capturemode` | **Single Shot** — bracketing OFF | `Bracketing S 3.0 Steps 5 Pictures` |
| `shutterspeed` | **30** | `1/60` |
| `iso` | **2000** | `400` |
| `f-number` | `f/6.7` | `f/6.7` ✅ (keep — it is wide open at 500 mm) |

**First thing tomorrow: `./scripts/configure.sh`, then `./scripts/preflight.sh`.**

### Night test results (2026-08-09)
- Long-exposure ladder ran clean: 6 frames, 0 failed, correct EV order.
- **Long Exposure NR verified OFF** — a 30 s frame took 36 s including download.
- Frames looked hazy/veiled, and +2.5 stops (ISO 2000, wide open) made it **worse**,
  not better — the wash came up with the signal.
- **Context: aimed at distant hills from a terrace with artificial lighting.** So the
  veil is almost certainly atmospheric scattering over several km of low, humid,
  light-polluted air — not dew, and not underexposure. The apparent "defocus" of
  nearby foliage is expected if focus was set on the hills.
- **This is a useful eclipse-day preview:** it is the same physics as the Sun at 6°
  through ~9 airmasses. When a frame is *veiled* rather than *underexposed*, more
  exposure amplifies the veil. Remember this before lengthening the base exposure
  after the rehearsal.

---

## ⚠️ 0. OPEN BLOCKER — triggered frames are NOT being saved

**Discovered 2026-08-08, 4 days out. This breaks the current architecture until fixed.**

~100 frames were fired with `--trigger-capture` across today's bench and the 85 s
stress run. **None of them exist.** Not on the SD card (nothing in the camera's
playback), and not on disk — only the 13 frames that were *explicitly downloaded*
via `--capture-image-and-download` survive.

**What this means:** `--trigger-capture` is putting frames in camera SDRAM, and
they are discarded when not downloaded. The plan's central assumption — *"trigger
only during totality, the frames are safe on the card"* — **is false as currently
configured.**

### ❌ RULED OUT: "no SD card"

I hypothesised the card was missing. **It is not.** Confirmed by the user:

- **Kingston 128 GB SDXC UHS-II V60, 280 MB/s** is inserted.
- The camera **shoots to that card normally when used standalone**, and those
  frames appear in playback.

So the card works, the slot works, and writing works — **the failure is specific to
capture triggered over USB in PC Remote mode.**

> **Two wrong hypotheses in a row on this same question.** First I explained the
> empty `--storage-info` as "PC Remote doesn't expose storage" (a guess), then as
> "there is no card" (wrong). The honest position: **empty storage-info tells us
> nothing either way**, and I should have driven straight to the one decisive test
> — fire triggers, then look at playback — instead of reasoning from indirect
> evidence. That test is now step 1 of the plan.

**What is actually established:**

| | Status |
|---|---|
| Card present, fast, and writable standalone | ✅ confirmed |
| `--capture-image-and-download` persists frames | ✅ confirmed (13 files on disk) |
| `--trigger-capture` persists frames to card | ❌ **confirmed BROKEN** (~100 lost) |
| Card visible over PTP | ❌ never, in any configuration |

### The remaining suspect: the PC Remote menu setting

Sony bodies have, in the camera menu:

```
MENU -> Setup -> USB -> PC Remote Settings -> Still Img. Save Dest.
        options:  PC Only  |  PC+Camera  |  Camera Only
```

If this is on **`PC Only`**, the card is never written while tethered — which
matches the evidence exactly: explicit downloads work, triggered frames vanish.

**gphoto2's `capturetarget=card+sdram` does NOT override this.** It only tells
gphoto2 where to look; the camera's own PC Remote setting decides what gets
written. That is why the setting read back as correct while frames still vanished.

### Fix, in priority order

1. **Set `Still Img. Save Dest.` to `Camera Only` (or `PC+Camera`).**
   Then re-verify: fire 5 triggers, and check the camera's playback shows 5 new
   frames. **Do not proceed until you have seen them there.**
2. If that setting doesn't exist or doesn't help, **check a card is actually
   inserted and that "Release without Card" is DISABLED** — with it enabled the
   camera will happily shoot into the void.
3. Re-run the 85 s stress test and confirm the frame count on the card.

### 🟢 PROMOTED TO PRIMARY PLAN: drop the laptop from the critical path

**This is no longer a fallback — it is the safer default, and it is the only path
we have actually PROVEN writes frames to the card.**

The user confirmed the camera **shoots to the card normally when used standalone**.
That is the one capture path with evidence behind it. The tethered path has ~100
lost frames against it. **The exposure ladder is entirely in-camera** — the
laptop contributes nothing during totality except a trigger every 1.2 s. A **wired
remote release** (or the camera's own intervalometer) does the identical job with:

- no USB stack, no PC Remote mode, and therefore none of this save-destination problem
- no risk of a USB disconnect mid-totality
- frames written to the card the ordinary way, exactly like any normal shoot

What you lose: the live ladder display, the timing log, and remote focus assist.
Those are genuinely useful for *setup and rehearsal* — but during the 85 seconds
themselves, the laptop is a dependency, not an asset.

**Recommendation: rehearse both. Use tethered for setup and focus, then decide.**
If the save-destination fix works cleanly, tethered is fine. If it is at all
flaky, take the laptop out of the critical path.

---

## 1. The hard constraints

These are not preferences. Everything else in this project is downstream of them.

| Constraint | Value | Consequence |
|---|---|---|
| **Totality duration** | **85 seconds** (1 min 25 s) at Zaragoza | The *entire* capture budget is **85 s**. Every second of overhead is a lost frame. |
| **Sun altitude** | **6° above the western horizon** at maximum. Sunset is 21:07 — during the eclipse. | Need a genuinely unobstructed western horizon. Airmass ≈ 9 → expect **~3 stops of atmospheric extinction** plus strong reddening. Standard corona exposure tables will be wrong. |
| **No second chance** | Event is non-repeatable. | Prefer robust-and-boring over clever. Every failure mode must have a fallback. |
| **Lens** | Tamron 150-500mm f/5-6.7 | At 500 mm: f/6.7 wide open. See §3 for framing. |
| **Body** | Sony A7R III, 42 MP (7952×5304), 4.51 µm pixels | Uncompressed RAW = 85.8 MB/frame. |
| **Card** | **Kingston 128 GB SDXC UHS-II V60, 280 MB/s** | 280 MB/s is the READ rating. **V60 guarantees only ≥60 MB/s sustained WRITE** — see §4. |

### Contact times — Zaragoza, 12 Aug 2026 (CEST, UTC+2)

| Event | Time | Note |
|---|---|---|
| **C1** partial begins | `19:34:40` | Solar filter ON from here |
| **C2 — totality begins** | **`20:29:02`** | ⚡ **FILTER OFF. START SCRIPT.** |
| Maximum eclipse | `20:29:44` | Sun altitude **6°** |
| **C3 — totality ends** | **`20:30:27`** | ⚡ **FILTER ON IMMEDIATELY.** |
| C4 partial ends | `21:07:33` | Sun sets 21:07 — eclipse ends at the horizon |

**Totality = 85 seconds.** Verify these against your exact site coordinates before
the day — a few km of northing/southing changes the duration measurably, and
Zaragoza is not exactly on the centreline.

> 💡 **Worth considering:** the centreline runs north of Zaragoza city. Moving
> ~20–30 km toward it could buy meaningful extra seconds of totality — on an 85 s
> budget, +10 s is a 12% larger dataset. Worth checking a centreline map against
> your site options.

---

## 2. Bench findings — what the camera will and won't do over USB

Measured on 2026-08-08 against the real body. **These findings drive the architecture.**

### 🔴 Finding 1 — `expprogram` cannot be set over USB
```
gphoto2 --set-config expprogram=M   ->  succeeds silently, value stays "A"
```
The A7R III has a **physical mode dial**; PTP writes are ignored. While the camera
sits in `A`, all writes to `shutterspeed` are also silently discarded (confirmed:
set `1/1000`, read back `1/500`).
**→ The mode dial must be physically turned to M. Not scriptable.**

### 🟢 Finding 2 — bracketing **CAN** be armed over USB (earlier claim was wrong)
An initial test appeared to show `capturemode` writes being ignored. That was a
**stale-read artifact**, not a failed write:
```
gphoto2 --set-config capturemode='Bracketing C 3.0 Steps 5 Pictures'
  read immediately ->  "Bracketing C 1.0 Steps 9 Pictures"   (previous value!)
  read after 2 s   ->  "Bracketing C 3.0 Steps 5 Pictures"   ✅ it worked
```
**→ The whole HDR ladder can be armed from the script.** No drive dial needed.

### 🔴 Finding 3 — read-back is stale for ~1–2 s after any write
gphoto2 returns a cached property value immediately after a `--set-config`.
**Always `sleep 2` before verifying.** This is what produced the false Finding 2,
and it will produce false confidence in any verification code that doesn't wait.

### 🔴 Finding 4 — batching `--set-config` flags DROPS writes
```
gphoto2 --set-config focusmode=Manual --set-config whitebalance=Daylight \
        --set-config imagequality=RAW --set-config iso=400 --set-config f-number=f/8
  ->  4 of 5 applied;  whitebalance silently stayed "Cloudy"
  ->  same write, issued alone, succeeded first time
```
**→ Set one property per invocation, verify after a settle, and retry on mismatch.**
Batching is not just useless for speed (Finding 5) — it is actively unsafe.

### 🔴 Finding 5 — property writes are SLOW and wildly variable
| Operation | Measured |
|---|---|
| One `--set-config` (shutter) | **0.43 s / 3.39 s / 4.02 s** — 10× variance |
| 4 sets, batched in one invocation | **7.76 s** |
| 4 sets, separate invocations | **7.12 s** |

Batching does **not** help — the cost is per-property-write on the camera side
(~1.8 s average), not per-process. A 9-frame ladder driven by per-frame
`set-config` would burn **~16 s of pure overhead per cycle**, with multi-second
jitter. In an 85-second window that is unacceptable.

### 🔴 Finding 6 — `exposurecompensation` cannot be set over USB
```
gphoto2 --set-config exposurecompensation=0
  read after 3 s ->  "-1.3"    (unchanged — a real failure, not a stale read)
```
Confirmed against the settle delay, so this is genuine. The A7R III's
**exposure-compensation dial** is physical. It currently reads **-1.3 EV**, left
over from a previous shoot.

> **The real pattern:** only the two controls with *dedicated physical dials* —
> **mode** and **exposure compensation** — are unreachable over PTP. Everything
> else is settable. `capturemode` looked unreachable only because of the stale-read
> bug (Finding 3).
>
> In M mode with fixed ISO, exposure compensation has no effect on the exposure,
> but the dial must still be zeroed so it can't surprise us in any auto mode.

### 🟢 Finding 7 — triggering is cheap
| Operation | Measured |
|---|---|
| `--trigger-capture` (no download) | **0.21 s / 0.46 s / 0.83 s** |

Firing the shutter is fast. **Changing settings is what costs.**

### 🔴 Finding 8 — free-running triggers massively over-fire
A loop with no pacing produced **73 triggers in 12.4 s** (~0.17 s each). The camera
cannot shoot a 5-frame bracket in 0.17 s, so **most of those triggers were no-ops**.
Trigger latency being "cheap" measures only how fast gphoto2 returns — *not* whether
the camera acted.

**→ `eclipse-capture.sh` now paces to `-i <ms>` (default 1200 ms), measured from the
start of each cycle.** Verified: 12 s run → 5 evenly-spaced triggers. At 85 s that
is ~70 frames = ~14 complete ladders. **Tune `-i` in rehearsal** to the real duration of
one bracket burst.

### 🟢 Finding 9 — RESOLVED: `Bracketing S` gives a free exposure ladder
**This is the architecture.** With `capturemode = "Bracketing S 3.0 Steps 5 Pictures"`
and the mode dial on **M**, each trigger fires **one** frame and the camera advances
to the next exposure *by itself*. Verified by downloading 6 frames and reading EXIF:

| frame | shutter | EV offset |
|---|---|---|
| 1 | `1/30` | 0 |
| 2 | `1/250` | −3 |
| 3 | `1/4` | +3 |
| 4 | `1/2000` | −6 |
| 5 | `2s` | +6 |
| 6 | `1/30` | **ladder restarts** ✓ |

**12 EV of dynamic range, 5 frames, zero `--set-config` calls.**
`Bracketing C` (continuous) does *not* work over USB — `--trigger-capture` sends a
press-and-release, and continuous bracketing needs the shutter *held*. One trigger
in C mode produced exactly one frame. **Use `Bracketing S`.**

### 📐 Why not "5 identical frames, then change the setting"

| Approach | Setting changes | Overhead per full ladder | Ladders in 85 s |
|---|---|---|---|
| Per-frame `set-config` over 5 exposures | 5 × ~1.6 s | **~8 s** | ~8, with multi-second jitter |
| **`Bracketing S` ladder** | **0** | **0 s** | **13 measured** |

The in-camera ladder wins outright. And you still get **multiple frames per exposure
level for stacking** — just run more ladder cycles: 14 cycles = 14 frames at *each*
of the 5 exposures, all with no setting changes. Same benefit, none of the cost.

### 🔴 Finding 10 — downloading is far too slow for totality
`--capture-image-and-download`: **1.3 – 5.4 s per frame** (42 MP: ~82 MB ARW + JPEG).
Confirms the decision to never download inside the 85 s window.

### 🟢 Finding 11 — file sizes, write speed, and the buffer (MEASURED)

| | Measured |
|---|---|
| ARW (uncompressed RAW) | **85.8 MB** avg (85.3–86.2) |
| JPEG (X.Fine) | **22.5 MB** avg (1.0–38.0 — varies hugely with exposure) |
| **Total per frame** | **~108 MB** (RAW+JPEG) |
| Save to SD, sustained | **~87 MB/s** — no stall over 69 consecutive frames |
| Download to PC | **1.3–5.4 s per frame** — 20–60× slower than the SD write |

**85.8 MB confirms the camera is set to UNCOMPRESSED RAW** (compressed would be
~42 MB). RAW compression is a **camera-menu setting** — it is not exposed over PTP.

**Do you have to wait for a frame to save? No.** The camera writes in the
background while accepting the next trigger. Across a full 85 s run the
inter-frame time never exceeded 1275 ms against a 1200 ms target, and showed zero
upward drift — so at this cadence the script never needs to wait or poll.

**Why ARW and not CR2?** ARW (*Alpha RaW*) is simply Sony's raw format; CR2/CR3 are
Canon's. It is determined by the manufacturer, not a setting. All major processors
(Lightroom, RawTherapee, darktable, PixInsight, Siril) read ARW natively.


### Buffer depth vs. write margin — the number that actually matters

**We never filled the buffer, so its depth is unmeasured.** Published A7R III figures
are ~**28 frames uncompressed RAW** / ~76 compressed. That depth is irrelevant here:
the buffer only fills if you shoot *faster than the card drains it*, and we don't.

What *does* matter is the **sustained write margin**, and it is thinner than it looks:

| Config | Per frame | At 1.2 s/frame | vs card's V60 floor (60 MB/s) |
|---|---|---|---|
| RAW+JPEG (current) | ~108 MB | **~90 MB/s** | **1.5× over the guaranteed floor** |
| **Plain RAW** | 85.8 MB | **~72 MB/s** | 1.2× over the floor |
| Plain RAW @ `-i 1500` | 85.8 MB | **~57 MB/s** | **within the floor** ✅ |

The card is a **V60**: the "280 MB/s" on the label is the *read* rating, and V60
guarantees only **≥60 MB/s sustained write**. We measured ~87 MB/s with no stall
over 69 frames, so this card comfortably beats its own floor in practice — but the
*guaranteed* number is 60, and cards slow down as they fill and as they heat up.

The 85 s run showed zero drift, so the card sustains ≥87 MB/s *today, on this card,
at this temperature*. But there is no proven margin above that. A slower card, a hot
day, or a fuller card (SD cards slow as they fill) could push it into backing up.

> **Recommendation: switch to plain `RAW` for the event.** Dropping the 22.5 MB JPEG
> buys ~18% write headroom and ~1.5 GB per run, for the loss of in-field JPEG
> previews — which matter far less than not stalling during the only 85 seconds
> that count. Keep RAW+JPEG for rehearsals, where previews are genuinely useful.

### 🟢 Finding 13 — RESOLVED: aperture IS fully settable over USB

Claimed twice, wrongly, that the front dial owned aperture in M mode. **It does not.**

| Attempt | Result |
|---|---|
| 2026-08-08: set `f/8`, `f/9`, `f/11` (3 retries each) | all read back `f/7.1` — I concluded "frozen" |
| 2026-08-09: set `f/6.3` | moved to **`f/6.7`** — clamped to the lens max at 500 mm |
| 2026-08-09: set `f/8` via `configure.sh` | **`f/8` ✅ — stuck first time** |

Opening up works, stopping down works. **The cause of the original failures is
unknown** — and rather than invent a third theory, the operational answer is the
one already built into `configure.sh`: **write, settle, read back, retry.** That
loop handles it regardless of cause.

Also note `f-number` tracks the lens: it read `f/6.7` at 500 mm and `f/6.3` after
the zoom moved. **Set the zoom first, then the aperture, then verify.**

> **Three wrong calls on this project, all the same shape:** a read-back that
> didn't change, interpreted as "the camera refused the write", when the real cause
> was clamping, staleness, or invisibility. **A non-changing read-back is not
> evidence of refusal.** Test in the direction that must succeed, and let the
> retry loop do the rest.

### Aperture decision: **f/8**, not wide open

Wide open at 500 mm is `f/6.7` — ⅔ stop more light, which is tempting against ~3
stops of extinction. **Going with `f/8` anyway**, because:
- Less vignetting. **Vignetting is a smooth radial falloff that mimics the corona**
  (see the flats discussion in the runsheet) — the less there is, the less the flats
  have to correct and the less risk of baking a fake gradient into the result.
- Sharper: this lens is soft wide open at the long end.
- The ⅔ stop is cheaper to buy back with ISO than the vignetting is to remove.

### 🔴 Finding 14 — the SD card is INVISIBLE over PTP
In Sony "PC Remote" mode the camera exposes **no storage device at all**:
```
gphoto2 --storage-info      ->  empty
gphoto2 -R --list-files     ->  0 files
gphoto2 --summary           ->  "Storage Devices Summary:"  (empty)
```
A single trigger, watched with `--wait-event`, yields:
```
FILEADDED capt0000.jpg /
CAPTURECOMPLETE
```
**One file, and it is a JPEG — despite `imagequality=RAW`.** That is the SDRAM
proxy; the ARW is presumed to go to the card, where PTP cannot see it.

Once `imagequality=RAW` was applied, a trigger reports `FILEADDED capt0000.arw`, and
downloads produce real **82 MB ARW** files — so RAW capture is confirmed working.

**Still unverified: whether frames also land on the SD card.** PTP cannot see the
card, so the "frames are safe on the card if USB drops" claim rests on
`capturetarget=card+sdram` behaving as documented. **Check the camera's playback
screen after a test run** — it costs a minute and it de-risks the whole event.

Consequence for offload: **use a card reader**, not USB. See `scripts/offload.sh`.

### ✅ Architectural conclusion

> **Do not change a single camera property between C2 and C3.**
> Arm in-camera bracketing beforehand; during totality, only ever call
> `--trigger-capture` in a loop. Each trigger fires an entire HDR ladder at burst
> speed with zero USB property writes.

This converts the per-frame cost from ~1.8 s to ~0.2 s and removes all jitter from
the critical path. It also means **the eclipse script is almost trivially simple** —
which is exactly what you want for a one-shot, non-repeatable event.

---

## 3. Optics & framing (computed for this rig)

Image scale at 500 mm with 4.51 µm pixels: **1.86 arcsec/pixel**

| | At 500 mm | At 150 mm |
|---|---|---|
| Field of view | **4.11° × 2.74°** | 13.7° × 9.1° |
| Solar disk diameter | **~1015 px** | ~305 px |
| Frame height in solar radii | **±5.2 R☉ from centre** | ±17 R☉ |

**500 mm is the right choice for the corona.** The inner and middle corona
(typically imaged to 2–4 R☉) fits comfortably with margin. 150 mm is the fallback
for a wide "corona + landscape + horizon" context shot — worth considering given
the sun will be sitting just above the horizon, which is a genuinely rare
composition for this eclipse.

**Tracking:** the Sun drifts only ~2.5 arcsec/min relative to sidereal rate, so
~5 arcsec over the whole of totality — **negligible**. Plain sidereal tracking is
fine; no solar rate needed.

> ⚠️ **Polar alignment at sunset is the practical problem** — no stars will be
> visible when you need to align. Plan to polar-align the night before and not
> move the mount, or use a daytime alignment method.

---

## 4. Exposure strategy (to be validated — see §6)

Corona brightness spans roughly **10⁴–10⁵** from the inner corona at the limb to
the faint outer streamers. No single exposure captures it; that's the whole point
of the HDR ladder.

Baseline from Espenak's corona tables, at **f/8, ISO 100**:

| Feature | Shutter |
|---|---|
| Prominences / chromosphere | 1/2000 – 1/1000 |
| Inner corona (0.1 R☉) | 1/500 |
| Corona 0.5 R☉ | 1/60 |
| Corona 1 R☉ | 1/15 |
| Corona 2 R☉ | 1/4 |
| Corona 4 R☉ | 1 s |
| Outer corona / earthshine | 2–4 s |

**Then correct for our situation (sun at 6°, airmass ≈ 9):**
- **+3 stops** for atmospheric extinction (≈0.25 mag/airmass → ~2.3 mag → ~3 stops).
  Summer haze and Ebro-valley dust could push this further — the rehearsal will tell us.
- Lens is f/6.7 wide open at 500 mm, not f/8 — wide open buys back ~0.5 stop but
  costs sharpness. **f/8 is the better trade**: extinction is the bigger problem and
  is cheaper to pay for with ISO than with a soft corona.
- **ISO 400** base rather than 100, to keep the longest exposure ≤1 s. On an 85 s
  budget you cannot afford 2–4 s frames — a single 4 s exposure is **5% of totality**.

**Working proposal:** `f/8, ISO 400`, `Bracketing S 3.0 Steps 5 Pictures`, with the
**base shutter at `1/60`**. The camera then walks this ladder by itself:

| EV | −6 | −3 | 0 | +3 | +6 |
|---|---|---|---|---|---|
| shutter | `1/4000` | `1/500` | `1/60` | `1/8` | `1s` |
| targets | prominences, chromosphere | inner corona | 0.5–1 R☉ | 1–2 R☉ | outer corona |

Sum of exposures ≈ **1.1 s** per ladder. At `-i 1200` that is ~5 frames per 6 s →
**~14 complete ladders in 85 s**, which is also roughly where the buffer runs out.

> **Base shutter drives cycle time.** At base `1/30` the +6 EV frame is a **2 s**
> exposure — 2.4% of totality in one frame, and it forces `-i 2300`. At base `1/60`
> the longest frame is 1 s. Do not go slower than `1/60` without a reason.


### Where the exposure numbers came from — and their status

**They are derived from published tables, not measured. Treat them as a starting
point that the rehearsal must correct.**

The source is Espenak's standard corona exposure guide, the long-established
reference for eclipse photography, built on `t = f² / (ISO × Q)` where `Q` is a
brightness factor per coronal feature. The §4 table is that guide at f/8, ISO 100.

Two corrections were then applied:
1. **−2 stops** for shooting at ISO 400 instead of ISO 100.
2. **+3 stops** for atmospheric extinction with the Sun at 6° (airmass ≈ 9,
   ≈0.25 mag/airmass → ≈2.3 mag ≈ 3 stops).

Net: **+1 stop** relative to the f/8 ISO 100 table. The aperture then landed on
f/7.1 rather than f/8 (Finding 13), which is another +⅓ stop of light.

**The weakest link is the extinction estimate.** It is a textbook coefficient, not
a measurement of the Ebro valley on a hazy August evening — summer dust could
easily make it 4 stops. **This is exactly what the sunset rehearsal is for:** shoot
the real ladder at ~6° altitude and check where the histograms actually land.

### Should the bracket have more frames for finer steps?

Good instinct, but the camera forces a trade-off — **you cannot have both wide span
and fine steps.** The available brackets are:

| Mode | Frames | Step | Total span |
|---|---|---|---|
| `Bracketing S 1.0 Steps 9 Pictures` | 9 | 1 EV | **8 EV** |
| `Bracketing S 2.0 Steps 5 Pictures` | 5 | 2 EV | **8 EV** |
| **`Bracketing S 3.0 Steps 5 Pictures`** | 5 | 3 EV | **12 EV** ← current |

There is no 2.0×9 or 3.0×9 — 9-frame brackets cap at 1.0 EV steps, so the widest
9-frame span is only 8 EV. Our required range (prominences at ~1/4000 to outer
corona at ~1 s) is **~12 EV**, so a 9-frame ladder would simply not reach the ends.

**Keep 3.0 × 5 for now.** Span is the scarcer resource: missing the ends of the
range loses data that cannot be recovered, whereas 3 EV gaps across a *smooth
radial gradient* like the corona merge perfectly well — HDR merging interpolates
between stops, and the corona has no hard edges except the limb itself.

**What the rehearsal should decide:** whether the −6 EV and +6 EV frames are
actually earning their place. If −6 comes back pure black and +6 comes back blown,
the real range is narrower than 12 EV and you should switch to **2.0 × 5** for
2 EV sampling over 8 EV. That is a one-line change.

> **Optional refinement, if you want finer sampling anyway:** we have time for ~13
> ladders but only need ~6–8. You could shoot half at base `1/60`, spend **one**
> 1.6 s `set-config` mid-totality to move the base to `1/90` (½ stop), then shoot
> the rest — interleaving the two ladders to an effective 1.5 EV spacing. It costs
> 1.6 s and one point of failure in the middle of the critical window. **I would
> not do it on an 85 s eclipse**, but it is available if the rehearsal shows the
> 3 EV gaps genuinely hurting.


### Logging strategy — why not `gphoto2 --debug`

**gphoto2 does have verbose modes** (`--debug`, `--debug-logfile`). They are the
wrong tool inside the critical window: they emit megabytes of PTP chatter per
call and measurably slow every trigger. Trading frames for log volume during an
85-second event is a bad deal.

**Instead the capture log is DERIVED, not queried.** The ladder is fully known in
advance, so at arm time the script computes each position's EV offset and the
shutter it should land on, then logs those per frame **without touching the camera
mid-run**. Cost during totality: zero.

```
ladder : 5 frames x 3.0 EV, base 1/60
         pos 1/5   EV +0.0   -> 1/60
         pos 2/5   EV -3.0   -> 1/500
         pos 3/5   EV +3.0   -> 1/8
         pos 4/5   EV -6.0   -> 1/4000
         pos 5/5   EV +6.0   -> 1s
frame   7  ladder  2/3   pos 2/5  EV -3.0  1/500    t+7.561s
```

The live display shows the same, with a progress bar and countdown:
```
LADDER  2/13 [=========             ] frame 3/5  EV +3.0  1/8      T-41s
```

**Derived ≠ verified.** The log says what the camera *should* have done. Confirm
what it *did* with `./scripts/exif-summary.sh` against the offloaded files — that
reads real EXIF, and it is what caught both the aperture and bracket-order facts.

> Use `gphoto2 --debug --debug-logfile=x.txt <cmd>` freely for **diagnostics
> outside the critical window** — it is genuinely useful for tracking down a
> setting that won't stick. Never during totality.

### Grace period — do not use the full 85 s

**Right call, and it is a safety issue, not just data hygiene.** The default is now
**75 s**: start ~5 s after C2, stop ~5 s before C3.

Overrunning C3 points an **unfiltered 500 mm lens at the returning photosphere**.
The +6 EV frame is a 1 s exposure — a full second of focused sunlight on the
sensor. And you need both hands free to get the filter back on.

At `-i 1200`, 75 s still yields **~62 frames = 12 complete ladders** versus 13 at
85 s. Losing one ladder to buy a 10-second safety margin is an easy trade.

### Aperture: pick it once and never touch it
Currently reads **f/7.1, not the f/8 that was set** — the Tamron is a *variable*
aperture zoom, so the available f-stops shift with focal length. **Set the zoom to
500 mm first, then set the aperture, then verify.** Never bracket aperture: it
changes diffraction and vignetting frame to frame and wrecks the HDR merge.

### Capture budget — 85 seconds

**MEASURED, not estimated** — full 85 s dress run at `-i 1200`, 2026-08-08:

| Item | Measured |
|---|---|
| Frames captured | **69** (0 failed) → **13 complete ladders** |
| Inter-frame interval | min 1185 / median 1247 / **max 1275 ms** |
| Q1 → Q4 mean | 1242 → 1237 → 1238 → **1247 ms** (flat) |
| Frames exceeding 1400 ms | **0** |
| Data written | ~7.4 GB in 85 s ≈ **87 MB/s sustained** |

### 🟢 The buffer is NOT the binding limit

Earlier this document asserted the buffer would stall at ~15 cycles. **That was
wrong.** The timing is perfectly flat from frame 1 to frame 69 — the card drains
the buffer as fast as it fills at this cadence. The buffer only matters if you
shoot *faster* than the card writes, and 1.2 s/frame is comfortably below that.

**Consequences:**
- **Keep uncompressed RAW.** The usual argument for compressed RAW is buffer depth,
  and we don't need it. Sony's compressed RAW is lossy and its artifacts appear
  exactly at extreme high-contrast edges — i.e. the solar limb and the diamond
  ring. Not worth the risk for a benefit we don't need.
- **`-i 1200` is close to the floor anyway**: the +6 EV frame is a 1 s exposure, so
  the interval cannot go below ~1.1 s regardless of buffer.
- **RAW+JPEG is affordable** — the 22.5 MB JPEG is ~20% of the write budget and
  buys instant field verification. Keep it unless the card is tight.
- **Card space is now the real constraint**: ~108 MB/frame × 69 = **7.4 GB per run**.
  Budget ≥25 GB for rehearsals plus the event.

---

## 5. Directory layout

```
eclipse-test/
├── PROJECT.md                     <- you are here: objective, findings, progress
├── SHARE-eclipse-briefing.md      <- camera-agnostic briefing, safe to hand to
│                                     colleagues on other systems (Canon etc.)
├── config/
│   └── camera-settings.md         <- THE settings reference: every settable
│                                     parameter, its legal values, and gotchas
├── reference/
│   ├── gphoto2-all-config.txt     <- raw `--list-all-config` dump (generated)
│   └── settable-params.tsv        <- parsed, machine-readable (generated)
├── scripts/
│   ├── dump-camera-config.sh      <- regenerate reference/ from the live camera
│   ├── configure.sh               <- apply eclipse config (verify + retry)
│   ├── preflight.sh               <- go/no-go check, incl. manual checklist
│   ├── focus-assist.sh            <- interactive remote focus (you watch screen)
│   ├── eclipse-capture.sh         <- THE totality loop (ENTER-triggered)
│   ├── offload.sh                 <- post-event offload (card reader preferred)
│   └── exif-summary.sh            <- validate the ladder from real EXIF
├── captures/
│   ├── test/                      <- bench + rehearsal shots, one dir per session
│   │   └── first-light/           <- 2026-08-08 initial connectivity test
│   ├── raw/                       <- ARW
│   └── jpeg/                      <- JPEG
├── docs/
│   ├── eclipse-day-runsheet.md    <- THE day: timeline + darks/flats/bias. PRINT IT
│   ├── exposure-ladder.md         <- the ladder in plain English, no bash
│   ├── test-plan.md               <- the rehearsal checklist
│   └── lens-setup.md              <- Tamron switches: VC / AF-MF / limiter / focus
└── logs/                          <- timing logs, per-run capture manifests
```

**Note:** this repo is for **testing and development**. The live eclipse capture
should run from a frozen, tested copy — do not edit scripts on eclipse day.

---

## 6. Progress & checklist

### Done
- [x] Camera detected over USB (`usb:006,002`) — Sony A7R III, PC Control mode
- [x] Test capture + download verified end-to-end (42 MP JPEG, 31 MB)
- [x] Full parameter set enumerated — 98 settable params → `config/camera-settings.md`
- [x] Benchmarked set-config vs trigger latency → **architecture decided** (§2)
- [x] Framing / image-scale math for 150-500 mm (§3)
- [x] Location fixed: **Ebro valley / Zaragoza** → C2 20:29:02, C3 20:30:27, **85 s**
- [x] **Mode dial → M**, exp-comp dial → 0, High ISO NR off
- [x] **Long Exposure NR VERIFIED off empirically** (2026-08-09): a 30 s exposure
      completed in 36 s total *including download*. With LENR on the camera shoots
      an equal-length dark frame after every exposure ≥1 s, so it would have been
      60 s+. This is the cheapest way to test it — no menu diving required
- [x] Applied all USB-settable config (`scripts/configure.sh`) — RAW, Manual focus,
      Daylight WB, ISO 400, `Bracketing S 3.0 Steps 5 Pictures`, base `1/60`
- [x] **Exposure ladder PROVEN by EXIF** (Finding 9): 1/2000·1/250·1/30·1/4·2s,
      restarts on frame 6. Zero `set-config` calls needed.
- [x] Built + live-tested `preflight.sh`, `configure.sh`, `eclipse-capture.sh`,
      `offload.sh`, `exif-summary.sh`
- [x] `eclipse-capture.sh` now **ENTER-triggered**; paced (`-i 1200`) → ~14 ladders/85 s
- [x] **Preflight passes 11/12** — only the battery check fails

### Next — blocking, in order

**⓪ BLOCKER — see §0. Nothing else matters until this is fixed.**
- [ ] 🔴 **Camera menu → Setup → USB → PC Remote Settings → Still Img. Save Dest.**
      → set to **`Camera Only`** (or `PC+Camera`)
- [ ] 🔴 Confirm an SD card is inserted and **"Release without Card" is DISABLED**
- [ ] 🔴 **Fire 5 triggers, then look at playback.** Do not proceed until you have
      SEEN 5 new frames on the card
- [ ] Re-run the 85 s stress test and count the frames that actually persisted

**① Physically at the camera**
- [ ] 🔴 **CHARGE THE BATTERY — now at 20%.** Dropped 62%→20% in one session
- [ ] **Check playback**: confirm the ~30 bench frames are on the **SD card**, and
      that they are **ARW**. This is the last unverified assumption (Finding 12) —
      PTP cannot see the card, so only your eyes can confirm it
- [ ] Decide `imagequality`: currently **RAW+JPEG (X.Fine)**, which roughly halves
      buffer depth vs plain RAW. Plain RAW = more ladders before a stall

**② Then, on the bench**
- [x] Zoom set to 500 mm — aperture still frozen at **f/7.1** (Finding 13).
      Accepted: f/7.1 is 1/3 stop faster than f/8, constant, and known
- [x] Ran full 85 s dry run — **69 frames, 0 failed, no buffer stall** (Finding 11)
- [x] `-i 1200` validated: median 1247 ms, max 1275 ms, zero drift

**③ Then, in the field**
- [ ] **Dress rehearsal on the setting sun** at ~6° altitude, same time of day.
      Highest-value test available, and there are 4 days to do it. Calibrate the
      +3-stop extinction guess against real histograms.
- [ ] **Practise the calibration set** — darks straight after C3 (temperature
      matters), twilight flats ~45 min later. See `docs/eclipse-day-runsheet.md`
- [ ] Confirm the western horizon is clear from the actual site
- [ ] Polar-align plan (no stars at sunset — align the night before)
- [ ] Fresh battery, fast UHS-II card, ≥25 GB free
- [ ] Consider moving toward the centreline north of Zaragoza for extra seconds

### Known risks
| Risk | Mitigation |
|---|---|
| Clouds / obstructed western horizon | Scout the site; have a mobile plan B |
| USB disconnect mid-totality | **UNMITIGATED until §0 is fixed** — frames currently do not reach the card at all. Fix the save destination, or drop the laptop and use a wired release |
| Focus drift or accidental bump | Manual focus, tape the focus ring, verify before C2 |
| Solar filter still on at C2 | **Manual step** — must be removed at C2. Build it into the countdown |
| Buffer stall mid-burst | Measure in rehearsal; fall back to fewer frames per bracket |
| Battery dies | Fresh battery + USB power; log level before the run |
| Script bug on the day | Freeze the script after rehearsal. No edits on eclipse day |

---

## 7. Open questions

1. ~~Where exactly?~~ **Decided: Ebro valley / Zaragoza.** Still worth pinning exact site coords.
2. ~~Tethered or standalone?~~ **Decided: tethered to laptop.**
3. **One rig or two?** A second body at 150 mm (or a phone) for the landscape/context
   shot would be cheap insurance and a very different, memorable image.
4. **Do you want partial-phase capture too** (C1→C2, C3→C4), or totality only?
   Partial phases need a solar filter and a much slower cadence.
