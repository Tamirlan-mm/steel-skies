#!/bin/bash
# ambientCG sets (CC0): fetch.sh <src folder> <id> ...
S=$1; shift
for a in "$@"; do o=$S/acg/$a; mkdir -p $o; [ -s $o/${a}_2K-JPG_Color.jpg ] && continue
curl -sSL -m 100 -A asset-fetch/1.0 "https://ambientcg.com/get?file=${a}_2K-JPG.zip" -o $o/z.zip && unzip -qo -d $o $o/z.zip && rm $o/z.zip; ls $o | head -20; done
