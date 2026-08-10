# Expedition Experiments — extracted from `expedition-brochure.pdf`

Source: "Expedícia Astronomického klubu Bratislava za úplným zatmením Slnka,
12. augusta 2026, Španielsko" — informačná brožúra, pp. 41–84 (section
"Zatmenie: experimenty, vybavenie"). Original is in Slovak; translated/summarized
here. Page numbers refer to the PDF.

**⚠️ Conflict with this repo's architecture:** Experiment 7 (p. 78–81) is the one
that maps directly onto `scripts/eclipse-capture.sh` — same body (Sony A7R III)
and same lens (Tamron 150-500mm). But the brochure's script design assumes the
computer can drive **per-frame shutter-speed changes** during totality (an HDR
loop cycling `1/2000s → 500s → 250s → 30s → 8s → 2s → 2s`, plus a separate
high-speed Baily's-beads burst at fixed `1/8000s`). PROJECT.md §2 found that
**property writes over USB are slow (~1.8 s each) and must never happen between
C2 and C3** — the whole reason this repo's architecture is "arm `Bracketing S`
in-camera beforehand, only ever call `--trigger-capture`/`--capture-image`
during totality." These two designs are incompatible as written. Reconcile
before eclipse day — see "Reconciliation needed" at the bottom.

---

## Equipment inventory (p. 41–42)

### Cameras
| Model | Scriptable | Lens | Owner | Experiment |
|---|---|---|---|---|
| Nikon D3200 | Yes | Tamron 150-600mm | Marek | Exp 1 — Polarimetry |
| Canon EOS 550D | Yes | Canon 70-200mm | Jakub | Exp 2 — Thermography |
| Canon EOS 600D | Yes | Tamron 70-210mm | Janči | Exp 2 — Thermography |
| Nikon Z50 | Yes | Nikkor DX 16-50mm | Veronika | Exp 3 — Wide HDR |
| Nikon D3100 | Yes | Tamron AF SP 70-300mm | Mišo Šu. | Exp 6 — Timelapse |
| **Sony Alpha A7R III** | **Yes** | **Tamron AF 150-500mm** | **Maťo** | **Exp 7 — Baily's beads + high-res corona** |

### Video cameras
| Model | Owner | Experiment |
|---|---|---|
| Sony FX-7 | Marek | Exp 4 — Baily's beads (video) |
| Panasonic HC-V770 | Marek | Exp 5 — Flash spectrum |

### Mounts and tripods
| Model | Notes | Experiment |
|---|---|---|
| Bresser EQ5 | Needs motor drive | Exp 2 — Thermography |
| NexStar GoTo | Needs motor drive | Exp 1 — Polarimetry |
| Manfrotto (photo) | No drive | Exp 3 — Wide HDR |
| Celestron EQ1 I. | Motor drive recommended | Exp 4 — Baily's beads |
| Celestron EQ1 II. | Motor drive recommended | Exp 5 — Flash spectrum |
| Hama tripod | No drive | Exp 6 — Timelapse |
| Manfrotto + SWSA (SkyWatcher Star Adventurer) | Motor drive recommended | **Exp 7** |
| Plain tripod | No drive | General nature shots |

### Accessories
| Item | Used for |
|---|---|
| Linear polarizing filters (3×) | Exp 1 — Polarimetry |
| Diffraction grating (transmission, ~100–200 lines/mm, e.g. Star Analyser 100) | Exp 5 — Flash spectrum |
| AstroSolar filter film | Any experiment (solar filter) |
| SkyWatcher Star Adventurer | Exp 7 — mount add-on |
| Teleconverter | (unassigned) |
| Light meter ("Jasomer") | (unassigned) |

---

## Experiment summary table (p. 42)

| # | Experiment | Camera | Lens | Mount |
|---|---|---|---|---|
| 1 | Polarimetry (K-corona) | Nikon D3200 | Tamron 150-600mm | NexStar GoTo |
| 2 | Multispectral thermography | Canon 600D / Canon 550D | Tamron 70-210mm / Canon 70-200mm | Bresser EQ5 (both, on lane 1) |
| 3 | Wide-angle HDR corona | Nikon Z50 | Nikkor DX 16-50mm | Manfrotto |
| 4 | Baily's beads (video) | Sony FX7 | Integrated | Celestron EQ1 I. |
| 5 | Flash spectrum | Panasonic HC-V770 | Integrated | Celestron EQ1 II. |
| 6 | Timelapse | Nikon D3100 | Tamron AF SP 70-300mm | Hama |
| 7 | Baily's beads + high-res corona structure | **Sony αA7R III** | **Tamron AF 150-500mm** | Manfrotto + SWSA |

---

## Experiment 1: K-corona polarimetry (p. 43–47)

**Goal:** Separate the polarized K-corona (electron-scattered light — reveals
electron density and magnetic-field geometry) from the unpolarized F-corona
(dust-scattered light) via Stokes-parameter imaging at four filter angles.

**Gear:** Nikon D3200, Tamron 150-600mm (set to 600mm), NexStar GoTo mount,
linear polarizing filter in a 3D-printed ring with click-stops at 0°, 45°, 90°, 135°.

**Settings:** `f/8, ISO 200, 600mm focal length`

**Exposure ladder per angle** (script fires this identical series at each of the
4 filter angles):
| # | Shutter | Target |
|---|---|---|
| 1 | 1/2000s | Inner corona, prominences |
| 2 | 1/1000s | Inner corona |
| 3 | 1/500s | Mid corona |
| 4 | 1/250s | Mid corona |
| 5 | 1/125s | Mid/outer boundary |
| 6 | 1/60s | Outer corona |
| 7 | 1/30s | Outer corona |
| 8 | 1/15s | Farthest streamers |

**Timeline:** T1–T2 polar-align + focus; T2 remove filter; T2+5s run 0° series
(exposure bracket 1/2000s→1s, 1EV steps); T2+25s rotate to 45°, repeat; T2+45s →
90°; T2+65s → 135°; T2+85s repeat best-performing series until end of totality;
T3 refit solar filter.

**Processing:** Dark/flat calibration, registration on solar disk, Stokes params
`I = ½(I₀+I₉₀+I₄₅+I₁₃₅)`, `Q = I₀−I₉₀`, `U = I₄₅−I₁₃₅`, then `pB = √(Q²+U²)`,
`p = pB/I`, `α = ½·atan2(U,Q)`. Use Python/numpy or MATLAB for full-matrix ops.

---

## Experiment 2: Multispectral thermography (p. 47–55)

**Goal:** Map coronal temperature (1–3 million K) via emission-line ratio of
Fe XIV (530.3nm, green) vs Fe X (637.4nm, red), using the camera's native Bayer
RGB mask as three simultaneous narrowband channels (no external filter wheel).

**Gear (two parallel rigs, same mount lane):**
- Rig A: Canon 600D, Tamron 70-210mm, Bresser EQ5 (lane 1), red filter in 3D ring
- Rig B: Canon 550D, Canon 70-200mm, Bresser EQ5 (lane 1), green filter in 3D ring

**Settings:** `f/5.6 (or per lens), ISO 400`, RAW only (.CR2/.NEF), white balance
locked to Daylight/Sun.

**Atmosphere correction:** at 10° altitude, add +1.5 to +2 EV over theoretical
zenith values.

**Exposure ladder** (looped continuously from T2+2s to T3−2s):
| Label | Shutter | Target |
|---|---|---|
| Fast 1 | 1/350s | Inner corona, brightest prominences |
| Fast 2 | 1/180s | Low corona |
| Mid 1 | 1/90s | Mid corona, streamer bases |
| Mid 2 | 1/45s | Mid corona |
| Slow 1 | 1/20s | Outer corona |
| Slow 2 | 1/10s | Far corona, wave structures |

**Timeline:** T2+2s→T3−2s continuous HDR loop (no filters); T3+10s refit solar
filter immediately; T4+300s shoot master flats/darks.

**Processing (SiriL):** stack darks/biases/flats → calibrate lights → register on
solar/lunar disk → HDR-merge (32-bit, additive-with-scaling normalization) →
decompose Bayer RGB → PixelMath ratio `(G × 1.3) / R` (1.3 = atmospheric
extinction coefficient k) → visualize as false-color temperature map in GIMP
(blue-black = ~1M K, orange/red = mid, yellow/white = 2–3M K) → separately build
an atmosphere-corrected true-color RGB composite (R=R, G=G×1.3, B=B×1.7).

---

## Experiment 3: Wide-angle HDR corona (p. 56–59)

**Goal:** Documentary/aesthetic HDR capturing the full ~20 EV dynamic range from
dark landscape to inner corona in one frame, at low altitude (10°) with horizon
and sky context.

**Gear:** Nikon Z50, Nikkor DX 16-50mm at 16mm (≈24mm equiv.), stable photo tripod.

**Settings:** `f/5.6, ISO 200, 16mm`. Orient camera landscape; put horizon in the
bottom quarter of the frame.

**Exposure ladder** (looped from T2 to T3):
| # | Shutter | Target |
|---|---|---|
| 1 | 1/2000s | Inner corona |
| 2 | 1/500s | Mid corona |
| 3 | 1/125s | Outer corona |
| 4 | 1/30s | Stars/bright planets near horizon |
| 5 | 1/8s | Horizon and sky |
| 6 | 1/2s | Landscape in shadow |
| 7 | 2s | Deep foreground detail |

Keep shooting a little after totality for the "purple light" glow.

**Processing:** RAW only, lens profile correction (Nikkor Z DX 16-50mm) for
vignette/distortion, sub-pixel align (Photoshop Auto-Align / Photomatix), HDR
Merge with low de-ghosting strength (preserve faint streamers), tone-map
(lift shadows, compress highlights, gentle S-curve, boost vibrance), 16-bit TIFF
export.

---

## Experiment 4: Baily's beads — video (p. 60–64)

**Goal:** High-speed record of the last/first fragments of photosphere shining
through lunar valleys at C2/C3, providing a precise time reference for
Experiment 5's flash-spectrum correlation.

**Gear:** Sony FX7 (3-CCD), Celestron EQ1 I. tripod, AstroSolar filter, sun shade.
Low altitude (5°) — expect strong reddening and ~11 airmasses.

**Settings:**
- Format: HDV 1080i (50 interlaced fields/s)
- Shutter: manual, **1/1000s**
- Iris: manual, **f/5.6–f/8.0**
- Built-in camera ND filters: **OFF** (adjust exposure via iris only, since the
  AstroSolar filter is already dense — ND5.0)
- Gain: fixed **0 dB**
- White balance: Outdoor/Sun or manual 5600K — do not change mid-eclipse
- Focus: **manual**, focus during partial phase ~20 min before totality on solar
  edge/sunspots, then lock (tape ring); do not rely on "Infinite" preset
- Stabilization: **SteadyShot OFF**

**Timeline:**
| Time | Action |
|---|---|
| T2−10:00 | Manual focus to infinity, SteadyShot off, filter on |
| T2−05:00 | Lock in shutter 1/1000s, gain 0dB, iris f/5.6, ND off |
| T2−02:00 | Start REC |
| T2−00:30 | Science recording: bead decay through filter |
| T2 (contact) | Remove filter the instant the last bead disappears |
| Totality | May open iris to f/1.6 for corona detail |
| T3−00:10 | Iris back to f/8.0–f/11 in prep for outgoing brightness |
| T3−00:05 | Do NOT refit filter — prepare for brightness surge |
| T3 (contact) | Record emerging beads, unfiltered |
| T3+00:03 | Refit filter or cap lens within 3s max |
| T3+01:00 | Stop REC |

**Processing:** PIPP de-interlace (Keep all frames → 50 fps, monochrome, stretch
to square pixels, no crop, TIFF out) → LiMovie aperture photometry per bead
(inner circle 20–30% larger than bead, outer annulus on clean sky for
background subtraction) → object tracking on → export CSV → find 50%-intensity
contact point in Excel → cross-check the profile against LimbProfiler
(occultations.org.nz) using GPS coords + measured contact time.

---

## Experiment 5: Flash spectrum (p. 65–71)

**Goal:** Capture the chromosphere's emission-line spectrum, visible for only a
few seconds around C2/C3 when the photosphere's continuum is blocked.

**Gear:** Panasonic HC-V770, Celestron EQ1 II. tripod, transmission diffraction
grating (~100–200 lines/mm, e.g. Star Analyser 100) mounted on the 49mm filter
thread, oriented so the spectrum spreads along the sensor's long axis.

**Settings:**
- Format: **AVCHD Progressive 1080/50p** (or MP4 1080/50p @ 28–50 Mbps) — 50 fps
  is required for 0.02s time resolution
- Mode: full manual (M/MNL)
- Shutter: **1/500–1/1000s while filtered**; at T2−0:15 as the disk nearly
  vanishes, open up to **1/250s** to catch faint emission lines
- Iris: wide open, **f/1.8–f/2.8**; Gain locked at **0 dB**
- White balance: **Sunny** preset (do not use AWB — it would fight the spectrum's
  color shift)
- Focus: **manual**, focus during partial phase on the Fraunhofer absorption
  lines' sharpness, then lock
- Stabilization: **Hybrid O.I.S. OFF**

**Timeline:**
| Time | Action |
|---|---|
| T2−10:00 | Compose spectrum (0th order at frame edge, 1st order across display), filter on |
| T2−05:00 | Lock 1080/50p, MF, WB Sunny, gain 0dB, shutter 1/1000s |
| T2−02:00 | Start REC |
| T2−00:30 | **Critical:** remove filter, immediately set shutter to ~1/250s |
| T2−00:10 to T2 | Science recording — flash spectrum in (Fraunhofer → emission) |
| Totality | Corona-only spectrum (Fe XIV green + Fe X red); may extend shutter to 1/50s |
| T3−00:10 | Shutter back to 1/250s (or 1/500s), prep for outgoing flash |
| T3 (contact) | Record outgoing flash spectrum |
| T3+00:03 | Refit filter or cap lens, max 3s |
| T3+01:00 | Stop REC |

**Processing:** PIPP extract (progressive, full color, optional crop to spectral
band, TIFF out) → BASS Project or RSpec spectral analysis: slice/aperture tool
across the spectrum → 2-point wavelength calibration (0th order = 0Å, Hα peak =
6563Å) → identify lines via reference table below → per-frame intensity export
to Excel for a given line → chromosphere-height calc:
`thickness_km = decay_duration_s × limb_velocity_km_s` (limb velocity from
Occult4 or similar, for the exact GPS coords/time).

**Reference emission lines:**
| λ (Å) | Color | Element |
|---|---|---|
| 6563 | Red | H-α (brightest chromosphere line) |
| 5876 | Yellow | He I - D₃ (discovered at an eclipse) |
| 5184 | Green | Mg I - b₁ |
| 4861 | Blue-green | H-β |
| 4340 | Blue-violet | H-γ |
| 3968 | UV/violet | Ca II - H |
| 3934 | UV/violet | Ca II - K |

---

## Experiment 6: Eclipse timelapse (p. 71–77)

**Goal:** One composite image showing the whole ~2h eclipse progression against
the Spanish landscape, sun descending toward the western horizon.

**Gear:** Sony α100, SAL 18-250mm lens (set to **24–28mm**), Hama tripod, cable
release with 2s self-timer (mirror lockup workaround — no separate MLU on this body).

**Exposure A — partial phases (filtered):**
`M mode, ISO 100, f/8 or f/11, shutter 1/500–1/2000s` (tune on site so the solar
disk isn't blown out; background sky must read pure black).

**Exposure B — totality (unfiltered, bracketed):**
`M mode, Single Shot drive (not 2s timer — don't burn totality time), ISO 100,
f/8 (do not change — risks nudging focus/zoom)`. Manually step shutter through:
`1/1000s, 1/500s, 1/250s, 1/125s, 1/60s, 1/30s, 1/15s, 1/8s, 1/4s, 1/2s, 1s`.

**Exposure C — final landscape shot (unfiltered):** `M or A mode, 2s self-timer,
ISO 100–200, f/8`, let the meter set shutter for a well-exposed dusk landscape.

**Timeline:** every 5 min during partial phases (Exposure A, filtered) from C1;
last partial shot at T−2min; strip filter at C2, bracket through Exposure B
during totality (≥2 full passes through the ladder); refit filter the instant a
diamond-ring flash appears at C3; resume 5-min-interval Exposure A shots through
C4; final Exposure C landscape shot at dusk.

**Processing:** RawTherapee for RAW development per folder (partial/totality/
landscape — black-point + WB per folder, copy/paste settings across each
folder's sequence, export 16-bit TIFF) → GIMP layer stack (landscape bottom,
totality above it in Lighten/Screen mode, partial-phase frames stacked
chronologically above that, each in Lighten/Value-Lighten blend mode) → align
via Move tool if the tripod drifted → mask out stray cloud brightness → flatten
→ Levels/Curves polish → export JPEG 100%.

---

## Experiment 7: Baily's beads + high-resolution corona structure (p. 78–83)

**⭐ Directly relevant to this repo — same body and lens as `PROJECT.md`.**

**Goal:** Combine a high-speed Baily's-beads burst at C2/C3 with an HDR bracket
sequence of corona structure during totality, using the 42MP A7R III at 500mm.

**Gear:** Sony αA7R III, Tamron AF 150-500mm (set to max 500mm, Flex Zoom Lock
engaged), Manfrotto tripod + SkyWatcher Star Adventurer (single-axis motorized
equatorial head).

**Mount setup:** level Manfrotto tripod head via bubble level, set SWSA latitude
dial by GPS-derived latitude, compass-align polar axis to true north (away from
car/metal), set SWSA tracking-rate switch to **Solar**, mount declination bar +
counterweight, balance for zero drift in any position.

**Camera prep:**
- Lens VC (stabilization): **OFF**; body SteadyShot: **OFF**
- Manual focus via Focus Magnifier on sunspots/solar edge through the solar
  filter, then tape the focus ring
- **USB Connection menu setting: PC Remote**
- **Save destination: Slot 1 (SD) + PC simultaneously** — matches PROJECT.md's
  finding that `capturetarget=card+sdram` is the only available option
- **Drive mode: Single Shooting** — brochure explicitly says the script sends
  its own shutter commands and neither self-timer nor in-camera bracketing may
  be active. **This is the opposite of `PROJECT.md`'s `Bracketing S` architecture.**

**Fixed exposure triangle:** RAW only, **f/8** (matches PROJECT.md's Finding-13
aperture decision), **ISO 100** (PROJECT.md instead uses ISO 400 as its base).

**Exposure A — Baily's beads (unfiltered, high speed), shot tight around C2 and C3:**
- `M mode, ISO 100, f/8, shutter 1/8000s` (or 1/4000s depending on horizon
  brightness)
- Script fires the fastest possible back-to-back sequence, targeting 5–8
  frames/second over USB

**Exposure B — corona structure (unfiltered, HDR loop), shot during totality itself:**
- `M mode, ISO 100, f/8`
- Shutter cycles through: **1/2000s, 1/500s, 1/255s, 1/30s, 1/8s, 1/2s, 2s**
  (shortest → longest, then immediately restart)

**Timeline:**
| Time | Action |
|---|---|
| T−90min | Assemble hardware: level tripod, polar-align north, mount dec bar/counterweight, lens to 500mm, body attached, balance axes |
| T−60min | Fit solar filter, enable SWSA Solar tracking, locate+center sun, MF via Focus Magnifier, tape focus ring, disable stabilization, connect USB to laptop/rig |
| T−15min | Verify no drift; run script's test loop — 3 test frames through filter, confirm disk-write + exposure |
| T−30s (pre-C2) | Operator carefully pulls solar filter; hands off — script takes over from here |
| T2−10s to T2+5s | **Auto Exposure A:** script sets 1/8000s, fires burst capturing crescent collapse + diamond ring |
| T2+5s to T3−10s | **Auto Exposure B:** script cycles the 7-step HDR ladder continuously; operator only watches the monitor |
| T3−10s to T3+5s | **Auto Exposure A again:** back to 1/8000s for the emerging beads on the opposite limb |
| T3+10s | **Operator immediately refits solar filter** — unfiltered sun at 500mm can damage the shutter/sensor within seconds |

**Processing:**
1. RawTherapee: develop the 1/8000s beads burst (pick ~12 frames, pull highlight
   reconstruction, boost micro-contrast/sharpening, copy/paste settings across
   the set) → 16-bit TIFF.
2. Pick one clean, unaltered set of 7 corona exposures (one per shutter step)
   from mid-totality, develop with a neutral profile (no exposure changes,
   preserve the script's programmed ratio) → 16-bit TIFF.
3. **Luminance HDR:** load the 7 corona TIFFs (EXIF-read exposure times
   automatically), align with Hugin AM, tone-map with **Mantiuk '06** (or
   Fattal), Contrast Enhancement ≈0.1–0.3, save as 16-bit TIFF.
4. **GIMP finishing:** duplicate layer, apply High Pass filter (radius 5–8px) to
   the duplicate, blend mode Overlay/Soft Light, flatten, export as JPEG 100%.

---

## Secondary program (p. 84+, not fully extracted — outside camera-script scope)

Two ancillary non-photographic experiments run alongside the main capture:
1. **Meteorological — boundary-layer thermodynamics:** calibrated weather
   station (PT100/thermocouple + datalogger ideally), shaded temperature sensor
   at 1.5m, barometer on stable surface. Logging cadence: every 10 min from
   T−30min baseline, tightening to every 2 min from T2 to T3+10min. Watches for
   thermal lag (~5–15 min delay after C1), relative-humidity rise, and the
   "eclipse wind" pressure pulse before C2.
2. **Biophysical — plant photonastic response:** video recording of flora
   (closing flowers/leaves) reacting to the abnormally fast light drop during
   totality, compared to normal dusk dimming.

(Brochure continues to travel logistics, flights, and transfer points — not
experiment-relevant, not extracted.)

---

## Reconciliation needed before eclipse day

`scripts/eclipse-capture.sh` currently implements the **PROJECT.md architecture**
(in-camera `Bracketing S 3.0 Steps 5 Pictures`, ISO 400, base shutter `1/60`,
zero `--set-config` calls during totality, drive mode NOT Single Shooting). The
**brochure's Experiment 7** spec requires **Single Shooting** with the *script*
driving discrete per-frame shutter changes (ISO 100, f/8, a 7-step HDR ladder
plus a separate 1/8000s beads burst) during the 85s window — exactly the
per-property-write pattern PROJECT.md's Finding 4/5 showed costs ~1.8s and
multi-second jitter per write, and that Finding 3's stale-read bug makes
unsafe to verify quickly.

Before rehearsal, decide one of:
- **Keep the current `Bracketing S` architecture** (recommended by PROJECT.md's
  own findings) and treat Experiment 7's exposure *table* (not its per-frame
  `set-config` mechanism) as a target to approximate with bracket steps.
- **Adopt Experiment 7's literal per-frame-shutter design**, accepting the
  ~1.8s/write cost — likely reduces total frames per totality substantially
  and needs its own rehearsal to measure real throughput.
- **Split the difference**: use `Bracketing S` for the Exposure-B corona ladder
  (already close to a 5-frame Bracketing S span) and a fixed-shutter burst
  (no per-frame changes) for the Exposure-A Baily's-beads windows at C2/C3.
