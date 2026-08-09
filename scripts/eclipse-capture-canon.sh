#!/usr/bin/env bash
# Totality capture loop for Canon EOS bodies (e.g. Canon EOS 550D)
# Tailored for Experiment 2 (Multispectral Thermography) & General Corona HDR.
#
# HOW IT WORKS:
#   1. Sets capturetarget = "Memory card" so frames write ONLY to the SD card during totality (zero USB transfer delay).
#   2. Cycles exposure ladder over USB (/main/capturesettings/shutterspeed) and triggers shutter (--trigger-capture).
#   3. AT THE END OF THE SCRIPT: Automatically downloads all newly captured photos from the SD card onto the PC!
#
# Default Thermography Ladder (Exp 2 - Brochure p. 49):
#   1. 1/320s  (Fast 1: Inner corona, prominences)
#   2. 1/160s  (Fast 2: Low corona)
#   3. 1/80s   (Mid 1: Mid corona)
#   4. 1/40s   (Mid 2: Mid corona)
#   5. 1/20s   (Slow 1: Outer corona)
#   6. 1/10s   (Slow 2: Long corona)
#
# Usage:
#   ./scripts/eclipse-capture-canon.sh                 # arm, then press ENTER at C2
#   ./scripts/eclipse-capture-canon.sh -d 75           # duration (default 75 s)
#   ./scripts/eclipse-capture-canon.sh -i 1000         # ms between triggers
#   ./scripts/eclipse-capture-canon.sh -a 20:29:07     # auto-start at clock time
#   ./scripts/eclipse-capture-canon.sh --no-download    # skip auto-download at end

set -uo pipefail
cd "$(dirname "$0")/.."

SCRIPT_START_TIME=$(date +%s%3N)
DURATION=75
INTERVAL_MS=1000
START_AT=""
AUTO_DOWNLOAD=1
NOTE="Canon Totality Capture (Experiment 2)"
SHUTTERS=("1/320" "1/160" "1/80" "1/40" "1/20" "1/10")

while [[ $# -gt 0 ]]; do
  case "$1" in
    -d) DURATION="$2"; shift 2 ;;
    -i) INTERVAL_MS="$2"; shift 2 ;;
    -a) START_AT="$2"; shift 2 ;;
    -m) NOTE="$2"; shift 2 ;;
    -s) IFS=' ' read -r -a SHUTTERS <<< "$2"; shift 2 ;;
    --no-download) AUTO_DOWNLOAD=0; shift ;;
    -h|--help) sed -n '2,20p' "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

# Kill any automounting GVFS processes that lock Canon USB interface
pkill -9 -f gvfsd-gphoto2 2>/dev/null || true
sleep 0.5

STAMP="$(date '+%Y%m%d-%H%M%S')"
LOG="logs/capture-canon-$STAMP.log"
mkdir -p logs captures/raw
log()  { printf '%s  %s\n' "$(date '+%H:%M:%S.%3N')" "$*" | tee -a "$LOG"; }
logf() { printf '%s  %s\n' "$(date '+%H:%M:%S.%3N')" "$*" >> "$LOG"; }
get()  { gphoto2 --get-config "$1" 2>/dev/null | sed -n 's/^Current: //p'; }

get_last_sd_index() {
  gphoto2 --list-files 2>/dev/null | awk '/#[0-9]+/ {num=$1} END {sub(/^#/, "", num); print num+0}'
}

log "=== eclipse-capture-canon: $NOTE ==="

gphoto2 --auto-detect 2>/dev/null | grep -q 'usb:' || { log "FATAL: no camera detected"; exit 1; }

# Force capture target to SD card
gphoto2 --set-config /main/settings/capturetarget="Memory card" >/dev/null 2>&1 || true

MODE="$(get /main/capturesettings/autoexposuremode)"
APER="$(get /main/capturesettings/aperture)"; ISOV="$(get /main/imgsettings/iso)"
QUAL="$(get /main/imgsettings/imageformat)"; BATT="$(get /main/status/batterylevel)"
TARGET="$(get /main/settings/capturetarget)"

# Record starting SD card index before totality begins
SD_START_INDEX=$(get_last_sd_index)
FIRST_NEW_INDEX=$(( SD_START_INDEX + 1 ))

log "camera : Canon EOS ($MODE) | f/$APER | ISO $ISOV | format $QUAL | target $TARGET | batt $BATT"
log "SD card: starting at file #$SD_START_INDEX"
log "ladder : ${#SHUTTERS[@]} frames (${SHUTTERS[*]})"

NFRAMES=${#SHUTTERS[@]}
TOTFRAMES=$(( DURATION * 1000 / INTERVAL_MS ))
LADDERS=$(( TOTFRAMES / NFRAMES ))
LADDERS_MAX=$(( (TOTFRAMES + NFRAMES - 1) / NFRAMES ))
(( LADDERS_MAX < 1 )) && LADDERS_MAX=1

log "plan   : ${DURATION}s @ ${INTERVAL_MS}ms interval -> ~$LADDERS complete ladders (~$TOTFRAMES frames)"

[[ "$MODE" == "Manual" ]] || log "WARNING: exposure mode=$MODE, not Manual — shutter setting may fail!"
case "${BATT%\%}" in ''|*[!0-9]*) ;; *) (( ${BATT%\%} < 40 )) && log "WARNING: battery $BATT is low" ;; esac

