#!/usr/bin/env python3
"""
Preflight check for Canon EOS bodies (e.g. Canon EOS 550D)
Usage: python3 scripts/preflight_canon.py
"""

import sys
import os
import subprocess
import time
import datetime

# Color formatting helpers
GREEN = "\033[32m"
RED = "\033[31m"
YELLOW = "\033[33m"
GRAY = "\033[90m"
RESET = "\033[0m"

start_time = time.perf_counter()
pass_count = 0
fail_count = 0

def ok(msg):
    global pass_count
    print(f"  {GREEN}✓{RESET} {msg}")
    pass_count += 1

def bad(msg):
    global fail_count
    print(f"  {RED}✗{RESET} {msg}")
    fail_count += 1

def warn(msg):
    print(f"  {YELLOW}!{RESET} {msg}")

def kill_gvfs():
    subprocess.run(['pkill', '-9', '-f', 'gvfsd-gphoto2'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.3)

def get_config(path):
    try:
        res = subprocess.run(
            ['gphoto2', '--get-config', path],
            capture_output=True, text=True, timeout=5
        )
        for line in res.stdout.splitlines():
            if line.startswith('Current: '):
                return line[9:].strip()
    except Exception:
        pass
    return ""

def want_config(path, expected, how="usb"):
    actual = get_config(path)
    if not actual:
        bad(f"{path} — could not read (camera asleep or disconnected?)")
    elif actual == expected:
        ok(f"{path} = {actual}")
    elif how == "dial":
        bad(f"{path} = '{actual}', need '{expected}'  →  FIX BY HAND (mode dial)")
    else:
        bad(f"{path} = '{actual}', need '{expected}'  →  fixable over USB")

def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/..")
    kill_gvfs()

    print("=== Camera detection ===")
    try:
        res = subprocess.run(['gphoto2', '--auto-detect'], capture_output=True, text=True, timeout=5)
        lines = [line.strip() for line in res.stdout.splitlines() if 'usb:' in line]
        if lines:
            ok(" ".join(lines[0].split()))
        else:
            bad("No camera detected. Check USB cable and ensure camera is turned ON.")
            print("\nAborting — nothing else can be checked.")
            sys.exit(1)
    except Exception as e:
        bad(f"Failed to run gphoto2 --auto-detect: {e}")
        sys.exit(1)

    print("\n=== Exposure mode & physical dials ===")
    want_config("/main/capturesettings/autoexposuremode", "Manual", how="dial")

    print("\n=== USB-settable exposure & format ===")
    want_config("/main/imgsettings/whitebalance", "Daylight")

    qual = get_config("/main/imgsettings/imageformat")
    if qual.startswith("RAW"):
        ok(f"/main/imgsettings/imageformat = {qual}")
    else:
        bad(f"imageformat = '{qual}', need RAW (or RAW+L)  →  fixable over USB")

    target = get_config("/main/settings/capturetarget")
    if "Memory card" in target or "card" in target.lower():
        ok(f"/main/settings/capturetarget = {target}")
    else:
        warn(f"capturetarget = '{target}' (consider setting to Memory card)")

    print("\n=== Current exposure (informational) ===")
    print(f"  ISO      {get_config('/main/imgsettings/iso')}")
    print(f"  Aperture {get_config('/main/capturesettings/aperture')}")
    print(f"  Shutter  {get_config('/main/capturesettings/shutterspeed')}")

    print("\n=== Power ===")
    batt = get_config("/main/status/batterylevel")
    batt_num = batt.replace("%", "").strip()
    if batt_num.isdigit() and int(batt_num) >= 70:
        ok(f"Battery {batt}")
    elif batt_num.isdigit():
        bad(f"Battery {batt} — fit a fresh one, 70% minimum")
    else:
        warn(f"Battery level unreadable ({batt})")

    print("\n=== Clock (NTP Synchronization) ===")
    try:
        res = subprocess.run(
            ['timedatectl', 'show', '-p', 'NTPSynchronized', '--value'],
            capture_output=True, text=True, timeout=3
        )
        if res.stdout.strip() == "yes":
            now_str = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S %Z')
            ok(f"System clock NTP-synchronised — {now_str}")
        else:
            bad("System clock NOT NTP-synchronised — run: sudo timedatectl set-ntp true")
    except Exception:
        warn("timedatectl unavailable; verify the clock by hand")

    print("\n=== Manual Checklist — CONFIRM BY EYE ===")
    print("""  CAMERA MENU & SETTINGS
  [ ] Mode dial ................. MANUAL (M)
  [ ] Long Exposure NR .......... OFF
  [ ] High ISO NR ............... OFF
  [ ] Auto power-off / sleep .... DISABLED
  [ ] SD Card ................... Formatted, >=16 GB free space

  LENS & MOUNT (Canon 70-200mm / Tamron 70-210mm on Bresser EQ5)
  [ ] Image Stabilizer (IS/VC) .. OFF
  [ ] AF/MF switch .............. MF (Manual Focus)
  [ ] Focus ring ................ Focused on solar limb (filter ON), TAPED securely
  [ ] Aperture .................. f/5.6 or f/8 as planned
  [ ] Green/Red filter .......... Mounted in 3D frame (for Experiment 2)

  SAFETY
  [ ] Solar filter .............. ON until C2, back ON immediately at C3""")

    elapsed = time.perf_counter() - start_time
    print()
    if fail_count == 0:
        print(f"{GREEN}=== PREFLIGHT PASSED — {pass_count} checks ==={RESET}")
        print(f"{GRAY}(Execution time: {elapsed:.3f} s){RESET}")
    else:
        print(f"{RED}=== PREFLIGHT FAILED — {pass_count} ok, {fail_count} to fix ==={RESET}")
        print(f"{GRAY}(Execution time: {elapsed:.3f} s){RESET}")
        sys.exit(1)

if __name__ == '__main__':
    main()
