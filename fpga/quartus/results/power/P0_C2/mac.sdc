# Target clock: 50 MHz
create_clock -name clk -period 20.000 [get_ports {clk}]

# Device-specific clock uncertainty
derive_clock_uncertainty

# Assumed external interface timing
set_input_delay -clock clk -max 1.000 \
    [get_ports {A[*] B[*] valid_in clear_acc rst}]

set_input_delay -clock clk -min 0.000 \
    [get_ports {A[*] B[*] valid_in clear_acc rst}]

set_output_delay -clock clk -max 1.000 \
    [get_ports {Y[*] valid_out}]

set_output_delay -clock clk -min 0.000 \
    [get_ports {Y[*] valid_out}]
