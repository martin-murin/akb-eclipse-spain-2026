#!/usr/bin/env python3
"""
Regenerate camera capability reference files from the live camera.
Usage:
    python3 scripts/dump_camera_config.py

Writes:
    reference/gphoto2-all-config.txt   raw `gphoto2 --list-all-config` output
    reference/settable-params.tsv      parsed: path <TAB> label <TAB> type <TAB> current <TAB> choices
"""

import sys
import os
import subprocess

def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/..")
    os.makedirs("reference", exist_ok=True)

    raw_file = "reference/gphoto2-all-config.txt"
    tsv_file = "reference/settable-params.tsv"

    print("Dumping live camera config...")
    try:
        res = subprocess.run(['gphoto2', '--list-all-config'], capture_output=True, text=True, timeout=30)
        with open(raw_file, 'w') as f:
            f.write(res.stdout)
    except Exception as e:
        print(f"Error dumping config: {e}")
        sys.exit(1)

    path = ""
    label = ""
    ro = ""
    type_str = ""
    cur = ""
    ch = ""

    lines_written = 0
    tsv_lines = []

    def flush():
        nonlocal lines_written
        if not path or ro == "1":
            return
        tsv_lines.append(f"{path}\t{label}\t{type_str}\t{cur}\t{ch}\n")
        lines_written += 1

    with open(raw_file, 'r') as f:
        for line in f:
            line_str = line.rstrip('\r\n')
            if line_str.startswith('/main/'):
                if path:
                    flush()
                path = line_str
                label = ""
                ro = ""
                type_str = ""
                cur = ""
                ch = ""
            elif line_str.startswith('Label: '):
                label = line_str[7:]
            elif line_str.startswith('Readonly: '):
                ro = line_str[10:]
            elif line_str.startswith('Type: '):
                type_str = line_str[6:]
            elif line_str.startswith('Current: '):
                cur = line_str[9:]
            elif line_str.startswith('Choice: '):
                c = line_str[8:]
                # strip leading index number if present
                parts = c.split(' ', 1)
                c_val = parts[1] if len(parts) > 1 and parts[0].isdigit() else c
                ch = (ch + " | " + c_val) if ch else c_val
            elif line_str.startswith('Bottom: '):
                ch += f"min={line_str[8:]} "
            elif line_str.startswith('Top: '):
                ch += f"max={line_str[5:]} "
            elif line_str.startswith('Step: '):
                ch += f"step={line_str[6:]}"
            elif line_str == 'END':
                flush()
                path = ""

    with open(tsv_file, 'w') as f:
        f.writelines(tsv_lines)

    raw_line_count = len(res.stdout.splitlines())
    print(f"Wrote {raw_file} ({raw_line_count} lines)")
    print(f"Wrote {tsv_file} ({lines_written} settable parameters)")

if __name__ == '__main__':
    main()
