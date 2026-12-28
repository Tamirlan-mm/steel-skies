#!/bin/bash
# heavy jobs queue: at most 2 at once on this 4-core machine. usage: rq.sh <command...>
D=/tmp/claude-0/s/393651046135/scratchpad/t34w/full/.slots; mkdir -p $D
while :; do for i in 1 2; do exec 9>$D/$i; if flock -n 9; then nice -n 5 "$@"; exit $?; fi; done; sleep .7; done
