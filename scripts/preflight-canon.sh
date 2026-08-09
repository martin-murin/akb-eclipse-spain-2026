#!/usr/bin/env bash
# Preflight check for Canon EOS bodies (e.g. Canon EOS 550D)
# Usage: ./scripts/preflight-canon.sh

set -uo pipefail
cd "$(dirname "$0")/.."

SCRIPT_T0=$(date +%s%3N)
PASS=0; FAIL=0
ok()   { printf '  \033[32m✓\033[0m %s\n' "$*"; PASS=$((PASS+1)); }
bad()  { printf '  \033[31m✗\033[0m %s\n' "$*"; FAIL=$((FAIL+1)); }
warn() { printf '  \033[33m!\033[0m %s\n' "$*"; }
print_time() {
  local elapsed=$(( $(date +%s%3N) - SCRIPT_T0 ))
  printf '\033[90m(Execution time: %d.%03d s)\033[0m\n' $((elapsed/1000)) $((elapsed%1000))
}

# Unmount any automounting GVFS processes that lock Canon USB interface
pkill -9 -f gvfsd-gphoto2 2>/dev/null || true

# Read a config value; empty string if unreadable.
get() { gphoto2 --get-config "$1" 2>/dev/null | sed -n 's/^Current: //p'; }

# Assert a config equals an expected value.
want() {
  local path="$1" expect="$2" how="${3:-usb}" actual
  actual="$(get "$path")"
  if [[ -z "$actual" ]]; then
    bad "$path — could not read (camera asleep or disconnected?)"
  elif [[ "$actual" == "$expect" ]]; then
    ok "$path = $actual"
  elif [[ "$how" == "dial" ]]; then
    bad "$path = '$actual', need '$expect'  →  FIX BY HAND (mode dial)"
  else
    bad "$path = '$actual', need '$expect'  →  fixable over USB"
  fi
}

echo "=== Camera detection ==="
DETECT="$(gphoto2 --auto-detect 2>&1)"
if grep -q 'usb:' <<<"$DETECT"; then
  ok "$(grep 'usb:' <<<"$DETECT" | head -1 | sed 's/  */ /g')"
else
  bad "No camera detected. Check USB cable and ensure camera is turned ON."
  echo; echo "Aborting — nothing else can be checked."; exit 1
fi

echo
echo "=== Exposure mode & physical dials ==="
want /main/capturesettings/autoexposuremode "Manual" dial

echo
echo "=== USB-settable exposure & format ==="
want /main/imgsettings/whitebalance Daylight

QUAL="$(get /main/imgsettings/imageformat)"
case "$QUAL" in
  RAW|RAW*) ok "/main/imgsettings/imageformat = $QUAL" ;;
  *)        bad "imageformat = '$QUAL', need RAW (or RAW+L)  →  fixable over USB" ;;
esac

TARGET="$(get /main/settings/capturetarget)"
case "$TARGET" in
  "Memory card"|"card"*) ok "/main/settings/capturetarget = $TARGET" ;;
  *)                     warn "capturetarget = '$TARGET' (consider setting to Memory card)" ;;
esac

echo
echo "=== Current exposure (informational) ==="
printf '  ISO      %s\n'  "$(get /main/imgsettings/iso)"
printf '  Aperture %s\n'  "$(get /main/capturesettings/aperture)"
printf '  Shutter  %s\n'  "$(get /main/capturesettings/shutterspeed)"

echo
echo "=== Power ==="
BATT="$(get /main/status/batterylevel)"
BATTN="${BATT%\%}"
if [[ -n "$BATTN" && "$BATTN" -ge 70 ]] 2>/dev/null; then ok "Battery $BATT"
elif [[ -n "$BATTN" ]]; then bad "Battery $BATT — fit a fresh one, 70% minimum"
else warn "Battery level unreadable ($BATT)"; fi

echo
echo "=== Clock (NTP Synchronization) ==="
if command -v timedatectl >/dev/null 2>&1; then
  if timedatectl show -p NTPSynchronized --value 2>/dev/null | grep -q yes; then
    ok "System clock NTP-synchronised — $(date '+%Y-%m-%d %H:%M:%S %Z')"
  else
    bad "System clock NOT NTP-synchronised — run: sudo timedatectl set-ntp true"
  fi
else
  warn "timedatectl unavailable; verify the clock by hand"
fi

echo
echo "=== Manual Checklist — CONFIRM BY EYE ==="
cat <<'EOF'
  CAMERA MENU & SETTINGS
  [ ] Mode dial ................. MANUAL (M)
  [ ] Long Exposure NR .......... OFF
  [ ] High ISO NR ............... OFF
  [ ] Auto power-off / sleep .... DISABLED
  [ ] SD Card ................... Formatted, >=16 GB free space

  LENS & MOUNT (Canon 70-200mm / Tamron 70-210mm on Bresser EQ5)
  [ ] Image Stabilizer (IS/VC) .. OFF
  [ ] AF/MF switch .............. MF (Manual Focus)
  [ ] Focus ring ................ Focused on solar limb (filter ON), TAPED securely
  [ ] Aperture .................. f/5.6 or f/8 as planned
  [ ] Green/Red filter .......... Mounted in 3D frame (for Experiment 2)

  SAFETY
  [ ] Solar filter .............. ON until C2, back ON immediately at C3
EOF

echo
if [[ $FAIL -eq 0 ]]; then
  printf '\033[32m=== PREFLIGHT PASSED — %d checks ===\033[0m\n' "$PASS"
  print_time
else
  printf '\033[31m=== PREFLIGHT FAILED — %d ok, %d to fix ===\033[0m\n' "$PASS" "$FAIL"
  print_time
  exit 1
fi
