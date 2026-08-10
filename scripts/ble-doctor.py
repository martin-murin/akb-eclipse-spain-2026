#!/usr/bin/env python
"""
BLE connection doctor -- reports every layer of state, so you never have to
guess whether the camera is really connected and listening.

There are FOUR independent layers, and all four must be green:

  1. adapter        is the laptop's Bluetooth radio up?
  2. advertising    is the camera broadcasting?
  3. OS bond        does BlueZ consider it paired/bonded/trusted?
  4. camera accept  has the CAMERA registered us as a remote commander?

Layer 4 is the one that bites: layers 1-3 can all be green while the camera
silently ignores every command. The only proof of layer 4 is a status
notification arriving when you press the shutter.

Usage:
  PY=~/miniconda3/envs/astro/bin/python
  $PY scripts/ble-doctor.py                 # report only, fires nothing
  $PY scripts/ble-doctor.py --fire          # also sends ONE shutter, watches for proof
"""
import argparse, asyncio, subprocess, sys
from bleak import BleakScanner, BleakClient

ADDR = "74:7A:90:0B:FE:5E"
RC   = "0000ff01-0000-1000-8000-00805f9b34fb"   # remote control (write)
ST   = "0000ff02-0000-1000-8000-00805f9b34fb"   # status (notify)
SONY_MFR = 0x012D

SEQ = [("half-press down", bytes([0x01, 0x06])),
       ("shutter down",    bytes([0x01, 0x09])),
       ("shutter up",      bytes([0x01, 0x08])),
       ("half-press up",   bytes([0x01, 0x07]))]

OK, NO, WARN = "\033[32m✓\033[0m", "\033[31m✗\033[0m", "\033[33m!\033[0m"


def sh(*a):
    try:
        return subprocess.run(a, capture_output=True, text=True, timeout=10).stdout
    except Exception:
        return ""


async def main(fire):
    print("\n=== 1. adapter ===")
    ctl = sh("bluetoothctl", "list")
    print(f"  {OK if ctl.strip() else NO} {ctl.strip() or 'no controller found'}")
    rk = sh("rfkill", "list", "bluetooth")
    blocked = "yes" in rk.lower().split("soft blocked:")[-1][:6] if "soft blocked" in rk.lower() else False
    print(f"  {NO if blocked else OK} rfkill: {'BLOCKED' if blocked else 'not blocked'}")

    print("\n=== 2. is the camera advertising? ===")
    devs = await BleakScanner.discover(timeout=10.0, return_adv=True)
    hit = None
    for d, a in devs.values():
        if d.address.upper() == ADDR.upper():
            hit = (d, a); break
    if hit:
        d, a = hit
        print(f"  {OK} {d.address}  {d.name}  rssi={a.rssi}")
        md = (a.manufacturer_data or {}).get(SONY_MFR)
        print(f"     manufacturer 0x012D: {md.hex(' ') if md else '(absent)'}")
    else:
        print(f"  {NO} not advertising  ({len(devs)} other BLE devices seen)")
        print("     -> camera asleep, or Bluetooth Function is Off")

    print("\n=== 3. OS bond (BlueZ) ===")
    info = sh("bluetoothctl", "info", ADDR)
    if not info.strip():
        print(f"  {NO} BlueZ does not know this device at all (never paired / removed)")
    else:
        for k in ("Name", "Paired", "Bonded", "Trusted", "Connected"):
            line = [l.strip() for l in info.splitlines() if l.strip().startswith(k + ":")]
            if line:
                val = line[0].split(":", 1)[1].strip()
                good = val in ("yes",) or k == "Name"
                print(f"  {OK if good else NO} {k}: {val}")

    print("\n=== 4. does the CAMERA accept us? ===")
    if not hit and "Connected: yes" not in info:
        print(f"  {WARN} cannot test -- camera not reachable")
        return

    # bluetoothd holding the link stops advertising; drop it so bleak can connect
    if "Connected: yes" in info:
        sh("bluetoothctl", "disconnect", ADDR)
        await asyncio.sleep(3)

    target = await BleakScanner.find_device_by_address(ADDR, timeout=15.0) or ADDR
    try:
        async with BleakClient(target, timeout=25.0) as c:
            print(f"  {OK} GATT connected")
            got = []
            def on_status(_h, data: bytearray):
                got.append(bytes(data))
                print(f"     \033[36m[camera] {data.hex(' ')}\033[0m")
            try:
                await c.start_notify(ST, on_status)
                print(f"  {OK} subscribed to status characteristic")
            except Exception as e:
                print(f"  {NO} cannot subscribe to status: {e}")

            if not fire:
                print(f"  {WARN} not firing (use --fire to send one shutter and test for real)")
                await asyncio.sleep(2)
                return

            print("\n  sending one full shutter sequence...")
            for name, payload in SEQ:
                try:
                    await c.write_gatt_char(RC, payload, response=True)
                    print(f"     {OK} {name:<16} {payload.hex(' ')}")
                except Exception as e:
                    print(f"     {NO} {name:<16} {e}")
                await asyncio.sleep(0.05)

            print("\n  waiting 3 s for the camera to report back...")
            await asyncio.sleep(3.0)

            print()
            if got:
                print(f"  {OK} CAMERA RESPONDED -- {len(got)} status notification(s)")
                print("     Layer 4 is GREEN. The camera accepts us as a remote.")
            else:
                print(f"  {NO} SILENCE -- camera received the writes and ignored them")
                print("     Layer 4 is RED. The camera has not registered us as a")
                print("     remote commander. Re-pair while confirming ON THE CAMERA")
                print("     (see docs/ble-setup.md).")
    except Exception as e:
        print(f"  {NO} connect failed: {e}")


ap = argparse.ArgumentParser()
ap.add_argument("--fire", action="store_true", help="send one shutter actuation")
asyncio.run(main(ap.parse_args().fire))
