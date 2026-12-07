#!/usr/bin/env bash

set -euo pipefail

cd /mnt/c/A9_Quartus

MODELSIM=/mnt/c/altera/13.1/modelsim_ase/win32aloem
VSIM="$MODELSIM/vsim.exe"
VLOG="$MODELSIM/vlog.exe"

RESULT_DIR=results/modelsim_batch

mkdir -p "$RESULT_DIR"

# Backup current vector file
BACKUP=$(mktemp)
cp vectors/rtl_vectors.csv "$BACKUP"

# Restore vector file when script exits
restore_vectors() {
    cp "$BACKUP" vectors/rtl_vectors.csv
    rm -f "$BACKUP"
}

trap restore_vectors EXIT

echo "========== COMPILE RTL =========="

"$VLOG" -sv rtl/mac_parameterized.sv
"$VLOG" -sv rtl/mac_pipeline.sv
"$VLOG" -sv rtl/mac_pipeline2.sv

echo "========== COMPILE TESTBENCH =========="

"$VLOG" -sv tb/mac_python_equivalence_tb.sv
"$VLOG" -sv tb/mac_pipeline_stream_tb.sv
"$VLOG" -sv tb/mac_pipeline2_stream_tb.sv

PASS_COUNT=0
FAIL_COUNT=0

echo "architecture,config,loaded_vectors,output_checks,errors,status" \
    > "$RESULT_DIR/summary.csv"

for p in P0 P1 P2
do
    case "$p" in
        P0) TB=mac_python_equivalence_tb ;;
        P1) TB=mac_pipeline_stream_tb ;;
        P2) TB=mac_pipeline2_stream_tb ;;
    esac

    for c in C1 C2 C3 C4 C5
    do
        case "$c" in
            C1) IW=6;  IF=2;  AW=15; AF=4  ;;
            C2) IW=8;  IF=4;  AW=19; AF=8  ;;
            C3) IW=10; IF=6;  AW=23; AF=12 ;;
            C4) IW=12; IF=8;  AW=27; AF=16 ;;
            C5) IW=16; IF=12; AW=35; AF=24 ;;
        esac

        TAG="${p}_${c}"
        LOG="$RESULT_DIR/${TAG}.log"

        echo
        echo "========== RUNNING $TAG =========="

        cp "vectors/rtl_vectors_${c}.csv" \
           vectors/rtl_vectors.csv

        rm -f "$LOG" "$RESULT_DIR/${TAG}.wlf"

        if [ "$p" = P0 ]; then
            rm -f results/mac_python_equivalence.vcd
        fi

        RC=0

        "$VSIM" \
            -c \
            -onfinish exit \
            -l "$LOG" \
            -wlf "$RESULT_DIR/${TAG}.wlf" \
            -gINPUT_WIDTH="$IW" \
            -gINPUT_FRAC="$IF" \
            -gACC_WIDTH="$AW" \
            -gACC_FRAC="$AF" \
            -gOUTPUT_WIDTH=8 \
            -gOUTPUT_FRAC=4 \
            "work.$TB" \
            -do "log -r /*; run -all; quit -f" \
            || RC=$?

        if [ "$p" = P0 ]; then
            if [ -f results/mac_python_equivalence.vcd ]; then
                cp results/mac_python_equivalence.vcd \
                   "$RESULT_DIR/${TAG}.vcd"
            fi
        fi

        LOADED=NA
        CHECKS=NA
        ERRORS=NA
        STATUS=FAIL

        if [ -f "$LOG" ]; then

            LOADED=$(awk -F: \
                '/^# (Total vectors|Loaded vectors)/ {
                    gsub(/[[:space:]]/, "", $2)
                    v=$2
                }
                END {print (v=="" ? "NA" : v)}' "$LOG")

            ERRORS=$(awk -F: \
                '/^# Errors[[:space:]]*:/ {
                    gsub(/[[:space:]]/, "", $2)
                    v=$2
                }
                END {print (v=="" ? "NA" : v)}' "$LOG")

            if [ "$p" = P0 ]; then
                CHECKS="$LOADED"
                PASS_PATTERN='^# EQUIVALENCE RESULT: PASS'
            else
                CHECKS=$(awk -F: \
                    '/^# Output checks/ {
                        gsub(/[[:space:]]/, "", $2)
                        v=$2
                    }
                    END {print (v=="" ? "NA" : v)}' "$LOG")

                PASS_PATTERN='^# (P2 )?PIPELINE STREAMING TEST: PASS'
            fi

            if [ "$RC" -eq 0 ] && \
               [ "$LOADED" = 655 ] && \
               [ "$CHECKS" = 655 ] && \
               [ "$ERRORS" = 0 ] && \
               grep -qE "$PASS_PATTERN" "$LOG"
            then
                STATUS=PASS
            fi
        fi

        if [ "$STATUS" = PASS ]; then
            PASS_COUNT=$((PASS_COUNT + 1))
        else
            FAIL_COUNT=$((FAIL_COUNT + 1))
        fi

        echo "$p,$c,$LOADED,$CHECKS,$ERRORS,$STATUS" \
            >> "$RESULT_DIR/summary.csv"

        echo "========== $TAG : $STATUS =========="
    done
done

echo
echo "========== MODELSIM BATCH SUMMARY =========="
echo "Total configurations : 15"
echo "PASS                 : $PASS_COUNT"
echo "FAIL                 : $FAIL_COUNT"

if [ "$FAIL_COUNT" -eq 0 ]; then
    echo "MODELSIM BATCH RESULT: PASS"
else
    echo "MODELSIM BATCH RESULT: FAIL"
    exit 1
fi
