#!/bin/bash
# The Windows build: build.sh <godot 4.8> [code]. "code" makes only the program and its
# small pack; the models, land and sounds (export/data) are left as they are.
set -e
cd "$(dirname "$0")/../../godot"; G=$1; mkdir -p export/data
"$G" --headless --path . --export-release Windows "export/Tiger 131.exe"
[ "$2" = code ] || for p in land tiger_outside tiger_inside; do "$G" --headless --path . --export-pack $p export/data/$p.pck; done
ls -la export export/data