# --- Go signal ---------------------------------------------------------------
if [[ -n "$START_AT" ]]; then
  TARGET_SEC=$(date -d "today $START_AT" +%s) || { log "FATAL: bad -a time"; exit 2; }
  (( TARGET_SEC < $(date +%s) )) && { log "FATAL: $START_AT already passed"; exit 2; }
  log "armed — auto-start at $START_AT"
  while (( $(date +%s) < TARGET_SEC )); do
    printf '\r  T-%3ds   ** FILTER OFF AT T-0 **  ' "$(( TARGET_SEC - $(date +%s) ))"; sleep 0.2
  done
  printf '\r%*s\r' 48 ''
else
  echo
  echo "  ┌──────────────────────────────────────────────────┐"
  echo "  │  CANON ARMED. Filter OFF at C2, then press ENTER. │"
  echo "  │  Frames save to SD card during totality.        │"
  echo "  │  Ctrl-C to abort.                                │"
  echo "  └──────────────────────────────────────────────────┘"
  read -r
fi

# --- Critical window (Totality Loop - SD card only) ---------------------------
T0=$(date +%s%3N); END=$(( T0 + DURATION * 1000 ))
N=0; FAILS=0; DONE_LADDERS=0
log ">>> GO — ${DURATION}s, target ~$LADDERS ladders"
echo

while (( $(date +%s%3N) < END )); do
  CYCLE=$(date +%s%3N)
  N=$((N+1))
  POS=$(( (N-1) % NFRAMES ))
  LADDER=$(( (N-1) / NFRAMES + 1 ))
  TARGET_SHUTTER="${SHUTTERS[$POS]}"

  # Set shutter speed for current ladder step
  gphoto2 --set-config /main/capturesettings/shutterspeed="$TARGET_SHUTTER" >/dev/null 2>&1
  sleep 0.15

  # Trigger capture (saves to SD card)
  if gphoto2 --trigger-capture >/dev/null 2>&1; then
    MS=$(( $(date +%s%3N) - T0 ))
    logf "$(printf 'frame %3d  ladder %2d/%-2d  pos %d/%d  shutter %-7s  t+%d.%03ds' \
      "$N" "$LADDER" "$LADDERS_MAX" "$((POS+1))" "$NFRAMES" \
      "$TARGET_SHUTTER" "$((MS/1000))" "$((MS%1000))")"
    (( POS == NFRAMES-1 )) && DONE_LADDERS=$((DONE_LADDERS+1))
  else
    FAILS=$((FAILS+1))
    logf "$(printf 'frame %3d  ladder %2d/%-2d  pos %d/%d  *** FAILED ***' \
      "$N" "$LADDER" "$LADDERS_MAX" "$((POS+1))" "$NFRAMES")"
  fi

  MS=$(( $(date +%s%3N) - T0 ))
  REMAIN=$(( (END - $(date +%s%3N) + 999) / 1000 )); (( REMAIN < 0 )) && REMAIN=0
  FILL=$(( MS * 22 / (DURATION * 1000) )); (( FILL > 22 )) && FILL=22
  BAR="$(printf '%*s' "$FILL" '' | tr ' ' '=')$(printf '%*s' $((22-FILL)) '')"
  printf '\r  LADDER %2d/%-2d [%s] frame %d/%d  shutter %-7s T-%02ds ' \
    "$LADDER" "$LADDERS_MAX" "$BAR" "$((POS+1))" "$NFRAMES" \
    "$TARGET_SHUTTER" "$REMAIN"

  NEXT=$(( CYCLE + INTERVAL_MS ))
  while (( $(date +%s%3N) < NEXT && $(date +%s%3N) < END )); do sleep 0.02; done
done
printf '\n\n'

MS=$(( $(date +%s%3N) - T0 )); PARTIAL=$(( N % NFRAMES ))
log "<<< DONE totality capture in $((MS/1000)).$((MS%1000))s"
log "    frames  : $N   ($FAILS failed)"
log "    ladders : $DONE_LADDERS complete$( (( PARTIAL )) && printf ', 1 partial (%d/%d frames)' "$PARTIAL" "$NFRAMES" )"
log "    coverage: ~$DONE_LADDERS frames at each of the $NFRAMES exposures"
log "*** SOLAR FILTER BACK ON ***"

# --- Post-totality Auto-Download step ----------------------------------------
if [[ $AUTO_DOWNLOAD -eq 1 ]]; then
  SD_END_INDEX=$(get_last_sd_index)
  if (( SD_END_INDEX >= FIRST_NEW_INDEX )); then
    COUNT=$(( SD_END_INDEX - FIRST_NEW_INDEX + 1 ))
    log "=== Auto-downloading $COUNT new photos (#$FIRST_NEW_INDEX to #$SD_END_INDEX) from SD card to PC ==="
    pkill -9 -f gvfsd-gphoto2 2>/dev/null || true; sleep 0.3
    
    if gphoto2 --get-file "${FIRST_NEW_INDEX}-${SD_END_INDEX}" --filename "captures/raw/canon_%Y%m%d_%H%M%S_%n.%C" >/dev/null 2>&1; then
      log "✓ Successfully copied $COUNT photos to captures/raw/"
    else
      log "WARNING: Auto-download encountered an issue. Run: gphoto2 --get-all-files to copy manually."
    fi
  else
    log "Notice: No new files detected on SD card to download."
  fi
fi

TOTAL_ELAPSED=$(( $(date +%s%3N) - SCRIPT_START_TIME ))
log "total run time: $((TOTAL_ELAPSED/1000)).$((TOTAL_ELAPSED%1000))s (including setup, capture & PC offload)"
log "verify : ./scripts/exif-summary.sh captures/raw     (checks exposure ladder)"
log "offload: ./scripts/offload.sh /path/to/card"
