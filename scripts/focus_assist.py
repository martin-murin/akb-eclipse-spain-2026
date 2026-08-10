#!/usr/bin/env python3
"""
Interactive remote focus helper (Python version).
Sends manual focus and live-view zoom commands over USB while you watch the camera screen.
Usage:
    python3 scripts/focus_assist.py
"""

import sys
import os
import subprocess
import time
import datetime
import tty
import termios

def gp(*args):
    try:
        subprocess.run(['gphoto2'] + list(args), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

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

def getch():
    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(sys.stdin.fileno())
        ch = sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
    return ch

def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/..")

    mode = get_config("focusmode")
    if mode != "Manual":
        print(f"  WARNING: camera focusmode={mode} (want Manual)")

    print("""
  ┌──────────────────────────────────────────────────────────┐
  │  REMOTE FOCUS ASSIST                                      │
  │                                                           │
  │  Watch the CAMERA SCREEN. This script only sends nudges.  │
  │                                                           │
  │    + / =   focus FAR  (step 1)      F  far,  step 5       │
  │    - / _   focus NEAR (step 1)      N  near, step 5       │
  │    m       toggle magnified live view                     │
  │    w a s d pan the magnifier                              │
  │    t       test frame -> downloads for a real check        │
  │    q       quit                                           │
  │                                                           │
  │  Focus on the SOLAR LIMB (filter on!) -- the sharpest      │
  │  edge available. Infinity is NOT at the hard stop.         │
  └──────────────────────────────────────────────────────────┘
""")

    mag = False
    nudge = 0

    while True:
        try:
            k = getch()
        except KeyboardInterrupt:
            break

        if k in ('+', '='):
            gp('--set-config', 'manualfocus=1')
            nudge += 1
            print(f"\r  far  +1   (net {nudge})")
        elif k in ('-', '_'):
            gp('--set-config', 'manualfocus=-1')
            nudge -= 1
            print(f"\r  near -1   (net {nudge})")
        elif k == 'F':
            gp('--set-config', 'manualfocus=5')
            nudge += 5
            print(f"\r  far  +5   (net {nudge})")
        elif k == 'N':
            gp('--set-config', 'manualfocus=-5')
            nudge -= 5
            print(f"\r  near -5   (net {nudge})")
        elif k == 'm':
            if mag:
                gp('--set-config', 'focusmagnifyexit=1')
                mag = False
                print("\r  magnify OFF")
            else:
                gp('--set-config', 'focusmagnify=1')
                mag = True
                print("\r  magnify ON")
        elif k == 'w':
            gp('--set-config', 'focusmagnifyup=1')
            print("\r  pan up")
        elif k == 's':
            gp('--set-config', 'focusmagnifydown=1')
            print("\r  pan down")
        elif k == 'a':
            gp('--set-config', 'focusmagnifyleft=1')
            print("\r  pan left")
        elif k == 'd':
            gp('--set-config', 'focusmagnifyright=1')
            print("\r  pan right")
        elif k == 't':
            os.makedirs("captures/test/focus", exist_ok=True)
            stamp = datetime.datetime.now().strftime('%H%M%S')
            fname = f"captures/test/focus/focus-{stamp}.%C"
            print("\r  capturing test frame...")
            res = subprocess.run(
                ['gphoto2', '--capture-image-and-download', '--filename', fname],
                capture_output=True, text=True
            )
            if res.returncode == 0:
                files = sorted(os.listdir("captures/test/focus"))
                last = files[-1] if files else fname
                print(f"\r  saved -> {last}")
            else:
                print("\r  capture failed")
        elif k == 'q':
            if mag:
                gp('--set-config', 'focusmagnifyexit=1')
            print(f"\r  done. net focus nudge from start: {nudge} steps")
            print("  TAPE THE FOCUS RING NOW, and disable camera auto-sleep.")
            break

if __name__ == '__main__':
    main()
