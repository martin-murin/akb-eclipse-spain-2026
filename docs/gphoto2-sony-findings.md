# Technical report: `--trigger-capture` does not persist frames on a Sony A7R III

**Investigated 2026-08-08 → 2026-08-10.** Written up rigorously because the failure is
silent — gphoto2 reports success for every lost frame — and because several plausible
explanations turned out to be wrong.

Measured values are stated as measured. Inferences are labelled as inferences.
Anything untested is listed in §8.

---

## 1. Environment

| | |
|---|---|
| Camera | Sony ILCE-7RM3 (α7R III), firmware **3.0**, serial …3809353 |
| Lens | Tamron 150-500 mm f/5-6.7 Di III VC VXD |
| Card | Kingston 128 GB SDXC **UHS-II V60** (label 280 MB/s read) |
| Host | Ubuntu **24.04.4 LTS**, x86-64 |
| CLI | `gphoto2` **2.5.28-2build2** |
| Library | `libgphoto2` **2.5.31-2.1ubuntu1.1** (system); **2.5.34** also built from source and tested |
| USB link | **negotiated 5000M (USB 3.0)** — verified with `lsusb -t`, Bus 006, `Class=Imaging` |
| Camera USB mode | *PC Remote* |
| `Still Img. Save Dest.` | **`PC+Camera`** (the only card-inclusive option this body offers) |
| Drive mode | `Bracketing S 3.0 Steps 5 Pictures` for most tests |
| Image quality | `RAW` (uncompressed, **85.8 MB/frame** measured) |

---

## 2. Problem statement

`gphoto2 --trigger-capture` fires the shutter — audibly, and the exposure occurs —
and **exits with status 0**. The frame is **not written to the SD card**, and is not
written anywhere else. It is silently lost.

No error is emitted at any layer.

---

## 3. Verification method

This matters, because two earlier diagnoses were wrong precisely because they relied
on indirect evidence.

**Indirect methods that proved useless:**

| Method | Why it misleads |
|---|---|
| `gphoto2 --storage-info` | Returns **empty in PC Remote mode whether or not a card is present** |
| `gphoto2 -R --list-files` | Returns `There is no file in folder '/'` regardless |
| gphoto2 exit status | `0` for frames that were lost |
| gphoto2 stdout | `New file is in location /capt0000.arw` for frames that were lost |
| Camera playback screen | **Playback is disabled while tethered in PC Remote** |

**The method that works:**

1. Switch camera to `USB Connection → Mass Storage`, replug
2. Card mounts as a normal block device (`/dev/sda1`, exFAT)
3. Count and timestamp files in `DCIM/100MSDCF`
4. Parse EXIF (`DateTimeOriginal` 0x9003, `ExposureTime` 0x829A) to attribute each
   file to a specific test run

All results in §4 were obtained this way.

---

## 4. Primary result

Test runs correlated against files that actually appeared on the card.
Camera clock runs ≈2 min behind the host; attribution is by EXIF timestamp.

| Host time | Command | Invocations | Files on card |
|---|---|---:|---:|
| 20:19:35 | `--trigger-capture`, unpaced | 73 | **0** |
| 20:21:08 | `--trigger-capture`, paced 1.2 s | 5 | **0** |
| 20:49 | `--capture-image-and-download` | 6 | **12** (RAW+JPEG) ✅ |
| 21:20:33 | `--trigger-capture`, paced 1.2 s, 85 s run | 69 | **0** |
| 01:19–01:40 | `--capture-image-and-download` | ~11 | **22** ✅ |
| 22:53:54 | `--trigger-capture` via capture script | 5 | **1** |
| 03:30 | `--capture-image` | 3 | **3** ✅ |
| 03:30–03:32 | `--trigger-capture` (libgphoto2 2.5.34) | 9 | **≤1** |

**Conclusion:** `--capture-image` and `--capture-image-and-download` persist
**every** frame. `--trigger-capture` persists **essentially none** — 0 of 69 in the
single largest controlled run.

---

## 5. Root cause

**libgphoto2 issue #966** — "Sony A7rIII (ILCE-7RM3A) ptp `--trigger-capture` leaves
camera writing to memory card forever" — describes this exact camera and symptom.
Quoting the issue:

> *"The issue stems from the `ptp_getobject` function called within
> `camera_wait_for_event` in `camlibs/ptp2/library.c`. This function is necessary to
> flush the image from the camera's SDRAM to the memory card, but `--trigger-capture`
> doesn't invoke it, leaving images stuck in the buffer."*

**Mechanism:** in Sony's PC Remote mode the host is a destination, not merely a
controller. The camera holds the captured frame in SDRAM and **finalises the card
write only after the host retrieves the object.** `--capture-image` performs that
retrieval (and discards the data); `--trigger-capture` does not. The frame remains in
SDRAM and is overwritten by the next capture.

**Corollary — this is not a settings problem.** `Still Img. Save Dest.` on this body
offers only `PC Only` and `PC+Camera`; there is **no "Camera Only"**, because the
mode exists to feed a host. The transfer is intrinsic to PC Remote, not an artefact
of gphoto2. gphoto2's defect is narrower: it *starts* the transaction and never
finishes it.

### 5.1 Secondary symptom: the camera is left jammed

Also reported in #966 and reproduced here. After a sequence of `--trigger-capture`
calls, the next `--capture-image` returns:

```
ERROR: Could not capture image.
ERROR: Could not capture.
```

