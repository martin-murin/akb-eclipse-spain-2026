# Experiment 3 — Wide-angle HDR corona (Nikon Z50): USB tethering feasibility

**Tested 2026-08-10.** Bench test, camera on the desk, lens pointed at the room.
Goal: establish whether the brochure's Exp-3 7-step exposure ladder (p. 56–59)
can be driven over USB by gphoto2 inside totality.

**Result: yes, comfortably. 8.2 s per complete 7-step ladder, every frame
persisted, every shutter speed verified in EXIF.**

This is a fundamentally better outcome than the Sony A7R III result in
`docs/gphoto2-sony-findings.md` — the Nikon does not have the SDRAM/host-retrieval
defect, and its card is readable over PTP, so verification is trivial.

---

## 1. Environment

| | |
|---|---|
| Camera | Nikon **Z 50**, firmware **V2.50**, serial …06091622 |
| Lens | Nikkor DX 16-50mm (sat at **20.5 mm** during the test) |
| Card | 128 GB in Slot 1, 116 GB free (2409 images) |
| Host | Linux 7.0.0-29-generic, x86-64 |
| Env | conda env **`astro`** |
| CLI | `gphoto2` **2.5.32**, built from source into `$CONDA_PREFIX` |
| Library | `libgphoto2` **2.5.33** / `libgphoto2_port` 0.12.2 (conda-forge) |
| USB link | **480M (USB 2.0)** — the Z50 has no USB 3; this is the ceiling |
| Battery | 100% |

### 1.1 Install (reproducible)

conda-forge ships `libgphoto2` but **not** the `gphoto2` CLI, so the CLI was
built from source against the conda library:

```bash
conda install -n astro -c conda-forge python=3.12 libgphoto2 libusb popt pkg-config
conda activate astro
curl -LO https://github.com/gphoto/gphoto2/releases/download/v2.5.32/gphoto2-2.5.32.tar.xz
tar xf gphoto2-2.5.32.tar.xz && cd gphoto2-2.5.32
PKG_CONFIG_PATH="$CONDA_PREFIX/lib/pkgconfig" ./configure --prefix="$CONDA_PREFIX" --disable-nls
make -j4 && make install
```

`ptp2.so` is present in the conda camlibs, which is all the Z50 needs.

---

## 2. Primary result — the ladder runs in 8.2 s

Brochure ladder, driven as `--set-config shutterspeed=X --trigger-capture`
in a **single gphoto2 process per frame**. 3 consecutive passes, unpaced:

| Step | Target | Config value | Pass 1 | Pass 2 | Pass 3 |
|---|---|---|---:|---:|---:|
| 1 | 1/2000s | `0.0005s` | 1.35 s | 0.68 s | 0.67 s |
| 2 | 1/500s | `0.0020s` | 0.65 s | 0.80 s | 0.75 s |
| 3 | 1/125s | `0.0080s` | 0.83 s | 0.84 s | 0.79 s |
| 4 | 1/30s | `0.0333s` | 0.71 s | 0.69 s | 0.73 s |
| 5 | 1/8s | `0.1250s` | 0.80 s | 0.82 s | 0.99 s |
| 6 | 1/2s | `0.5000s` | 1.30 s | 1.28 s | 1.28 s |
| 7 | 2s | `2.0000s` | 2.76 s | 2.89 s | 2.75 s |
| | **ladder total** | | **8.4 s** | **8.0 s** | **7.96 s** |

**24.64 s for 21 frames = 1.17 s/frame average.**

Frames written to card: **42 objects for 21 shots** (NEF+JPEG, so 2 files each) —
a perfect 21/21. Nothing was silently lost.

The first invocation of a session costs ~0.6 s extra (USB init). After that the
per-frame cost is essentially `max(exposure time, ~0.7 s)` — i.e. for every step
faster than ~1/2s the camera, not the ladder logic, is the floor.

### 2.1 Budget for totality

