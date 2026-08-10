#!/usr/bin/env python
"""
Find the Sony camera over Bluetooth LE and report what it exposes.

Sony Alpha bodies advertise with Bluetooth manufacturer ID 0x012D (301).
The remote-control service accepts single-byte-pair commands, notably:
    0x01 0x09  shutter DOWN
    0x01 0x08  shutter UP
(protocol reverse-engineered by the alpharemote / freemote / HYPOXIC projects)

Run this FIRST, with the camera on and Bluetooth Rmt Ctrl enabled.
It only scans and reads -- it never triggers the shutter.

Usage:  ~/miniconda3/envs/astro/bin/python scripts/ble-scan.py [seconds]
"""
import asyncio, sys
from bleak import BleakScanner, BleakClient

SONY_MFR = 0x012D          # 301 decimal
SCAN_S = float(sys.argv[1]) if len(sys.argv) > 1 else 12.0

# The remote-control characteristic is commonly this one on Alpha bodies.
# We do not assume it -- we enumerate and report whatever is writable.
LIKELY_RC = "0000ff01-0000-1000-8000-00805f9b34fb"


async def main():
    print(f"Scanning {SCAN_S:g}s for Sony BLE devices (manufacturer 0x{SONY_MFR:04X})...\n")
    found = await BleakScanner.discover(timeout=SCAN_S, return_adv=True)

    sony, others = [], []
    for dev, adv in found.values():
        if SONY_MFR in (adv.manufacturer_data or {}):
            sony.append((dev, adv))
        else:
            others.append((dev, adv))

    if not sony:
        print("No Sony device advertising.\n")
        print("Check on the camera:")
        print("  MENU > Network > Bluetooth Settings > Bluetooth Function > On")
        print("  MENU > Network > Bluetooth Rmt Ctrl  > On")
        print("Then put it in pairing mode and re-run.")
        if others:
            print(f"\n({len(others)} other BLE devices were visible, so the adapter works.)")
        return

    for dev, adv in sony:
        md = adv.manufacturer_data[SONY_MFR]
        print(f"FOUND  {dev.name or '(no name)'}   {dev.address}   rssi={adv.rssi}")
        print(f"       manufacturer data: {md.hex(' ')}")
        print(f"       services advertised: {adv.service_uuids or '(none)'}\n")

        print("       connecting to enumerate characteristics...")
        try:
            async with BleakClient(dev.address, timeout=20.0) as cli:
                print(f"       connected={cli.is_connected}\n")
                for svc in cli.services:
                    print(f"       service {svc.uuid}  {svc.description}")
                    for ch in svc.characteristics:
                        props = ",".join(ch.properties)
                        star = "  <== writable" if ("write" in props or
                                                    "write-without-response" in props) else ""
                        print(f"         char {ch.uuid}  [{props}]{star}")
                        if ch.uuid.lower() == LIKELY_RC:
                            print("              ^ this is the usual remote-control characteristic")
                print()
        except Exception as e:
            print(f"       could not connect: {e}")
            print("       -> pair the camera first (see instructions), then retry\n")


asyncio.run(main())
