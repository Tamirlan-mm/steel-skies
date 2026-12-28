#!/bin/bash
cd "$(dirname "$0")/.."; ./full/rq.sh timeout 500 venv/bin/python full/turret_look.py "$@" 2>&1 | grep --line-buffered -E "CHECK|SAVED|Error|error|line|built"