At 8.2 s/ladder, an ~85 s totality gives **~10 complete ladders**; a ~105 s
totality gives ~12. Compare the Sony's ~4–5 ladders. There is enough headroom to
spend time elsewhere (e.g. a longer dwell on the 2 s step for the purple-light
phase after C3).

### 2.2 EXIF verification (the only proof that counts)

Pass 3 (`_DSC3606`–`_DSC3612`) read back off the card:

| File | ExposureTime | FNumber | ISO | ExposureProgram | Bias |
|---|---|---|---|---|---|
| _DSC3606 | **1/2000 sec** | f/5.6 | 200 | Manual | 0.00 EV |
| _DSC3607 | **1/500 sec** | f/5.6 | 200 | Manual | 0.00 EV |
| _DSC3608 | **1/125 sec** | f/5.6 | 200 | Manual | 0.00 EV |
| _DSC3609 | **1/30 sec** | f/5.6 | 200 | Manual | 0.00 EV |
| _DSC3610 | **1/8 sec** | f/5.6 | 200 | Manual | 0.00 EV |
| _DSC3611 | **1/2 sec** | f/5.6 | 200 | Manual | 0.00 EV |
| _DSC3612 | **2 sec** | f/5.6 | 200 | Manual | 0.00 EV |

Exactly the brochure's ladder, in order, at the brochure's `f/5.6, ISO 200`.

---

## 3. Method comparison

| Method | Time/frame | Persists to card? | Notes |
|---|---:|---|---|
| `--trigger-capture` (capturetarget=Memory card) | **~1.2 s** | ✅ **5/5, 21/21** | **Use this.** |
| `--set-config shutterspeed=X --trigger-capture` | **~0.7–2.8 s** | ✅ 21/21 | One process; set-config is nearly free |
| `--capture-image-and-download` | 11.4 s | ✅ but **deletes card copy** | Too slow; see §4.1 |
| `--capture-image-and-download --keep` | 14.0 s | ✅ card copy retained | Slower still |

**`--set-config` is cheap on the Z50.** The Sony measured 1.55–2.60 s per property
write, which is what forced that camera into an in-camera-bracketing architecture.
Here, folding the shutter change into the capture process costs roughly nothing —
a 1/125s frame with a shutter change still completes in 0.79–0.84 s. **Experiment 3
can therefore use the brochure's literal per-frame design**, with no need for the
`Bracketing S` workaround PROJECT.md adopted for the Sony.

---

## 4. Footguns found

### 4.1 `capturetarget` defaults to `Internal RAM`

Out of the box the Z50 reported:

```
/main/settings/capturetarget   Current: Internal RAM   (choices: Internal RAM, Memory card)
```

With `Internal RAM`, captures do not reach the card. **Every session must run:**

```bash
gphoto2 --set-config capturetarget="Memory card"
```

*Not yet verified: whether this survives a camera power-cycle or USB replug.*
Assume it does not; the preflight script must set it unconditionally and read it back.

### 4.2 `--capture-image-and-download` deletes the frame from the card

Default behaviour, observed directly:

```
Saving file as test-...JPG
Deleting file /store_00010001/DCIM/349ROLL_/_DSC3586.JPG on the camera
```

The card copy is the backup that matters on eclipse day. If the download path is
ever used, **`--keep` is mandatory** (verified: with `--keep`, card delta = +2 and
the log says `Keeping file …`). Since we are using `--trigger-capture` this should
not arise, but any offload tooling must not inherit the default.

### 4.3 `gvfsd-gphoto2` steals the USB interface

The desktop auto-mounter claims the camera the moment it appears, producing:

```
Could not claim interface 0 (Device or resource busy)
```

It respawns on demand, so a one-off kill is not enough. Every script must start with:

```bash
pkill -f gvfsd-gphoto2; sleep 1
```

(`ladder-test.sh` already does this.) For eclipse day, consider masking it outright:
`systemctl --user mask gvfs-gphoto2-volume-monitor.service`.

### 4.4 `focusmode` is read-only over PTP

