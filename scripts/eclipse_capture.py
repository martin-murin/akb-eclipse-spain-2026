#!/usr/bin/env python3
"""
Totality capture loop — manual start, in-camera bracket ladder (Sony A7R III / PTP).
Usage:
    python3 scripts/eclipse_capture.py [-d 75] [-i 1200] [-a 20:29:07] [-m 'totality']
"""

import sys
import os
import argparse
import subprocess
import time
import datetime
import math
import re

script_start_time = time.perf_counter()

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

def precompute_ladder(n_frames, step, base_shutter):
    try:
        if '/' in base_shutter:
            parts = base_shutter.split('/')
            b = float(parts[0]) / float(parts[1])
        else:
            b = float(base_shutter)
    except Exception:
        b = None

    offs = [0.0]
    for k in range(1, n_frames // 2 + 1):
        offs.extend([-k * step, +k * step])
    offs = offs[:n_frames]

    shutter_steps = [
        30, 25, 20, 15, 13, 10, 8, 6, 5, 4, 3.2, 2.5, 2, 1.6, 1.3, 1, 0.8, 0.6, 0.5, 0.4,
        1/3, 1/4, 1/5, 1/6, 1/8, 1/10, 1/13, 1/15, 1/20, 1/25, 1/30, 1/40, 1/50, 1/60,
        1/80, 1/100, 1/125, 1/160, 1/200, 1/250, 1/320, 1/400, 1/500, 1/640, 1/800,
        1/1000, 1/1250, 1/1600, 1/2000, 1/2500, 1/3200, 1/4000, 1/5000, 1/6400, 1/8000
    ]

    def fmt_s(x):
        return f"{x:g}s" if x >= 1 else f"1/{round(1/x)}"

    results = []
    for o in offs:
        if b is None:
            results.append((f"{o:+.1f}", "?"))
        else:
            target_t = b * (2 ** o)
            closest = min(shutter_steps, key=lambda s: abs(s - target_t))
            results.append((f"{o:+.1f}", fmt_s(closest)))
    return results

def main():
    parser = argparse.ArgumentParser(description="Sony Totality Capture Loop")
    parser.add_argument('-d', '--duration', type=int, default=75, help='Duration in seconds (default: 75)')
    parser.add_argument('-i', '--interval', type=int, default=1200, help='Trigger interval in ms (default: 1200)')
    parser.add_argument('-a', '--start-at', type=str, default="", help='Auto-start clock time (e.g. 20:29:07)')
    parser.add_argument('-m', '--note', type=str, default="totality", help='Execution note')
    args = parser.parse_args()

    os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/..")
    os.makedirs("logs", exist_ok=True)

    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    log_path = f"logs/capture-{stamp}.log"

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

    log(f"=== eclipse-capture: {args.note} ===")

    try:
        res = subprocess.run(['gphoto2', '--auto-detect'], capture_output=True, text=True, timeout=5)
        if 'usb:' not in res.stdout:
            log("FATAL: no camera")
            sys.exit(1)
    except Exception as e:
        log(f"FATAL: no camera ({e})")
        sys.exit(1)

    prog = get_config("expprogram")
    mode = get_config("capturemode")
    base = get_config("shutterspeed")
    aper = get_config("f-number")
    isov = get_config("iso")
    qual = get_config("imagequality")
    foc = get_config("focusmode")
    batt = get_config("batterylevel")
    ec = get_config("exposurecompensation")

    log(f"camera : {prog} | {aper} | ISO {isov} | {qual} | focus {foc} | EC {ec} | batt {batt}")
    log(f"bracket: {mode}")

    m_n = re.search(r'(\d+)\s+Pictures$', mode)
    n_frames = int(m_n.group(1)) if m_n else 1

    m_s = re.search(r'Bracketing [SC] ([\d.]+)\s+Steps', mode)
    step = float(m_s.group(1)) if m_s else 0.0

    ladder_info = precompute_ladder(n_frames, step, base)
    ev_offsets = [item[0] for item in ladder_info]
    ev_shutters = [item[1] for item in ladder_info]

    totframes = (args.duration * 1000) // args.interval
    ladders = totframes // n_frames
    ladders_max = max(1, math.ceil(totframes / n_frames))

    log(f"ladder : {n_frames} frames x {step} EV, base {base}")
    for idx, (o_val, s_val) in enumerate(ladder_info):
        logf(f"         pos {idx+1}/{n_frames}   EV {o_val}   -> {s_val}")

    log(f"plan   : {args.duration}s @ {args.interval}ms -> ~{ladders} complete ladders (~{totframes} frames)")

    if prog != "M":
        log(f"WARNING: expprogram={prog}, not M — exposures may not be what you set")
    if not mode.startswith("Bracketing S "):
        log(f"WARNING: not 'Bracketing S ...' — every frame will use the SAME exposure")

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
        print("  │  ARMED.   Filter OFF at C2, then press ENTER.     │")
        print("  │  Ctrl-C to abort.                                 │")
        print("  └──────────────────────────────────────────────────┘")
        try:
            input()
        except KeyboardInterrupt:
            print("\nAborted.")
            sys.exit(0)

    t0 = time.perf_counter()
    end_time = t0 + args.duration
    n = 0
    fails = 0
    done_ladders = 0

    log(f">>> GO — {args.duration}s, target ~{ladders} ladders\n")

    while time.perf_counter() < end_time:
        cycle_start = time.perf_counter()
        n += 1
        pos = (n - 1) % n_frames
        ladder = (n - 1) // n_frames + 1

        res = subprocess.run(['gphoto2', '--trigger-capture'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ms_elapsed = int((time.perf_counter() - t0) * 1000)

        if res.returncode == 0:
            logf(f"frame {n:3d}  ladder {ladder:2d}/{ladders_max:<2d}  pos {pos+1}/{n_frames}  EV {ev_offsets[pos]:<5s} {ev_shutters[pos]:<7s}  t+{ms_elapsed//1000}.{ms_elapsed%1000:03d}s")
            if pos == n_frames - 1:
                done_ladders += 1
        else:
            fails += 1
            logf(f"frame {n:3d}  ladder {ladder:2d}/{ladders_max:<2d}  pos {pos+1}/{n_frames}  *** FAILED ***")

        remain = max(0, int(end_time - time.perf_counter() + 0.999))
        elapsed_tot = time.perf_counter() - t0
        fill = min(22, int(elapsed_tot * 22 / args.duration))
        bar = "=" * fill + " " * (22 - fill)

        print(f"\r  LADDER {ladder:2d}/{ladders_max:<2d} [{bar}] frame {pos+1}/{n_frames}  EV {ev_offsets[pos]:<5s} {ev_shutters[pos]:<7s} T-{remain:02d}s ", end="", flush=True)

        next_cycle = cycle_start + (args.interval / 1000.0)
        while time.perf_counter() < next_cycle and time.perf_counter() < end_time:
            time.sleep(0.05)

    print("\n")
    ms_total = int((time.perf_counter() - t0) * 1000)
    partial = n % n_frames
    partial_str = f", 1 partial ({partial}/{n_frames} frames)" if partial else ""

    log(f"<<< DONE in {ms_total//1000}.{ms_total%1000:03d}s")
    log(f"    frames  : {n}   ({fails} failed)")
    log(f"    ladders : {done_ladders} complete{partial_str}")
    log(f"    coverage: ~{done_ladders} frames at each of the {n_frames} exposures")
    log("*** SOLAR FILTER BACK ON ***")

    total_elapsed = time.perf_counter() - script_start_time
    log(f"total run time: {total_elapsed:.3f}s (including setup & arming)")
    log("verify : python3 scripts/exif_summary.py <dir>     (checks the ladder really fired)")
    log("offload: python3 scripts/offload.py /path/to/card")

if __name__ == '__main__':
    main()
