#!/usr/bin/env bash
# Preflight check — run this before every rehearsal AND on eclipse day.
# Verifies every setting that must be right, and LOUDLY fails the ones that
# can only be fixed by hand (physical dials / camera menu).
#
# Usage: ./scripts/preflight.sh

set -uo pipefail
cd "$(dirname "$0")/.."

PASS=0; FAIL=0
ok()   { printf '  \033[32m✓\033[0m %s\n' "$*"; PASS=$((PASS+1)); }
bad()  { printf '  \033[31m✗\033[0m %s\n' "$*"; FAIL=$((FAIL+1)); }
warn() { printf '  \033[33m!\033[0m %s\n' "$*"; }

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
    bad "$path = '$actual', need '$expect'  →  FIX BY HAND (physical dial)"
  else
    bad "$path = '$actual', need '$expect'  →  fixable over USB"
  fi
}

echo "=== Camera detection ==="
DETECT="$(gphoto2 --auto-detect 2>&1)"
if grep -q 'usb:' <<<"$DETECT"; then
  ok "$(grep 'usb:' <<<"$DETECT" | head -1 | sed 's/  */ /g')"
else
  bad "No camera detected. Check USB, and that the camera is ON and in PC Remote mode."
  echo; echo "Aborting — nothing else can be checked."; exit 1
fi

echo
echo "=== Physical dials (cannot be set over USB — turn them by hand) ==="
want /main/capturesettings/expprogram           M            dial
want /main/capturesettings/exposurecompensation 0            dial
ACT_MODE="$(get /main/capturesettings/capturemode)"
if [[ "$ACT_MODE" == Bracketing\ S\ * ]]; then
  ok "/main/capturesettings/capturemode = $ACT_MODE"
else
  bad "capturemode = '$ACT_MODE', need 'Bracketing S ...' (C does not work over USB)"
fi

echo
echo "=== USB-settable exposure & format ==="
want /main/capturesettings/focusmode    Manual
want /main/imgsettings/whitebalance     Daylight
want /main/settings/capturetarget       card+sdram
want /main/imgsettings/imagesize        Large
want /main/capturesettings/sensorcrop   Off

QUAL="$(get /main/capturesettings/imagequality)"
case "$QUAL" in
  RAW|RAW*) ok "/main/capturesettings/imagequality = $QUAL" ;;
  *)        bad "imagequality = '$QUAL', need RAW (or RAW+JPEG)  →  fixable over USB" ;;
esac

echo
echo "=== Current exposure (informational — verify against your plan) ==="
printf '  ISO      %s\n'  "$(get /main/imgsettings/iso)"
printf '  Aperture %s\n'  "$(get /main/capturesettings/f-number)"
printf '  Shutter  %s\n'  "$(get /main/capturesettings/shutterspeed)"
printf '           \033[90m(this is the CURRENT LADDER POSITION, not the base —\n'
printf '            it changes after every frame while bracketing is armed)\033[0m\n'

echo
echo "=== Power ==="
BATT="$(get /main/status/batterylevel)"
BATTN="${BATT%\%}"
if [[ -n "$BATTN" && "$BATTN" -ge 70 ]] 2>/dev/null; then ok "Battery $BATT"
elif [[ -n "$BATTN" ]]; then bad "Battery $BATT — fit a fresh one, 70% minimum"
else warn "Battery level unreadable"; fi

echo
echo "=== Clock (matters: C2 is a hard 85-second window) ==="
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
echo "=== Cannot be checked over USB — CONFIRM BY EYE IN THE CAMERA MENU ==="
cat <<'EOF'
  *** BLOCKER -- VERIFY THIS FIRST (see PROJECT.md section 0) ***
  [ ] PC Remote -> Still Img. Save Dest. ... "Camera Only" or "PC+Camera"
  [ ] SD card inserted, "Release without Card" ... DISABLED
  [ ] Fired 5 test triggers and SAW 5 new frames in playback
      (triggered frames were NOT persisting as of 2026-08-08)

  CAMERA MENU
  [ ] Long Exposure NR .......... OFF   (doubles every >=1s exposure!)
  [ ] High ISO NR ............... OFF
  [ ] Auto power-off / sleep .... DISABLED  (focus-by-wire can reset on power cycle)
  [ ] Bracket order/step ........ set as planned
  [ ] Card ...................... UHS-II, formatted, >=25 GB free

  LENS SWITCHES  (invisible over USB -- see docs/lens-setup.md)
  [ ] VC ........................ OFF   (drifts framing between frames = broken HDR)
  [ ] AF/MF ..................... MF
  [ ] Focus limiter ............. inf-15m
  [ ] Zoom ...................... 500 mm, taped if the barrel creeps
  [ ] Focus ..................... on the LIMB, not at the hard stop, then taped
  [ ] Aperture .................. f/7.1 (front dial; PTP cannot set it in M)

  SAFETY
  [ ] Solar filter .............. ON until C2, back ON at C3
EOF

echo
if [[ $FAIL -eq 0 ]]; then
  printf '\033[32m=== PREFLIGHT PASSED — %d checks ===\033[0m\n' "$PASS"
else
  printf '\033[31m=== PREFLIGHT FAILED — %d ok, %d to fix ===\033[0m\n' "$PASS" "$FAIL"
  exit 1
fi
