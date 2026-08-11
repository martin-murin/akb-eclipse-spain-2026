#!/usr/bin/env bash
# Experiment 3 — Wide-angle HDR corona (Nikon Z50).  Totality capture loop.
#
# HOW IT WORKS (measured on the bench 2026-08-10 — see FINDINGS.md):
#   Each frame is one process:  --set-config shutterspeed=X --trigger-capture
#   On the Z50 the property write is essentially free when folded into the
#   capture, so unlike the Sony (scripts/eclipse-capture.sh) this script can
#   drive the brochure's exposure ladder literally, per frame, from the host.
#
#   Measured steady-state cost per step:
#     1/2000 0.67s   1/500 0.75s   1/125 0.80s   1/30 0.71s
#     1/8    0.82s   1/2   1.28s   2s    2.76s
#   Full 7-step ladder = 7.8 s.  Fast 4 steps (corona only) = 2.95 s.
#
# ★ COUNTED, NOT TIMED. The run is a fixed number of ladders and passes. The
#   clock does not control anything — no deadline, no `while now < end`. Time is
#   only ever MEASURED, for the log.
#
#   Why: the timing approach failed silently. This box ships uutils coreutils,
#   whose `date` ignores the %3N width modifier and returns nanoseconds, so
#   `date +%s%3N` yields a 19-digit number and a `while now < T0+75000` loop
#   exits after ZERO iterations — shooting nothing and reporting success.
#   (That is a live bug in scripts/eclipse-capture.sh. See FINDINGS.md §4.6.)
#   A counted loop cannot fail that way. We know what each frame costs, so we
#   set the count instead and let the frames define the duration.
#
#   Overrunning C3 is harmless HERE: at 16 mm there is no solar filter to refit
#   and no sensor risk, and the brochure wants frames after totality anyway for
#   the purple-light glow. Do NOT copy this reasoning to the 500 mm rig.
#
# LADDER SHAPE — "corona-weighted" (default):
#   Steps 5-7 (1/8, 1/2, 2s) expose the landscape, which barely changes across
#   85 s; looping all seven would spend ~55% of totality on near-duplicates.
#   So: a COMPLETE 7-step ladder at the start, at mid-totality (max eclipse,
#   the darkest sky and the money shot), and at the end — three fully mergeable
#   HDR sets — with the fast corona steps looped in the gaps.
#   Use -f to shoot the literal brochure loop (all 7, end to end) instead.
#
# --trigger-capture, NOT --capture-image-and-download:
#   Frames stay on the card. Downloading costs 11-14 s/frame over the Z50's
#   USB 2.0 link and, without --keep, DELETES the card copy. Offload afterwards.
#   Verified: 21 triggers -> 21 frames on card, every shutter correct in EXIF.
#
# TWO CAMERAS ON ONE HOST: this rig shares a laptop with the Sony (Exp 7), so
#   the body is pinned by model name at arm time — USB device numbers change on
#   replug, hard-coded ports do not survive. Exp 3 moves almost no data over USB
#   (trigger only), so it should not contend with the Sony's 85 MB/frame reads.
#
# Usage:
#   ./exp3-capture.sh                 # arm, ENTER at C2. Defaults ~= 79 s.
#   ./exp3-capture.sh -n 19           # fast corona passes between the ladders
#   ./exp3-capture.sh -F 3            # complete 7-step ladders (open/mid/close)
#   ./exp3-capture.sh -f -L 10        # literal brochure loop, 10 full ladders
#   ./exp3-capture.sh -p 2            # +2 full ladders after C3 (purple light)
#   ./exp3-capture.sh -a 20:29:02     # auto-start at a clock time instead
#   ./exp3-capture.sh -P usb:001,006  # pin an explicit port
#   ./exp3-capture.sh -t              # dry run: plan only, no shutter fired
#
# NO SOLAR FILTER is involved. At 16 mm the Sun is tiny; there is nothing to
# remove at C2 and nothing to refit at C3. Nobody needs to touch the camera.

set -uo pipefail
cd "$(dirname "$0")"

MODEL="Nikon Z50"
BUDGET_S=85          # Zaragoza totality, for the plan sanity-check only
NFULL=3              # complete 7-step ladders: open, max eclipse, close
NFAST=19             # fast corona passes, split evenly between the gaps
NLADDERS=10          # -f mode: number of complete ladders
FULL_LOOP=0
POST=0               # extra full ladders after the main run (purple light)
START_AT=""
PORT=""
DRYRUN=0
NOTE="exp3-totality"

