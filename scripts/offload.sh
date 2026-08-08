#!/usr/bin/env bash
# Offload frames after the event.
#
# IMPORTANT: in Sony "PC Remote" mode the SD card is NOT exposed over PTP
# (`--storage-info` is empty, `--list-files` returns 0). So there are two paths:
#
#   1. CARD READER (preferred, and much faster): pull the card, mount it, and
#      point this script at the mount:   ./scripts/offload.sh /media/martin/EOS_DIGITAL
#   2. USB download: only works for frames still in camera SDRAM, and costs
#      1.3-5.4 s per frame. Fine for a handful, useless for hundreds.
#
# Usage:
#   ./scripts/offload.sh /path/to/card/mount     # copy from card
#   ./scripts/offload.sh --usb                   # pull whatever USB will give

set -uo pipefail
cd "$(dirname "$0")/.."

DEST="captures/$(date '+%Y%m%d')-eclipse"
mkdir -p "$DEST"

if [[ "${1:-}" == "--usb" ]]; then
  echo "Downloading from camera over USB into $DEST/ ..."
  echo "(slow: 1.3-5.4 s/frame — use a card reader for bulk offload)"
  gphoto2 --get-all-files --filename "$DEST/%f.%C" || {
    echo
    echo "USB offload returned nothing. This is EXPECTED in PC Remote mode:"
    echo "the card is invisible over PTP. Pull the card and re-run:"
    echo "    ./scripts/offload.sh /path/to/card/mount"
    exit 1
  }
elif [[ -n "${1:-}" && -d "${1:-}" ]]; then
  SRC="$1"
  echo "Copying from card at $SRC -> $DEST/"
  find "$SRC" -type f \( -iname '*.arw' -o -iname '*.jpg' \) -print0 \
    | rsync -ah --info=progress2 --files-from=- --from0 / "$DEST/" 2>/dev/null \
    || cp -av "$SRC"/DCIM/*/*.{ARW,JPG,arw,jpg} "$DEST/" 2>/dev/null
else
  echo "Usage: $0 /path/to/card/mount    (or --usb)"
  echo
  echo "Mounted volumes that look like camera cards:"
  lsblk -o NAME,LABEL,SIZE,MOUNTPOINT 2>/dev/null | grep -Ei 'mmc|sd[b-z]|/media|/run/media' || echo "  (none found)"
  exit 2
fi

echo
ARW=$(find "$DEST" -iname '*.arw' | wc -l)
JPG=$(find "$DEST" -iname '*.jpg' | wc -l)
echo "Offloaded: $ARW ARW, $JPG JPG  ->  $DEST/  ($(du -sh "$DEST" | cut -f1))"
echo "Inspect the exposure ladder with:  ./scripts/exif-summary.sh $DEST"
