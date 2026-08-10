#!/usr/bin/env python3
"""
Preflight check — run this before every rehearsal AND on eclipse day.
Verifies camera settings and fails on errors requiring manual fix.
Usage: python3 scripts/preflight.py
"""

import sys
import os
import subprocess
import time
import datetime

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
        bad(f"{path} = '{actual}', need '{expected}'  →  FIX BY HAND (physical dial)")
    else:
        bad(f"{path} = '{actual}', need '{expected}'  →  fixable over USB")

def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/..")

    print("=== Camera detection ===")
    try:
        res = subprocess.run(['gphoto2', '--auto-detect'], capture_output=True, text=True, timeout=5)
        lines = [line.strip() for line in res.stdout.splitlines() if 'usb:' in line]
        if lines:
            ok(" ".join(lines[0].split()))
        else:
            bad("No camera detected. Check USB, and that the camera is ON and in PC Remote mode.")
            print("\nAborting — nothing else can be checked.")
            sys.exit(1)
    except Exception as e:
        bad(f"Failed to run gphoto2 --auto-detect: {e}")
        sys.exit(1)

    print("\n=== Physical dials (cannot be set over USB — turn them by hand) ===")
    want_config("/main/capturesettings/expprogram", "M", how="dial")
    want_config("/main/capturesettings/exposurecompensation", "0", how="dial")

    act_mode = get_config("/main/capturesettings/capturemode")
    if act_mode.startswith("Bracketing S "):
        ok(f"/main/capturesettings/capturemode = {act_mode}")
    else:
        bad(f"capturemode = '{act_mode}', need 'Bracketing S ...' (C does not work over USB)")

    print("\n=== USB-settable exposure & format ===")
    want_config("/main/capturesettings/focusmode", "Manual")
    want_config("/main/imgsettings/whitebalance", "Daylight")
    want_config("/main/settings/capturetarget", "card+sdram")
    want_config("/main/imgsettings/imagesize", "Large")
    want_config("/main/capturesettings/sensorcrop", "Off")

    qual = get_config("/main/capturesettings/imagequality")
    if qual.startswith("RAW"):
        ok(f"/main/capturesettings/imagequality = {qual}")
    else:
        bad(f"imagequality = '{qual}', need RAW (or RAW+JPEG)  →  fixable over USB")

    print("\n=== Current exposure (informational — verify against your plan) ===")
    print(f"  ISO      {get_config('/main/imgsettings/iso')}")
    print(f"  Aperture {get_config('/main/capturesettings/f-number')}")
    print(f"  Shutter  {get_config('/main/capturesettings/shutterspeed')}")
    print(f"           {GRAY}(this is the CURRENT LADDER POSITION, not the base —\n"
          f"            it changes after every frame while bracketing is armed){RESET}")

    print("\n=== Power ===")
    batt = get_config("/main/status/batterylevel")
    batt_num = batt.replace("%", "").strip()
    if batt_num.isdigit() and int(batt_num) >= 70:
        ok(f"Battery {batt}")
    elif batt_num.isdigit():
        bad(f"Battery {batt} — fit a fresh one, 70% minimum")
    else:
        warn(f"Battery level unreadable ({batt})")

    print("\n=== Clock (matters: C2 is a hard 85-second window) ===")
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

    print("\n=== Cannot be checked over USB — CONFIRM BY EYE IN THE CAMERA MENU ===")
    print("""  *** BLOCKER -- VERIFY THIS FIRST (see PROJECT.md section 0) ***
  [ ] PC Remote -> Still Img. Save Dest. ... "Camera Only" or "PC+Camera"
  [ ] SD card inserted, "Release without Card" ... DISABLED
  [ ] Fired 5 test triggers and SAW 5 new frames in playback
      (triggered frames were NOT persisting as of 2026-08-08)

  CAMERA MENU
  [ ] Long Exposure NR .......... OFF   (doubles every >=1s exposure!)
  [ ] High ISO NR ............... OFF
  [ ] Auto power-off / sleep .... DISABLED  (focus-by-wire can reset on power cycle)
  [ ] Bracket order/step ........ set as planned
  [ ] Card ...................... UHS-II, formatted, >=25 GB free

  LENS SWITCHES  (invisible over USB -- see docs/lens-setup.md)
  [ ] VC ........................ OFF   (drifts framing between frames = broken HDR)
  [ ] AF/MF ..................... MF
  [ ] Focus limiter ............. inf-15m
  [ ] Zoom ...................... 500 mm, taped if the barrel creeps
  [ ] Focus ..................... on the LIMB, not at the hard stop, then taped
  [ ] Aperture .................. f/7.1 (front dial; PTP cannot set it in M)

  SAFETY
  [ ] Solar filter .............. ON until C2, back ON at C3""")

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
