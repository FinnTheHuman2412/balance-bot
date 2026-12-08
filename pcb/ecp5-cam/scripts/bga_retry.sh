#!/bin/bash
# Run bga.py up to 4 times; each pass starts from the placed board and routes the previous failures first.
# Usage: scripts/bga_retry.sh placed.kicad_pcb out.kicad_pcb
set -e
S=$(cd $(dirname $0) && pwd); IN=$1; OUT=$2; FIRST=""
for pass in 1 2 3 4; do
  cp $IN $OUT
  R=$(/usr/bin/python3 $S/bga.py $OUT $FIRST 2>&1 | grep -v -i "leak\|^.*Debug:")
  NEW=$(echo "$R" | grep '^FAILED_BALLS' | cut -d' ' -f2-)
  echo "pass $pass: $(echo "$R" | head -1)  failed: ${NEW:-none}"
  [ -z "$NEW" ] && break
  for bl in $NEW; do case " $FIRST " in *" $bl "*) ;; *) FIRST="$FIRST $bl";; esac; done
done
echo "$R" | tail -n +2
