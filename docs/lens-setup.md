# Lens Setup — Tamron 150-500mm f/5-6.7 Di III VC VXD

**None of these switches are visible over USB** (0 matches in the full gphoto2
config dump). They cannot be scripted, checked, or recovered remotely — they are
set by hand and verified by eye. Get them wrong and the software cannot tell you.

## Variable aperture = a free focal-length check

The 150-500 mm is **f/5 at 150 mm and f/6.7 at 500 mm**. The maximum aperture
narrows as you zoom, so the apertures the camera *offers* tell you where the zoom is:

| focal length | widest available |
|---|---|
| 150 mm | **f/5** |
| ~300 mm | ~f/6.3 |
| **500 mm** | **f/6.7** |

**→ If `f/5` is selectable, you are NOT at 500 mm.** Try dialling wider than f/6.7:
if it moves, the zoom has crept. Stopping *down* (f/8, f/11 …) works at every focal
length, which is why f/8 is always available.

This also explains apertures appearing to change on their own during testing —
`f/7.1`, `f/6.7`, `f/6.3` were the zoom moving, not the camera misbehaving.

## The three switches

| Switch | Set to | Why |
|---|---|---|
| **VC ON/OFF** | **OFF** | See below — this one genuinely matters |
| **VC Mode 1/2/3** | irrelevant once VC is OFF | Mode 1 = general, 2 = panning, 3 = capture-priority |
| **AF / MF** | **MF** | The lens switch is authoritative, not the camera setting |
| **Focus limiter** | **∞–15m** | Sun is at infinity; restricting the range gives finer control |

## VC must be OFF

Vibration Compensation is Tamron's image stabiliser. On a tripod or tracked EQ
mount it does **harm, not good**:

- It hunts for motion that isn't there and can inject slow low-frequency drift —
  the stabiliser fighting a stationary target.
- It **shifts framing slightly between frames**, which is exactly what breaks an
  HDR merge. Every frame in a ladder must land on the same pixels.
- It draws battery continuously, and battery is already tight.

This is standard practice for all tripod astrophotography, not a Tamron quirk.
**Turn it off and leave it off.**

## AF → MF, and what focus-by-wire means for you

`focusmode=Manual` is already set over USB, but **the physical switch is the one
that counts.** Set it to **MF**.

The 150-500 Di III VC VXD is **focus-by-wire** — the focus ring is an electronic
encoder, not mechanically coupled to the optics. Two consequences that matter:

1. **Taping the focus ring is less protective than on a mechanical lens.** It stops
   accidental knocks, but focus is held electronically, not by friction.
2. **⚠️ Focus can shift or reset when the lens loses power** — camera sleep, battery
   swap, power cycle. On eclipse day this is a live risk: if the camera sleeps
   between your setup and C2, you may lose focus without any visible warning.

**→ Disable camera auto-sleep/power-save before the event, and re-verify focus in
magnified live view within a few minutes of C2.**

## Focus limiter → ∞–15m

The Sun is at infinity, so the near range is dead weight. Restricting it:
- prevents any AF hunt through the close range if AF is ever engaged by accident;
- on a focus-by-wire lens, **the same ring rotation now covers a smaller distance
  range**, giving finer control exactly where you need it.

Use `FULL` only if you also intend to shoot something closer — you don't.

## ⚠️ Infinity is NOT at the hard stop

Modern lenses, this one included, focus **past** infinity to allow for thermal
expansion. **Racking the ring to the end stop leaves you out of focus.** At 500 mm
on a 42 MP sensor the depth of focus is tiny; being slightly past infinity is
plainly visible as a soft corona.

**Focus properly:**
1. Solar filter ON. Point at the Sun.
2. `gphoto2 --set-config /main/actions/focusmagnify=1` (plus `focusmagnifyup/down/
   left/right`) to magnify live view.
3. Focus on the **limb of the solar disk** — the sharpest available edge. Or, if
   the sky is dark enough, on a bright star.
4. Tape the ring, and note the position.

**Temperature drift:** focus shifts as the lens cools, and you are shooting into a
sunset — the temperature will be dropping through the whole partial phase.
**Re-check focus during the partial phase, as late as you safely can before C2.**

## Remote focus — use `scripts/focus-assist.sh`

**Tested 2026-08-08 with the lens switch on MF:** `manualfocus` (−7…+7) and all
`focusmagnify*` actions accept commands **without error**. What is still unproven
is whether the optics actually move — gphoto2 cannot see the image, so it cannot
tell you. **You confirm that on the camera screen the first time you run it.**

That split is the whole point:

| | |
|---|---|
| **The script does** | drive the focus motor, toggle and pan magnified live view, fire test frames |
| **You do** | watch the screen and judge sharpness |

This is **better than turning the ring by hand** — nobody touches the rig, so there
is no vibration and nothing gets nudged out of alignment.

```bash
./scripts/focus-assist.sh
   + / -   nudge far / near (step 1)      F / N   step 5
   m       toggle magnified live view     wasd    pan
   t       test frame -> downloaded for a pixel-level check
   q       quit
```

Do **not** call any focus action during totality.

## Pre-flight lens check (by eye — nothing here is scriptable)

```
[ ] VC .................. OFF
[ ] AF/MF ............... MF
[ ] Focus limiter ....... ∞–15m
[ ] Zoom ................ 500 mm, and taped if the barrel creeps
[ ] Focus ............... set on the limb, NOT at the hard stop, taped
[ ] Camera auto-sleep ... DISABLED (focus-by-wire can reset on power cycle)
```
