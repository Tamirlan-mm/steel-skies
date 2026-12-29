#!/bin/bash
# The Windows build: build.sh <godot 4.8> [code]. "code" makes only the program and its
# small pack; the models, land and sounds (export/data) are left as they are.
set -e -o pipefail
cd "$(dirname "$0")/../../godot"; G=$1; mkdir -p export/data
# the export itself says nothing of a script that does not compile: walk through the game first
walk=$("$G" --headless --path . --fixed-fps 30 --script res://tests/ways.gd 2>&1 || true)
echo "$walk" | grep "МИМО\|мимо:\|SCRIPT ERROR" || true
case "$walk" in *"SCRIPT ERROR"*) exit 1;; *"мимо: 0 из"*) ;; *) exit 1;; esac
"$G" --headless --path . --export-release Windows "export/Tiger 131.exe"
# the packs have what the game asks for: start the finished one, away from the project's own files
sees() { (cd export && "$G" --headless --main-pack "Tiger 131.pck" --fixed-fps 30 --script "$PWD/../tests/pack.gd" -- --data="$PWD/data" 2>&1) || true; }
"$G" --headless --path . --export-pack extra export/data/extra.pck      # small raw files: smoke, light, sounds, voices
[ "$2" = code ] || for p in land t34 tiger_outside tiger_inside tiger_engine; do "$G" --headless --path . --export-pack $p export/data/$p.pck; done
got=$(sees); echo "$got" | grep "pack:\|not found\|SCRIPT ERROR" | sort -u | head || true
case "$got" in *"not found"*|*"SCRIPT ERROR"*) exit 1;; *"pack: ok"*) ;; *) exit 1;; esac
ls -la export export/data
