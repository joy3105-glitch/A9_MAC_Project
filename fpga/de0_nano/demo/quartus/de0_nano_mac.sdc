# ==========================================
# 50 MHz system clock
# ==========================================

create_clock -name CLOCK_50 \
    -period 20.000 \
    [get_ports {CLOCK_50}]

derive_clock_uncertainty

# ==========================================
# Asynchronous push buttons
# ==========================================

set_false_path -from [get_ports {KEY[0]}]
set_false_path -from [get_ports {KEY[1]}]

# ==========================================
# Human-visible LED outputs
# ==========================================

set_false_path -to [get_ports {LED[*]}]