```
/main/capturesettings/focusmode   Current: AF-A   Readonly: 1
```

The brochure needs manual focus at infinity. **This cannot be set from the host —
it must be set on the camera body and taped**, and belongs on the physical
pre-totality checklist, not in a script. Same for `expprogram` (`Current: M`,
`Readonly: 1`) — already correct, but host-unsettable, so verify it on the body.

### 4.5 Image quality is `NEF+Normal`, brochure says RAW only

```
/main/capturesettings/imagequality   Current: NEF+Normal
  choices: JPEG Basic, JPEG Normal, JPEG Fine, NEF (Raw), NEF+Basic, NEF+Normal, NEF+Fine
```

Every shot currently writes two files (~24 MB NEF + ~3.5 MB JPEG). Setting
`NEF (Raw)` matches the brochure and cuts card writes by ~13%. Not yet measured
whether it improves the per-frame time — the ladder is exposure-bound, not
write-bound, so probably not, but it is worth one A/B before the rehearsal.

### 4.6 🔴 HOST BUG — `date +%s%3N` returns nanoseconds, breaking every timing loop

**Not a camera problem, and the most dangerous thing found today.**

This box now ships **uutils coreutils 0.8.0** (`/usr/bin/date -> ../lib/cargo/bin/coreutils/date`),
a Rust reimplementation that **silently ignores `date`'s `%3N` width modifier** and
returns full nanoseconds instead:

```
$ date +%s%3N
1786370944457837679          # 19 digits — wanted 13 (epoch ms)
```

Consequence, measured:

```
T0=$(date +%s%3N); END=$(( T0 + 75 * 1000 ))
while (( $(date +%s%3N) < END )); do ... done
  ->  loop ran 0 iterations in 0s of wall time (intended 75 s)
```

Because the nanosecond field advances ~1e9 per second, adding `75*1000` buys ~75 µs.
**The loop exits immediately, having fired nothing, and the script reports success.**

**This affects `scripts/eclipse-capture.sh` — the Sony/Exp-7 totality script.** It uses
`date +%s%3N` for `T0`, `END`, the whole `while` loop and every frame timestamp
(lines 76-77, 165, 170, 196-197, 204-209). Run on this machine today it would fire
**zero frames during totality**.

It clearly worked before: `logs/capture-20260809-230330.log` shows correct `.649`
millisecond stamps and a real `DONE in 75.9s` / 61 frames. So GNU coreutils was in
place then and the system has changed under the script since — which is exactly why
this must be re-checked on the eclipse-day machine rather than assumed.

**Fix (portable across GNU and uutils — truncate `%N` instead of asking for width):**

```bash
now() { local t; t="$(date +%s%N)"; printf '%s' "${t:0:13}"; }   # epoch ms
ts()  { local t; t="$(date '+%H:%M:%S.%N')"; printf '%s' "${t:0:12}"; }
```

`exp3-capture.sh` uses this form and **asserts at startup** that it yields 13 digits,
refusing to run otherwise. `exp3-preflight.sh` checks it and warns about
`eclipse-capture.sh`. **`scripts/eclipse-capture.sh` has NOT been changed** — that is
the Exp-7 script and the fix is the owner's call.

### 4.7 Focal length was 20.5 mm, brochure specifies 16 mm

Operator task on the day (zoom ring to the 16 mm stop, then tape). Worth asserting
in preflight: EXIF `FocalLength` should read 16 mm, and `FocalLengthIn35mmFilm` 24 mm.

---

## 5. Differences from the Sony findings

| | Sony A7R III | **Nikon Z50** |
|---|---|---|
| `--trigger-capture` persistence | **0 of 69** — silently lost | **21 of 21** ✅ |
| Card visible over PTP | ❌ `--list-files` always empty | ✅ full DCIM listing |
| Verification method | Requires Mass Storage replug | `--list-files` + `--show-exif`, live |
| `--set-config` cost | 1.55–2.60 s | **~0 s** folded into capture |
| Per-frame (no download) | n/a (lost) | **~0.7–1.2 s** |
| Architecture forced | In-camera `Bracketing S` | **Per-frame host control works** |

