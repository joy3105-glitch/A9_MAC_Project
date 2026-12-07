#!/usr/bin/env bash

set -u
set -o pipefail

ROOT="/mnt/c/A9_Quartus"
QUARTUS="/mnt/c/altera_lite/25.1std/quartus/bin64"

PROJECTS="$ROOT/quartus_sweep"
RESULTS="$ROOT/results/quartus_sweep"

mkdir -p "$PROJECTS" "$RESULTS"

STATUS="$RESULTS/run_status.csv"

echo "architecture,config,map,fit,sta,status" > "$STATUS"

TOTAL=0
PASS=0
FAIL=0

for ARCH in P0 P1 P2
do
    case "$ARCH" in
        P0) TOP="mac_parameterized" ;;
        P1) TOP="mac_pipeline" ;;
        P2) TOP="mac_pipeline2" ;;
    esac

    for CFG in C1 C2 C3 C4 C5
    do
        case "$CFG" in
            C1) IW=6;  IF=2;  AW=15; AF=4 ;;
            C2) IW=8;  IF=4;  AW=19; AF=8 ;;
            C3) IW=10; IF=6;  AW=23; AF=12 ;;
            C4) IW=12; IF=8;  AW=27; AF=16 ;;
            C5) IW=16; IF=12; AW=35; AF=24 ;;
        esac

        NAME="${ARCH}_${CFG}"

        # Optional: run only one selected configuration
        if [[ $# -gt 0 && "$NAME" != "$1" ]]; then
            continue
        fi

        DIR="$PROJECTS/$NAME"
        OUT="$RESULTS/$NAME"

        mkdir -p "$DIR" "$OUT"

        TOTAL=$((TOTAL + 1))

        echo
        echo "========================================"
        echo "RUNNING $NAME"
        echo "TOP: $TOP"
        echo "INPUT: $IW/$IF"
        echo "ACC:   $AW/$AF"
        echo "========================================"

        cp "$ROOT/results/quartus/P0_C2_constrained/mac.sdc" \
           "$DIR/mac.sdc"

        cd "$ROOT" || exit 1

        if ! "$QUARTUS/quartus_sh.exe" \
            -t scripts/create_quartus_project.tcl \
            "$NAME" "$TOP" "$IW" "$IF" "$AW" "$AF" 1 \
            > "$OUT/create.log" 2>&1
        then
            echo "$ARCH,$CFG,SKIP,SKIP,SKIP,CREATE_FAIL" >> "$STATUS"
            FAIL=$((FAIL + 1))
            echo "$NAME: CREATE FAIL"
            continue
        fi

        cd "$DIR" || exit 1

        echo "[1/3] Analysis & Synthesis"

        if ! "$QUARTUS/quartus_map.exe" \
            "$NAME" --rev="$NAME" \
            > "$OUT/map.log" 2>&1
        then
            echo "$ARCH,$CFG,FAIL,SKIP,SKIP,FAIL" >> "$STATUS"
            FAIL=$((FAIL + 1))
            echo "$NAME: MAP FAIL"
            continue
        fi

        echo "[2/3] Fitter"

        if ! "$QUARTUS/quartus_fit.exe" \
            "$NAME" --rev="$NAME" \
            > "$OUT/fit.log" 2>&1
        then
            echo "$ARCH,$CFG,PASS,FAIL,SKIP,FAIL" >> "$STATUS"
            FAIL=$((FAIL + 1))
            echo "$NAME: FIT FAIL"
            continue
        fi

        echo "[3/3] Timing Analyzer"

        if ! "$QUARTUS/quartus_sta.exe" \
            "$NAME" --rev="$NAME" \
            > "$OUT/sta.log" 2>&1
        then
            echo "$ARCH,$CFG,PASS,PASS,FAIL,FAIL" >> "$STATUS"
            FAIL=$((FAIL + 1))
            echo "$NAME: STA FAIL"
            continue
        fi

        cp output_files/*.rpt "$OUT/"
        cp output_files/*.summary "$OUT/"
        cp "$NAME.qsf" mac.sdc "$OUT/"

        echo "$ARCH,$CFG,PASS,PASS,PASS,PASS" >> "$STATUS"

        PASS=$((PASS + 1))

        echo "$NAME: COMPILATION PASS"

    done
done

echo
echo "========================================"
echo "QUARTUS SWEEP SUMMARY"
echo "========================================"
echo "Total configurations : $TOTAL"
echo "Compilation PASS     : $PASS"
echo "Compilation FAIL     : $FAIL"
echo "========================================"

cat "$STATUS"

if [[ "$FAIL" -ne 0 || "$TOTAL" -eq 0 ]]; then
    exit 1
fi
