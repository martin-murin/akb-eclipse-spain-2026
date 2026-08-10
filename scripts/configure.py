#!/usr/bin/env python3
"""
Apply the eclipse camera configuration safely (for Sony A7R III / PTP bodies).
Usage:
    python3 scripts/configure.py [--iso 400] [--aperture f/7.1] [--shutter 1/60] [--bracket 'MODE']
"""

import sys
import os
import argparse
import subprocess
import time

GREEN = "\033[32m"
RED = "\033[31m"
YELLOW = "\033[33m"
GRAY = "\033[90m"
RESET = "\033[0m"

SETTLE = 2.0
RETRIES = 3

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

def set_verified(path, want):
    got = get_config(path)
    if got == want:
        print(f"  {GRAY}={RESET} {path:<22} {want} {GRAY}(already set){RESET}")
        return True
    
    for attempt in range(1, RETRIES + 1):
        subprocess.run(
            ['gphoto2', '--set-config', f"{path}={want}"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        time.sleep(SETTLE)
        got = get_config(path)
        if got == want:
            print(f"  {GREEN}✓{RESET} {path:<22} {want}")
            return True
        print(f"  {YELLOW}…{RESET} {path:<22} attempt {attempt} got '{got}', retrying")

    print(f"  {RED}✗{RESET} {path:<22} FAILED — want '{want}', got '{got}'")
    return False

def main():
    parser = argparse.ArgumentParser(description="Configure Sony camera for solar eclipse capture.")
    parser.add_argument('--iso', default='400', help='ISO setting (default: 400)')
    parser.add_argument('--aperture', default='f/7.1', help='Aperture setting (default: f/7.1)')
    parser.add_argument('--shutter', default='1/60', help='Shutter speed setting (default: 1/60)')
    parser.add_argument('--bracket', default='Bracketing S 3.0 Steps 5 Pictures', help='Bracket mode')
    args = parser.parse_args()

    os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/..")
    start_time = time.perf_counter()

    print("=== Detect ===")
    try:
        res = subprocess.run(['gphoto2', '--auto-detect'], capture_output=True, text=True, timeout=5)
        lines = [line.strip() for line in res.stdout.splitlines() if 'usb:' in line]
        if lines:
            print(f"  {GREEN}✓{RESET} {' '.join(lines[0].split())}")
        else:
            print("No camera detected.")
            sys.exit(1)
    except Exception as e:
        print(f"Error detecting camera: {e}")
        sys.exit(1)

    print("\n=== Physical dials — CANNOT be set from here ===")
    mode = get_config("expprogram")
    if mode == "M":
        print(f"  {GREEN}✓{RESET} expprogram = M")
    else:
        print(f"  {RED}✗{RESET} expprogram = {mode}  →  TURN THE MODE DIAL TO M BY HAND.")
        print("      Until you do, shutterspeed writes are silently ignored.")

    ec = get_config("exposurecompensation")
    if ec == "0":
        print(f"  {GREEN}✓{RESET} exposurecompensation = 0")
    else:
        print(f"  {RED}✗{RESET} exposurecompensation = {ec}  →  ZERO THE EXP-COMP DIAL BY HAND.")

    print("\n=== Format & focus ===")
    failed = 0
    if not set_verified("imagequality", "RAW"): failed += 1
    if not set_verified("focusmode", "Manual"): failed += 1
    if not set_verified("whitebalance", "Daylight"): failed += 1
    if not set_verified("imagesize", "Large"): failed += 1
    if not set_verified("sensorcrop", "Off"): failed += 1
    if not set_verified("capturetarget", "card+sdram"): failed += 1

    print("\n=== Exposure ===")
    if not set_verified("iso", args.iso): failed += 1
    if not set_verified("f-number", args.aperture): failed += 1

    print("\n=== Bracketing ===")
    if not set_verified("capturemode", args.bracket): failed += 1

    if mode == "M":
        print("\n=== Shutter (bracket centre) ===")
        if not set_verified("shutterspeed", args.shutter): failed += 1
    else:
        print(f"\n  {YELLOW}!{RESET} Skipping shutterspeed — camera is not in M mode.")

    print("\n=== Still requires the camera menu (not exposed over PTP) ===")
    print("  [ ] Long Exposure NR  -> OFF")
    print("  [ ] High ISO NR       -> OFF")

    elapsed = time.perf_counter() - start_time
    print()
    if failed == 0:
        print(f"{GREEN}=== Configuration applied. Run python3 scripts/preflight.py to confirm. ==={RESET}")
        print(f"{GRAY}(Execution time: {elapsed:.3f} s){RESET}")
    else:
        print(f"{RED}=== Some settings failed — re-run, or set them on the camera. ==={RESET}")
        print(f"{GRAY}(Execution time: {elapsed:.3f} s){RESET}")
        sys.exit(1)

if __name__ == '__main__':
    main()
