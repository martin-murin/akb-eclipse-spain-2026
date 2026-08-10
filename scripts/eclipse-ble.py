#!/usr/bin/env python
"""
ECLIPSE CAPTURE  --  Bluetooth, one press of ENTER, no cable.

    ~/miniconda3/envs/astro/bin/python scripts/eclipse-ble.py

WHAT IT DOES
  Repeatedly holds the shutter over BLE. With drive mode = Cont. Bracket
  3.0EV x 5, ONE held press fires the whole 5-frame ladder:

      1/4000 . 1/500 . 1/60 . 1/8 . 1s      (12 EV, ~1.7 s)

  So every burst is a complete HDR set. No ladder position to track, no
  settings changed during totality, nothing to touch on the camera.

  Default run is 95 s = C2 -> C3 + 10 s, so the first burst catches the
  diamond ring / Baily's beads on the way in and the last catches them on
  the way out. Frames land on the CARD.

MEASURED (2026-08-10, verified against the card by EXIF)
  hold 2.5 s   -- full 5-frame burst. 0.6 s truncated it to 4 (lost the 1 s rung)
  cadence 6 s  -- 5 x 85 MB = 425 MB to write at ~87 MB/s
  => ~15 bursts in 95 s = ~15 complete ladders

BEFORE YOU RUN
  camera: M mode . Cont. Bracket 3.0EV x 5 . base 1/60 . ISO 400 . f/8
          RAW . manual focus . Bluetooth Rmt Ctrl ON . card in . USB unplugged

ON THE DAY
  C2: filter OFF, press ENTER, look up.
  C3+10s: filter back ON.
"""
import argparse, asyncio, subprocess, sys, time
from bleak import BleakScanner, BleakClient

ADDR_DEFAULT = "74:7A:90:0B:FE:5E"
RC = "0000ff01-0000-1000-8000-00805f9b34fb"    # remote control (write)
ST = "0000ff02-0000-1000-8000-00805f9b34fb"    # status (notify)

FOCUS_DOWN, FOCUS_UP   = bytes([0x01, 0x06]), bytes([0x01, 0x07])
SHUT_DOWN, SHUT_UP     = bytes([0x01, 0x09]), bytes([0x01, 0x08])

LADDER = "1/4000 . 1/500 . 1/60 . 1/8 . 1s"


async def main(a):
    log_path = f"logs/ble-{time.strftime('%Y%m%d-%H%M%S')}.log"
    logf = open(log_path, "w")
    def log(msg):
        line = f"{time.strftime('%H:%M:%S')}  {msg}"
        print(line); logf.write(line + "\n"); logf.flush()

    # bluetoothd holding the link stops the camera advertising
    try:
        if "Connected: yes" in subprocess.run(
                ["bluetoothctl", "info", a.addr], capture_output=True,
                text=True, timeout=10).stdout:
            subprocess.run(["bluetoothctl", "disconnect", a.addr],
                           capture_output=True, timeout=15)
            await asyncio.sleep(3)
    except Exception:
        pass

    log(f"connecting to {a.addr}")
    dev = await BleakScanner.find_device_by_address(a.addr, timeout=20.0) or a.addr
    async with BleakClient(dev, timeout=25.0) as cli:
        if not cli.is_connected:
            log("FATAL: could not connect"); return 1

        frames = [0]
        try:
            await cli.start_notify(
                ST, lambda h, d: frames.__setitem__(
                    0, frames[0] + (1 if len(d) >= 3 and d[0] == 2 and d[2] == 0x20 else 0)))
        except Exception:
            pass   # notifications are a bonus; they undercount during bursts

        n_bursts = int(a.duration / a.cadence)
        log(f"connected.  ladder per burst: {LADDER}")
        log(f"plan: {a.duration:g}s at {a.cadence:g}s -> ~{n_bursts} bursts "
            f"= ~{n_bursts} ladders = ~{n_bursts*5} frames")

        print()
        print("   +--------------------------------------------------+")
        print("   |                                                  |")
        print("   |    FILTER OFF  --  then press ENTER              |")
        print("   |                                                  |")
        print("   +--------------------------------------------------+")
        await asyncio.get_event_loop().run_in_executor(None, sys.stdin.readline)

        t0 = time.time(); end = t0 + a.duration
        n = fails = 0
        log(f">>> GO  ({a.duration:g}s)")

        while time.time() < end:
            cyc = time.time()
            n += 1
            try:
                await cli.write_gatt_char(RC, FOCUS_DOWN, response=True)
                await asyncio.sleep(0.04)
                await cli.write_gatt_char(RC, SHUT_DOWN, response=True)
                await asyncio.sleep(a.hold)
                await cli.write_gatt_char(RC, SHUT_UP, response=True)
                await asyncio.sleep(0.04)
                await cli.write_gatt_char(RC, FOCUS_UP, response=True)
            except Exception as e:
                fails += 1
                logf.write(f"  burst {n} FAILED: {e}\n"); logf.flush()
                # never abort: a lost burst costs one ladder, stopping costs the eclipse

            el, left = time.time() - t0, max(0, end - time.time())
            bar = "#" * int(el / a.duration * 30)
            print(f"\r   BURST {n:2d}   [{bar:<30}]   T-{int(left):3d}s   ",
                  end="", flush=True)
            logf.write(f"  burst {n} at t+{el:.1f}s\n"); logf.flush()

            rest = a.cadence - (time.time() - cyc)
            if rest > 0:
                await asyncio.sleep(min(rest, max(0.0, end - time.time())))

        print("\n")
        await asyncio.sleep(1.0)
        log(f"<<< DONE in {time.time()-t0:.1f}s")
        log(f"    bursts sent : {n}  ({fails} failed)")
        log(f"    expected    : ~{n*5} frames on the card")
        log(f"    (status notifications undercount bursts -- trust the card)")
        print()
        print("   *** FILTER BACK ON ***")
        print()
        log(f"log: {log_path}")
    return 0


p = argparse.ArgumentParser()
p.add_argument("--addr", default=ADDR_DEFAULT)
p.add_argument("--duration", type=float, default=95.0,
               help="seconds to run (default 95 = C2 to C3+10s)")
p.add_argument("--hold", type=float, default=2.5,
               help="shutter hold per burst (2.5 s captures all 5 rungs)")
p.add_argument("--cadence", type=float, default=6.0,
               help="seconds between bursts (buffer needs ~5 s for 425 MB)")
sys.exit(asyncio.run(main(p.parse_args())))
