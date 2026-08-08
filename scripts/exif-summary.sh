#!/usr/bin/env bash
# Print the exposure of every frame in a directory — the way to VALIDATE that a
# bracket ladder actually did what you think it did.
#
# No exiftool on this box, so this uses a small pure-Python EXIF walker.
#
# Usage: ./scripts/exif-summary.sh captures/test/bracket-check

set -uo pipefail
DIR="${1:-captures}"

python3 - "$DIR" <<'PY'
import struct, glob, os, sys, collections

def exif(path):
    with open(path,'rb') as f: data = f.read(256*1024)
    off = 0
    if data[:2] == b'\xff\xd8':                      # JPEG: find APP1/Exif
        i = 2
        while i < len(data)-4:
            if data[i] != 0xFF: break
            marker, size = data[i+1], struct.unpack('>H', data[i+2:i+4])[0]
            if marker == 0xE1 and data[i+4:i+10] == b'Exif\x00\x00':
                off = i+10; break
            i += 2 + size
        if not off: return {}
    endian = '<' if data[off:off+2] == b'II' else '>'
    tags = {}
    def read_ifd(base):
        try: n = struct.unpack(endian+'H', data[base:base+2])[0]
        except struct.error: return
        for k in range(n):
            e = base + 2 + k*12
            try: tag, typ, cnt = struct.unpack(endian+'HHI', data[e:e+8])
            except struct.error: return
            valoff = struct.unpack(endian+'I', data[e+8:e+12])[0]
            if typ == 5 and cnt == 1:
                p = off + valoff
                if p+8 <= len(data):
                    num, den = struct.unpack(endian+'II', data[p:p+8])
                    tags[tag] = (num, den)
            else:
                tags[tag] = valoff
    read_ifd(off + struct.unpack(endian+'I', data[off+4:off+8])[0])
    if 0x8769 in tags: read_ifd(off + tags[0x8769])
    return tags

def fmt_ss(s):
    if not s: return "?"
    return f"1/{round(1/s)}" if s < 1 else f"{s:g}s"

d = sys.argv[1]
# JPEG first (universally parseable); fall back to any raw container.
# TIFF-based raws (ARW/CR2/NEF/DNG) parse with the same walker. CR3 is
# ISO-BMFF and will NOT parse here -- shoot RAW+JPEG on Canon R-series.
RAW_EXT = ('arw', 'cr2', 'cr3', 'nef', 'dng', 'raf', 'orf', 'rw2')
def find(exts):
    out = []
    for e in exts:
        pat = ''.join(f'[{c.lower()}{c.upper()}]' for c in e)
        out += glob.glob(os.path.join(d, '**', f'*.{pat}'), recursive=True)
    return sorted(out)
files = find(('jpg', 'jpeg')) or find(RAW_EXT)
if not files:
    print(f"no JPEG or raw files found under {d}"); sys.exit(1)
if files and files[0].lower().endswith('.cr3'):
    print("NOTE: CR3 is ISO-BMFF, not TIFF -- this parser cannot read it.")
    print("      Shoot RAW+JPEG and re-run, or use exiftool.\n")

print(f"{'file':<24} {'shutter':>9} {'aperture':>9} {'ISO':>6} {'MB':>7}")
print("-"*60)
hist = collections.Counter()
for p in files:
    t = exif(p)
    rat = lambda tag: (t[tag][0]/t[tag][1]) if isinstance(t.get(tag), tuple) and t[tag][1] else None
    ss, fn, iso = rat(0x829A), rat(0x829D), t.get(0x8827)
    hist[fmt_ss(ss)] += 1
    print(f"{os.path.basename(p):<24} {fmt_ss(ss):>9} "
          f"{('f/'+format(fn,'g')) if fn else '?':>9} {iso if isinstance(iso,int) else '?':>6} "
          f"{os.path.getsize(p)/1e6:>7.1f}")

print("-"*60)
print(f"{len(files)} frames, {len(hist)} distinct exposures")
for k, v in sorted(hist.items(), key=lambda kv: -kv[1]):
    print(f"   {k:>9}  x{v}")
if len(hist) == 1:
    print("\n  !! Only ONE exposure across all frames — the bracket did NOT advance.")
PY
