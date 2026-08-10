#!/usr/bin/env python3
"""
Offload frames after the event.
Usage:
    python3 scripts/offload.py /path/to/card/mount     # copy from card
    python3 scripts/offload.py --usb                   # pull whatever USB will give
"""

import sys
import os
import subprocess
import datetime
import shutil
import glob

def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/..")

    today_str = datetime.datetime.now().strftime('%Y%m%d')
    dest_dir = f"captures/{today_str}-eclipse"
    os.makedirs(dest_dir, exist_ok=True)

    arg = sys.argv[1] if len(sys.argv) > 1 else ""

    if arg == "--usb":
        print(f"Downloading from camera over USB into {dest_dir}/ ...")
        print("(slow: 1.3-5.4 s/frame — use a card reader for bulk offload)")
        res = subprocess.run(['gphoto2', '--get-all-files', '--filename', f"{dest_dir}/%f.%C"])
        if res.returncode != 0:
            print("\nUSB offload returned nothing. This is EXPECTED in PC Remote mode:")
            print("the card is invisible over PTP. Pull the card and re-run:")
            print(f"    python3 scripts/offload.py /path/to/card/mount")
            sys.exit(1)
    elif arg and os.path.isdir(arg):
        src_dir = arg
        print(f"Copying from card at {src_dir} -> {dest_dir}/")
        
        # Search for ARW, CR2, CR3, NEF, DNG, JPG files
        exts = ('*.arw', '*.ARW', '*.cr2', '*.CR2', '*.cr3', '*.CR3', '*.jpg', '*.JPG', '*.jpeg', '*.JPEG')
        found_files = []
        for ext in exts:
            found_files.extend(glob.glob(os.path.join(src_dir, '**', ext), recursive=True))

        if not found_files:
            print(f"No image files found under {src_dir}")
            sys.exit(1)

        copied = 0
        for fpath in found_files:
            rel_name = os.path.basename(fpath)
            dest_file = os.path.join(dest_dir, rel_name)
            shutil.copy2(fpath, dest_file)
            copied += 1
        print(f"Copied {copied} files.")
    else:
        print("Usage: python3 scripts/offload.py /path/to/card/mount    (or --usb)\n")
        print("Mounted volumes that look like camera cards:")
        try:
            res = subprocess.run(['lsblk', '-o', 'NAME,LABEL,SIZE,MOUNTPOINT'], capture_output=True, text=True)
            lines = [line for line in res.stdout.splitlines() if any(k in line.lower() for k in ('mmc', 'sdb', 'sdc', '/media', '/run/media'))]
            if lines:
                for line in lines:
                    print(f"  {line}")
            else:
                print("  (none found)")
        except Exception:
            print("  (unable to run lsblk)")
        sys.exit(2)

    arw_count = len(glob.glob(os.path.join(dest_dir, '*.[aA][rR][wW]'))) + len(glob.glob(os.path.join(dest_dir, '*.[cC][rR]2'))) + len(glob.glob(os.path.join(dest_dir, '*.[cC][rR]3')))
    jpg_count = len(glob.glob(os.path.join(dest_dir, '*.[jJ][pP][gG]'))) + len(glob.glob(os.path.join(dest_dir, '*.[jJ][pP][eE][gG]')))

    try:
        du_res = subprocess.run(['du', '-sh', dest_dir], capture_output=True, text=True)
        size_str = du_res.stdout.split()[0] if du_res.stdout else "?"
    except Exception:
        size_str = "?"

    print(f"\nOffloaded: {arw_count} RAW, {jpg_count} JPG  ->  {dest_dir}/  ({size_str})")
    print(f"Inspect the exposure ladder with:  python3 scripts/exif_summary.py {dest_dir}")

if __name__ == '__main__':
    main()
