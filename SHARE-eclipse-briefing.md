# Eclipse 2026 — Shared Briefing (camera-agnostic)

**For colleagues shooting the 12 Aug 2026 total solar eclipse from the Ebro valley.**
Nothing here is Sony-specific. Where a step depends on your body, it says so and
tells you what to test rather than what to assume.

Derived from bench-testing a Sony A7R III + Tamron 150-500 on Linux/gphoto2 over
2026-08-08/09. **Everything marked ⚠️ is a place I got it wrong first** — those are
the ones worth reading twice.

---

## 1. The event (applies to everyone)

**Zaragoza, 12 August 2026 — all times CEST (UTC+2)**

| Event | Time |
|---|---|
| C1 partial begins | `19:34:40` |
| **C2 — totality begins** | **`20:29:02`** |
| Maximum (Sun altitude **6°**) | `20:29:44` |
| **C3 — totality ends** | **`20:30:27`** |
| C4 partial ends | `21:07:33` |

- **Totality = 85 seconds.** That is the entire capture budget.
- **The Sun is only 6° above the western horizon.** You need a genuinely
  unobstructed western skyline — scout it, don't assume.
- Sunset is 21:07, *during* the eclipse.
- **Verify these against your own site coordinates.** A few km of northing changes
  the duration measurably; Zaragoza is not on the centreline, which runs north of
  the city. Moving toward it buys seconds.

## 2. The one thing that changes every exposure calculation

At 6° altitude the airmass is ≈9, so expect **~3 stops of atmospheric extinction**
plus heavy reddening. **Every standard corona exposure table will be ~3 stops too
short**, because they all assume a high Sun.

Standard starting point is Espenak's corona tables (`t = f²/(ISO × Q)`) at f/8,
ISO 100:

| Feature | Shutter (f/8, ISO 100, high Sun) |
|---|---|
| Prominences / chromosphere | 1/2000 – 1/1000 |
| Inner corona (0.1 R☉) | 1/500 |
| Corona 0.5 R☉ | 1/60 |
| Corona 1 R☉ | 1/15 |
| Corona 2 R☉ | 1/4 |
| Corona 4 R☉ | 1 s |
| Outer corona | 2–4 s |

Then adjust for **your** ISO and aperture, and add **~3 stops** for extinction.

> ⚠️ **That +3 is a textbook coefficient, not a measurement.** Summer haze and
> Ebro dust could make it 4. **The single highest-value thing you can do before
> the 12th is a dress rehearsal on the setting Sun at ~6° altitude**, shoot your
> real bracket, and look at the histograms. Nothing else validates this.

## 3. Framing — work out your own numbers

Image scale in arcsec/pixel = `206265 × pixel_pitch_mm / focal_length_mm`

Worked example (42 MP full-frame, 4.51 µm pixels, 500 mm):
- **1.86 arcsec/pixel**, field of view **4.11° × 2.74°**
- Solar disk ≈ **1015 px** across
- Frame height ≈ **±5.2 R☉** from centre — comfortably covers the inner and middle
  corona (usually imaged to 2–4 R☉)

**Rules of thumb:** ~400–600 mm on full frame is the sweet spot for corona detail.
Below ~300 mm the disk gets small; above ~800 mm you start clipping the corona and
tracking errors bite. A **second wide body (~150 mm) for corona-above-the-horizon
landscape** is worth considering — at 6° altitude that composition is genuinely rare.

**Tracking:** the Sun drifts only ~2.5 arcsec/min from sidereal, so ~5 arcsec over
all of totality — negligible. Plain sidereal tracking is fine.

> ⚠️ **Polar alignment at sunset is the real problem** — no stars when you need
> them. Align the night before and don't move the mount, or use a daytime method.

## 4. The architecture that matters: let the camera run the ladder

**The core finding, and it transfers to any body.**

Changing exposure over USB between frames is **slow and jittery** — on the Sony it
measured **~1.6 s per setting change (0.9–2.2 s)**. Five of those per ladder burns
~8 s of an 85 s totality. Meanwhile firing the shutter costs ~0.15 s.

**So: arm the camera's own auto-bracketing before totality, then only ever trigger.**
The camera advances the exposure itself, at zero cost. Your script (or remote
release) does exactly one thing in a loop: pull the trigger.

| Approach | Setting changes | Overhead per ladder |
|---|---|---|
| Change settings per frame | 5 × ~1.6 s | **~8 s** |
| **In-camera bracket ladder** | **0** | **0 s** |

You still get multiple frames per exposure level for stacking — just run more
ladder cycles.

### ⚠️ Canon users: check your bracket range first

This is where bodies differ most, and it may break the plan for you:

