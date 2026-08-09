# Test Plan — 4 days to totality

Ordered by value. Do them in order; each unblocks the next.

## T-4 — BLOCKER FIRST: make frames actually persist

**~100 triggered frames vanished on 2026-08-08.** Nothing below matters until this
is fixed and verified. See PROJECT.md section 0.

Card is confirmed present and working (Kingston 128 GB UHS-II V60; the camera
shoots to it fine standalone). The failure is specific to USB-triggered capture.

1. **Unplug the USB cable.** Sony locks PC Remote Settings while actively tethered
   — that is the likeliest reason the menu item is greyed out.
2. With USB disconnected: **Setup -> USB -> USB Connection -> `PC Remote`**, then
   **PC Remote Settings -> Still Img. Save Dest. -> `Camera Only`**. It should now
   be editable. Also confirm "Release without Card" is DISABLED.
3. Reconnect USB and confirm the setting stuck.
4. `for i in 1 2 3 4 5; do gphoto2 --trigger-capture; done`
5. **Look at the camera's playback and COUNT.** Five new frames, or it is still
   broken. This is the only test that settles it — do not infer it from
   `--storage-info`, which has been misleading twice.
6. Only then re-run the 85 s stress test and count what persisted.

**Do not spend more than one session on this.** The standalone path (wired remote
release / in-camera intervalometer) is already proven to write to the card, and the
laptop contributes nothing during totality except a trigger every 1.2 s.
See PROJECT.md section 0.

## T-4 (also) — Bench: unblock the dials

Everything below happens indoors, camera on the desk.

1. **Turn the mode dial to `M`.** Then:
   ```bash
   gphoto2 --get-config expprogram          # expect: Current: M
   gphoto2 --set-config shutterspeed=1/1000
   gphoto2 --get-config shutterspeed        # expect: Current: 1/1000  (it stuck!)
   ```
   If shutter now sticks, Finding 1 is confirmed and closed.

2. **Turn the drive dial to bracketing (BRK C).** Set step/count in the camera menu
   (start with 1.0 EV × 9, and try 3.0 EV × 5). Then:
   ```bash
   gphoto2 --get-config capturemode         # expect: Current: Bracketing C ...
   ```

3. **Does one trigger fire the whole ladder?**
   ```bash
   gphoto2 --trigger-capture                # listen: 1 click or 9?
   ```
   This is *the* critical unknown. If one trigger only fires one frame, the whole
   architecture in PROJECT.md §2 needs rethinking — the fallback is holding the
   shutter via `--set-config /main/actions/capture=1`, or a physical intervalometer.

4. **Time a full bracket cycle** — how many fit in 85 s?
   ```bash
   time (for i in $(seq 1 10); do gphoto2 --trigger-capture; done)
   ```
   Record: frames written, wall time, whether the buffer stalled. Log to `logs/`.

5. **Menu settings that PTP cannot reach** — set by hand, verify by eye:
   - Long Exposure NR → **OFF** (critical: doubles every ≥1 s exposure)
     **Quick empirical test:** shoot one 30 s frame and time it. ~35 s total = off.
     ~65 s = on. (Verified off on 2026-08-09.)
   - High ISO NR → **OFF**
   - Silent/electronic shutter → decide (silent avoids vibration; may limit bracketing)
   - Image quality → **RAW** (or RAW+JPEG for field previews)

## T-3 — Dress rehearsal on the setting sun

**The single highest-value test available.** Same time of day, same low sun
altitude, same rig, same script. Nothing else validates the extinction guess.

- Set up the mount and lens exactly as planned, aimed west near sunset.
- **With a solar filter on**, shoot the sun at ~3–5° altitude.
- Run the real bracket ladder. Bring the RAWs home and check the histograms:
  does the ladder actually span from clipped-highlight to noise-floor?
- Calibrate the extinction correction: how many stops darker is the low sun than
  the standard tables predict? Feed the answer back into PROJECT.md §4.
- Practice the **filter-off transition** — this is a manual step under time
  pressure and it must be muscle memory.

## T-2 — Full timing dry run

- Simulate the whole sequence against a stopwatch: filter off → start script →
  85 s of triggering → filter on. No camera changes, just the choreography.
- Verify polar alignment plan. **Align the night before if at all possible** —
  there will be no stars when you need them at sunset.
- Confirm the western horizon is genuinely clear from the actual site.
- Card: format fresh, confirm free space for ~300 RAWs (~25 GB). Battery: fresh.

## T-1 — Freeze

- **Freeze the script.** Copy it to a separate `live/` directory. No edits after this.
- Print the checklist on paper. Phone batteries die, laptops sleep.
- Pack: spare battery, spare card, headlamp (red), tape for the focus ring,
  solar filter, and the printed contact times.

## Eclipse day — 12 Aug 2026

- Arrive early. Set up in daylight.
- Focus on the solar limb through the filter using `focusmagnify`, then **tape the
  focus ring**.
- Verify `batterylevel`, free space, and that a test trigger writes a file.
- **At C2: filter OFF, start the script.** Then look up — the script has it.
- **At C3: filter ON immediately.** Never look at the re-emerging sun unfiltered.

---

## Safety — non-negotiable

The sun is only safe to view and image **unfiltered during totality itself**.
Before C2 and after C3, a certified solar filter must be on the lens, and eyes
must be protected. An unfiltered 500 mm lens pointed at even a sliver of
photosphere will destroy the sensor in seconds and will cause permanent eye
injury through a viewfinder. Use live view, never the optical path, when the
filter is off-and-on.