while getopts "n:F:L:p:a:P:m:fth" opt; do
  case $opt in
    n) NFAST="$OPTARG" ;;
    F) NFULL="$OPTARG" ;;
    L) NLADDERS="$OPTARG" ;;
    p) POST="$OPTARG" ;;
    a) START_AT="$OPTARG" ;;
    P) PORT="$OPTARG" ;;
    m) NOTE="$OPTARG" ;;
    f) FULL_LOOP=1 ;;
    t) DRYRUN=1 ;;
    h) sed -n '2,60p' "$0"; exit 0 ;;
    *) exit 2 ;;
  esac
done

# Brochure Exp 3 ladder (p. 56-59), shortest -> longest.
LAD_VAL=(0.0005s 0.0020s 0.0080s 0.0333s 0.1250s 0.5000s 2.0000s)
LAD_LAB=(1/2000  1/500   1/125   1/30    1/8     1/2     2s)
LAD_TGT=("inner corona" "mid corona" "outer corona" "stars/planets" \
         "horizon+sky" "landscape shadow" "deep foreground")
LAD_MS=( 670 750 800 710 820 1280 2760)          # measured; PLANNING ONLY
NSTEP=${#LAD_VAL[@]}
FASTN=4                                          # steps 1-4 = the corona steps

FULL_MS=0; for m in "${LAD_MS[@]}";        do FULL_MS=$((FULL_MS+m)); done
FAST_MS=0; for i in $(seq 0 $((FASTN-1))); do FAST_MS=$((FAST_MS+LAD_MS[i])); done

STAMP="$(date '+%Y%m%d-%H%M%S')"
LOG="logs/exp3-$STAMP.log"
mkdir -p logs

# Clock is used for the LOG ONLY — never for control flow. Even so, do not use
# `date +%s%3N`/`%3N`: uutils coreutils ignores the width modifier and returns
# nanoseconds. Truncating %N is correct on both uutils and GNU.
now() { local t; t="$(date +%s%N)"; printf '%s' "${t:0:13}"; }   # epoch ms
ts()  { local t; t="$(date '+%H:%M:%S.%N')"; printf '%s' "${t:0:12}"; }
log()  { printf '%s  %s\n' "$(ts)" "$*" | tee -a "$LOG"; }
logf() { printf '%s  %s\n' "$(ts)" "$*" >> "$LOG"; }

# ---------------------------------------------------------------- arm --------
log "=== exp3-capture: $NOTE ==="

# The desktop auto-mounter claims the USB interface and respawns on demand.
# The [g] bracket stops pkill matching its own caller's command line — without
# it, running this from a one-liner that contains the pattern kills the shell.
pkill -f '[g]vfsd-gphoto2' 2>/dev/null && { log "killed gvfsd-gphoto2"; sleep 1; }

# Deliberately NOT killing stray gphoto2 processes: the Sony (Exp 7) runs on
# this same host and blanket-killing gphoto2 would take its capture down too.

DETECT="$(gphoto2 --auto-detect 2>/dev/null)"
NCAM=$(grep -c 'usb:' <<<"$DETECT")
if [[ -z "$PORT" ]]; then
  PORT="$(grep "$MODEL" <<<"$DETECT" | awk '{print $NF}' | head -1)"
fi
[[ -z "$PORT" ]] && { log "FATAL: no '$MODEL' found. Detected:"; log "$DETECT"; exit 1; }
GP=(gphoto2 --port "$PORT")
log "camera : $MODEL on $PORT   ($NCAM camera(s) on this host)"
(( NCAM > 1 )) && log "note   : more than one camera present — pinned by model name"

get() { "${GP[@]}" --get-config "$1" 2>/dev/null | sed -n 's/^Current: //p'; }

# Prove the camera actually answers BEFORE trusting any later read. A hung
# gphoto2 from a previous run holds the USB interface, and then every --get-config
# returns empty — which would otherwise look like a camera set up wrongly.
if [[ -z "$(get expprogram)" ]]; then
  log "FATAL: camera detected but not responding on $PORT."
  log "       Something else holds the interface. Check with:"
  log "         fuser -v /dev/bus/usb/$(tr ',' '/' <<<"${PORT#usb:}")"
  log "       Usually a stray gphoto2 from an earlier run, or gvfsd-gphoto2."
  exit 1
fi

# Frames must land on the card, not in the camera's SDRAM. This is the single
# most important setting and it defaults WRONG ("Internal RAM") — set it every
# run, never assume it survived a power-cycle. See FINDINGS.md §4.1.
"${GP[@]}" --set-config capturetarget="Memory card" >/dev/null 2>&1
CT="$(get capturetarget)"
[[ "$CT" == "Memory card" ]] \
  && log "target : $CT" \
  || { log "FATAL: capturetarget='$CT', must be 'Memory card' — frames would be lost"; exit 1; }

PROG="$(get expprogram)"; APER="$(get f-number)"; ISOV="$(get iso)"
QUAL="$(get imagequality)"; FOC="$(get focusmode)"; BATT="$(get batterylevel)"
EC="$(get exposurecompensation)"; MODE="$(get capturemode)"
log "config : $PROG | $APER | ISO $ISOV | $QUAL | focus $FOC | EC $EC | batt $BATT | $MODE"

# Fail loud on anything that would silently ruin the set.
FATAL=0
[[ "$PROG" == "M"      ]] || { log "WARNING: expprogram=$PROG, not M — exposures will not be what you set"; FATAL=1; }
[[ "$APER" == "f/5.6"  ]] || log "WARNING: aperture $APER, brochure specifies f/5.6"
[[ "$ISOV" == "200"    ]] || log "WARNING: ISO $ISOV, brochure specifies 200"
[[ "$EC"   == "0"      ]] || log "WARNING: exposure compensation $EC, should be 0"
[[ "$FOC"  == "Manual" ]] || log "WARNING: focus mode '$FOC' — set MF on the body and tape the ring (cannot be set over USB)"
[[ "$QUAL" == NEF*     ]] || log "WARNING: image quality '$QUAL' — brochure specifies RAW"
case "${BATT%\%}" in ''|*[!0-9]*) ;; *) (( ${BATT%\%} < 40 )) && log "WARNING: battery $BATT is low" ;; esac
(( FATAL )) && log "^^^ fix the above before firing, or expect an unusable set"

