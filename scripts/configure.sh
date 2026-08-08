#!/usr/bin/env bash
# Apply the eclipse camera configuration, safely.
#
# Handles the three verified write hazards (PROJECT.md §2):
#   (a) expprogram / exposurecompensation are physical dials -> can only warn
#   (b) read-back is stale for ~1-2 s      -> settle before verifying
#   (c) batched --set-config drops writes  -> one property per invocation
#
# Idempotent: skips properties already at the target value. Safe to re-run.
#
# Usage: ./scripts/configure.sh [--iso N] [--aperture f/N] [--shutter S] [--bracket 'MODE']

set -uo pipefail
cd "$(dirname "$0")/.."

ISO=400
APERTURE=f/7.1                                 # frozen by the front dial in M mode (Finding 13); accepted
SHUTTER=1/60                                   # bracket CENTRE -> ladder 1/4000 .. 1s
BRACKET='Bracketing S 3.0 Steps 5 Pictures'    # S = one trigger per frame, camera advances the ladder

while [[ $# -gt 0 ]]; do
  case "$1" in
    --iso)      ISO="$2";      shift 2 ;;
    --aperture) APERTURE="$2"; shift 2 ;;
    --shutter)  SHUTTER="$2";  shift 2 ;;
    --bracket)  BRACKET="$2";  shift 2 ;;
    -h|--help)  sed -n '2,12p' "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

SETTLE=2      # seconds to wait before read-back (hazard b)
RETRIES=3

get() { gphoto2 --get-config "$1" 2>/dev/null | sed -n 's/^Current: //p'; }

# set_verified <path> <value> — one property, one invocation, settle, verify, retry.
set_verified() {
  local path="$1" want="$2" got attempt
  got="$(get "$path")"
  if [[ "$got" == "$want" ]]; then
    printf '  \033[90m=\033[0m %-22s %s \033[90m(already set)\033[0m\n' "$path" "$want"
    return 0
  fi
  for attempt in $(seq 1 $RETRIES); do
    gphoto2 --set-config "$path=$want" >/dev/null 2>&1
    sleep "$SETTLE"
    got="$(get "$path")"
    if [[ "$got" == "$want" ]]; then
      printf '  \033[32m✓\033[0m %-22s %s\n' "$path" "$want"
      return 0
    fi
    printf '  \033[33m…\033[0m %-22s attempt %d got "%s", retrying\n' "$path" "$attempt" "$got"
  done
  printf '  \033[31m✗\033[0m %-22s FAILED — want "%s", got "%s"\n' "$path" "$want" "$got"
  return 1
}

echo "=== Detect ==="
gphoto2 --auto-detect 2>/dev/null | grep 'usb:' || { echo "No camera."; exit 1; }

echo
echo "=== Physical dials — CANNOT be set from here ==="
MODE="$(get expprogram)"
if [[ "$MODE" == "M" ]]; then
  printf '  \033[32m✓\033[0m expprogram = M\n'
else
  printf '  \033[31m✗\033[0m expprogram = %s  →  TURN THE MODE DIAL TO M BY HAND.\n' "$MODE"
  printf '      Until you do, shutterspeed writes are silently ignored.\n'
fi
EC="$(get exposurecompensation)"
if [[ "$EC" == "0" ]]; then
  printf '  \033[32m✓\033[0m exposurecompensation = 0\n'
else
  printf '  \033[31m✗\033[0m exposurecompensation = %s  →  ZERO THE EXP-COMP DIAL BY HAND.\n' "$EC"
fi

echo
echo "=== Format & focus ==="
FAILED=0
set_verified imagequality  RAW           || FAILED=1
set_verified focusmode     Manual        || FAILED=1
set_verified whitebalance  Daylight      || FAILED=1
set_verified imagesize     Large         || FAILED=1
set_verified sensorcrop    Off           || FAILED=1
set_verified capturetarget card+sdram    || FAILED=1

echo
echo "=== Exposure ==="
set_verified iso       "$ISO"      || FAILED=1
set_verified f-number  "$APERTURE" || FAILED=1

echo
echo "=== Bracketing ==="
set_verified capturemode "$BRACKET" || FAILED=1

if [[ "$MODE" == "M" ]]; then
  echo
  echo "=== Shutter (bracket centre) ==="
  set_verified shutterspeed "$SHUTTER" || FAILED=1
else
  echo
  printf '  \033[33m!\033[0m Skipping shutterspeed — camera is not in M mode.\n'
fi

echo
echo "=== Still requires the camera menu (not exposed over PTP) ==="
echo "  [ ] Long Exposure NR  -> OFF"
echo "  [ ] High ISO NR       -> OFF"

echo
if [[ $FAILED -eq 0 ]]; then
  printf '\033[32m=== Configuration applied. Run ./scripts/preflight.sh to confirm. ===\033[0m\n'
else
  printf '\033[31m=== Some settings failed — re-run, or set them on the camera. ===\033[0m\n'
  exit 1
fi
