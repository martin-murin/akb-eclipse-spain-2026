#!/usr/bin/env python3
"""
Totality capture loop for Canon EOS bodies (e.g. Canon EOS 550D)
Tailored for Experiment 2 (Multispectral Thermography) & General Corona HDR.

HOW IT WORKS:
  1. Sets capturetarget = "Memory card" so frames write ONLY to the SD card during totality (zero USB transfer delay).
  2. Cycles exposure ladder over USB (/main/capturesettings/shutterspeed) and triggers shutter (--trigger-capture).
  3. AT THE END OF THE SCRIPT: Automatically downloads all newly captured photos from the SD card onto the PC!

Default Thermography Ladder (Exp 2 - Brochure p. 49):
  1. 1/320s  (Fast 1: Inner corona, prominences)
  2. 1/160s  (Fast 2: Low corona)
  3. 1/80s   (Mid 1: Mid corona)
  4. 1/40s   (Mid 2: Mid corona)
  5. 1/20s   (Slow 1: Outer corona)
  6. 1/10s   (Slow 2: Long corona)

Usage:
  python3 scripts/eclipse_capture_canon.py                 # arm, then press ENTER at C2
  python3 scripts/eclipse_capture_canon.py -d 75           # duration (default 75 s)
  python3 scripts/eclipse_capture_canon.py -i 1000         # ms between triggers
  python3 scripts/eclipse_capture_canon.py -a 20:29:07     # auto-start at clock time
  python3 scripts/eclipse_capture_canon.py --no-download    # skip auto-download at end
"""

import sys
import os
import argparse
import subprocess
import time
import datetime
import math

script_start_time = time.perf_counter()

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

def get_last_sd_index():
    try:
        res = subprocess.run(['gphoto2', '--list-files'], capture_output=True, text=True, timeout=10)
        nums = []
        for line in res.stdout.splitlines():
            if line.startswith('#'):
                parts = line.split()
                if parts:
                    n_str = parts[0].lstrip('#')
                    if n_str.isdigit():
                        nums.append(int(n_str))
        if nums:
            return max(nums)
    except Exception:
        pass
    return 0

