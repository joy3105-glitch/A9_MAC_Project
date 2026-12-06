#!/usr/bin/env bash

PROJECT="$HOME/A9_MAC_Project"

RUN_DIR="$PROJECT/asic_physical/designs/P0_C2/runs/P0_C2_trial03"

BASE_DIR="$PROJECT/asic_physical/results/P0_C2_trial03/intermediate_verification"

SKY130="$HOME/.ciel/sky130A/libs.ref/sky130_fd_sc_hd/verilog"

TB="$PROJECT/tb/mac_asic_equivalence_tb.sv"

VECTOR="$PROJECT/results/rtl_vectors_C2.csv"

mkdir -p "$BASE_DIR"

SUMMARY="$BASE_DIR/summary.csv"

echo "stage,compile_status,simulation_status,vectors,errors,result" \
    > "$SUMMARY"

STAGES=(
    "07_global_placement"
    "09_placement_resizer"
    "14_post_cts_resizer"
    "15_routing_design_resizer"
    "17_routing_timing_resizer"
    "19_global_routing"
    "22_fill_insertion"
    "36_signoff"
)

NETLISTS=(
    "$RUN_DIR/tmp/placement/7-global.nl.v"
    "$RUN_DIR/tmp/placement/9-resizer.nl.v"
    "$RUN_DIR/tmp/cts/14-mac_parameterized.resized.nl.v"
    "$RUN_DIR/tmp/15-mac_parameterized.nl.v"
    "$RUN_DIR/tmp/17-mac_parameterized.nl.v"
    "$RUN_DIR/tmp/routing/global.nl.v"
    "$RUN_DIR/tmp/routing/22-fill.nl.v"
    "$RUN_DIR/tmp/signoff/36-mac_parameterized.nl.v"
)

for i in "${!STAGES[@]}"
do
    STAGE="${STAGES[$i]}"
    NETLIST="${NETLISTS[$i]}"

    echo
    echo "========== $STAGE =========="

    if [ ! -s "$NETLIST" ]; then
        echo "Missing netlist: $NETLIST"

        echo "$STAGE,NA,NA,NA,NA,MISSING" \
            >> "$SUMMARY"

        continue
    fi

    WORK="$BASE_DIR/$STAGE"

    mkdir -p "$WORK/vectors" "$WORK/results"

    cp "$VECTOR" "$WORK/vectors/rtl_vectors.csv"

    cd "$WORK" || exit 1

    iverilog -g2012 -gno-specify \
        -DFUNCTIONAL \
        '-DUNIT_DELAY=#0.001' \
        -s mac_asic_equivalence_tb \
        -Pmac_asic_equivalence_tb.INPUT_WIDTH=8 \
        -Pmac_asic_equivalence_tb.INPUT_FRAC=4 \
        -Pmac_asic_equivalence_tb.ACC_WIDTH=19 \
        -Pmac_asic_equivalence_tb.ACC_FRAC=8 \
        -Pmac_asic_equivalence_tb.OUTPUT_WIDTH=8 \
        -Pmac_asic_equivalence_tb.OUTPUT_FRAC=4 \
        -o simulation.vvp \
        "$SKY130/primitives.v" \
        "$SKY130/sky130_fd_sc_hd.v" \
        "$NETLIST" \
        "$TB" \
        > compile.log 2>&1

    COMPILE_STATUS=$?

    if [ "$COMPILE_STATUS" -ne 0 ]; then
        tail -n 20 compile.log

        echo "$STAGE,$COMPILE_STATUS,NA,NA,NA,COMPILE_FAIL" \
            >> "$SUMMARY"

        continue
    fi

    vvp simulation.vvp > simulation.log 2>&1

    SIM_STATUS=$?

    VECTORS=$(awk -F: '/Total vectors/ {
        gsub(/[[:space:]]/, "", $2); print $2
    }' simulation.log | tail -n 1)

    ERRORS=$(awk -F: '/^Errors/ {
        gsub(/[[:space:]]/, "", $2); print $2
    }' simulation.log | tail -n 1)

    RESULT=$(awk -F: '/EQUIVALENCE RESULT/ {
        gsub(/[[:space:]]/, "", $2); print $2
    }' simulation.log | tail -n 1)

    if [ "$SIM_STATUS" -ne 0 ]; then
        RESULT="SIM_FAIL"
    elif [ "$VECTORS" != "655" ]; then
        RESULT="INCOMPLETE"
    elif [ "$ERRORS" != "0" ] || [ "$RESULT" != "PASS" ]; then
        RESULT="FAIL"
    fi

    echo "$STAGE,$COMPILE_STATUS,$SIM_STATUS,${VECTORS:-NA},${ERRORS:-NA},$RESULT" \
        >> "$SUMMARY"

    grep -E \
        'Total vectors|^Errors|EQUIVALENCE RESULT' \
        simulation.log

    grep -m 3 '^FAIL:' simulation.log

    echo "Verification status: $RESULT"
done

echo
echo "========== FINAL SUMMARY =========="

cat "$SUMMARY"
