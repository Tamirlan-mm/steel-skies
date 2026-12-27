#!/bin/bash
# heavy jobs queue: at most 3 at once on this 4-core machine. usage: rq.sh <command...>
D=tools/tiger131/full/.slots; mkdir -p $D
while :; do for i in 1 2 3; do exec 9>$D/$i; if flock -n 9; then nice -n 5 "$@"; exit $?; fi; done; sleep .7; done