def main():
    parser = argparse.ArgumentParser(description="Canon EOS Totality Capture Script")
    parser.add_argument('-d', '--duration', type=int, default=75, help='Totality capture duration in seconds (default: 75)')
    parser.add_argument('-i', '--interval', type=int, default=1000, help='Inter-trigger interval in ms (default: 1000)')
    parser.add_argument('-a', '--start-at', type=str, default="", help='Auto-start clock time (e.g. 20:29:07)')
    parser.add_argument('-m', '--note', type=str, default="Canon Totality Capture (Experiment 2)", help='Execution note')
    parser.add_argument('-s', '--shutters', type=str, default="1/320 1/160 1/80 1/40 1/20 1/10", help='Space-separated shutter ladder')
    parser.add_argument('--no-download', action='store_true', help='Skip auto-downloading files at end')
    args = parser.parse_args()

    os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/..")
    os.makedirs("logs", exist_ok=True)
    os.makedirs("captures/raw", exist_ok=True)

    kill_gvfs()

    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    log_path = f"logs/capture-canon-{stamp}.log"

    def log(msg):
        t_str = datetime.datetime.now().strftime('%H:%M:%S.%f')[:-3]
        line = f"{t_str}  {msg}"
        print(line)
        with open(log_path, 'a') as f:
            f.write(line + "\n")

    def logf(msg):
        t_str = datetime.datetime.now().strftime('%H:%M:%S.%f')[:-3]
        line = f"{t_str}  {msg}"
        with open(log_path, 'a') as f:
            f.write(line + "\n")

    log(f"=== eclipse-capture-canon: {args.note} ===")

    try:
        res = subprocess.run(['gphoto2', '--auto-detect'], capture_output=True, text=True, timeout=5)
        if 'usb:' not in res.stdout:
            log("FATAL: no camera detected")
            sys.exit(1)
    except Exception as e:
        log(f"FATAL: camera detection failed: {e}")
        sys.exit(1)

    # Force capture target to Memory card
    subprocess.run(['gphoto2', '--set-config', '/main/settings/capturetarget=Memory card'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    mode = get_config("/main/capturesettings/autoexposuremode")
    aper = get_config("/main/capturesettings/aperture")
    isov = get_config("/main/imgsettings/iso")
    qual = get_config("/main/imgsettings/imageformat")
    batt = get_config("/main/status/batterylevel")
    target = get_config("/main/settings/capturetarget")

    sd_start_index = get_last_sd_index()
    first_new_index = sd_start_index + 1

    shutters = args.shutters.split()
    nframes = len(shutters)
    totframes = (args.duration * 1000) // args.interval
    ladders = totframes // nframes
    ladders_max = max(1, math.ceil(totframes / nframes))

    log(f"camera : Canon EOS ({mode}) | f/{aper} | ISO {isov} | format {qual} | target {target} | batt {batt}")
    log(f"SD card: starting at file #{sd_start_index}")
    log(f"ladder : {nframes} frames ({' '.join(shutters)})")
    log(f"plan   : {args.duration}s @ {args.interval}ms interval -> ~{ladders} complete ladders (~{totframes} frames)")

    if mode != "Manual":
        log(f"WARNING: exposure mode={mode}, not Manual — shutter setting may fail!")

    # Go signal
    if args.start_at:
        today_str = datetime.date.today().strftime('%Y-%m-%d')
        target_dt = datetime.datetime.strptime(f"{today_str} {args.start_at}", '%Y-%m-%d %H:%M:%S')
        target_sec = target_dt.timestamp()
        if target_sec < time.time():
            log(f"FATAL: {args.start_at} already passed")
            sys.exit(2)
        log(f"armed — auto-start at {args.start_at}")
        while time.time() < target_sec:
            rem = int(target_sec - time.time())
            print(f"\r  T-{rem:3d}s   ** FILTER OFF AT T-0 **  ", end="", flush=True)
            time.sleep(0.2)
        print(f"\r{' '*48}\r", end="", flush=True)
    else:
        print("\n  ┌──────────────────────────────────────────────────┐")
        print("  │  CANON ARMED. Filter OFF at C2, then press ENTER. │")
        print("  │  Frames save to SD card during totality.        │")
        print("  │  Ctrl-C to abort.                                │")
        print("  └──────────────────────────────────────────────────┘")
        try:
            input()
        except KeyboardInterrupt:
            print("\nAborted.")
            sys.exit(0)

    # Critical window
    t0 = time.perf_counter()
    end_time = t0 + args.duration
    n = 0
    fails = 0
    done_ladders = 0

    log(f">>> GO — {args.duration}s, target ~{ladders} ladders\n")

    while time.perf_counter() < end_time:
        cycle_start = time.perf_counter()
        n += 1
        pos = (n - 1) % nframes
        ladder = (n - 1) // nframes + 1
        target_shutter = shutters[pos]

        # Set shutter speed over USB
        subprocess.run(
            ['gphoto2', '--set-config', f'/main/capturesettings/shutterspeed={target_shutter}'],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        time.sleep(0.15)

        # Trigger capture
        res = subprocess.run(['gphoto2', '--trigger-capture'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ms_elapsed = int((time.perf_counter() - t0) * 1000)

        if res.returncode == 0:
            logf(f"frame {n:3d}  ladder {ladder:2d}/{ladders_max:<2d}  pos {pos+1}/{nframes}  shutter {target_shutter:<7s}  t+{ms_elapsed//1000}.{ms_elapsed%1000:03d}s")
            if pos == nframes - 1:
                done_ladders += 1
        else:
            fails += 1
            logf(f"frame {n:3d}  ladder {ladder:2d}/{ladders_max:<2d}  pos {pos+1}/{nframes}  *** FAILED ***")

        remain = max(0, int(end_time - time.perf_counter() + 0.999))
        elapsed_tot = time.perf_counter() - t0
        fill = min(22, int(elapsed_tot * 22 / args.duration))
        bar = "=" * fill + " " * (22 - fill)

        print(f"\r  LADDER {ladder:2d}/{ladders_max:<2d} [{bar}] frame {pos+1}/{nframes}  shutter {target_shutter:<7s} T-{remain:02d}s ", end="", flush=True)

        next_cycle = cycle_start + (args.interval / 1000.0)
        while time.perf_counter() < next_cycle and time.perf_counter() < end_time:
            time.sleep(0.02)

    print("\n")
    ms_total = int((time.perf_counter() - t0) * 1000)
    partial = n % nframes
    partial_str = f", 1 partial ({partial}/{nframes} frames)" if partial else ""

    log(f"<<< DONE totality capture in {ms_total//1000}.{ms_total%1000:03d}s")
    log(f"    frames  : {n}   ({fails} failed)")
    log(f"    ladders : {done_ladders} complete{partial_str}")
    log(f"    coverage: ~{done_ladders} frames at each of the {nframes} exposures")
    log("*** SOLAR FILTER BACK ON ***")

    # Post-totality Auto-Download
    if not args.no_download:
        sd_end_index = get_last_sd_index()
        if sd_end_index >= first_new_index:
            count = sd_end_index - first_new_index + 1
            log(f"=== Auto-downloading {count} new photos (#{first_new_index} to #{sd_end_index}) from SD card to PC ===")
            kill_gvfs()
            dl_res = subprocess.run([
                'gphoto2', '--get-file', f"{first_new_index}-{sd_end_index}",
                '--filename', 'captures/raw/canon_%Y%m%d_%H%M%S_%n.%C'
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if dl_res.returncode == 0:
                log(f"✓ Successfully copied {count} photos to captures/raw/")
            else:
                log("WARNING: Auto-download encountered an issue. Run: gphoto2 --get-all-files to copy manually.")
        else:
            log("Notice: No new files detected on SD card to download.")

    total_elapsed = time.perf_counter() - script_start_time
    log(f"total run time: {total_elapsed:.3f}s (including setup, capture & PC offload)")
    log("verify : python3 scripts/exif_summary.py captures/raw     (checks exposure ladder)")
    log("offload: python3 scripts/offload.py /path/to/card")

if __name__ == '__main__':
    main()
