#!/usr/bin/env python3
"""
Print the exposure of every frame in a directory — validate bracket ladders from real EXIF.
Usage:
    python3 scripts/exif_summary.py [dir]
"""

import struct
import glob
import os
import sys
import collections

def exif(path):
    with open(path, 'rb') as f:
        data = f.read(256 * 1024)
    off = 0
    if data[:2] == b'\xff\xd8':  # JPEG: find APP1/Exif
        i = 2
        while i < len(data) - 4:
            if data[i] != 0xFF:
                break
            marker, size = data[i+1], struct.unpack('>H', data[i+2:i+4])[0]
            if marker == 0xE1 and data[i+4:i+10] == b'Exif\x00\x00':
                off = i + 10
                break
            i += 2 + size
        if not off:
            return {}
    
    endian = '<' if data[off:off+2] == b'II' else '>'
    tags = {}
    
    def read_ifd(base):
        try:
            n = struct.unpack(endian + 'H', data[base:base+2])[0]
        except struct.error:
            return
        for k in range(n):
            e = base + 2 + k * 12
            try:
                tag, typ, cnt = struct.unpack(endian + 'HHI', data[e:e+8])
            except struct.error:
                return
            valoff = struct.unpack(endian + 'I', data[e+8:e+12])[0]
            if typ == 5 and cnt == 1:
                p = off + valoff
                if p + 8 <= len(data):
                    num, den = struct.unpack(endian + 'II', data[p:p+8])
                    tags[tag] = (num, den)
            else:
                tags[tag] = valoff

    try:
        ifd0_off = off + struct.unpack(endian + 'I', data[off+4:off+8])[0]
        read_ifd(ifd0_off)
        if 0x8769 in tags:
            read_ifd(off + tags[0x8769])
    except Exception:
        pass

    return tags

def fmt_ss(s):
    if not s:
        return "?"
    return f"1/{round(1/s)}" if s < 1 else f"{s:g}s"

def main():
    target_dir = sys.argv[1] if len(sys.argv) > 1 else "captures"
    raw_exts = ('arw', 'cr2', 'cr3', 'nef', 'dng', 'raf', 'orf', 'rw2')

    def find_files(exts):
        out = []
        for e in exts:
            pattern = os.path.join(target_dir, '**', f'*.{e}')
            out.extend(glob.glob(pattern, recursive=True))
            pattern_upper = os.path.join(target_dir, '**', f'*.{e.upper()}')
            out.extend(glob.glob(pattern_upper, recursive=True))
        return sorted(list(set(out)))

    files = find_files(('jpg', 'jpeg')) or find_files(raw_exts)
    if not files:
        print(f"no JPEG or raw files found under {target_dir}")
        sys.exit(1)

    if files[0].lower().endswith('.cr3'):
        print("NOTE: CR3 is ISO-BMFF, not TIFF -- this parser cannot read it.")
        print("      Shoot RAW+JPEG and re-run, or use exiftool.\n")

    print(f"{'file':<32} {'shutter':>9} {'aperture':>9} {'ISO':>6} {'MB':>7}")
    print("-" * 68)
    hist = collections.Counter()

    for p in files:
        t = exif(p)
        rat = lambda tag: (t[tag][0] / t[tag][1]) if isinstance(t.get(tag), tuple) and t[tag][1] else None
        ss = rat(0x829A)
        fn = rat(0x829D)
        iso = t.get(0x8827)
        hist[fmt_ss(ss)] += 1
        fn_str = f"f/{fn:g}" if fn else "?"
        iso_str = str(iso) if isinstance(iso, int) else "?"
        size_mb = os.path.getsize(p) / 1e6
        print(f"{os.path.basename(p):<32} {fmt_ss(ss):>9} {fn_str:>9} {iso_str:>6} {size_mb:>7.1f}")

    print("-" * 68)
    print(f"{len(files)} frames, {len(hist)} distinct exposures")
    for k, v in sorted(hist.items(), key=lambda kv: -kv[1]):
        print(f"   {k:>9}  x{v}")
    if len(hist) == 1:
        print("\n  !! Only ONE exposure across all frames — the bracket did NOT advance.")

if __name__ == '__main__':
    main()
