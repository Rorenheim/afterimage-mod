#!/bin/bash
# Builds AFTRM.dll (32-bit) with Zig: pip install ziglang, then ./build.sh [output folder] [-DAFTERIMAGE_DEV]
# PYTHON chooses the Python that has ziglang.
OUT=$(readlink -m "${1:-build}"); X=$2; cd "$(dirname "$(readlink -f "$0")")" || exit 1; O=$(mktemp -d); mkdir -p "$OUT"
CC="${PYTHON:-python3} -m ziglang c++ -target x86-windows-gnu -O2 -std=c++20 -fms-extensions -Wno-everything -ffile-prefix-map=$PWD=. $X"
S="ddraw engine terrain models grass citadel creature gpu image light sky precip options"; p=
for f in $S; do $CC -c $f.cpp -o $O/$f.o & p="$p $!"; done; for q in $p; do wait $q || exit 1; done
$CC -s -shared $(for f in $S; do echo $O/$f.o; done) -o $O/AFTRM.dll -ld3d11 -ldxgi -ldxguid -luuid -lgdi32 -luser32 -ladvapi32 -lwinmm || exit 1
cp $O/AFTRM.dll "$OUT/" && rm -r "$O" && echo "built $OUT/AFTRM.dll"