# ---------------------------------------------------------------- plan -------
# Everything below is decided HERE, before the shutter matters. The run loop
# then just executes a fixed count.
if (( FULL_LOOP )); then
  GAP1=0; GAP2=0
  TOTFRAMES=$(( NLADDERS * NSTEP ))
  EST_MS=$(( NLADDERS * FULL_MS ))
  log "ladder : LITERAL brochure loop — $NLADDERS complete ladders x $NSTEP steps"
else
  GAP1=$(( (NFAST + 1) / 2 )); GAP2=$(( NFAST - GAP1 ))
  TOTFRAMES=$(( NFULL * NSTEP + NFAST * FASTN ))
  EST_MS=$(( NFULL * FULL_MS + NFAST * FAST_MS ))
  log "ladder : corona-weighted — $NFULL full ladders (open/max/close) + $NFAST fast passes"
  log "         sequence: FULL, ${GAP1}x fast, FULL, ${GAP2}x fast, FULL"
  log "         full = $NSTEP steps, ${FULL_MS}ms   fast = steps 1-$FASTN, ${FAST_MS}ms"
fi
(( POST > 0 )) && { TOTFRAMES=$(( TOTFRAMES + POST * NSTEP )); EST_MS=$(( EST_MS + POST * FULL_MS )); }

log "plan   : $TOTFRAMES frames, est. $((EST_MS/1000)).$(( (EST_MS%1000)/100 ))s  (budget ${BUDGET_S}s totality)"
if (( EST_MS > BUDGET_S * 1000 )); then
  log "WARNING: estimate exceeds totality by $(( (EST_MS - BUDGET_S*1000) / 1000 ))s."
  (( POST > 0 )) && log "         (that is expected — you asked for $POST post-C3 ladders)"
fi
for i in "${!LAD_VAL[@]}"; do
  logf "$(printf '         step %d  %-7s %-9s %-18s %5dms%s' \
    "$((i+1))" "${LAD_LAB[$i]}" "${LAD_VAL[$i]}" "${LAD_TGT[$i]}" "${LAD_MS[$i]}" \
    "$( (( i < FASTN )) && printf '  [fast]' )")"
done
log "output : card only, no download  (offload afterwards)"
(( POST > 0 )) && log "post   : +$POST full ladders past C3 for purple light — RE-CHECK EXPOSURES on the day"

if (( DRYRUN )); then log "--- dry run, nothing fired ---"; exit 0; fi

