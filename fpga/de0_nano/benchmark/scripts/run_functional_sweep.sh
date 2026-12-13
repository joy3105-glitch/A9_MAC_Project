#!/usr/bin/env bash

set -u
set -o pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"

cd "$ROOT" || exit 1

B=fpga/de0_nano/benchmark
R="$B/results/functional_sweep"

mkdir -p "$R"

widths=(6 8 10 12 16)
fracs=(2 4 6 8 12)

passed=0
failed=0

SUMMARY="$R/summary.csv"

echo "config,architecture,input_width,input_frac,acc_width,acc_frac,vectors,completed_runs,total_checks,total_errors,latency_cycles,ii_cycles,run_cycles,status" \
    > "$SUMMARY"

echo "======================================"
echo "MAC HARDWARE BENCHMARK FUNCTIONAL SWEEP"
echo "======================================"

for arch in 0 1 2
do
    for i in 0 1 2 3 4
    do

        c=$((i + 1))

        iw=${widths[$i]}
        inf=${fracs[$i]}

        aw=$((2 * iw + 3))
        af=$((2 * inf))

        config="P${arch}_C${c}"

        ROM="$B/rom/mac_vectors_C${c}.hex"
        CSV="results/rtl_vectors_C${c}.csv"

        COMPILE_LOG="$R/${config}_compile.log"
        SIM_LOG="$R/${config}_simulation.log"

        VVP="/tmp/benchmark_functional_${config}.vvp"

        echo
        echo "========== $config =========="
        echo "INPUT=$iw/$inf ACC=$aw/$af"

        if [ ! -f "$ROM" ] || [ ! -f "$CSV" ]
        then

            echo "$config: MISSING INPUT FILE"

            echo "$config,P$arch,$iw,$inf,$aw,$af,655,,,,,,,FAIL_INPUT" \
                >> "$SUMMARY"

            failed=$((failed + 1))
            continue

        fi

        # =====================================
        # Compile parameterized testbench
        # =====================================

        if ! iverilog -g2012 \
            -s mac_benchmark_core_tb \
            -Pmac_benchmark_core_tb.ARCH=$arch \
            -Pmac_benchmark_core_tb.INPUT_WIDTH=$iw \
            -Pmac_benchmark_core_tb.INPUT_FRAC=$inf \
            -Pmac_benchmark_core_tb.ACC_WIDTH=$aw \
            -Pmac_benchmark_core_tb.ACC_FRAC=$af \
            -Pmac_benchmark_core_tb.OUTPUT_WIDTH=8 \
            -Pmac_benchmark_core_tb.OUTPUT_FRAC=4 \
            -Pmac_benchmark_core_tb.VECTOR_COUNT=655 \
            -Pmac_benchmark_core_tb.ROM_FILE="\"$ROM\"" \
            -Pmac_benchmark_core_tb.CSV_FILE="\"$CSV\"" \
            -o "$VVP" \
            rtl/mac_parameterized.sv \
            rtl/mac_pipeline.sv \
            rtl/mac_pipeline2.sv \
            "$B/rtl/mac_benchmark_rom.sv" \
            "$B/rtl/mac_benchmark_dut.sv" \
            "$B/rtl/mac_benchmark_core.sv" \
            "$B/tb/mac_benchmark_core_tb.sv" \
            > "$COMPILE_LOG" 2>&1
        then

            echo "$config: COMPILE FAIL"

            echo "$config,P$arch,$iw,$inf,$aw,$af,655,,,,,,,FAIL_COMPILE" \
                >> "$SUMMARY"

            failed=$((failed + 1))
            continue

        fi

        echo "Compile: PASS"

        # =====================================
        # Run simulation
        # =====================================

        sim_rc=0

        vvp "$VVP" > "$SIM_LOG" 2>&1 || sim_rc=$?

        # =====================================
        # Extract results
        # =====================================

        runs=$(awk -F: \
            '/^Completed runs/{gsub(/ /,"",$2);print $2}' \
            "$SIM_LOG" | tail -n 1)

        checks=$(awk -F: \
            '/^Total checks/{gsub(/ /,"",$2);print $2}' \
            "$SIM_LOG" | tail -n 1)

        errors=$(awk -F: \
            '/^Total errors/{gsub(/ /,"",$2);print $2}' \
            "$SIM_LOG" | tail -n 1)

        latency=$(awk -F: \
            '/^Latency cycles/{gsub(/ /,"",$2);print $2}' \
            "$SIM_LOG" | tail -n 1)

        ii=$(awk -F: \
            '/^II cycles/{gsub(/ /,"",$2);print $2}' \
            "$SIM_LOG" | tail -n 1)

        cycles=$(awk -F: \
            '/^Total run cycles/{gsub(/ /,"",$2);print $2}' \
            "$SIM_LOG" | tail -n 1)

        expected_latency=$((arch + 1))

        if [ "$sim_rc" -eq 0 ] \
            && grep -qx "BENCHMARK CORE TEST: PASS" "$SIM_LOG" \
            && [ "$runs" = "3" ] \
            && [ "$errors" = "0" ] \
            && [ "$latency" = "$expected_latency" ] \
            && [ "$ii" = "1" ]
        then

            status="PASS"
            passed=$((passed + 1))

        else

            status="FAIL"
            failed=$((failed + 1))

        fi

        echo "Completed runs : $runs"
        echo "Total checks   : $checks"
        echo "Total errors   : $errors"
        echo "Latency        : $latency"
        echo "II             : $ii"
        echo "Run cycles     : $cycles"
        echo "$config FUNCTIONAL BENCHMARK: $status"

        echo "$config,P$arch,$iw,$inf,$aw,$af,655,$runs,$checks,$errors,$latency,$ii,$cycles,$status" \
            >> "$SUMMARY"

        rm -f "$VVP"

    done
done

echo
echo "========== FINAL SUMMARY =========="
echo "Passed : $passed"
echo "Failed : $failed"
echo "CSV    : $SUMMARY"

if [ "$passed" -eq 15 ] && [ "$failed" -eq 0 ]
then

    echo "FUNCTIONAL BENCHMARK SWEEP: PASS"

else

    echo "FUNCTIONAL BENCHMARK SWEEP: FAIL"
    exit 1

fi
