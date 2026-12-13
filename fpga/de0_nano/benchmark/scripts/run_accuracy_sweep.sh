#!/usr/bin/env bash

set -u
set -o pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"

cd "$ROOT" || exit 1

B=fpga/de0_nano/benchmark
R="$B/results/accuracy_sweep"

mkdir -p "$R"

widths=(6 8 10 12 16)
fracs=(2 4 6 8 12)

passed=0
failed=0

SUMMARY="$R/batch_summary.csv"

echo "config,batch,vectors,captured_samples,total_checks,total_errors,status" \
    > "$SUMMARY"

echo "======================================"
echo "MAC ACCURACY BENCHMARK SWEEP"
echo "======================================"

for i in 0 1 2 3 4
do

    c=$((i + 1))
    config="C$c"

    iw=${widths[$i]}
    inf=${fracs[$i]}

    aw=$((2 * iw + 3))
    af=$((2 * inf))

    mkdir -p "$R/$config"

    for batch in $(seq 0 9)
    do

        bn=$(printf "%02d" "$batch")

        ROM="$B/rom/accuracy/$config/batch_${bn}.hex"
        CSV="$B/rom/accuracy/$config/batch_${bn}.csv"

        PREFIX="$R/$config/batch_${bn}"

        ACTUAL="${PREFIX}_actual.csv"
        COMPILE_LOG="${PREFIX}_compile.log"
        SIM_LOG="${PREFIX}_simulation.log"
        ANALYSIS_LOG="${PREFIX}_analysis.log"

        VVP="/tmp/benchmark_accuracy_${config}_${bn}.vvp"

        echo
        echo "========== P1-$config BATCH $bn =========="

        rm -f "$ACTUAL" "$VVP" "$ANALYSIS_LOG"

        if [ ! -f "$ROM" ] || [ ! -f "$CSV" ]
        then

            echo "MISSING INPUT FILE"

            echo "$config,$bn,800,,,,FAIL_INPUT" \
                >> "$SUMMARY"

            failed=$((failed + 1))
            continue

        fi

        if ! iverilog -g2012 \
            -s mac_benchmark_accuracy_tb \
            -Pmac_benchmark_accuracy_tb.INPUT_WIDTH=$iw \
            -Pmac_benchmark_accuracy_tb.INPUT_FRAC=$inf \
            -Pmac_benchmark_accuracy_tb.ACC_WIDTH=$aw \
            -Pmac_benchmark_accuracy_tb.ACC_FRAC=$af \
            -Pmac_benchmark_accuracy_tb.VECTOR_COUNT=800 \
            -Pmac_benchmark_accuracy_tb.ROM_FILE="\"$ROM\"" \
            -Pmac_benchmark_accuracy_tb.CSV_FILE="\"$CSV\"" \
            -o "$VVP" \
            rtl/mac_parameterized.sv \
            rtl/mac_pipeline.sv \
            rtl/mac_pipeline2.sv \
            "$B/rtl/mac_benchmark_rom.sv" \
            "$B/rtl/mac_benchmark_dut.sv" \
            "$B/rtl/mac_benchmark_core.sv" \
            "$B/tb/mac_benchmark_core_tb.sv" \
            "$B/tb/mac_benchmark_accuracy_tb.sv" \
            > "$COMPILE_LOG" 2>&1
        then

            echo "COMPILE FAIL"

            echo "$config,$bn,800,,,,FAIL_COMPILE" \
                >> "$SUMMARY"

            failed=$((failed + 1))
            continue

        fi

        echo "Compile: PASS"

        sim_rc=0

        vvp "$VVP" \
            +OUTPUT_FILE="$ACTUAL" \
            > "$SIM_LOG" 2>&1 || sim_rc=$?

        checks=$(awk -F: \
            '/^Total checks/{gsub(/ /,"",$2);print $2}' \
            "$SIM_LOG" | tail -n 1)

        errors=$(awk -F: \
            '/^Total errors/{gsub(/ /,"",$2);print $2}' \
            "$SIM_LOG" | tail -n 1)

        captured=$(awk -F: \
            '/^Captured samples/{gsub(/ /,"",$2);print $2}' \
            "$SIM_LOG" | tail -n 1)

        if [ "$sim_rc" -eq 0 ] \
            && grep -qx "BENCHMARK CORE TEST: PASS" "$SIM_LOG" \
            && grep -qx "ACCURACY CAPTURE: PASS" "$SIM_LOG" \
            && [ "$errors" = "0" ] \
            && [ "$captured" = "100" ] \
            && [ -f "$ACTUAL" ] \
            && [ "$(wc -l < "$ACTUAL")" -eq 101 ]
        then

            if python3 "$B/scripts/analyze_accuracy_batch.py" \
                --config "$config" \
                --batch "$batch" \
                > "$ANALYSIS_LOG" 2>&1 \
                && grep -qx \
                    "ACCURACY BATCH VERIFICATION: PASS" \
                    "$ANALYSIS_LOG"
            then

                status="PASS"
                passed=$((passed + 1))

            else

                status="FAIL_ANALYSIS"
                failed=$((failed + 1))

            fi

        else

            status="FAIL_SIMULATION"
            failed=$((failed + 1))

        fi

        echo "Captured samples : $captured"
        echo "Total checks     : $checks"
        echo "Total errors     : $errors"
        echo "$config BATCH $bn: $status"

        echo "$config,$bn,800,$captured,$checks,$errors,$status" \
            >> "$SUMMARY"

        rm -f "$VVP"

    done
done

echo
echo "========== FINAL SUMMARY =========="
echo "Passed batches : $passed"
echo "Failed batches : $failed"
echo "CSV            : $SUMMARY"

if [ "$passed" -eq 50 ] && [ "$failed" -eq 0 ]
then

    echo "ACCURACY BENCHMARK SWEEP: PASS"

else

    echo "ACCURACY BENCHMARK SWEEP: FAIL"
    exit 1

fi
