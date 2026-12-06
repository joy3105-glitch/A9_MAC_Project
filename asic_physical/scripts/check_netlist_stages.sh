#!/usr/bin/env bash

PROJECT="$HOME/A9_MAC_Project"

RUN_DIR="$PROJECT/asic_physical/designs/P0_C2/runs/P0_C2_trial03"

BASE_DIR="$PROJECT/asic_physical/results/P0_C2_trial03/stage_verification"

SKY130="$HOME/.ciel/sky130A/libs.ref/sky130_fd_sc_hd/verilog"

TB="$PROJECT/tb/mac_asic_equivalence_tb.sv"

VECTOR="$PROJECT/results/rtl_vectors_C2.csv"

mkdir -p "$BASE_DIR"

SUMMARY="$BASE_DIR/summary.csv"

echo "stage,delay_mode,compile_status,simulation_status,vectors,errors,result" \
    > "$SUMMARY"

for STAGE in synthesis placement routing final
do
    case "$STAGE" in
        synthesis)
            NETLIST="$RUN_DIR/results/synthesis/mac_parameterized.v"
            ;;
        placement)
            NETLIST="$RUN_DIR/results/placement/mac_parameterized.nl.v"
            ;;
        routing)
            NETLIST="$RUN_DIR/results/routing/mac_parameterized.nl.v"
            ;;
        final)
            NETLIST="$RUN_DIR/results/final/verilog/gl/mac_parameterized.nl.v"
            ;;
    esac

    if [ ! -s "$NETLIST" ]; then
        echo "Missing netlist: $NETLIST"
        echo "$STAGE,NA,NA,NA,NA,NA,MISSING" >> "$SUMMARY"
        continue
    fi

    for MODE in zero_delay unit_delay
    do
        WORK="$BASE_DIR/${STAGE}_${MODE}"

        mkdir -p "$WORK/vectors" "$WORK/results"

        cp "$VECTOR" "$WORK/vectors/rtl_vectors.csv"

        cd "$WORK" || exit 1

        if [ "$MODE" = "zero_delay" ]; then
            DELAY_ARG='-DUNIT_DELAY='
        else
            DELAY_ARG='-DUNIT_DELAY=#0.001'
        fi

        echo
        echo "========== $STAGE : $MODE =========="

        iverilog -g2012 -gno-specify \
            -DFUNCTIONAL "$DELAY_ARG" \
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
            echo "COMPILE FAILED"
            tail -n 20 compile.log

            echo "$STAGE,$MODE,$COMPILE_STATUS,NA,NA,NA,COMPILE_FAIL" \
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

        echo "$STAGE,$MODE,$COMPILE_STATUS,$SIM_STATUS,${VECTORS:-NA},${ERRORS:-NA},$RESULT" \
            >> "$SUMMARY"

        grep -E 'Total vectors|^Errors|EQUIVALENCE RESULT' \
            simulation.log

        echo "Verification status: $RESULT"
    done
done

echo
echo "========== FINAL SUMMARY =========="

cat "$SUMMARY"