Lesson 1 from the Sony report ("exit status 0 does not mean a frame was saved")
still governed this test — every claim above is backed by a card file count and,
for the ladder, by EXIF. It just happens that on this body the optimistic reading
was also the true one.

---

## 5a. Capture script — validated end to end

`exp3-capture.sh` implements a **corona-weighted** shape rather than the brochure's
flat 7-step loop. Steps 5-7 (1/8, 1/2, 2 s) expose the landscape, which barely changes
across 85 s; looping all seven would spend ~55% of totality re-shooting it. Instead:

- a **complete 7-step ladder** at the open, at **mid-totality** (max eclipse — darkest
  sky, and the frame most likely to be the keeper), and at the close — three fully
  mergeable HDR sets
- the **fast corona steps (1-4, 2.95 s)** looped in the gaps
- for an 80 s window: **3 full ladders + ~19 fast passes ≈ 97 frames**
- `-f` shoots the literal brochure loop instead

Started by **operator ENTER at C2** (`-a HH:MM:SS` also supported). There is no solar
filter at 16 mm, so nobody has to touch the camera — the keypress is the only human act.

The body is **pinned by model name** at arm time, not by a hard-coded port, because
this rig shares a laptop with the Sony (Exp 7) and USB device numbers change on replug.
Exp 3 moves almost no data over USB (trigger only), so it should not contend with the
Sony's 85 MB/frame reads.

**Bench validation, 25 s window (2026-08-10):**

| | |
|---|---|
| Frames fired | **26, 0 failed** |
| Wall clock | 26.25 s (1.25 s overshoot — the closing ladder runs to completion) |
| Card delta | **+52 objects** = 26 × (NEF+JPG) — every frame persisted |
| Phase logic | opening FULL → 3 fast passes → closing FULL ✅ |
| Mid ladder | correctly **skipped** — 25 s left no room for it |
| Closing ladder EXIF | 1/2000, 1/500, 1/125, 1/30, 1/8, 1/2, 2 s ✅ |

The ~1.3 s overshoot is by design (a ladder in progress is never cut off). At the
default `-d 80` the run ends ~81.5 s after C2, still ~3.5 s inside an 85 s totality.

`exp3-preflight.sh` checks the host clock, gvfs, camera pinning, the body-only settings
(`expprogram`, `focusmode`), the USB-settable exposure triangle, battery and card space,
then prints the capture plan. Current status on the bench: **12 passed, 0 failed, READY**.

---

## 6. Not tested / open

- **Persistence of `capturetarget` across power-cycle / replug** (§4.1).
- **`NEF (Raw)` only vs `NEF+Normal`** timing A/B (§4.5).
- **Sustained thermal/buffer behaviour** — longest run here was 21 frames over
  25 s. A full-totality rehearsal (~10 ladders, ~70 frames, ~1.7 GB) has not been
  done; the card buffer could stall on a longer run.
- **Battery drain while tethered** over a 2-hour eclipse (started and ended at 100%
  in this short test).
- **Behaviour with the lens actually at 16 mm and focused at infinity in MF** —
  all test frames were AF-A on a room interior.
- **Cable strain relief / replug recovery** — what the script does if USB drops
  mid-totality is unspecified.

---

## 7. Files

- **`exp3-capture.sh`** — the totality capture script (`-h` for options)
- **`exp3-preflight.sh`** — run before every rehearsal and on the day
- `ladder-test.sh` — the throughput harness (`./ladder-test.sh <passes>`)
- `logs/ladder-20260810-153525.log` — the 3-pass run above
- `config/z50-all-config.txt` — full `--list-all-config` dump (384 settable paths)
- `captures/` — test frames pulled to disk (gitignored)

Test frames `_DSC3586`–`_DSC3613` are still on the card and should be cleared
before eclipse day.
