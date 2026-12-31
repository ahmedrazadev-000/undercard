#!/bin/bash
# tools/giants/fit.sh volt 2 : builds one more costume for a fighter who is made by tools/giants, from fresh skin to /home/claude/work/fit/<id>-<n>.glb
W=/home/claude/work; id=$1; n=$2; T=$W/fit/$id-$n/tex; mkdir -p $T; cp -f $W/fresh/tex/${id}_* $T/ 2>/dev/null; cp -f $W/tex/ahmed_hair.png $W/tex/camille_hair.png $T/; cd "$(dirname "$0")"
case $id in vorga|drakor|titan|magnar) f=$id.py;; *) f=five.py;; esac
WHO=$id FIT=$n TEX=$T python3 $f
