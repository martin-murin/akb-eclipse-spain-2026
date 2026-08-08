# The Exposure Ladder — in plain English

No bash. This is what the camera actually does during totality and why.

## The idea in one paragraph

The corona spans a brightness range of roughly **10,000:1** from the bright inner
edge at the Moon's limb out to the faint outer streamers. No single exposure can
record all of it — anything that shows the outer corona blows out the inner corona
to white, and anything that holds the inner corona detail leaves the outer corona
in the noise. So we shoot the **same subject at five different exposures**, over
and over, and merge them afterwards into one image with the full range.

**The camera does this by itself.** We set its built-in bracketing to "5 frames,
3 EV apart" before totality. Then every time it's triggered it takes **one** frame
and automatically moves to the next exposure. After five frames it starts over.
We never change a setting during totality — we just pull the trigger repeatedly.

## The five exposures

Base exposure `1/60 s`, at **f/7.1, ISO 400**, steps of 3 EV (3 stops):

| Fired | Shutter | vs base | What it's for |
|:---:|---:|:---:|---|
| 1st | `1/60` | 0 | Mid corona, ~0.5–1 solar radii |
| 2nd | `1/500` | −3 EV | Inner corona, just off the limb |
| 3rd | `1/8` | +3 EV | Outer corona, 1–2 solar radii |
| 4th | `1/4000` | −6 EV | **Darkest** — prominences, chromosphere, diamond ring |
| 5th | `1s` | +6 EV | **Brightest** — faint outer corona, earthshine on the Moon |

Then it repeats: 6th frame is `1/60` again, and so on.

**Sorted dark → bright**, which is how they'll stack in the merge:

```
1/4000  ·  1/500  ·  1/60  ·  1/8  ·  1s
   ^                                   ^
   prominences                    outer corona
   (12 stops of range, end to end)
```

> **Why the odd firing order** (middle, dark, bright, darkest, brightest)? That's
> just how the camera sequences a bracket. It doesn't matter — every frame is
> timestamped and carries its own EXIF, so the merge sorts them out. It only
> matters for understanding the log.

## How many, and how long

- One trigger every **1.2 seconds**
- Five frames = **one complete ladder** = **6 seconds**
- We run for **75 seconds** (not the full 85 — see below)

**That gives 12 complete ladders = 60 frames.**

Which means **12 frames at each of the five exposures.** That redundancy is
useful twice over: you can throw away any frame spoiled by a gust or a passing
cloud, and you can average the rest to cut noise.

```
0s     6s     12s    18s    24s    30s    36s    42s    48s    54s    60s    66s   72s
├──────┼──────┼──────┼──────┼──────┼──────┼──────┼──────┼──────┼──────┼──────┼──────┤
 lad 1  lad 2  lad 3  lad 4  lad 5  lad 6  lad 7  lad 8  lad 9  lad10  lad11  lad12
```

Actual light-gathering time per ladder is only ~1.1 s (the `1s` frame dominates);
the rest is the gap between triggers.

## Why not more frames, or finer steps?

The camera forces a trade-off — you can't have both a wide range and fine steps:

| Bracket setting | Frames | Step | Total range |
|---|---|---|---|
| 1.0 EV × 9 frames | 9 | 1 EV | 8 EV |
| 2.0 EV × 5 frames | 5 | 2 EV | 8 EV |
| **3.0 EV × 5 frames** ← ours | 5 | 3 EV | **12 EV** |

There is no "3 EV × 9 frames" option — 9-frame brackets max out at 1 EV steps, so
their total reach is only 8 EV. We need ~12 EV to get from prominences to outer
corona, so **the wide-but-coarse option is the only one that covers the subject.**

3 EV gaps sound coarse, but the corona is a smooth radial gradient with no hard
edges (except the limb itself), and HDR merging interpolates between exposures
perfectly well. **Missing the ends of the range would lose data permanently;
gaps in the middle would not.**

**What the rehearsal should decide:** if the `1/4000` frame comes back pure black
and the `1s` frame comes back blown out, the real range is narrower than 12 EV —
in which case switch to `2.0 EV × 5` for finer sampling over 8 EV.

## Does this actually cover the corona? Honest answer

**Confident about the span. Less confident about where it's anchored.**

Converting Espenak's f/8 ISO100 table to our rig (−2 stops for ISO 400, −⅓ for
f/7.1, **+3 for extinction** = net **+⅔ stop**):

| Feature | Needed here | Nearest rung | Off by |
|---|---|---|---|
| Prominences / chromosphere | `1/1270` | `1/4000` | −1.7 (safely under, no clipping) |
| Inner corona 0.1 R☉ | `1/317` | `1/500` | −0.7 |
| Corona 0.5 R☉ | `1/38` | `1/60` | −0.7 |
| Corona 1 R☉ | `1/10` | `1/8` | +0.3 |
| Corona 2 R☉ | `1/3` | `1s` | +1.3 |
| Corona 4 R☉ | `1.6s` | `1s` | −0.7 |
| **Outer corona 6–8 R☉** | `4.7s` | `1s` | **−2.2 — not reached** |

**What I'm confident about:**
- **No gaps.** Rungs are 3 EV apart but each frame holds ~11 stops, so consecutive
  rungs overlap by ~8 stops. Continuity is not in question.
