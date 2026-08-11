#!/usr/bin/env bash
# Experiment 3 (Wide-angle HDR corona, Nikon Z50) — throughput test for the
# brochure's 7-step exposure ladder (p. 56-59).
#
# Measures the real cost of  --set-config shutterspeed  +  --trigger-capture
# per frame, which decides whether the ladder can be looped inside totality.
#
# Usage:  ./ladder-test.sh [n_passes]      (default 1)
set -u

PASSES="${1:-1}"
FOLDER="/store_00010001/DCIM/349ROLL_"
LOGDIR="$(dirname "$0")/logs"
mkdir -p "$LOGDIR"
LOG="$LOGDIR/ladder-$(date +%Y%m%d-%H%M%S).log"

# Brochure Exp 3 ladder: 1/2000, 1/500, 1/125, 1/30, 1/8, 1/2, 2s
LADDER=(0.0005s 0.0020s 0.0080s 0.0333s 0.1250s 0.5000s 2.0000s)
LABEL=(1/2000 1/500 1/125 1/30 1/8 1/2 2s)

# gvfs auto-mounter steals the USB interface; drop it before we start.
pkill -f '[g]vfsd-gphoto2' 2>/dev/null && sleep 1

count_files() { gphoto2 --folder "$FOLDER" --list-files 2>/dev/null | grep -c "^#"; }

{
echo "=== Exp3 ladder test  $(date -Is) ==="
echo "passes=$PASSES"
BEFORE=$(count_files)
echo "files on card before: $BEFORE"
echo

RUN_START=$(date +%s.%N)
for p in $(seq 1 "$PASSES"); do
  for i in "${!LADDER[@]}"; do
    s=$(date +%s.%N)
    gphoto2 --set-config shutterspeed="${LADDER[$i]}" --trigger-capture >/dev/null 2>&1
    rc=$?
    e=$(date +%s.%N)
    printf "pass %d  step %d  %-7s (%s)  rc=%d  %.2fs\n" \
      "$p" "$((i+1))" "${LABEL[$i]}" "${LADDER[$i]}" "$rc" "$(echo "$e-$s" | bc)"
  done
done
RUN_END=$(date +%s.%N)

echo
TOTAL=$(echo "$RUN_END-$RUN_START" | bc)
FRAMES=$((PASSES * ${#LADDER[@]}))
printf "total: %.2fs for %d frames  =>  %.2fs/frame\n" "$TOTAL" "$FRAMES" \
  "$(echo "$TOTAL/$FRAMES" | bc -l)"

sleep 3
AFTER=$(count_files)
echo "files on card after:  $AFTER   (delta $((AFTER-BEFORE)))"
echo "expected delta: $FRAMES frames x files-per-shot (2 if NEF+JPEG, 1 if NEF only)"
} 2>&1 | tee "$LOG"

echo
echo "log: $LOG"
