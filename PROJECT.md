# Eclipse 2026 — Automated Corona HDR Capture

**Target event:** Total solar eclipse, **12 August 2026**, Ebro valley (Zaragoza)
**Status as of 2026-08-10:** 🟢 **2 DAYS OUT** — capture system verified; sunset rehearsal outstanding
**Rig:** Sony A7R III + Tamron 150-500 mm on tracked EQ mount, **triggered over Bluetooth**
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

## ✅ THE PLAN — Bluetooth, verified end-to-end 2026-08-10

```bash
cd ~/astro/eclipse-test && conda activate astro
python scripts/eclipse-ble.py
```

**C2: filter OFF → press ENTER → look up.  C3+10 s: filter ON.** Nothing else.

**On the day, work from `CHECKLIST.md`** — pre-flight / flight / post-flight, printable.

### Verified dress rehearsal, 95 s, read back from the card by EXIF

```
16 bursts · 80 frames · 0 short bursts
every burst:  1/4000 · 1/500 · 1/60 · 1/8 · 1s
spacing:      5-7 s, no drift across the full run
```

### Why one press per ladder works

Drive mode **`Cont. Bracket 3.0EV × 5`**. Holding the shutter over BLE for **2.5 s**
fires the **entire 5-frame ladder** in ~1.7 s. So each burst is a complete 12 EV HDR
set — no ladder position to track, no settings changed during totality, nothing to
touch on the camera. The first burst catches the C2 diamond ring, the last catches
C3 beads on the way out.

| setting | value | why (all measured) |
|---|---|---|
| `--duration` | 95 s | C2 → C3 + 10 s |
| `--hold` | 2.5 s | 0.6 s truncated the burst, dropping the `1s` rung |
| `--cadence` | 6 s | 5 × 85 MB = 425 MB to write at ~87 MB/s |

### Camera state required

`M` mode · `Cont. Bracket 3.0EV × 5` · base `1/60` · ISO 400 · f/8 · RAW ·
manual focus · **`Bluetooth Rmt Ctrl` = On** · card in · **USB unplugged**

> ⚠️ **`Bluetooth Rmt Ctrl` is under `MENU → Network` as its own item**, not inside
> `Bluetooth Settings`. It is **Off by default and `Reset Network Set.` turns it back
> Off** — that single setting silently broke everything for a full session. Check it
> every time.

### Fallback: tethered

`./scripts/eclipse-capture.sh` — `--capture-image-and-download` over USB, ~5 ladders
instead of 16, but files land on the laptop as well as the card. Fully tested. Use it
if Bluetooth will not connect on the day.

---

## 🟢 0b. USB path (fallback) — use `--capture-image`, not `--trigger-capture`

**Fixed and verified 2026-08-10.** `scripts/eclipse-capture.sh` now calls
`--capture-image`. Proof, read off the card directly:

```
DSC05303  1/60     DSC05308  1/60
DSC05304  1/500    DSC05309  1/500
DSC05305  1/8      DSC05310  1/8
DSC05306  1/4000   DSC05311  1/4000
DSC05307  1s       DSC05312  1s
10 captures -> 10 files on card, 2 complete ladders, all 5 rungs
```

**Cost: ~3.6 s/frame** (3.0–7.0 s observed) versus 0.15 s for a trigger →
**~4 complete ladders in 75 s** instead of 12. That is the price of frames that
exist. `--capture-image` blocks until the flush completes, so it self-paces;
`INTERVAL_MS` now defaults to 0.

**Also ruled out: the camera's built-in Interval Shoot Func.** (firmware 3.0) is
**mutually exclusive with bracket drive mode** — the camera refuses with *"not
available: interval shooting"*. It would give 12 ladders but destroy the ladder
itself. An *external* wired timer remote does not have this problem: it presses
the physical shutter, so the drive mode stays on `BRK S`.

### ❌ Ruled out: newer libgphoto2 (built and tested 2026-08-10)

