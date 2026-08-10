# Bluetooth remote — full reset and pairing sequence

**The critical fact:** the camera keeps its *own* registry of paired remote
commanders, separate from the operating system's Bluetooth bond. All of BlueZ can
say `Paired: yes / Bonded: yes / Trusted: yes` while the camera still ignores every
command — because *it* never registered us.

Symptom of that state: **writes succeed, zero status notifications, no shutter.**

The camera shows a confirmation prompt during pairing, **and it must be accepted on
the camera within a few seconds.** If it times out (or you were at the laptop
instead of the camera), the OS bond completes and the camera's side does not.

---

## Four layers, all must be green

| Layer | What it means | How to check |
|---|---|---|
| 1. adapter | laptop radio is up | `bluetoothctl list`, `rfkill list bluetooth` |
| 2. advertising | camera is broadcasting | BLE scan finds `M-A7R3` |
| 3. OS bond | BlueZ paired/bonded/trusted | `bluetoothctl info <addr>` |
| 4. **camera accept** | camera registered us as a remote | **status notification arrives on shutter** |

Layers 1–3 lie. **Only layer 4 is proof.** Check it with:

```bash
~/miniconda3/envs/astro/bin/python scripts/ble-doctor.py --fire
```

---

## Full reset sequence

Do these **in order**. Steps 4–6 need you standing at the camera.

### 1. Clear the laptop's bond
```bash
bluetoothctl remove 74:7A:90:0B:FE:5E
```
(Harmless if it says the device is unknown.)

### 2. Clear the camera's registry
```
MENU → Network → Bluetooth Settings → Reset Bluetooth Setting
```
This wipes the camera's list of paired devices. **Also unpair the phone**
(α-Remote and Android Bluetooth settings) — the A7R III bonds with one remote at
a time and the phone will block the laptop.

### 3. Turn the right things on, IN THIS ORDER
```
MENU → Network → Bluetooth Settings → Bluetooth Function → On
MENU → Network → Bluetooth Rmt Ctrl  → On      ← MUST be On BEFORE pairing
```
If `Bluetooth Rmt Ctrl` is Off when you pair, the camera files the laptop as a
smartphone (location sync) rather than a remote, and remote commands are ignored.

### 4. Put the camera into pairing mode
```
MENU → Network → Bluetooth Settings → Pairing
```
Leave this screen up. **Stay at the camera.**

### 5. Start pairing from the laptop
```bash
~/miniconda3/envs/astro/bin/python scripts/ble-pair.py
```

### 6. ⚠️ ACCEPT THE PROMPT ON THE CAMERA
Within a few seconds the camera asks whether to pair. **Press OK / the centre
button.** This is the step that has been failing — the prompt appears briefly and
must be accepted, otherwise the camera never registers the laptop.

### 7. Verify — on the camera
```
MENU → Network → Bluetooth Settings
```
It should now **list a paired device**. If it lists nothing, step 6 did not take —
repeat from step 1.

### 8. Verify — from the laptop
```bash
~/miniconda3/envs/astro/bin/python scripts/ble-doctor.py --fire
```
Success looks like:
```
  ✓ CAMERA RESPONDED -- 2 status notification(s)
     Layer 4 is GREEN.
```
and you hear the shutter.

---

## If it still fails

- **Camera asleep** — it stops advertising. Disable auto power-off:
  `MENU → Setup → Power Save Start Time → Off`
- **Phone still bonded** — unpair it completely, on both phone and camera
- **USB plugged in** — unplug it. PC Remote mode and BLE remote can conflict, and
  frames captured in PC Remote go to SDRAM and are lost
- **bluetoothd holding the link** — the camera stops advertising while connected;
  the scripts drop that link automatically before connecting

## Everyday use, once paired

```bash
PY=~/miniconda3/envs/astro/bin/python

$PY scripts/ble-doctor.py --fire                       # health check + 1 frame
$PY scripts/ble-capture.py --addr 74:7A:90:0B:FE:5E --test   # one ladder (5 frames)
$PY scripts/ble-capture.py --addr 74:7A:90:0B:FE:5E          # arm, ENTER, 75 s
```

Frames land on the **card only** — offload with a card reader afterwards.
