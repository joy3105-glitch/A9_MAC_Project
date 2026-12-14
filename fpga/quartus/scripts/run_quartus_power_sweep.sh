#!/usr/bin/env bash

set -u
set -o pipefail

Q=/mnt/c/altera_lite/25.1std/quartus/bin64
PROJECTS=/mnt/c/A9_Quartus/quartus_sweep

REPO="$(cd "$(dirname "$0")/../../.." && pwd)"
OUT="$REPO/fpga/quartus/results/power"

mkdir -p "$OUT"

STATUS="$OUT/power_run_status.csv"

echo "architecture,config,assembler,power,status" > "$STATUS"

PASS=0
FAIL=0

for p in P0 P1 P2
do
    for c in C1 C2 C3 C4 C5
    do
        n="${p}_${c}"
        D="$PROJECTS/$n"
        R="$OUT/$n"

        mkdir -p "$R"

        echo
        echo "========== $n =========="

        if ! cd "$D"; then
            echo "$p,$c,SKIP,SKIP,FAIL" >> "$STATUS"
            FAIL=$((FAIL + 1))
            continue
        fi

        if ! "$Q/quartus_asm.exe" "$n" --rev="$n" \
            > "$R/assembler.log" 2>&1
        then
            echo "$p,$c,FAIL,SKIP,FAIL" >> "$STATUS"
            FAIL=$((FAIL + 1))
            tail -n 15 "$R/assembler.log"
            continue
        fi

        if ! "$Q/quartus_pow.exe" "$n" --rev="$n" \
            > "$R/power.log" 2>&1
        then
            echo "$p,$c,PASS,FAIL,FAIL" >> "$STATUS"
            FAIL=$((FAIL + 1))
            tail -n 15 "$R/power.log"
            continue
        fi

        if ! cp \
            "output_files/$n.pow.rpt" \
            "output_files/$n.pow.summary" \
            mac.sdc "$n.qsf" "$R/"
        then
            echo "$p,$c,PASS,PASS,REPORT_FAIL" >> "$STATUS"
            FAIL=$((FAIL + 1))
            continue
        fi

        grep -E \
        'Total Thermal Power|Core Dynamic Thermal|Core Static Thermal|I/O Thermal|Power Estimation Confidence' \
        "$R/$n.pow.summary"

        echo "$p,$c,PASS,PASS,PASS" >> "$STATUS"

        PASS=$((PASS + 1))
    done
done

echo
echo "========== FPGA POWER SWEEP SUMMARY =========="
echo "Total configurations: 15"
echo "PASS: $PASS"
echo "FAIL: $FAIL"

cat "$STATUS"

test "$PASS" -eq 15 && test "$FAIL" -eq 0