Built **libgphoto2 2.5.34** (3 releases newer than the system's 2.5.31) from source
into an isolated prefix at `~/opt/gphoto-local`. **No system packages touched** —
run via `~/opt/gphoto-local/gp234`, a wrapper that sets `LD_LIBRARY_PATH`,
`CAMLIBS`, `IOLIBS` for that process only.

Motivation was sound: 2.5.32 imported Sony's *officially documented* protocol, and
issue #966 is now closed.

| | 2.5.31 (system) | 2.5.34 (local build) |
|---|---|---|
| `--capture-image` | 3.05 s | **3.0–6.0 s** — no better |
| `--trigger-capture` | 0.15 s, saves nothing | 0.06–0.12 s, **still jams the camera** |
| Reported filename | `/capt0000.arw` | `/capt_DSC05342.ARW` ← *does* track the real name |
| `--storage-info` | empty | still empty |

**Verdict: not fixed.** After 6 `--trigger-capture` calls the next `--capture-image`
returned `ERROR: Could not capture` — the camera was left unresponsive, exactly the
#966 symptom. It recovered only on a second attempt.

**`apt` is also a dead end:** Ubuntu 24.04 LTS is frozen at 2.5.31 — `apt-cache
policy` shows the candidate equals the installed version. There is no newer package.

Build notes, if ever revisited: needs libusb (built locally), libltdl header staged
from the libtool tarball, and `CFLAGS=-Dlibiconv_open=iconv_open` to work around a
misdetected iconv. `--with-camlibs=ptp2` keeps the build to ~2 minutes.

### ❌ Ruled out: overriding the capture target (tested 2026-08-10)

Tried, because it looks like it should help. It cannot:

| Control | Values offered | State |
|---|---|---|
| gphoto2 `capturetarget` | `sdram`, `card+sdram` | already **`card+sdram`** — no "card only" exists |
| camera PTP `0xd222` | `1`, `17` | already **`17`**; writes are ignored, stays 17 |

**Both are already set to include the card, and neither can be changed further.**

More fundamentally, this is the wrong axis. **Capture target says *where* the camera
puts the image. The bug is about *completion*.** `--trigger-capture` never issues
`ptp_getobject`, so the transaction is never finished and the camera never finalises
the write — regardless of what destination is configured. It is a client-side
omission in libgphoto2, not a camera-side destination question.

Proof it is not a destination problem: `--capture-image` writes to the card
perfectly with these exact same target settings.

### Original diagnosis (kept for the record)

## 🔴 0b. Why `--trigger-capture` failed

**Settled 2026-08-09 by reading the card directly** (camera switched to Mass
Storage, card mounted, all 196 files scanned by EXIF). No more inference.

| Laptop time | What ran | Triggers | Files on card |
|---|---|---:|---:|
| 20:19:35 | free-run trigger test | 73 | **0** |
| 20:21:08 | paced trigger test | 5 | **0** |
| 20:49 | bracket-check — capture **+ DOWNLOAD** | 6 | **12** ✅ (RAW+JPG) |
| 21:20:33 | **85 s stress run** — trigger-capture | 69 | **0** |
| 22:36 | method A/B/C test | 7 | 2 |
| 01:19–01:40 | night tests — capture **+ DOWNLOAD** | ~11 | **22** ✅ |
| 22:53:54 | save test via script — trigger-capture | 5 | **1** |

**The pattern is unambiguous:**
- `--capture-image-and-download` → **always lands on the card.**
- `--trigger-capture` → **essentially never does.** 69 triggers, zero files.

### Why the earlier reasoning failed

Sony's help guide says you cannot release the shutter with `PC+Camera` selected and
no card inserted. Our shutter released, so I concluded a card was present *and that
frames were therefore reaching it*. **The second half does not follow.** Card
present → shutter releases. That says nothing about whether a given PTP capture
path commits the frame to storage. I turned a valid premise into an invalid
conclusion and called the blocker resolved when it wasn't.

**The settings were never the problem.** `Still Img. Save Dest. = PC+Camera` is
correct and is the only sensible option (there is no "Camera Only" on this body).
The problem is the *capture method*.

### ⭐ ROOT CAUSE — known libgphoto2 bug, this exact camera

**libgphoto2 issue #966** ("Sony A7rIII ptp --trigger-capture leaves camera writing
to memory card forever"):

> *"The issue stems from the `ptp_getobject` function called within
> `camera_wait_for_event`. This function is necessary to flush the image from the
> camera's SDRAM to the memory card, but `--trigger-capture` doesn't invoke it,
> leaving images stuck in the buffer."*

`--trigger-capture` fires the shutter but **never completes the transaction that
commits the frame to storage.** The frame sits in SDRAM and is overwritten by the
next one. Nothing to do with settings, the card, or PC Remote configuration.

**This also subsumes Finding 8.** The report notes the camera *"becomes unresponsive
to subsequent commands... subsequent capture attempts fail silently without
triggering new exposures."* Our 73-triggers-in-12-s result was not "over-firing" —
**the first trigger jammed the camera and every later one was a no-op.** One cause,
two symptoms.

It also explains the single anomaly in our data: the one run of
`--trigger-capture --wait-event=8s` DID leave files on the card. That was the flush.

**Documented workarounds:**
1. `--trigger-capture --wait-event=FILEADDED` — reported as "equally slow"
2. **`--capture-image`** — forces the flush via `ptp_getobject` ← most promising
3. Continuous mode + `--bulb`

### Consequence: the architecture must change

`eclipse-capture.sh` as written **would have produced almost nothing on eclipse
day.** Options, in order of preference:

1. **🟢 Wired remote release / in-camera intervalometer — RECOMMENDED.**
   Pressing the camera's own shutter writes to the card the ordinary way; the 173
   older files on this card are proof. Bracket is armed in-camera, so the ladder
   still works exactly as designed. **No USB in the critical path at all.**
2. **🟡 `--capture-image-and-download`** — proven to persist, but costs
   **1.3–5.4 s per frame**. At ~3.5 s average that is ~17 s per 5-frame ladder →
   only **~4 ladders in 75 s** instead of 12. Usable as a backup, not a plan.
3. **🟢 `--capture-image`** (no download) — **now the leading USB candidate.** It
   invokes the `ptp_getobject` flush that `--trigger-capture` skips, so it should
   commit to card without paying the download cost. **Needs timing:** if a frame
   costs ≲1.2 s the tethered plan survives intact; if it costs 3 s+, we get ~4
   ladders instead of 12 and the wired release wins.

**Test protocol now that we can count reliably:** note the highest `DSC#####` on the
card → switch to PC Remote → fire N frames by one method → switch to Mass Storage →
recount. Slow, but it is the only method that has ever given a straight answer.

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
├── CHECKLIST.md                   <- ★ PRINT THIS: pre-flight / flight / post-flight
├── SHARE-eclipse-briefing.md      <- camera-agnostic briefing, safe to hand to
│                                     colleagues on other systems (Canon etc.)
├── config/
│   └── camera-settings.md         <- THE settings reference: every settable
│                                     parameter, its legal values, and gotchas
├── reference/
│   ├── gphoto2-all-config.txt     <- raw `--list-all-config` dump (generated)
│   └── settable-params.tsv        <- parsed, machine-readable (generated)
├── scripts/
│   ├── eclipse-ble.py             <- ★ THE capture script (Bluetooth, one ENTER)
│   ├── ble-doctor.py              <- 4-layer BLE health check (--fire to test)
│   ├── ble-pair.py                <- guided pairing
│   ├── exposure-calc.py           <- ladder vs corona-feature coverage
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
│   ├── ble-setup.md               <- Bluetooth pairing + the 4-layer diagnostic
│   ├── gphoto2-sony-findings.md   <- rigorous technical report on the PTP bug
│   ├── options-comparison.md      <- every capture method tested + why we chose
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
