#!/usr/bin/env python
"""
Totality capture over Bluetooth LE -- no USB, no gphoto2, no PC Remote mode.

WHY THIS EXISTS
  Over USB (PC Remote), the camera will not commit a frame to its card until the
  host retrieves the image, which costs ~3 s/frame (see docs/gphoto2-sony-findings.md).
  Driven over Bluetooth the camera is NOT in PC Remote mode: it behaves as if you
  pressed its own shutter button, writes to its own card at full speed, and no
  image data crosses any cable.

HOW IT WORKS
  Sony's BLE remote protocol takes two-byte commands on a writable characteristic:
      01 09   shutter DOWN
      01 08   shutter UP
  With drive mode = "Bracketing S", each down/up pair fires ONE frame and the
  camera advances to the next rung of the ladder by itself.
  With "Bracketing C", holding DOWN fires the whole burst -- see --hold.

  Frames land on the CARD only. Offload afterwards with a card reader.

USAGE
  PY=~/miniconda3/envs/astro/bin/python

  $PY scripts/ble-capture.py --scan                 # find the camera, print address
  $PY scripts/ble-capture.py --addr AA:BB:.. --test # fire 5 frames, one ladder
  $PY scripts/ble-capture.py --addr AA:BB:..        # arm, ENTER, run 75 s

  --hold 2.5   hold the shutter 2.5 s per press (for Bracketing C bursts)
  --interval   MINIMUM seconds per frame (default 2.0 -- measured floor for
               100%% reliability; below that the camera drops frames because it
               is still writing 85 MB of RAW to the card)
  --duration   seconds to run (default 75)

PACING
  Two mechanisms, both needed:
    1. wait for the camera's shutter-CLOSED notification (proof it exposed)
    2. enforce --interval as a floor (the camera is still WRITING after close)
  Measured at 75 s: 1.2 s -> 63 presses but only 41 frames (65%, ladder desyncs)
                    2.0 s -> every press confirmed (100%), ~7 complete ladders
"""
import argparse, asyncio, subprocess, sys, time
from bleak import BleakScanner, BleakClient

SONY_MFR = 0x012D
# Sony BLE remote command bytes. The camera generally expects a HALF PRESS
# (focus) to bracket the full press -- a bare shutter-down is often ignored.
# Sequence per frame:  focus down -> shutter down -> shutter up -> focus up
CMD_FOCUS_DOWN   = bytes([0x01, 0x06])   # half-press DOWN
CMD_FOCUS_UP     = bytes([0x01, 0x07])   # half-press RELEASE
CMD_SHUTTER_DOWN = bytes([0x01, 0x09])
CMD_SHUTTER_UP   = bytes([0x01, 0x08])

STATUS_CHAR = "0000ff02-0000-1000-8000-00805f9b34fb"   # notifies AF lock / shutter open

# Ladder as configured on the camera (base 1/60, 3.0 EV x 5, order -/0/+).
# Display only -- the camera owns the real sequence.
LADDER = ["1/4000", "1/500", "1/60", "1/8", "1s"]


async def find_camera(timeout=12.0):
    devs = await BleakScanner.discover(timeout=timeout, return_adv=True)
    hits = [(d, a) for d, a in devs.values() if SONY_MFR in (a.manufacturer_data or {})]
    return hits


async def writable_char(client):
    """Pick the remote-control characteristic: prefer ff01, else first writable."""
    fallback = None
    for svc in client.services:
        for ch in svc.characteristics:
            w = "write" in ch.properties or "write-without-response" in ch.properties
            if not w:
                continue
            if ch.uuid.lower().startswith("0000ff01"):
                return ch
            if fallback is None:
                fallback = ch
    return fallback


