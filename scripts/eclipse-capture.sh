#!/usr/bin/env bash
# Totality capture loop — manual start, in-camera bracket ladder.
#
# HOW IT WORKS (verified on the bench 2026-08-08):
#   With capturemode = "Bracketing S <step> Steps <n> Pictures", each trigger
#   fires ONE frame and the camera advances to the next exposure by itself.
#   After n frames the ladder restarts. So N triggers = N/n complete HDR ladders,
#   with ZERO --set-config calls during totality.
#
#   Measured firing order for a 5-frame bracket:  0, -1x, +1x, -2x, +2x  (x=step)
#   e.g. step 3.0, base 1/60 ->  1/60, 1/500, 1/8, 1/4000, 1s
#
# WHY NOT change settings per frame: a single --set-config costs ~1.6 s
# (0.9-2.2 s, highly variable). Five of those per ladder would burn ~8 s of an
# 85 s totality. The in-camera ladder costs nothing.
#
# GRACE PERIOD: default is 75 s, not the full 85 s of totality. Start ~5 s after
# C2 and stop ~5 s before C3. At 12 ladders vs 13 the data loss is trivial; the
# safety margin is not.
#
# ON LOGGING: gphoto2 --debug exists but is unusable inside the critical window
# (megabytes per call, and it slows every trigger). Instead this logs DERIVED
# state: the ladder is known in advance, so each frame's expected EV offset and
# shutter are computed ONCE at arm time and logged without ever querying the
# camera mid-run. Verify against reality afterwards with exif-summary.sh.
#
# Usage:
#   ./scripts/eclipse-capture.sh                 # arm, then press ENTER to fire
#   ./scripts/eclipse-capture.sh -d 75           # duration (default 75 s)
#   ./scripts/eclipse-capture.sh -i 1200         # ms between triggers
#   ./scripts/eclipse-capture.sh -a 20:29:07     # auto-start at a clock time
#
# WARNING: as of 2026-08-08 triggered frames were NOT reaching the card -- see
# PROJECT.md section 0. Verify frames persist BEFORE relying on this. Downloading
# costs 1.3-5.4 s/frame -- NEVER during totality.

set -uo pipefail
cd "$(dirname "$0")/.."

DURATION=75          # NOT 85: ~5 s grace at each end of totality.
INTERVAL_MS=1200     # must exceed the LONGEST frame in the ladder + overhead.
                     # base 1/60 -> longest is 1 s -> 1200 ms is about right.
                     # base 1/30 -> longest is 2 s -> use -i 2300.
START_AT=""
NOTE="totality"

while getopts "d:i:a:m:h" opt; do
  case $opt in
    d) DURATION="$OPTARG" ;;
    i) INTERVAL_MS="$OPTARG" ;;
    a) START_AT="$OPTARG" ;;
    m) NOTE="$OPTARG" ;;
    h) sed -n '2,34p' "$0"; exit 0 ;;
    *) exit 2 ;;
  esac
done

STAMP="$(date '+%Y%m%d-%H%M%S')"
LOG="logs/capture-$STAMP.log"
mkdir -p logs
log()  { printf '%s  %s\n' "$(date '+%H:%M:%S.%3N')" "$*" | tee -a "$LOG"; }
logf() { printf '%s  %s\n' "$(date '+%H:%M:%S.%3N')" "$*" >> "$LOG"; }
get()  { gphoto2 --get-config "$1" 2>/dev/null | sed -n 's/^Current: //p'; }

# --- Arm: everything expensive happens here, before the clock matters --------
log "=== eclipse-capture: $NOTE ==="

gphoto2 --auto-detect 2>/dev/null | grep -q 'usb:' || { log "FATAL: no camera"; exit 1; }

PROG="$(get expprogram)"; MODE="$(get capturemode)"
BASE="$(get shutterspeed)"; APER="$(get f-number)"; ISOV="$(get iso)"
QUAL="$(get imagequality)"; FOC="$(get focusmode)"; BATT="$(get batterylevel)"
EC="$(get exposurecompensation)"

log "camera : $PROG | $APER | ISO $ISOV | $QUAL | focus $FOC | EC $EC | batt $BATT"
log "bracket: $MODE"

NFRAMES=$(sed -n 's/.* \([0-9]\+\) Pictures$/\1/p' <<<"$MODE"); [[ -z "$NFRAMES" ]] && NFRAMES=1
STEP=$(sed -n 's/.*Bracketing [SC] \([0-9.]\+\) Steps.*/\1/p' <<<"$MODE"); [[ -z "$STEP" ]] && STEP=0

# Precompute the ladder ONCE: EV offsets in firing order + the shutter each
# should land on. Keeps the critical loop free of any computation or querying.
LADDER_TSV="$(python3 - "$NFRAMES" "$STEP" "$BASE" <<'PY'
import sys
n, step, base = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
try:
    b = (float(base.split('/')[0])/float(base.split('/')[1])) if '/' in base else float(base)
except Exception:
    b = None
