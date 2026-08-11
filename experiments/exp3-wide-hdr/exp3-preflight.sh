#!/usr/bin/env bash
# Experiment 3 preflight — Nikon Z50, wide-angle HDR corona.
# Run before every rehearsal AND on eclipse day, before arming exp3-capture.sh.
#
# Checks in three groups:
#   1. things the HOST must get right (clock helpers, gvfs, free space)
#   2. things only a HUMAN can fix (focus, focal length, tripod)
#   3. things the script can set over USB (and does)
#
# Usage: ./exp3-preflight.sh

set -uo pipefail
cd "$(dirname "$0")"

MODEL="Nikon Z50"
PASS=0; FAIL=0
ok()   { printf '  \033[32m✓\033[0m %s\n' "$*"; PASS=$((PASS+1)); }
bad()  { printf '  \033[31m✗\033[0m %s\n' "$*"; FAIL=$((FAIL+1)); }
warn() { printf '  \033[33m!\033[0m %s\n' "$*"; }

echo "=== Host ==="

# uutils coreutils ignores date's %3N width modifier and returns nanoseconds.
# Any script doing `date +%s%3N` arithmetic then loops zero times. Silent, fatal.
T="$(date +%s%N)"; T="${T:0:13}"
if [[ ${#T} -eq 13 ]]; then ok "clock: truncated %N gives ms ($T)"
else bad "clock: cannot get epoch-ms — '${T}' (${#T} digits)"; fi
T3="$(date +%s%3N)"
if [[ ${#T3} -eq 13 ]]; then ok "date supports %3N (GNU coreutils)"
else warn "date IGNORES %3N (${#T3} digits — uutils coreutils). exp3-capture.sh handles this;"
     warn "  ../../scripts/eclipse-capture.sh does NOT — its totality loop would run 0 iterations."
fi

if pgrep -f '[g]vfsd-gphoto2' >/dev/null 2>&1; then
  warn "gvfsd-gphoto2 is running — it will steal the USB interface (exp3-capture.sh kills it)"
else ok "no gvfsd-gphoto2 holding the camera"; fi

# A hung gphoto2 from an earlier run holds the interface and makes every read
# come back empty. Report it; do NOT kill — the Sony (Exp 7) shares this host.
STRAY="$(pgrep -a -x gphoto2 2>/dev/null | grep -v "$$" || true)"
if [[ -n "$STRAY" ]]; then
  warn "a gphoto2 process is already running — if reads fail below, this is why:"
  while IFS= read -r l; do warn "    $l"; done <<<"$STRAY"
  warn "  do NOT blanket-kill gphoto2: the Sony rig shares this laptop"
else ok "no stray gphoto2 process"; fi

command -v gphoto2 >/dev/null && ok "gphoto2 $(gphoto2 --version 2>/dev/null | head -1 | awk '{print $2}')" \
                              || bad "gphoto2 not on PATH — conda activate astro"

echo
echo "=== Camera detection ==="
DETECT="$(gphoto2 --auto-detect 2>&1)"
PORT="$(grep "$MODEL" <<<"$DETECT" | awk '{print $NF}' | head -1)"
if [[ -n "$PORT" ]]; then
  ok "$MODEL on $PORT"
  NCAM=$(grep -c 'usb:' <<<"$DETECT")
  (( NCAM > 1 )) && warn "$NCAM cameras on this host — exp3-capture.sh pins by model, good"
else
  bad "No '$MODEL' detected. Camera on? USB cable seated?"
  echo; echo "Aborting — nothing else can be checked."; exit 1
fi
GP=(gphoto2 --port "$PORT")
get() { "${GP[@]}" --get-config "$1" 2>/dev/null | sed -n 's/^Current: //p'; }

want() {
  local path="$1" expect="$2" how="${3:-usb}" actual
  actual="$(get "$path")"
  if   [[ -z "$actual"        ]]; then bad "$path — unreadable (camera asleep?)"
  elif [[ "$actual" == "$expect" ]]; then ok "${path##*/} = $actual"
  elif [[ "$how" == "hand"    ]]; then bad "${path##*/} = '$actual', need '$expect'  →  FIX ON THE BODY"
  else bad "${path##*/} = '$actual', need '$expect'  →  fixable over USB"; fi
}

echo
echo "=== Must be fixed on the body (read-only over USB) ==="
want /main/capturesettings/expprogram M      hand
want /main/capturesettings/focusmode  Manual hand
warn "focal length: brochure wants 16 mm — check EXIF reads 16 mm / 24 mm equiv, then tape the zoom ring"
warn "framing: landscape orientation, horizon in the BOTTOM QUARTER of the frame"
warn "tripod: stable, no drive needed. Do not bump between C2 and C3."

echo
echo "=== Set over USB (exp3-capture.sh sets capturetarget itself) ==="
"${GP[@]}" --set-config capturetarget="Memory card" >/dev/null 2>&1
want /main/settings/capturetarget          "Memory card"
want /main/capturesettings/f-number        f/5.6
want /main/imgsettings/iso                 200
want /main/capturesettings/exposurecompensation 0

QUAL="$(get imagequality)"
case "$QUAL" in
  "NEF (Raw)") ok "imagequality = $QUAL" ;;
  NEF*)        warn "imagequality = $QUAL — brochure says RAW only; NEF+JPEG writes ~13% more per frame" ;;
  *)           bad  "imagequality = '$QUAL' — no RAW! Set 'NEF (Raw)'" ;;
esac

echo
echo "=== Capacity & power ==="
BATT="$(get batterylevel)"
case "${BATT%\%}" in
  ''|*[!0-9]*) warn "battery unreadable" ;;
  *) if   (( ${BATT%\%} >= 60 )); then ok "battery $BATT"
     elif (( ${BATT%\%} >= 40 )); then warn "battery $BATT — swap before totality"
     else bad "battery $BATT — TOO LOW, swap now"; fi ;;
esac

FREE="$("${GP[@]}" --storage-info 2>/dev/null | sed -n 's/^free=\([0-9]*\).*/\1/p' | head -1)"
if [[ -n "$FREE" ]]; then
  MB=$(( FREE / 1024 ))
  # ~97 frames worst case at ~28 MB (NEF+JPEG) = ~2.7 GB
  if (( MB > 8000 )); then ok "card free: ${MB} MB (need ~2700 MB for a full run)"
  elif (( MB > 3000 )); then warn "card free: ${MB} MB — tight; clear old frames"
  else bad "card free: ${MB} MB — NOT ENOUGH for a full totality run"; fi
else warn "could not read free space"; fi

echo
echo "=== Dry run of the capture plan ==="
./exp3-capture.sh -t 2>&1 | sed -n 's/^[0-9:.]*  /  /p' | grep -E "ladder|est\.|target" || warn "dry run produced no plan"

echo
printf '  %d passed, %d failed\n' "$PASS" "$FAIL"
if (( FAIL )); then
  printf '  \033[31mNOT READY\033[0m — fix the ✗ items above.\n'; exit 1
else
  printf '  \033[32mREADY\033[0m — arm with:  ./exp3-capture.sh\n'
fi