- **The bright end is safe.** `1/4000` is 1.7 stops shorter than prominences need,
  so they land well inside the frame's range rather than clipping.
- **The middle — 0.5 to 2 R☉, the visually dramatic part — is well covered**, every
  rung within ~1 stop of ideal.

**What I'm not confident about:**
- **Beyond ~4 R☉ we probably don't reach.** The `1s` frame is 2.2 stops short of
  what the far outer corona wants.
- **The whole ladder sits ~⅔ stop under ideal** (base `1/60` vs an ideal ~`1/40`).
  Small, and inside the tolerance discussed below — but it is a systematic bias.
- **The anchor rests on the +3 stop extinction guess.** That is the real uncertainty.

**The mitigating argument:** at 6° altitude, through ~9 airmasses, the faint outer
corona is likely swamped by **atmospheric scattering** — twilight glow and haze set
a background floor that no exposure gets under. Chasing 6 R☉ is probably futile
here regardless of shutter speed. Sky background, not sensor noise, is the limit.

**What the rehearsal decides:** whether to shift the base from `1/60` to `1/40` to
centre the ladder. It costs cycle time (the longest frame becomes 1.6 s, forcing
`-i 1800` and dropping ~12 ladders to ~8), so only do it if the histograms say the
whole set is genuinely underexposed.

## Why 75 seconds and not the full 85

Totality is 85 s (C2 `20:29:02` → C3 `20:30:27`). We start ~5 s late and stop ~5 s
early, on purpose.

**This is a safety margin, not just tidiness.** Overrunning C3 points an unfiltered
500 mm lens at the returning Sun — and the `+6 EV` frame is a **full second** of
focused sunlight on the sensor. You also need both hands free to get the filter
back on.

Cost: 12 ladders instead of 13. Cheap.

## There is only ONE variable: shutter time

Worth being blunt about, because the "EV" column above makes it look like two
knobs. It isn't.

| Parameter | During the whole eclipse |
|---|---|
| ISO | **400 — fixed** |
| Aperture | **f/7.1 — fixed** (it is frozen by the dial anyway) |
| Exposure compensation | **0 — and irrelevant**: in M mode with fixed ISO it does nothing at all |
| **Shutter time** | **the only thing that changes** |

**"EV" is not a parameter. It is a unit for describing the shutter times.**

Because ISO and aperture never move, "−3 EV" simply means "one eighth of the base
time" and "+3 EV" means "eight times the base time". Same number, two notations:

| Shutter | = base × | written as |
|---|---|---|
| `1/4000` | ÷ 64 | −6 EV |
| `1/500` | ÷ 8 | −3 EV |
| `1/60` | × 1 | 0 (the base) |
| `1/8` | × 8 | +3 EV |
| `1s` | × 64 | +6 EV |

The only reason EV notation appears at all is that **the camera's bracket menu is
labelled in EV** — you tell it "3.0 EV steps, 5 frames" and it works out those five
shutter times itself. If the menu were labelled in fractions it would say
"÷64, ÷8, ×1, ×8, ×64" and mean exactly the same thing.

So the complete description of what happens during totality is:

> **The camera cycles the shutter through 1/4000, 1/500, 1/60, 1/8, 1s. Nothing
> else moves. We pull the trigger every 1.2 s.**

## So why isn't the base just settled now?

It is — it's `1/60`. Changing it would slide all five shutter times together
(`1/125` base makes every frame twice as fast, `1/30` twice as slow). The reason
it's described as adjustable at all is narrow and specific:

**One input in the exposure calculation cannot be computed, only measured: the
atmospheric extinction.** With the Sun at 6° the light passes through ~9 airmasses,
and the standard coefficient gives ~3 stops of dimming. But that is a textbook
average — actual haze, dust and humidity on the evening of the 12th could make it 2
stops or 4. No amount of arithmetic settles it. Only pointing the camera at a
low Sun does.

**That is the entire reason for the rehearsal.** Not to fine-tune, but to confirm
the one number we had to assume.

## And the good news: the ladder is deliberately wide enough not to care

This is why `3.0 EV × 5` was chosen over `1.0 EV × 9`, and it is worth
understanding — it is insurance against exactly this uncertainty.

The ladder spans **12 EV**. The subject needs roughly **12 EV**. So:

| If the base shutter is off by | What actually happens |
|---|---|
| ±1 stop | Barely noticeable. You lose a sliver at one end, waste part of one frame at the other |
| ±2 stops | Still covers the corona. The extreme frame at one end becomes useless |
| ±3 stops | Now you start genuinely clipping one end |

A narrow-but-fine ladder (`1.0 EV × 9`, only 8 EV of span) would have **no such
tolerance** — a 2-stop base error would put the outer corona entirely outside the
captured range, unrecoverably.

**So the base is fixed, and being somewhat wrong about it is survivable by design.**
The rehearsal is there to turn "somewhat wrong" into "right", not to rescue a plan
that depends on precision.

## The rule for the day

**Set the base after the rehearsal. Then freeze it and do not touch it again.**

Changing anything on eclipse day means a `--set-config` costing ~1.6 s of an 85 s
window, a chance to fat-finger a value under pressure, and an untested
configuration at the only moment that counts.
