#!/usr/bin/env python
"""
Pair the laptop with the camera as a REMOTE COMMANDER.

Run this with the camera sitting on its Pairing screen
(MENU > Network > Bluetooth Settings > Pairing), with
Bluetooth Rmt Ctrl already set to On.

*** THE CAMERA WILL ASK YOU TO CONFIRM. PRESS OK ON THE CAMERA. ***
That prompt is the whole point -- it is what registers us in the camera's
own list of remotes. An OS-level bond alone is not enough.

Usage:  ~/miniconda3/envs/astro/bin/python scripts/ble-pair.py [address]
"""
import asyncio, subprocess, sys
from bleak import BleakScanner, BleakClient

ADDR = sys.argv[1] if len(sys.argv) > 1 else "74:7A:90:0B:FE:5E"
ST   = "0000ff02-0000-1000-8000-00805f9b34fb"


def sh(*a):
    try:
        return subprocess.run(a, capture_output=True, text=True, timeout=15).stdout
    except Exception:
        return ""


async def main():
    print(f"\nPairing with {ADDR}\n")
    print("  Camera must be on:  MENU > Network > Bluetooth Settings > Pairing")
    print("  and Bluetooth Rmt Ctrl must already be On.\n")

    # A stale bond makes the camera skip its confirmation prompt, which is
    # exactly the prompt we need. Clear it first.
    info = sh("bluetoothctl", "info", ADDR)
    if "Paired: yes" in info:
        print("  clearing stale OS bond so the camera prompts again ...")
        sh("bluetoothctl", "remove", ADDR)
        await asyncio.sleep(3)

    print("  scanning ...")
    dev = await BleakScanner.find_device_by_address(ADDR, timeout=25.0)
    if dev is None:
        print("\n  NOT FOUND. The camera is not advertising.")
        print("  - is it awake?  (disable Power Save Start Time)")
        print("  - Bluetooth Function = On ?")
        print("  - is it on the Pairing screen ?")
        return 1
    print(f"  found {dev.name}")

    print("\n  connecting and requesting pairing ...")
    print("  >>> WATCH THE CAMERA AND PRESS OK WHEN IT ASKS <<<\n")
    try:
        async with BleakClient(dev, timeout=40.0) as c:
            print(f"  connected = {c.is_connected}")
            try:
                res = await c.pair()
                print(f"  pair() returned {res}")
            except Exception as e:
                print(f"  pair() raised: {e}")

            # Give you time to press OK on the camera, and watch for any
            # notification -- the camera going chatty is a good sign.
            heard = []
            try:
                await c.start_notify(ST, lambda h, d: heard.append(bytes(d)))
            except Exception:
                pass
            for i in range(20, 0, -1):
                print(f"\r  waiting {i:2d}s for camera confirmation ... ", end="", flush=True)
                await asyncio.sleep(1)
            print()
            if heard:
                print(f"  camera sent {len(heard)} notification(s) -- promising")
    except Exception as e:
        print(f"  connect/pair failed: {e}")

    print("\n=== result ===")
    info = sh("bluetoothctl", "info", ADDR)
    for k in ("Paired", "Bonded", "Trusted"):
        line = [l.strip() for l in info.splitlines() if l.strip().startswith(k + ":")]
        print(f"  {k}: {line[0].split(':',1)[1].strip() if line else '?'}")
    sh("bluetoothctl", "trust", ADDR)

    print("\nNOW CHECK THE CAMERA:")
    print("  MENU > Network > Bluetooth Settings  -- does it LIST a paired device?")
    print("  If yes:  ./scripts/ble-doctor.py --fire   should make the shutter fire.")
    print("  If no:   the confirmation was missed. See docs/ble-setup.md and retry.")
    return 0


sys.exit(asyncio.run(main()))
