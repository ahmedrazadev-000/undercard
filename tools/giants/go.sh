#!/bin/sh
# tools/giants/go.sh magnar [donor.glb] : sculpt, build, look
W=/home/claude/work; cd "$(dirname "$0")/../.."; [ -z "$SKIP" ] && python3 tools/sculpt.py $W/${1}_base.glb $1 $W/${1}_body.glb $W/${1}_detail.npz $2 | tail -1; (cd tools/giants && python3 $1.py) && WHO=$1 node dev/play.mjs dev/look.mjs | grep -v "warning\|CONSOLE"