# ---------------------------------------------------------------- fire -------
N=0; FAILS=0; FULLS=0; FASTS=0; T0=0

# One frame. Never queries the camera, never consults a deadline.
shoot() {
  local i="$1" kind="$2" ms
  N=$((N+1))
  if "${GP[@]}" --set-config shutterspeed="${LAD_VAL[$i]}" --trigger-capture >/dev/null 2>&1; then
    ms=$(( $(now) - T0 ))
    logf "$(printf 'frame %3d/%3d  %-4s step %d/%d  %-7s %-18s t+%d.%03ds' \
      "$N" "$TOTFRAMES" "$kind" "$((i+1))" "$NSTEP" "${LAD_LAB[$i]}" "${LAD_TGT[$i]}" \
      "$((ms/1000))" "$((ms%1000))")"
  else
    FAILS=$((FAILS+1))
    logf "$(printf 'frame %3d/%3d  %-4s step %d  %-7s *** FAILED ***' \
      "$N" "$TOTFRAMES" "$kind" "$((i+1))" "${LAD_LAB[$i]}")"
  fi
  # Progress is frames done / frames planned — no clock involved.
  local fill=$(( N * 24 / TOTFRAMES )); (( fill > 24 )) && fill=24
  printf '\r  [%s%s] %-4s %-7s  %3d/%-3d ' \
    "$(printf '%*s' "$fill" '' | tr ' ' '=')" "$(printf '%*s' $((24-fill)) '')" \
    "$kind" "${LAD_LAB[$i]}" "$N" "$TOTFRAMES"
}

full_ladder() { local i; for i in "${!LAD_VAL[@]}"; do shoot "$i" FULL; done; FULLS=$((FULLS+1)); }
fast_pass()   { local i; for i in $(seq 0 $((FASTN-1))); do shoot "$i" fast; done; FASTS=$((FASTS+1)); }

# --- go signal ---
if [[ -n "$START_AT" ]]; then
  TARGET=$(date -d "today $START_AT" +%s) || { log "FATAL: bad -a time"; exit 2; }
  (( TARGET < $(date +%s) )) && { log "FATAL: $START_AT already passed"; exit 2; }
  log "armed — auto-start at $START_AT"
  while (( $(date +%s) < TARGET )); do
    printf '\r  T-%3ds  ' "$(( TARGET - $(date +%s) ))"; sleep 0.2
  done
  printf '\r%*s\r' 40 ''
else
  echo
  echo "  ┌────────────────────────────────────────────────────┐"
  echo "  │  ARMED.   Press ENTER at C2 (20:29:02).            │"
  echo "  │  No filter to remove. Ctrl-C to abort.             │"
  echo "  └────────────────────────────────────────────────────┘"
  read -r
fi

T0=$(now)
log ">>> GO — $TOTFRAMES frames planned"
echo

if (( FULL_LOOP )); then
  for _ in $(seq 1 "$NLADDERS"); do full_ladder; done
else
  full_ladder                                             # open
  for _ in $(seq 1 "$GAP1"); do fast_pass; done
  (( NFULL >= 2 )) && full_ladder                         # max eclipse
  for _ in $(seq 1 "$GAP2"); do fast_pass; done
  (( NFULL >= 3 )) && full_ladder                         # close
  # Any ladders beyond 3 go on the end rather than being silently dropped.
  for _ in $(seq 4 "$NFULL"); do full_ladder; done
fi

if (( POST > 0 )); then
  printf '\n'
  log "--- post-totality: $POST full ladders (purple light) ---"
  for _ in $(seq 1 "$POST"); do full_ladder; done
fi
printf '\n'

# ---------------------------------------------------------------- done -------
MS=$(( $(now) - T0 ))
log "<<< DONE in $((MS/1000)).$((MS%1000))s   (estimated $((EST_MS/1000))s)"
log "    frames      : $N of $TOTFRAMES planned   ($FAILS failed)"
log "    full ladders: $FULLS   (complete $NSTEP-step HDR sets, mergeable)"
log "    fast passes : $FASTS   ($(( FASTS * FASTN )) corona frames)"
DRIFT=$(( MS - EST_MS ))
log "    drift       : $(( DRIFT / 1000 )).$(( (DRIFT % 1000 + 1000) % 1000 ))s vs estimate — retune LAD_MS if this grows"
log "verify : gphoto2 --port $PORT --folder /store_00010001/DCIM/<ROLL> --list-files | wc -l"
log "log    : $LOG"