async def press(client, ch, hold, half=True, gap=0.03):
    """One shutter actuation. `half` sends the focus half-press around it,
    which most Sony bodies require before the shutter will release."""
    resp = "write" in ch.properties          # use with-response when available
    w = lambda b: client.write_gatt_char(ch, b, response=resp)
    if half:
        await w(CMD_FOCUS_DOWN)
        await asyncio.sleep(gap)
    await w(CMD_SHUTTER_DOWN)
    await asyncio.sleep(hold if hold > 0 else gap)
    await w(CMD_SHUTTER_UP)
    if half:
        await asyncio.sleep(gap)
        await w(CMD_FOCUS_UP)


async def run(args):
    if args.scan or not args.addr:
        print("Scanning for Sony BLE devices...")
        hits = await find_camera()
        if not hits:
            print("\nNothing found. On the camera:")
            print("  MENU > Network > Bluetooth Settings > Bluetooth Function > On")
            print("  MENU > Network > Bluetooth Rmt Ctrl  > On")
            return 1
        for d, a in hits:
            print(f"  {d.address}   {d.name or '(no name)'}   rssi={a.rssi}")
        print("\nRe-run with:  --addr <address>")
        return 0

    # BlueZ quirk: while bluetoothd holds the connection the camera stops
    # advertising, so bleak cannot find it and raises BleakDeviceNotFoundError.
    # Drop the bluetoothd link first; the bond survives, and bleak reconnects.
    try:
        out = subprocess.run(["bluetoothctl", "info", args.addr],
                             capture_output=True, text=True, timeout=10).stdout
        if "Connected: yes" in out:
            print("  bluetoothd holds the link -- disconnecting so bleak can take it")
            subprocess.run(["bluetoothctl", "disconnect", args.addr],
                           capture_output=True, timeout=15)
            await asyncio.sleep(3)
        if "Paired: yes" not in out:
            print("  WARNING: not paired. Writes will fail with 'Not permitted'.")
            print("  Pair first:  bluetoothctl -> agent on / pair %s / trust %s"
                  % (args.addr, args.addr))
    except Exception:
        pass   # bluetoothctl absent or odd -- just try to connect

    print(f"resolving {args.addr} ...")
    target = await BleakScanner.find_device_by_address(args.addr, timeout=15.0)
    if target is None:
        print("  not in scan cache; falling back to raw address")
        target = args.addr

    print("connecting ...")
    async with BleakClient(target, timeout=25.0) as cli:
        if not cli.is_connected:
            print("could not connect"); return 1
        ch = await writable_char(cli)
        if ch is None:
            print("no writable characteristic found -- is Bluetooth Rmt Ctrl on?"); return 1

        # Subscribe to the status characteristic: the camera notifies when the
        # shutter actually opens. This is PROOF a frame was taken -- far better
        # than trusting that a write succeeded.
        # Camera status frames observed on this body:
        #   02 a0 20  shutter OPEN      02 a0 00  shutter CLOSED
        # Count only the opens -- that is one frame actually exposed.
        shots = {"n": 0}
        closed = asyncio.Event()          # set when the camera reports shutter CLOSED
        def on_status(_h, data: bytearray):
            if len(data) >= 3 and data[0] == 0x02:
                if data[2] == 0x20:       # shutter OPEN -> a frame is being exposed
                    shots["n"] += 1
                elif data[2] == 0x00:     # shutter CLOSED -> camera is free again
                    closed.set()
        try:
            await cli.start_notify(STATUS_CHAR, on_status)
            print(f"subscribed to status {STATUS_CHAR}")
        except Exception as e:
            print(f"(status notify unavailable: {e})")
        print(f"connected. using characteristic {ch.uuid}")
        print(f"mode: {'HOLD %.1fs per press (Bracketing C)' % args.hold if args.hold else 'tap (Bracketing S)'}")

        n_frames = int(args.duration / max(args.interval, 0.05))
        print(f"plan: {args.duration:g}s at {args.interval:g}s -> ~{n_frames} presses"
              f" (~{n_frames//len(LADDER)} ladders)\n")

        if args.test:
            print("TEST: firing 5 frames = one ladder\n")
            for i in range(5):
                t0 = time.time()
                closed.clear()
                await press(cli, ch, args.hold, half=not args.no_half)
                acked = True
                if not args.blind:
                    try:
                        await asyncio.wait_for(closed.wait(), timeout=args.ack_timeout)
                    except asyncio.TimeoutError:
                        acked = False
                print(f"  frame {i+1}/5  rung {LADDER[i]:>7}   "
                      f"{int((time.time()-t0)*1000):5d} ms  "
                      f"{'ack' if acked else 'NO ACK'}")
                await asyncio.sleep(args.interval)
            await asyncio.sleep(1.5)
            n = shots["n"]
            print(f"\n  CAMERA CONFIRMED {n}/5 exposures" +
                  ("  <-- all good" if n >= 5 else "  <-- MISSING FRAMES"))
            return 0

        print("  +------------------------------------------------+")
        print("  |  ARMED.  Filter OFF at C2, then press ENTER.    |")
        print("  |  Ctrl-C to abort.                              |")
        print("  +------------------------------------------------+")
        await asyncio.get_event_loop().run_in_executor(None, sys.stdin.readline)

        t0 = time.time(); end = t0 + args.duration
        n = fails = 0
        while time.time() < end:
            cyc = time.time()
            n += 1
            pos = (n - 1) % len(LADDER)
            lad = (n - 1) // len(LADDER) + 1
            try:
                closed.clear()
                await press(cli, ch, args.hold, half=not args.no_half)
                # Wait for the camera to report the shutter closed before moving
                # on. Without this, presses arrive while the camera is still busy
                # and are silently DROPPED -- measured 22 of 63 lost at a blind
                # 1.2 s cadence, which also desyncs the ladder position.
                if not args.blind:
                    try:
                        await asyncio.wait_for(closed.wait(), timeout=args.ack_timeout)
                    except asyncio.TimeoutError:
                        pass          # no ack; carry on rather than stall
            except Exception as e:
                fails += 1
                print(f"\n  frame {n} FAILED: {e}")
            el = time.time() - t0
            bar = "=" * int(el / args.duration * 22)
            print(f"\r  LADDER {lad:2d}  [{bar:<22}] frame {pos+1}/{len(LADDER)}"
                  f"  {LADDER[pos]:>7}  confirmed:{shots['n']:3d}"
                  f"  T-{int(end-time.time()):02d}s ", end="", flush=True)
            slp = args.interval - (time.time() - cyc)
            if slp > 0:
                await asyncio.sleep(min(slp, max(0.0, end - time.time())))
        el = time.time() - t0
        await asyncio.sleep(1.5)
        print(f"\n\nDONE in {el:.1f}s")
        print(f"  presses sent      : {n}  ({fails} failed)")
        print(f"  CAMERA CONFIRMED  : {shots['n']} exposures"
              + ("" if shots['n'] >= n else f"   <-- {n - shots['n']} not confirmed!"))
        print(f"  complete ladders  : ~{shots['n']//len(LADDER)}")
        print("*** SOLAR FILTER BACK ON ***")
        print("Frames are on the CARD. Offload with a card reader.")
    return 0


p = argparse.ArgumentParser()
p.add_argument("--addr")
p.add_argument("--scan", action="store_true")
p.add_argument("--test", action="store_true")
p.add_argument("--duration", type=float, default=75.0)
p.add_argument("--interval", type=float, default=2.0,
               help="minimum seconds per frame. MEASURED: 2.0 gives 100%% confirmed, "
                    "1.6 gives 94%%, 1.2 gives 65%% (frames dropped AND ladder desyncs)")
p.add_argument("--hold", type=float, default=0.0, help="seconds to hold (Bracketing C)")
p.add_argument("--blind", action="store_true",
               help="do not wait for the camera's shutter-closed ack (old behaviour)")
p.add_argument("--ack-timeout", type=float, default=3.0,
               help="max seconds to wait for the shutter-closed notification")
p.add_argument("--no-half", action="store_true",
               help="skip the focus half-press (bare shutter command only)")
sys.exit(asyncio.run(run(p.parse_args())))