- **Sony** offers up to **±6 EV in 5 frames** (3.0 EV steps) — a 12 EV span.
- **Most Canon EOS bodies cap AEB at ±3 EV**, typically 3–7 frames. That is an
  **8 EV span at best**, and many bodies only do 3 frames / ±2 EV.

A corona ladder wants **~12 EV** (prominences to outer corona). If your AEB can't
reach that, your options are:
1. Two bracket passes at different base exposures (costs one setting change),
2. Accept a narrower span and lose either prominences or the outer corona,
3. Fall back to per-frame setting changes and accept fewer cycles.

**Find out which camp you're in before the 12th.** Also confirm whether your body
brackets *shutter* in M mode (it should) rather than aperture.

### Pacing

Don't free-run the trigger. On the Sony, an unpaced loop fired 73 triggers in 12 s
— far faster than the camera could shoot, so **most were silently no-ops**. Pace to
just over your longest bracket frame. We used **1.2 s**, giving ~12 ladders in 75 s.

## 5. ⚠️ Verify frames actually persist — do not assume

**This cost us ~100 frames.** On the Sony, tethered triggering appeared to work
perfectly — the script reported success, the camera fired, the settings all read
back correct — and **not a single frame was written to the card.** They went to
camera RAM and were discarded.

**The only test that settles it:**
```
fire ~5 frames  →  look at the camera's playback  →  count them
```
Do **not** infer it from `gphoto2 --storage-info` or `--list-files`. On Sony in PC
Remote mode both return empty *whether or not a card is present*, which misled me
twice. Canon bodies generally do expose the card filesystem over PTP, so those
commands are more trustworthy for you — but **still verify by playback.**

Look for a menu setting along the lines of *PC Remote / tethering → image save
destination*, and make sure it includes the card, not just the host.

> ### ⭐ What worked for us: Bluetooth, not USB
>
> Sony bodies (firmware >= 3) accept a **BLE remote protocol** that is fully
> reverse-engineered and drivable from Linux in ~50 lines of Python (`bleak`).
> Commands are two bytes on characteristic `0000ff01-...`:
> `01 06` focus down, `01 09` shutter down, `01 08` shutter up, `01 07` focus up.
>
> Because the camera is **not** in PC Remote mode, it writes to its own card at full
> speed and nothing crosses a cable. Better still: with drive mode = continuous
> bracket, **holding the shutter fires the entire bracket as one burst** — for us,
> a complete 5-frame 12 EV ladder in ~1.7 s, giving 16 ladders in 95 s versus ~5
> tethered.
>
> Requires `MENU > Network > Bluetooth Rmt Ctrl` = **On** (its own menu item, off by
> default, and a network reset turns it back off). Canon/Nikon have their own remote
> protocols — worth checking whether yours is similarly open.
>
> **Strong recommendation regardless of body:** the safest capture path is a
> **wired remote release or the in-camera intervalometer**, with the bracket armed
> in-camera. No USB stack, no tethering mode, no save-destination question — frames
> land on the card the ordinary way. During totality a laptop contributes nothing
> but a trigger every ~1.2 s, so it is carrying risk without carrying value.
> Use the laptop for setup and focus; use a cable for the capture.

## 6. Lens setup (any brand)

| Setting | Set to | Why |
|---|---|---|
| **IS / VR / VC / OS** | **OFF** | On a tripod the stabiliser hunts for motion that isn't there, drifts framing between frames — which breaks HDR alignment — and drains battery |
| **AF → MF** | **MF**, on the lens switch | The physical switch is authoritative, not the camera menu |
| **Focus limiter** | the range that **includes infinity** | Prevents hunting; on focus-by-wire lenses it also gives finer control per degree of rotation |

### ⚠️ Infinity is NOT at the hard stop

Modern lenses focus **past** infinity for thermal expansion. Racking to the end
leaves you soft, and at long focal lengths on a high-res sensor it shows
immediately as a mushy corona.

**Focus on the solar limb** (filter on!) using magnified live view — it is the
sharpest edge available. Then tape the ring.

**Temperature drift is real here:** you are shooting into a sunset, so the
temperature falls throughout the partial phase and drags focus with it.
**Re-check focus as late as you safely can before C2.**

**If your lens is focus-by-wire** (many modern mirrorless lenses are): focus is held
electronically, not by friction — so it **can reset when the lens loses power**.
Disable auto power-off, and re-verify focus shortly before C2.

## 7. Data budget

Work out `frame_size × frames` before the day.

Our numbers: 42 MP uncompressed RAW = **85.8 MB**, +22.5 MB JPEG = ~108 MB/frame.
At 1.2 s/frame that is **~90 MB/s sustained** and **~7.4 GB per 85 s run**.

