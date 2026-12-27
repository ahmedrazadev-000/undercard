#!/bin/sh
# Rebuild fighters from source assets. usage: tools/build_fighters.sh <workDir> <cmu data dir> <Rocketbox Professions dir> <face donor dir> [fighter ...]
set -e; W=$1; C=$2; P=$3; D=$4; shift 4; cd "$(dirname "$0")/.."; mkdir -p "$W/tex" public/data; WHO=${*:-zaryab aya dorian seoyeon}
for w in $WHO; do case $w in dorian) d="$W/m12_donor.glb";; seoyeon) d="$W/f05_donor.glb";; *) d="";; esac; python3 tools/sculpt.py "$W/${w}_base.glb" $w "$W/${w}_body.glb" "$W/${w}_detail.npz" $d; done
case "$WHO" in *zaryab*|*aya*) (cd tools; python3 paint_fighters.py "$P" "$W/tex" "$W");; esac
case "$WHO" in *dorian*|*seoyeon*) (cd tools; python3 paint_wave2.py "$P" "$W/tex" "$W" "$D");; esac
python3 tools/bleed.py "$W" $WHO
for w in $WHO; do python3 tools/build_anims.py "$W/${w}_body.glb" $w "$C" "$W" "$W/${w}_anim.glb" public/data/${w}_tracks.json; done
node tools/pack_fighters.mjs "$W" $WHO
# The seven later fighters use paint_wave3.py: sculpt.py <base> <id> <body> <detail> <donor>, then paint_wave3.py <Professions> <tex> <work> <donor dir> <ids>, bleed.py, build_anims.py, pack_fighters.mjs.
# The title picture and the painted portraits of Ahmed Raza and Matteo: SET=dev/title.json OUT=<pose dir> node dev/play.mjs dev/title.mjs, then <blender python> tools/hair_layers.py <work> <pose dir> .7 44, then python tools/title_layers.py <pose dir>. Presets: dev/title.json, dev/art_ahmed.json, dev/art_matteo.json. The name: tools/logo.py. The hall behind him: tools/hall.py.
