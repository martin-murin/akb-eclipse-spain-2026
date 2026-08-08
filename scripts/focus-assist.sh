#!/usr/bin/env bash
# Interactive remote focus helper.
#
# THE DIVISION OF LABOUR: this script drives the focus motor over USB; YOU watch
# the camera's magnified live view and decide when it's sharp. gphoto2 cannot see
# the image, so it cannot judge focus -- but driving focus remotely means nobody
# touches the rig, so there is no vibration and nothing gets knocked out of
# alignment. That is strictly better than turning the ring by hand.
#
# Verified: with the lens switch on MF, both manualfocus and focusmagnify accept
# commands without error. Whether the optics actually move is what YOU confirm on
# screen the first time you run this.
#
# Usage: ./scripts/focus-assist.sh
#
#   +/=  nudge focus FAR   (larger step with F)
#   -/_  nudge focus NEAR  (larger step with N)
#   m    toggle magnified live view
#   arrows (wasd) pan the magnifier
#   t    take a test frame and download it for a pixel-level check
#   q    quit

set -uo pipefail
cd "$(dirname "$0")/.."

say() { printf '  %s\n' "$*"; }
gp()  { gphoto2 "$@" >/dev/null 2>&1; }

MODE="$(gphoto2 --get-config focusmode 2>/dev/null | sed -n 's/^Current: //p')"
[[ "$MODE" == "Manual" ]] || say "WARNING: camera focusmode=$MODE (want Manual)"

cat <<'EOF'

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

EOF

MAG=0
NUDGE=0
while true; do
  read -rsn1 k
  case "$k" in
    '+'|'=') gp --set-config manualfocus=1;  NUDGE=$((NUDGE+1)); say "far  +1   (net $NUDGE)" ;;
    '-'|'_') gp --set-config manualfocus=-1; NUDGE=$((NUDGE-1)); say "near -1   (net $NUDGE)" ;;
    'F')     gp --set-config manualfocus=5;  NUDGE=$((NUDGE+5)); say "far  +5   (net $NUDGE)" ;;
    'N')     gp --set-config manualfocus=-5; NUDGE=$((NUDGE-5)); say "near -5   (net $NUDGE)" ;;
    'm')
      if (( MAG )); then gp --set-config focusmagnifyexit=1; MAG=0; say "magnify OFF"
      else               gp --set-config focusmagnify=1;     MAG=1; say "magnify ON"; fi ;;
    'w') gp --set-config focusmagnifyup=1;    say "pan up" ;;
    's') gp --set-config focusmagnifydown=1;  say "pan down" ;;
    'a') gp --set-config focusmagnifyleft=1;  say "pan left" ;;
    'd') gp --set-config focusmagnifyright=1; say "pan right" ;;
    't')
      mkdir -p captures/test/focus
      F="captures/test/focus/focus-$(date +%H%M%S).%C"
      say "capturing test frame..."
      gphoto2 --capture-image-and-download --filename "$F" >/dev/null 2>&1 \
        && say "saved -> $(ls -t captures/test/focus/ | head -1)" \
        || say "capture failed" ;;
    'q')
      (( MAG )) && gp --set-config focusmagnifyexit=1
      say "done. net focus nudge from start: $NUDGE steps"
      say "TAPE THE FOCUS RING NOW, and disable camera auto-sleep."
      exit 0 ;;
  esac
done