> ⚠️ **Check your card's *write* rating, not the number on the label.** A "280 MB/s"
> UHS-II V60 card guarantees only **≥60 MB/s sustained write** — the big number is
> the read speed. Ours measured ~87 MB/s with no stall over 69 frames, but cards
> slow as they fill and heat up. **Shooting plain RAW instead of RAW+JPEG buys ~18%
> headroom** and is the cheapest safety margin available.

Buffer depth mattered less than expected: at 1.2 s/frame the card drained it as
fast as it filled, with zero timing drift across a full run.

## 8. ⚠️ Leave a grace period — this is a safety issue

**Do not shoot the full 85 seconds.** Start ~5 s after C2, stop ~5 s before C3.

Overrunning C3 points an unfiltered long lens at the **returning photosphere**, and
your longest bracket frame may be a full second of focused sunlight on the sensor.
You also need both hands free to get the filter back on.

Cost: one ladder out of ~13. Cheap insurance.

## 8b. Calibration frames — don't skip the flats

**For corona work, flats matter more than they do for almost anything else:**

> Lens vignetting is a smooth radial brightness falloff. **So is the corona.**
> Uncorrected vignetting is indistinguishable from real coronal structure — it gets
> baked into the final image as a fake gradient and cannot be separated out later.

- **FLATS** — the important ones. Twilight sky ~45 min after the eclipse is a
  near-perfect flat panel and it's already there. **Same aperture, zoom and focus
  as the light frames** — if you've touched any of them, the flats are worthless.
  ~20 frames, histogram peaking around 1/2 to 2/3 scale.
- **DARKS** — shoot these **immediately after C3, before the sensor cools**. Dark
  current is temperature-dependent; darks taken at home won't match. Same ISO,
  lens capped, ~15 frames at each of your longer exposures. Short frames
  (≤1/60 s) have negligible dark current — skip them.
- **BIAS** — optional and cheap. Cap on, fastest shutter, same ISO, ~20 frames.

The whole set costs ~15 minutes. **Do it before breaking the rig down**, not after.

## 9. Rehearsal plan

**Do this on the setting Sun, same time of day, same altitude. Nothing substitutes.**

1. Full rig as planned, aimed west near sunset, **solar filter on**.
2. Shoot the real bracket ladder at ~6° altitude.
3. Bring the files home and **check the histograms**: does the ladder span from
   clipped highlight to noise floor? Are the extreme frames earning their place?
4. Calibrate the extinction correction from what you see, and adjust the base
   exposure.
5. **Practise the filter-off transition at C2** until it is muscle memory.
6. Confirm frames actually persist (§5).
7. **Practise the calibration set too** — especially flats, since they depend on
   not having touched focus/zoom/aperture.

## 10. Safety — non-negotiable

The Sun is only safe to view or image **unfiltered during totality itself**. Before
C2 and after C3 a certified solar filter must be on the lens and your eyes must be
protected. An unfiltered long lens pointed at even a sliver of photosphere will
destroy a sensor in seconds and cause permanent eye injury through a viewfinder.
**Use live view, never the optical path, during filter changes.**

---

## What's in this repo that you can actually reuse

| Item | Portable? |
|---|---|
| This briefing | ✅ fully |
| `scripts/exif-summary.sh` | ✅ reads JPEG EXIF from any camera; also TIFF-based raws (ARW/CR2/NEF/DNG). **CR3 is not TIFF — shoot RAW+JPEG on Canon R-series** |
| `docs/test-plan.md` | ✅ structure and sequencing; ⚠️ Sony-specific in the details |
| `docs/lens-setup.md` | ✅ principles; ⚠️ Tamron/Sony specifics |
| `scripts/eclipse-capture.sh` | ⚠️ **the pacing/ladder logic is portable, the config strings are not** — it keys off Sony's `Bracketing S ...` capturemode name. Adapting it to Canon is maybe 20 lines |
| `scripts/preflight.sh`, `configure.sh` | ❌ hardcoded Sony config paths and values. Steal the *idea* (verify-and-retry, read back after every write), not the code |
| `config/camera-settings.md`, `reference/` | ❌ A7R III only |

### The methodology, which is the most portable part

1. **`--set-config` reporting success proves nothing.** Read the value back.
2. **Read-back can be stale** — on Sony, for 1–2 s after a write. Sleep before verifying.
3. **Batching `--set-config` flags silently dropped writes.** One property per call.
4. **Controls with dedicated physical dials may ignore USB entirely** (on the A7R III:
   mode, exposure compensation, and aperture-in-M). Check which of yours do.
5. **Verify from EXIF, not from `--get-config`.** That is what caught both the frozen
   aperture and the real bracket order. `exif-summary.sh` does this and is portable.
6. **Verify frames persist by looking at playback**, not by querying storage.

Run `gphoto2 --list-all-config > my-camera.txt` on your own body — it is the
starting point for everything, and Canon's tree differs substantially from Sony's.
