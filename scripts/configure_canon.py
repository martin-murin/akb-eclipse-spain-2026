#!/usr/bin/env python3
"""
Apply eclipse camera configuration for Canon EOS bodies (e.g. Canon EOS 550D)
Usage:
    python3 scripts/configure_canon.py [--iso 400] [--aperture 8] [--shutter 1/125] [--format RAW]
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

SETTLE = 1.0
RETRIES = 3

def kill_gvfs():
    subprocess.run(['pkill', '-9', '-f', 'gvfsd-gphoto2'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.5)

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
        print(f"  {GRAY}={RESET} {path:<36} {want} {GRAY}(already set){RESET}")
        return True
    
    for attempt in range(1, RETRIES + 1):
        subprocess.run(
            ['gphoto2', '--set-config', f"{path}={want}"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        time.sleep(SETTLE)
        got = get_config(path)
        if got == want:
            print(f"  {GREEN}✓{RESET} {path:<36} {want}")
            return True
        print(f"  {YELLOW}…{RESET} {path:<36} attempt {attempt} got '{got}', retrying")

    print(f"  {RED}✗{RESET} {path:<36} FAILED — want '{want}', got '{got}'")
    return False

def main():
    parser = argparse.ArgumentParser(description="Configure Canon EOS camera for solar eclipse capture.")
    parser.add_argument('--iso', default='400', help='ISO setting (default: 400)')
    parser.add_argument('--aperture', default='8', help='Aperture setting (default: 8)')
    parser.add_argument('--shutter', default='1/125', help='Shutter speed setting (default: 1/125)')
    parser.add_argument('--format', default='RAW', help='Image format (default: RAW)')
    parser.add_argument('--target', default='Memory card', help='Capture target (default: Memory card)')
    args = parser.parse_args()

    os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/..")
    start_time = time.perf_counter()

    kill_gvfs()

    print("=== Detect Canon Camera ===")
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

    print("\n=== Mode dial check ===")
    mode = get_config("/main/capturesettings/autoexposuremode")
    if mode == "Manual":
        print(f"  {GREEN}✓{RESET} autoexposuremode = Manual")
    else:
        print(f"  {RED}✗{RESET} autoexposuremode = {mode}  →  TURN THE MODE DIAL TO M BY HAND.")

    print("\n=== Format, White Balance & Target ===")
    failed = 0
    if not set_verified("/main/imgsettings/imageformat", args.format): failed += 1
    if not set_verified("/main/imgsettings/whitebalance", "Daylight"): failed += 1
    if not set_verified("/main/settings/capturetarget", args.target): failed += 1

    print("\n=== Exposure settings ===")
    if not set_verified("/main/imgsettings/iso", args.iso): failed += 1
    if not set_verified("/main/capturesettings/aperture", args.aperture): failed += 1
    if not set_verified("/main/capturesettings/shutterspeed", args.shutter): failed += 1

    elapsed = time.perf_counter() - start_time
    print()
    if failed == 0:
        print(f"{GREEN}=== Configuration applied. Run python3 scripts/preflight_canon.py to confirm. ==={RESET}")
        print(f"{GRAY}(Execution time: {elapsed:.3f} s){RESET}")
    else:
        print(f"{RED}=== Some settings failed — re-run, or verify on the camera screen. ==={RESET}")
        print(f"{GRAY}(Execution time: {elapsed:.3f} s){RESET}")
        sys.exit(1)

if __name__ == '__main__':
    main()
