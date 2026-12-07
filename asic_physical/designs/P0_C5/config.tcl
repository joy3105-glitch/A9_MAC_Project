# ==========================================
# A9 MAC - ASIC Physical Design
# Architecture: P0
# Configuration: C5
# Technology: SKY130 HD
# ==========================================

# Design
set ::env(DESIGN_NAME) mac_parameterized

set ::env(VERILOG_FILES) \
    "$::env(DESIGN_DIR)/src/mac_parameterized.sv"

# RTL parameters
set ::env(SYNTH_PARAMETERS) {
    INPUT_WIDTH=16
    INPUT_FRAC=12
    ACC_WIDTH=35
    ACC_FRAC=24
    OUTPUT_WIDTH=8
    OUTPUT_FRAC=4
}

# Clock
set ::env(CLOCK_PORT) "clk"
set ::env(CLOCK_PERIOD) "20.0"

# Floorplanning
set ::env(FP_SIZING) relative
set ::env(FP_CORE_UTIL) 40

# Placement
set ::env(PL_TARGET_DENSITY) 0.45

# ==========================================
# Physical Design Optimization - Trial03
# ==========================================

# Targeted antenna repair
set ::env(RUN_HEURISTIC_DIODE_INSERTION) 0
set ::env(GRT_REPAIR_ANTENNAS) 1
set ::env(GRT_MAX_DIODE_INS_ITERS) 3

# Use decap cells supported by the CDL library
set ::env(DECAP_CELL) {
    sky130_fd_sc_hd__decap_8
    sky130_fd_sc_hd__decap_6
    sky130_fd_sc_hd__decap_4
    sky130_fd_sc_hd__decap_3
}

# ==========================================
# Trial04 - Disable Post-CTS Timing Resizer
# ==========================================

set ::env(PL_RESIZER_TIMING_OPTIMIZATIONS) 0

# ==========================================
# Trial05 - Disable Global Routing Resizers
# ==========================================

set ::env(GLB_RESIZER_DESIGN_OPTIMIZATIONS) 0
set ::env(GLB_RESIZER_TIMING_OPTIMIZATIONS) 0
