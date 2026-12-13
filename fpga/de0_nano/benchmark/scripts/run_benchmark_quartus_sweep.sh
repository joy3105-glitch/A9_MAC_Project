#!/usr/bin/env bash

set -uo pipefail

W=/mnt/c/A9_Quartus/hardware/de0_nano/benchmark
Q=/mnt/c/altera_lite/25.1std/quartus/bin64
S="$W/quartus_sweep"
R="$W/results/quartus_sweep"

PROJECT=de0_nano_benchmark

mkdir -p "$R"

SUMMARY="$R/run_status.csv"

echo "config,return_code,sof_exists,elapsed_seconds,status" \
    > "$SUMMARY"

passed=0
failed=0

echo "========== BENCHMARK QUARTUS SWEEP =========="

for arch in 0 1 2
do
    for config in C1 C2 C3 C4 C5
    do
        name="P${arch}_${config}"

        P="$S/$name"
        O="$P/output_files"

        echo
        echo "========== $name =========="

        start=$(date +%s)

        (
            cd "$P" || exit 1

            "$Q/quartus_sh.exe" \
                --flow compile "$PROJECT"

        ) > "$R/${name}_compile.log" 2>&1

        rc=$?

        end=$(date +%s)
        elapsed=$((end - start))

        sof_exists=0

        if [ -s "$O/$PROJECT.sof" ]
        then
            sof_exists=1
        fi

        if [ "$rc" -eq 0 ] \
            && [ "$sof_exists" -eq 1 ] \
            && [ -s "$O/$PROJECT.map.rpt" ] \
            && [ -s "$O/$PROJECT.fit.summary" ] \
            && [ -s "$O/$PROJECT.sta.summary" ] \
            && grep -q \
                "Full Compilation was successful" \
                "$R/${name}_compile.log"
        then
            status=PASS
            passed=$((passed + 1))
        else
            status=FAIL
            failed=$((failed + 1))
        fi

        echo "Return code : $rc"
        echo "SOF exists  : $sof_exists"
        echo "Elapsed     : ${elapsed}s"
        echo "Status      : $status"

        echo "$name,$rc,$sof_exists,$elapsed,$status" \
            >> "$SUMMARY"

        grep -E \
            "Full Compilation was successful|Error \\(" \
            "$R/${name}_compile.log" \
            | tail -n 5 || true

    done
done

echo
echo "========== FINAL SWEEP SUMMARY =========="
echo "Total configurations: 15"
echo "Passed configurations: $passed"
echo "Failed configurations: $failed"
echo "Summary file: $SUMMARY"

if [ "$passed" -eq 15 ] && [ "$failed" -eq 0 ]
then
    echo "BENCHMARK QUARTUS SWEEP: PASS"
    exit 0
else
    echo "BENCHMARK QUARTUS SWEEP: FAIL"
    exit 1
fi
