#!/bin/bash
# rebuild the castings of the turret; usage: full/turret_make.sh [fast]
cd "$(dirname "$0")/.."; if [ "$1" = fast ]; then A=".012 130000";B=".006 60000";C=".006 40000"; fi
for k in "shell $A" "mantlet $B" "cupola $C"; do ./full/rq.sh timeout 400 venv/bin/python full/turret_sdf.py $k 2>&1 | grep --line-buffered -E "sdf|tris|Error|error"; done