and succeeds only on a second attempt. **This reframes an earlier observation:** an
unpaced loop produced 73 triggers in 12.4 s (~0.17 s each), which was initially
recorded as "the camera cannot shoot that fast, so most triggers were no-ops". The
real explanation is that **the first trigger jammed the camera and every subsequent
call was rejected.** One cause, two symptoms.

---

## 6. Timing measurements

All on the real camera, uncompressed RAW unless noted.

| Operation | Measured |
|---|---|
| `--trigger-capture` | **0.15 s** (0.06–0.12 s on 2.5.34) — *frames lost* |
| `--capture-image` (RAW, 85.8 MB) | **3.05 s** (3.0–6.0 s incl. outliers) |
| `--capture-image` (JPEG Standard, ~10 MB) | **2.03 s** |
| `--capture-image-and-download` | **1.3–5.4 s** |
| `--trigger-capture --wait-event=FILEADDED` | **2.7 s** (persistence *unverified*) |
| `--set-config shutterspeed=X` alone | **1.55–2.60 s**, no read-back |
| `--set-config` + `--capture-image`, separate processes | **4.8 s** |
| `--set-config` + `--capture-image`, one process | **5.7–7.5 s** (worse) |
| trivial `--get-config` (process + USB init) | **0.12–0.13 s** |
| SD write throughput, sustained | **~87 MB/s** (69 frames, no stall, zero drift) |

### 6.1 Cost decomposition of `--capture-image`

```
~2.0 s   camera-side fixed  (shutter, processing, card write)
~1.0 s   USB transfer of the 85 MB object
~0.13 s  gphoto2 process + USB initialisation
```

Derived from the RAW-vs-JPEG comparison: a 10 MB file costs 2.03 s, an 85 MB file
3.05 s. The ~1 s delta scales with file size; the ~2 s floor does not.

**Because init is only 0.13 s, batching cannot help — and measured, it does not.**

---

## 7. Hypotheses tested and rejected

| Hypothesis | Test | Outcome |
|---|---|---|
| No SD card inserted | User inspected slot; camera shoots to card standalone | ❌ rejected — card present, works |
| Wrong `Still Img. Save Dest.` | Read in menu | ❌ already `PC+Camera`; no "Camera Only" exists |
| gphoto2 `capturetarget` wrong | `--get-config capturetarget` | ❌ already `card+sdram`; only other value is `sdram` |
| Camera PTP property `0xd222` overridable | `--set-config /main/other/d222=1` | ❌ ignored; stays `17` (card-inclusive) |
| Card filesystem visible over PTP | `--storage-info`, `-R --list-files` | ❌ always empty, card present or not |
| Newer libgphoto2 fixes it | Built **2.5.34** from source, isolated prefix | ❌ same behaviour; still jams |
| Distro has a newer package | `apt-cache policy` | ❌ 24.04 frozen at 2.5.31; candidate == installed |
| Multi-frame batching amortises cost | `--frames 10` | ❌ **fired 1 frame**, reported success |
| Batching with interval | `--frames 5 --interval 1` | ❌ 3.48 s/frame — *slower* |
| Bracketing causes the slowness | Single-shot vs bracket, `--capture-image` | ❌ 2.95 vs 3.05 s — bracket is free |
| Camera's built-in Interval Shoot | Enabled in menu | ❌ **mutually exclusive with bracket drive mode** |
| USB link speed is the bottleneck | `lsusb -t` | ❌ negotiated 5000M (USB 3.0) |
| SD card write speed is the bottleneck | 85 s run, 69 frames | ❌ ~87 MB/s sustained, zero drift |

---

## 8. Not tested / open

- **`--trigger-capture` in Single Shot drive mode**, as a strict A/B against
  bracketing. Nearly all trigger tests ran with a bracket armed. The root cause is
  drive-mode-independent and issue #966 makes no mention of bracketing, so the
  expectation is that it fails identically — **but this was not isolated.**
- **`--trigger-capture --wait-event=FILEADDED` persistence.** Timed at 2.7 s; never
  verified against the card.
- **Sony Camera Remote SDK.** Officially supports ILCE-7RM3 and ships Linux builds.
  Not evaluated. *Inference:* it drives the same PC Remote mode over the same
  protocol, so the host-retrieval requirement is likely unchanged — but unverified.
- **Compressed RAW.** Would roughly halve the ~1 s data component (~2.55 s/frame
  predicted). Not measured; rejected on quality grounds (Sony's lossy RAW artefacts
  at high-contrast edges, i.e. the lunar limb).

---

## 9. Practical resolution

**Use `--capture-image-and-download`.** The USB transfer is unavoidable, so keeping
the bytes is free, and it yields two copies (laptop + card) plus immediate
verification without a card reader.

For the 75 s capture window this gives **~4–5 complete 5-frame ladders**.

The only route to full native speed is to remove the host entirely — a wired or
Bluetooth remote release, where the camera is not in PC Remote mode and no transfer
occurs. Sony's own Bluetooth remote protocol is supported by this body (firmware ≥3),
but the available open-source Android client (α-Remote) implements **manual button
presses only — no intervalometer** — so it cannot drive an unattended sequence.

---

## 10. Lessons for anyone reproducing this

1. **Exit status 0 and a printed filename do not mean a frame was saved.**
2. **`--storage-info` / `--list-files` are not evidence** on Sony in PC Remote mode.
3. **Camera playback is disabled while tethered** — checking it proves nothing.
4. **The only reliable check is Mass Storage mode plus a file count**, ideally with
   EXIF timestamps to attribute files to runs.
5. A read-back that does not change is **not** evidence a write was refused; it may
   be clamped, stale, or invisible. Three wrong conclusions here came from that.
