#!/usr/bin/env bash

set -u
set -o pipefail

PROJECT="$HOME/A9_MAC_Project"
BASE="$PROJECT/asic_physical/designs"
SKY130="$HOME/.ciel/sky130A/libs.ref/sky130_fd_sc_hd/verilog"
RESULTS="$PROJECT/asic_physical/results/postlayout_verification"

mkdir -p "$RESULTS"

SUMMARY="$RESULTS/summary.csv"

echo "config,compile_status,simulation_status,vectors,checks,errors,result" > "$SUMMARY"

for CFG in P1_C2 P2_C2 P1_C1 P1_C3 P1_C5
do
    echo
    echo "========== $CFG =========="

    ARCH="${CFG%_*}"
    CONFIG="${CFG#*_}"

    case "$ARCH" in
        P1)
            MODULE="mac_pipeline"
            TB="mac_asic_p1_stream_tb"
            ;;
        P2)
            MODULE="mac_pipeline2"
            TB="mac_asic_p2_stream_tb"
            ;;
    esac

    case "$CONFIG" in
        C1)
            IW=6
            IF=2
            AW=15
            AF=4
            ;;
        C2)
            IW=8
            IF=4
            AW=19
            AF=8
            ;;
        C3)
            IW=10
            IF=6
            AW=23
            AF=12
            ;;
        C5)
            IW=16
            IF=12
            AW=35
            AF=24
            ;;
    esac

    NETLIST="$BASE/$CFG/runs/${CFG}_final/results/final/verilog/gl/${MODULE}.nl.v"

    VECTOR="$PROJECT/results/rtl_vectors_${CONFIG}.csv"

    WORK="$RESULTS/$CFG"

    mkdir -p "$WORK/vectors" "$WORK/results"

    if [ ! -f "$NETLIST" ] || [ ! -f "$VECTOR" ]; then
        echo "ERROR: Missing netlist or vector file."
        echo "$CFG,NA,NA,NA,NA,NA,FAIL" >> "$SUMMARY"
        continue
    fi

    cp "$VECTOR" "$WORK/vectors/rtl_vectors.csv"

    cd "$WORK" || continue

    echo "INPUT_WIDTH : $IW"
    echo "INPUT_FRAC  : $IF"
    echo "ACC_WIDTH   : $AW"
    echo "ACC_FRAC    : $AF"

    iverilog -g2012 -gno-specify \
        -DFUNCTIONAL '-DUNIT_DELAY=#0.001' \
        -s "$TB" \
        -P"$TB.INPUT_WIDTH=$IW" \
        -P"$TB.INPUT_FRAC=$IF" \
        -P"$TB.ACC_WIDTH=$AW" \
        -P"$TB.ACC_FRAC=$AF" \
        -P"$TB.OUTPUT_WIDTH=8" \
        -P"$TB.OUTPUT_FRAC=4" \
        -o simulation.vvp \
        "$SKY130/primitives.v" \
        "$SKY130/sky130_fd_sc_hd.v" \
        "$NETLIST" \
        "$PROJECT/tb/$TB.sv" \
        > compile.log 2>&1

    COMPILE_STATUS=$?

    echo "Compile status: $COMPILE_STATUS"

    if [ "$COMPILE_STATUS" -ne 0 ]; then
        tail -n 15 compile.log
        echo "$CFG,$COMPILE_STATUS,NA,NA,NA,NA,FAIL" >> "$SUMMARY"
        continue
    fi

    vvp simulation.vvp > simulation.log 2>&1

    SIM_STATUS=$?

    echo "Simulation status: $SIM_STATUS"

    grep -E \
        'Vectors loaded|Output checks|^Errors|STREAMING TEST:' \
        simulation.log

    VECTORS=$(awk '/^Vectors loaded/{print $NF}' simulation.log)
    CHECKS=$(awk '/^Output checks/{print $NF}' simulation.log)
    ERRORS=$(awk '/^Errors/{print $NF}' simulation.log)

    VECTORS="${VECTORS:-NA}"
    CHECKS="${CHECKS:-NA}"
    ERRORS="${ERRORS:-NA}"

    RESULT="FAIL"

    if [ "$SIM_STATUS" -eq 0 ] &&
       [ "$VECTORS" = "655" ] &&
       [ "$CHECKS" = "655" ] &&
       [ "$ERRORS" = "0" ] &&
       grep -q 'STREAMING TEST: PASS' simulation.log
    then
        RESULT="PASS"
    fi

    echo "$CFG,$COMPILE_STATUS,$SIM_STATUS,$VECTORS,$CHECKS,$ERRORS,$RESULT" >> "$SUMMARY"

    if [ "$RESULT" = "FAIL" ]; then
        grep -m 5 '^ERROR:' simulation.log || true
    fi

done

echo
echo "========== POST-LAYOUT VERIFICATION SUMMARY =========="

cat "$SUMMARY"

