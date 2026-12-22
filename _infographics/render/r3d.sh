#!/bin/bash
# One render at a time: every render uses all the cores. r3d.sh <scenes file> <scene> [--w 640 --h 480 --s 16 --tag x]
S=/tmp/claude-0/s/466014189496/scratchpad
export R3D_TMP=$S/r3d; mkdir -p $R3D_TMP
cd "$(dirname "$0")"
exec flock $S/render.lock timeout 600 nice -n 12 $S/bv/bin/python "$@" 2>&1 | grep -vE "^Fra|CUEW|^$"
