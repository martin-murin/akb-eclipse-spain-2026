# Eclipse Day Runsheet — 12 August 2026

Everything that happens on the day, in order. **Print this.** Phone batteries die
and laptop screens are useless in the dark.

All times CEST. C2 `20:29:02` · Max `20:29:44` · C3 `20:30:27` · **Totality 85 s**

---

## Why calibration frames matter here (read once, in advance)

For eclipse corona work, **flats matter more than they do for almost anything else**:

> **Lens vignetting is a smooth radial brightness falloff. So is the corona.**
> Uncorrected vignetting is indistinguishable from real coronal structure — it will
> be baked into your final image as a fake brightness gradient, and you cannot
> separate them afterwards. A flat is the only thing that removes it.

**Darks** matter less than in deep-sky work (our longest frame is 1 s, not 5
minutes), but the `+6 EV` frames will show hot pixels against a near-black sky, and
those turn into coloured speckles in the outer corona.

**The whole calibration set costs ~15 minutes after the eclipse.** Do not skip it
and do not break the rig down first.

---

## Afternoon — setup (T-3 h, ~17:30)

- [ ] Arrive early. **Scout the western horizon** — you need it clear down to ~4°.
- [ ] Mount, tripod, level. Polar-align (see note below).
- [ ] Camera on, **solar filter ON before pointing anywhere near the Sun**.
- [ ] Tethered check: plug USB (`PC Remote`), run `./scripts/configure.sh` then
      `./scripts/preflight.sh` — expect all green. **Then unplug the cable.**
- [ ] `MENU → Network → Bluetooth Rmt Ctrl` → **On**  ⚠️ off by default, and
      `Reset Network Set.` turns it back off
- [ ] Drive mode → **`Cont. Bracket 3.0EV 5 Image`**
- [ ] `conda activate astro && python scripts/ble-doctor.py --fire`
      → must print **`CAMERA RESPONDED`**
- [ ] Short trial: `python scripts/eclipse-ble.py --duration 30`,
      then check playback for **5 groups of 5 frames**
- [ ] Verify card free space ≥25 GB. Fresh battery. Spare battery in pocket.
- [ ] Confirm camera **auto power-off is DISABLED**.

> **Polar alignment at sunset is the awkward part** — no stars when you need them.
> Best answer: align the night before and don't move the mount. Otherwise use a
> daytime/solar alignment method. Tracking accuracy needed is modest (the Sun
> drifts ~5 arcsec across all of totality) but the mount must not *slew* off target.

## T-1 h (~19:20) — focus and framing

- [ ] Zoom to **500 mm**, tape the zoom ring if the barrel creeps.
- [ ] **Focus on the solar limb** through the filter, magnified live view.
      `./scripts/focus-assist.sh` drives it from the laptop — no touching the rig.
- [ ] **Tape the focus ring.** Note the position.
- [ ] Frame with the Sun **off-centre**, leaving room for the corona — and remember
      the Sun drifts *down and right* toward the horizon as time passes.
- [ ] Do **not** touch zoom, focus or aperture again. Flats depend on it.

## C1 — 19:34:40 — partial phase begins

**Filter stays ON for this entire phase.**

- [ ] Optional but nice: one filtered frame every ~5 min for a composite sequence.
      Manual, low cadence — this is not the priority.
- [ ] **Re-check focus around 20:10.** Temperature is falling as the Sun sets and
      it drags focus with it. This is the last comfortable chance.
- [ ] ~20:20: `conda activate astro && python scripts/eclipse-ble.py`, let it sit
      **ARMED** at the FILTER OFF prompt. Confirm USB is unplugged.
- [ ] Watch for **shadow bands** on a white sheet in the last ~2 min before C2.

## ⚡ C2 — 20:29:02 — TOTALITY

Two actions, in this order, and nothing else:

1. **FILTER OFF**
2. **Press ENTER**

Then **look up.** The script has it. You will not get this back.

```
BURST  7   [########                      ]   T- 53s
```

Every burst is a complete `1/4000 · 1/500 · 1/60 · 1/8 · 1s` ladder. The **first**
burst catches the C2 diamond ring; the **last** catches beads after C3.

