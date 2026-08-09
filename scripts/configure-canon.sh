#!/usr/bin/env bash
# Apply eclipse camera configuration for Canon EOS bodies (e.g. Canon EOS 550D)
#
# Usage:
#   ./scripts/configure-canon.sh [--iso 400] [--aperture 5.6] [--shutter 1/125] [--raw-only]

set -uo pipefail
cd "$(dirname "$0")/.."

SCRIPT_T0=$(date +%s%3N)
ISO=400
APERTURE=8
SHUTTER=1/125
FORMAT="RAW"
TARGET="Memory card"

print_time() {
  local elapsed=$(( $(date +%s%3N) - SCRIPT_T0 ))
  printf '\033[90m(Execution time: %d.%03d s)\033[0m\n' $((elapsed/1000)) $((elapsed%1000))
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --iso)        ISO="$2";        shift 2 ;;
    --aperture)   APERTURE="$2";   shift 2 ;;
    --shutter)    SHUTTER="$2";    shift 2 ;;
    --format)     FORMAT="$2";     shift 2 ;;
    -h|--help)    sed -n '2,6p' "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

# Kill blocking GVFS process
pkill -9 -f gvfsd-gphoto2 2>/dev/null || true
sleep 0.5

SETTLE=1
RETRIES=3

get() { gphoto2 --get-config "$1" 2>/dev/null | sed -n 's/^Current: //p'; }

set_verified() {
  local path="$1" want="$2" got attempt
  got="$(get "$path")"
  if [[ "$got" == "$want" ]]; then
    printf '  \033[90m=\033[0m %-36s %s \033[90m(already set)\033[0m\n' "$path" "$want"
    return 0
  fi
  for attempt in $(seq 1 $RETRIES); do
    gphoto2 --set-config "$path=$want" >/dev/null 2>&1
    sleep "$SETTLE"
    got="$(get "$path")"
    if [[ "$got" == "$want" ]]; then
      printf '  \033[32m✓\033[0m %-36s %s\n' "$path" "$want"
      return 0
    fi
    printf '  \033[33m…\033[0m %-36s attempt %d got "%s", retrying\n' "$path" "$attempt" "$got"
  done
  printf '  \033[31m✗\033[0m %-36s FAILED — want "%s", got "%s"\n' "$path" "$want" "$got"
  return 1
}

echo "=== Detect Canon Camera ==="
gphoto2 --auto-detect 2>/dev/null | grep 'usb:' || { echo "No camera detected."; exit 1; }

echo
echo "=== Mode dial check ==="
MODE="$(get /main/capturesettings/autoexposuremode)"
if [[ "$MODE" == "Manual" ]]; then
  printf '  \033[32m✓\033[0m autoexposuremode = Manual\n'
else
  printf '  \033[31m✗\033[0m autoexposuremode = %s  →  TURN THE MODE DIAL TO M BY HAND.\n' "$MODE"
fi

echo
echo "=== Format, White Balance & Target ==="
FAILED=0
set_verified /main/imgsettings/imageformat  "$FORMAT"   || FAILED=1
set_verified /main/imgsettings/whitebalance Daylight || FAILED=1
set_verified /main/settings/capturetarget  "$TARGET"   || FAILED=1

echo
echo "=== Exposure settings ==="
set_verified /main/imgsettings/iso                   "$ISO"      || FAILED=1
set_verified /main/capturesettings/aperture          "$APERTURE" || FAILED=1
set_verified /main/capturesettings/shutterspeed       "$SHUTTER"  || FAILED=1

echo
if [[ $FAILED -eq 0 ]]; then
  printf '\033[32m=== Configuration applied. Run ./scripts/preflight-canon.sh to confirm. ===\033[0m\n'
  print_time
else
  printf '\033[31m=== Some settings failed — re-run, or verify on the camera screen. ===\033[0m\n'
  print_time
  exit 1
fi
