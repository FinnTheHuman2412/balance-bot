#!/bin/bash
# Downgrade a KiCad-10-format schematic written by the MCP tool to KiCad 9 (installed kicad-cli is 9.0.9)
f="$1"
sed -i '0,/(version 20260101)/s//(version 20250114)/; 0,/(generator_version "10.0")/s//(generator_version "9.0")/; /^\s*(body_style [0-9]*)\s*$/d; /^\s*(in_pos_files \(yes\|no\))\s*$/d' "$f"