offs = [0.0]
for k in range(1, n//2 + 1):
    offs += [-k*step, +k*step]
offs = offs[:n]
S = [30,25,20,15,13,10,8,6,5,4,3.2,2.5,2,1.6,1.3,1,0.8,0.6,0.5,0.4,1/3,1/4,1/5,1/6,1/8,
     1/10,1/13,1/15,1/20,1/25,1/30,1/40,1/50,1/60,1/80,1/100,1/125,1/160,1/200,1/250,
     1/320,1/400,1/500,1/640,1/800,1/1000,1/1250,1/1600,1/2000,1/2500,1/3200,1/4000,
     1/5000,1/6400,1/8000]
nm = lambda x: (f'{x:g}s' if x >= 1 else f'1/{round(1/x)}')
for o in offs:
    if b is None:
        print(f'{o:+.1f}\t?')
    else:
        t = b * (2 ** o)
        print(f'{o:+.1f}\t{nm(min(S, key=lambda s: abs(s - t)))}')
PY
)"
mapfile -t EV_OFFSETS < <(cut -f1 <<<"$LADDER_TSV")
mapfile -t EV_SHUTTERS < <(cut -f2 <<<"$LADDER_TSV")

TOTFRAMES=$(( DURATION * 1000 / INTERVAL_MS ))
LADDERS=$(( TOTFRAMES / NFRAMES ))                       # complete ladders expected
LADDERS_MAX=$(( (TOTFRAMES + NFRAMES - 1) / NFRAMES ))   # incl. a trailing partial
(( LADDERS_MAX < 1 )) && LADDERS_MAX=1
log "ladder : $NFRAMES frames x ${STEP} EV, base $BASE"
for i in $(seq 0 $((NFRAMES-1))); do
  logf "         pos $((i+1))/$NFRAMES   EV ${EV_OFFSETS[$i]}   -> ${EV_SHUTTERS[$i]}"
done
log "plan   : ${DURATION}s @ ${INTERVAL_MS}ms -> ~$LADDERS complete ladders (~$TOTFRAMES frames)"

[[ "$PROG" == "M" ]] || log "WARNING: expprogram=$PROG, not M — exposures may not be what you set"
[[ "$MODE" == Bracketing\ S\ * ]] || log "WARNING: not 'Bracketing S ...' — every frame will use the SAME exposure"
case "${BATT%\%}" in ''|*[!0-9]*) ;; *) (( ${BATT%\%} < 40 )) && log "WARNING: battery $BATT is low" ;; esac

# --- Go signal ---------------------------------------------------------------
if [[ -n "$START_AT" ]]; then
  TARGET=$(date -d "today $START_AT" +%s) || { log "FATAL: bad -a time"; exit 2; }
  (( TARGET < $(date +%s) )) && { log "FATAL: $START_AT already passed"; exit 2; }
  log "armed — auto-start at $START_AT"
  while (( $(date +%s) < TARGET )); do
    printf '\r  T-%3ds   ** FILTER OFF AT T-0 **  ' "$(( TARGET - $(date +%s) ))"; sleep 0.2
  done
  printf '\r%*s\r' 48 ''
else
  echo
  echo "  ┌──────────────────────────────────────────────────┐"
  echo "  │  ARMED.   Filter OFF at C2, then press ENTER.     │"
  echo "  │  Ctrl-C to abort.                                 │"
  echo "  └──────────────────────────────────────────────────┘"
  read -r
fi

# --- Critical window. No property writes, no camera queries. -----------------
T0=$(date +%s%3N); END=$(( T0 + DURATION * 1000 ))
N=0; FAILS=0; DONE_LADDERS=0
log ">>> GO — ${DURATION}s, target ~$LADDERS ladders"
echo

while (( $(date +%s%3N) < END )); do
  CYCLE=$(date +%s%3N)
  N=$((N+1))
  POS=$(( (N-1) % NFRAMES ))
  LADDER=$(( (N-1) / NFRAMES + 1 ))

  if gphoto2 --trigger-capture >/dev/null 2>&1; then
    MS=$(( $(date +%s%3N) - T0 ))
    logf "$(printf 'frame %3d  ladder %2d/%-2d  pos %d/%d  EV %-5s %-7s  t+%d.%03ds' \
      "$N" "$LADDER" "$LADDERS_MAX" "$((POS+1))" "$NFRAMES" \
      "${EV_OFFSETS[$POS]}" "${EV_SHUTTERS[$POS]}" "$((MS/1000))" "$((MS%1000))")"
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
  printf '\r  LADDER %2d/%-2d [%s] frame %d/%d  EV %-5s %-7s T-%02ds ' \
    "$LADDER" "$LADDERS_MAX" "$BAR" "$((POS+1))" "$NFRAMES" \
    "${EV_OFFSETS[$POS]}" "${EV_SHUTTERS[$POS]}" "$REMAIN"

  NEXT=$(( CYCLE + INTERVAL_MS ))
  while (( $(date +%s%3N) < NEXT && $(date +%s%3N) < END )); do sleep 0.05; done
done
printf '\n\n'

MS=$(( $(date +%s%3N) - T0 )); PARTIAL=$(( N % NFRAMES ))
log "<<< DONE in $((MS/1000)).$((MS%1000))s"
log "    frames  : $N   ($FAILS failed)"
log "    ladders : $DONE_LADDERS complete$( (( PARTIAL )) && printf ', 1 partial (%d/%d frames)' "$PARTIAL" "$NFRAMES" )"
log "    coverage: ~$DONE_LADDERS frames at each of the $NFRAMES exposures"
log "*** SOLAR FILTER BACK ON ***"
log "verify : ./scripts/exif-summary.sh <dir>     (checks the ladder really fired)"
log "offload: ./scripts/offload.sh /path/to/card"
