#!/usr/bin/env bash
# Regenerate the camera capability reference from the live camera.
# Usage: ./scripts/dump-camera-config.sh
#
# Writes:
#   reference/gphoto2-all-config.txt   raw `gphoto2 --list-all-config` output
#   reference/settable-params.tsv      parsed: path <TAB> label <TAB> type <TAB> current <TAB> choices
#
# Re-run this whenever firmware, lens, or camera mode changes -- the choice
# lists are NOT static. Notably: shutterspeed and f-number choices depend on
# the mounted lens and on expprogram (M vs A vs S).

set -euo pipefail
cd "$(dirname "$0")/.."

RAW=reference/gphoto2-all-config.txt
TSV=reference/settable-params.tsv

echo "Dumping live camera config..."
gphoto2 --list-all-config > "$RAW"

awk '
  /^\/main\// { if (path) flush(); path=$0; label=""; ro=""; type=""; cur=""; ch=""; next }
  /^Label: /    { label=substr($0,8); next }
  /^Readonly: / { ro=substr($0,11); next }
  /^Type: /     { type=substr($0,7); next }
  /^Current: /  { cur=substr($0,10); next }
  /^Choice: /   { c=substr($0,9); sub(/^[0-9]+ /,"",c); ch = ch ? ch " | " c : c; next }
  /^Bottom: /   { ch = ch "min=" substr($0,9) " "; next }
  /^Top: /      { ch = ch "max=" substr($0,6) " "; next }
  /^Step: /     { ch = ch "step=" substr($0,7); next }
  /^END/        { flush(); path=""; next }
  function flush() {
    if (path == "" || ro == "1") return
    printf "%s\t%s\t%s\t%s\t%s\n", path, label, type, cur, ch
  }
  END { }
' "$RAW" > "$TSV"

echo "Wrote $RAW ($(wc -l < "$RAW") lines)"
echo "Wrote $TSV ($(wc -l < "$TSV") settable parameters)"
