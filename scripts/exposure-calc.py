#!/usr/bin/env python3
"""
Corona exposure calculator.

WHERE THE NUMBERS COME FROM
  Espenak's standard corona exposure table -- the long-established reference for
  eclipse photography, expressed as t = f^2 / (ISO * Q), where Q is a brightness
  factor per coronal feature. Rather than quote Q values from memory, this uses
  the published table directly (f/8, ISO 100, high Sun) and rescales it.

  Rescaling is just physics, no eclipse-specific magic:
      t_yours = t_table * (f_yours/8)^2 * (100/ISO_yours) * 2^extinction_stops

  - aperture:   light scales with 1/f^2
  - ISO:        light needed scales with 1/ISO
  - extinction: each stop of atmospheric dimming doubles the exposure

WHAT YOU CHOOSE vs WHAT IS DERIVED
  You CHOOSE ISO, aperture and the bracket (steps x frames). The calculation then
  tells you the shutter each feature needs, and whether your ladder covers them.
  There is no formula that hands you "the right ISO" -- it is a trade:
      lower ISO  = less noise, but longer frames eat the 85 s budget
      wider f    = more light, but more vignetting (which mimics the corona)

Usage:
  ./scripts/exposure-calc.py                          # current plan
  ./scripts/exposure-calc.py --iso 800 --fnum 6.7
  ./scripts/exposure-calc.py --extinction 4           # if the rehearsal says worse
  ./scripts/exposure-calc.py --steps 1.0 --frames 9   # try a different bracket
"""
import argparse, math

# Espenak corona table: feature -> shutter (seconds) at f/8, ISO 100, high Sun
TABLE = [
    ("prominences / chromosphere", 1/2000),
    ("diamond ring / Baily's beads", 1/1000),
    ("inner corona  0.1 R", 1/500),
    ("corona  0.5 R", 1/60),
    ("corona  1.0 R", 1/15),
    ("corona  2.0 R", 1/4),
    ("corona  4.0 R", 1.0),
    ("outer corona 6-8 R", 3.0),
]

# Shutter speeds the A7R III actually offers (seconds)
RUNGS = [30,25,20,15,13,10,8,6,5,4,3.2,2.5,2,1.6,1.3,1,0.8,0.6,0.5,0.4,1/3,1/4,
         1/5,1/6,1/8,1/10,1/13,1/15,1/20,1/25,1/30,1/40,1/50,1/60,1/80,1/100,
         1/125,1/160,1/200,1/250,1/320,1/400,1/500,1/640,1/800,1/1000,1/1250,
         1/1600,1/2000,1/2500,1/3200,1/4000,1/5000,1/6400,1/8000]

def nm(t):
    return f"{t:g}s" if t >= 1 else f"1/{round(1/t)}"

def nearest(t):
    return min(RUNGS, key=lambda r: abs(math.log2(r/t)))

ap = argparse.ArgumentParser()
ap.add_argument("--iso", type=float, default=400)
ap.add_argument("--fnum", type=float, default=8.0)
ap.add_argument("--extinction", type=float, default=3.0, help="stops lost to atmosphere")
ap.add_argument("--base", type=str, default="1/60", help="bracket centre")
ap.add_argument("--steps", type=float, default=3.0, help="EV between frames")
ap.add_argument("--frames", type=int, default=5)
ap.add_argument("--sec-per-frame", type=float, default=3.05, help="measured capture cost")
ap.add_argument("--duration", type=float, default=75)
a = ap.parse_args()

scale = (a.fnum/8.0)**2 * (100.0/a.iso) * 2**a.extinction
base = eval(a.base) if "/" in a.base else float(a.base)

print(f"\nSETTINGS   ISO {a.iso:g}   f/{a.fnum:g}   extinction {a.extinction:+g} stops")
print(f"           net scaling vs the f/8 ISO100 table: x{scale:.2f} "
      f"({math.log2(scale):+.2f} stops)\n")

# Build the ladder in EV order (dark -> bright)
offs = sorted([0.0] + [s*k for k in range(1, a.frames//2+1) for s in (-a.steps, a.steps)])[:a.frames] \
       if a.frames % 2 else []
offs = [0.0]
for k in range(1, a.frames//2 + 1):
    offs += [-k*a.steps, +k*a.steps]
offs = sorted(offs[:a.frames])
ladder = [nearest(base * 2**o) for o in offs]

print("YOUR LADDER (dark -> bright)")
print("   " + "  ".join(f"{nm(r):>7}" for r in ladder))
print(f"   span {max(offs)-min(offs):g} EV in {a.frames} frames, {a.steps:g} EV apart\n")

print(f"{'feature':<30}{'needs':>9}{'nearest rung':>14}{'off by':>9}")
print("-"*63)
worst = []
for name, t_ref in TABLE:
    need = t_ref * scale
    best = min(ladder, key=lambda r: abs(math.log2(r/need)))
    err = math.log2(best/need)
    flag = ""
    if abs(err) > 2.0:
        flag = "  <-- NOT COVERED"; worst.append(name)
    elif abs(err) > 1.2:
        flag = "  <-- marginal"
    print(f"{name:<30}{nm(need):>9}{nm(best):>14}{err:>+8.1f}{flag}")

cycle = a.frames * a.sec_per_frame
print("-"*63)
print(f"\nCADENCE    {a.sec_per_frame:g} s/frame -> {cycle:.1f} s per ladder")
print(f"           {a.duration:g} s totality -> {a.duration/cycle:.1f} complete ladders "
      f"({int(a.duration/a.sec_per_frame)} frames)")
print(f"           = ~{int(a.duration/cycle)} frames at EACH of the {a.frames} exposures\n")
if worst:
    print("NOT COVERED: " + ", ".join(worst))
    print("  -> shift --base, or widen --steps, or accept losing these.\n")
