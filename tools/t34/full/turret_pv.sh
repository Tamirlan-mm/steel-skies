#!/bin/bash
# short preview: full/turret_pv.sh out/name.jpg <pv options>
cd "$(dirname "$0")/.."; ./full/rq.sh timeout 290 venv/bin/python full/pv.py turret "$@" 2>&1 | grep --line-buffered -E "problems|PROBLEM|SAVED|Error|error|line"
