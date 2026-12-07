#!/usr/bin/env bash

set -euo pipefail

if ! command -v sta >/dev/null 2>&1; then
    echo "ERROR: Run this script inside OpenLane Container."
    exit 1
fi

PROJECT="/home/joy/A9_MAC_Project"
BASE="$PROJECT/asic_physical/designs"
OUT="$PROJECT/asic_physical/results/postlayout_fmax"

LIB="/home/joy/.ciel/sky130A/libs.ref/sky130_fd_sc_hd/lib"

mkdir -p "$OUT"

export STA_LIB="$LIB/sky130_fd_sc_hd__tt_025C_1v80.lib"

for CFG in P0_C2
do
    echo
    echo "========== $CFG =========="

    TAG="${CFG}_final"

    case "${CFG%_*}" in
        P0)
            TAG="P0_C2_trial05"
            MODULE="mac_parameterized"
            ;;
        P1)
            MODULE="mac_pipeline"
            ;;
        P2)
            MODULE="mac_pipeline2"
            ;;
    esac

    RUN="$BASE/$CFG/runs/$TAG"

    export STA_CONFIG="$CFG"
    export STA_TOP="$MODULE"

    export STA_NETLIST="$RUN/results/final/verilog/gl/$MODULE.nl.v"

    export STA_SPEF="$RUN/results/final/spef/$MODULE.spef"

    export STA_SDC="$RUN/results/final/sdc/$MODULE.sdc"

    sta -exit \
        "$PROJECT/asic_physical/scripts/sta/postlayout_period_fine.tcl" \
        > "$OUT/${CFG}_fine.log" 2>&1

    grep -E '^PERIOD_NS|^worst slack|^Error:' \
        "$OUT/${CFG}_fine.log"

done

