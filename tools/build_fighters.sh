#!/bin/sh
# Rebuild both fighters from source assets. usage: tools/build_fighters.sh <workDir> <cmu data dir> <Rocketbox Professions dir>
set -e; W=$1; cd "$(dirname "$0")/.."; mkdir -p "$W/tex" public/data
for w in zaryab aya; do python3 tools/sculpt.py "$W/${w}_base.glb" $w "$W/${w}_body.glb" "$W/${w}_detail.npz"; done
python3 tools/paint_fighters.py "$3" "$W/tex" "$W"
python3 tools/build_anims.py "$W/zaryab_body.glb" zaryab "$2" "$W" "$W/zaryab_anim.glb" public/data/zaryab_tracks.json &
python3 tools/build_anims.py "$W/aya_body.glb" aya "$2" "$W" "$W/aya_anim.glb" public/data/aya_tracks.json; wait
node tools/pack_fighters.mjs "$W"