## ⚡ C3 — 20:30:27 — the script keeps running

- [ ] **Do NOT stop it.** It runs to C3 + 10 s on purpose, to catch the beads and
      diamond ring on the way out.
- [ ] **At C3 + 10 s: FILTER BACK ON**, regardless of what the script is doing.
- [ ] The final `1s` frame after C3 will be saturated and unusable. Expected —
      it is the price of catching the exit beads, and it costs nothing.

---

## Immediately after C3 — DARKS (temperature-matched)

**Do this first, before the sensor cools.** Dark current is temperature-dependent,
so darks taken now match your light frames; darks taken at home will not.

- [ ] **Lens cap on**, or filter on and lens covered — must be truly dark.
- [ ] Same **ISO 400**, same camera settings.
- [ ] Shoot **~15 frames at `1s`** and **~15 at `1/8`** — the two long exposures.
      The `1/60` and faster frames have negligible dark current; skip them.
- [ ] Easiest method: leave the bracket armed and just keep triggering with the cap
      on — you'll collect darks at all five exposures, which is harmless.

Takes ~2 minutes. Do it while the excitement is still wearing off.

## ~21:15–21:45 — FLATS (twilight sky)

The sky right after sunset is a near-perfect flat panel, and it's already there.

- [ ] **Do not change focus, zoom, or aperture.** If you have, flats are worthless.
- [ ] Remove the solar filter. Point at **blank sky ~30–60° up**, away from the
      sunset glow and away from any cloud.
- [ ] Switch to **aperture priority** *or* set the shutter manually so the histogram
      peaks around **1/2 to 2/3 of full scale** — bright, but nowhere near clipping.
- [ ] Shoot **~20 frames**, slewing slightly between them so any stars average out.
- [ ] If the sky is too bright: a white t-shirt stretched over the lens hood works.

> Flats correct **vignetting and dust motes** — both of which will otherwise
> masquerade as coronal structure. This is the calibration frame that matters most
> for this subject.

## Any time — BIAS (optional, cheap)

- [ ] Lens cap on, **fastest shutter** (`1/8000`), same ISO 400, ~20 frames.
- [ ] Takes 30 seconds. Some workflows use these instead of darks for short frames.

## Before leaving

- [ ] **Offload the card** with a card reader. BLE saves to the card only —
      there is no laptop copy.
- [ ] `./scripts/exif-summary.sh <dir>` — confirm the ladder fired: expect
      **~16 groups of 5**, each `1/4000 · 1/500 · 1/60 · 1/8 · 1s`.
- [ ] **Do not format the card.** Not until the files are verified on two disks.

---

## What else is worth capturing

| Target | When | Notes |
|---|---|---|
| **Diamond ring / Baily's beads** | C2 and C3 | ✅ **Covered automatically.** The first burst fires at C2 and the last after C3, each spanning 12 EV in ~1.7 s |
| **Prominences** | throughout totality | Pink/red at the limb. The `1/4000` and `1/500` frames hold them |
| **Earthshine on the Moon** | mid-totality | Needs the longest frames — the `1s` exposure |
| **360° horizon glow** | totality | A phone panorama. Genuinely striking, and free |
| **Landscape + corona wide shot** | totality | Second body at ~150 mm. At 6° altitude this composition is rare — arguably the more memorable image |
| **Shadow bands** | ~2 min either side of totality | White sheet on the ground, video. Faint, elusive, worth trying |
| **People reacting** | totality | You will not regret it |

> ⚠️ **Every one of these competes for 85 seconds.** The corona ladder is automated
> precisely so you can ignore it — don't fill the freed-up time with so many manual
> tasks that you never actually *watch* the eclipse. Pick at most one extra.

---

## Safety — non-negotiable

The Sun is safe to view or image unfiltered **only during totality itself**. Before
C2 and after C3, a certified solar filter must be on the lens and your eyes must be
protected. An unfiltered 500 mm lens pointed at even a sliver of photosphere
destroys a sensor in seconds and causes permanent eye injury through a viewfinder.

**Use live view, never the optical path, during filter changes.**
