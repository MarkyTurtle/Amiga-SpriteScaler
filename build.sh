#!/bin/sh
# Test the engine, then build a bootable disk for each game: build/<game>/<Title>.adf
# Needs vasmm68k_mot and python3 with the packages in requirements.txt. See BUILDING.md.
#   ./build.sh               every game
#   ./build.sh racer         only the games named
#   KEEP=1 ./build.sh        also copy the disks to disk/, the copies kept in the repo
set -e
cd "$(dirname "$0")"
TOOLS=engine/tools

echo "== engine tests"
mkdir -p build/test
TEST_IMAGES="assets/rock.png assets/tree.png assets/tower.png"
python3 $TOOLS/make_ladder.py build/test $TEST_IMAGES >/dev/null
python3 $TOOLS/make_floor.py build/test alps road checker >/dev/null
vasmm68k_mot -quiet -Fbin -Ibuild/test -Iengine/src -o build/test/harness.bin engine/tests/harness.s
python3 engine/tests/test_draw.py build/test/harness.bin $TEST_IMAGES
python3 engine/tests/test_floor.py build/test/harness.bin alps
export HORIZON=120 ROAD_HEIGHT=80               # and seen from lower down
python3 $TOOLS/make_floor.py build/test alps road checker >/dev/null
vasmm68k_mot -quiet -Fbin -DHORIZON=$HORIZON -DROAD_HEIGHT=$ROAD_HEIGHT -Ibuild/test -Iengine/src -o build/test/harness.bin engine/tests/harness.s
python3 engine/tests/test_floor.py build/test/harness.bin alps
vasmm68k_mot -quiet -Fbin -Iengine/src -o build/test/disk.bin engine/tests/test_disk.s
python3 engine/tests/test_disk.py build/test/disk.bin

vasmm68k_mot -quiet -Fbin -Iengine/src -o build/test/unpack.bin engine/tests/test_unpack.s
python3 engine/tests/test_unpack.py build/test/unpack.bin
vasmm68k_mot -quiet -Fbin -Iengine/src -o build/test/zx0.bin engine/tests/test_zx0.s
python3 engine/tests/test_unpack.py build/test/zx0.bin zx0

vasmm68k_mot -quiet -Fbin -Iengine/src -o build/boot.bin engine/src/boot.s
vasmm68k_mot -quiet -Fbin -Iengine/src -o build/unpack_boot.bin engine/src/unpack_boot.s

for game in ${*:-$(ls games)}; do
    TITLE= IMAGES= FLOOR= BACKDROP= HORIZON= ROAD_HEIGHT= MUSIC=
    . "games/$game/game.cfg"
    export HORIZON ROAD_HEIGHT; defines="${HORIZON:+-DHORIZON=$HORIZON} ${ROAD_HEIGHT:+-DROAD_HEIGHT=$ROAD_HEIGHT}"
    echo "== $game"
    out=build/$game; mkdir -p "$out"
    paths=
    for i in $IMAGES; do        # a game's own picture, or the shared one of that name. name:64 is a sheet of frames 64 wide, name@ has fewer sizes
        n=${i%%[:@]*}; w=${i#"$n"}
        if [ -f "games/$game/assets/$n.png" ]; then paths="$paths games/$game/assets/$n.png$w"; else paths="$paths assets/$n.png$w"; fi
    done
    python3 $TOOLS/make_ladder.py "$out" $paths
    FIRST_STAGE="$([ -f "games/$game/make_stages.py" ] && echo "games/$game")" python3 $TOOLS/make_floor.py "$out" $BACKDROP $FLOOR
    sets=                       # what is loaded while the game runs: track:file
    if [ -f "games/$game/make_stages.py" ]; then sets=$(python3 "games/$game/make_stages.py" "$out"); fi
    if [ -f "games/$game/make_panel.py" ]; then python3 "games/$game/make_panel.py" "$out"; fi
    if [ -n "$MUSIC" ]; then python3 $TOOLS/make_module.py "$out" $MUSIC; fi       # module, and which two channels
    if [ -n "$MUSIC" ]; then python3 engine/tests/test_music.py build/test ${MUSIC%% *}; fi
    python3 $TOOLS/make_sprites.py "$out" "games/$game/assets/player.png"
    for test in games/$game/test_*.py; do       # a game's own tests: test_x.py is given test_x.s, assembled
        [ -f "$test" ] || continue
        t=$(basename "$test" .py)
        vasmm68k_mot -quiet -Fbin $defines -Igames/$game -Iengine/src -o "$out/$t.bin" "games/$game/$t.s"
        python3 "$test" "$out/$t.bin"
    done
    vasmm68k_mot -quiet -Fhunkexe -kick1hunks $defines -nosym -I"$out" -I"games/$game" -Iengine/src -L "$out/main.lst" -o "$out/$game.hunks" "games/$game/main.s"
    python3 $TOOLS/link.py "$out/$game.hunks" 0x400 build/unpack_boot.bin "$out/$game.bin" > "$out/memory.txt"
    sed '$d' "$out/memory.txt"
    read at low <<END
$(tail -1 "$out/memory.txt")
END
    if [ -f "games/$game/assets/loading.png" ]; then        # a picture while it loads
        python3 $TOOLS/make_loading_file.py "$out" "games/$game/assets/loading.png" "$out/$game.bin" $at $low
        vasmm68k_mot -quiet -Fbin -I"$out" -Iengine/src -o "$out/loading.bin" engine/src/loading.s; sets="picture:$out/loading.bin $sets"
    fi
    python3 $TOOLS/build_disk.py build/boot.bin "$out/$game.bin" $at "$out/$TITLE.adf" $sets
    python3 engine/tests/test_boot.py "$out/$TITLE.adf" "$out/$game.hunks"
    if [ -f "games/$game/fork_check.py" ]; then python3 "games/$game/fork_check.py" "$out/$game.hunks" "$out/main.lst"; fi
    if [ -f "games/$game/play_race.py" ]; then
        riders=                 # five ways through the tree, and off its end, which between them go everywhere. All at once
        for way in plain:LLLLR- expanded:RRRRRH fast:LRLRRH plain:RRLRR- expanded:LLRLLH; do
            MACHINE=${way%:*} ROUTE=${way#*:} python3 "games/$game/play_race.py" "$out/$TITLE.adf" "$out/$game.hunks" "$out/main.lst" 2 & riders="$riders $!"
        done
        for rider in $riders; do wait $rider; done
    fi
    if [ -n "$KEEP" ]; then cp "$out/$TITLE.adf" disk/; fi
done
