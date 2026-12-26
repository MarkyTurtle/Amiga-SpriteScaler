#!/bin/sh
# Build and check everything: build/SpriteScaler.adf
# Needs vasmm68k_mot and python3 with the packages in requirements.txt. See BUILDING.md.
#   ./build.sh           build, test the drawing code, make and check the disk
#   ./build.sh keep      the same, then copy the disk to disk/image/, the copy kept in the repo
set -e
cd "$(dirname "$0")"
mkdir -p build
python3 tools/make_ladder.py assets build
vasmm68k_mot -quiet -Fbin -Ibuild -Isrc -o build/harness.bin tests/draw_harness.s
python3 tests/test_draw.py build/harness.bin assets
vasmm68k_mot -quiet -Fhunkexe -kick1hunks -nosym -Ibuild -Isrc -L build/main.lst -o build/scaler src/main.s
python3 tools/build_disk.py build/scaler disk/files build/SpriteScaler.adf
python3 tools/check_disk.py build/SpriteScaler.adf build/scaler disk/files
if [ "$1" = keep ]; then cp build/SpriteScaler.adf disk/image/SpriteScaler.adf; echo "kept in disk/image/"; fi
