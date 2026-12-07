read_liberty $::env(STA_LIB)
read_verilog $::env(STA_NETLIST)

link_design $::env(STA_TOP)

read_spef $::env(STA_SPEF)
read_sdc $::env(STA_SDC)

puts "========== TIMING SWEEP =========="

switch $::env(STA_CONFIG) {
    P0_C1 {set center 9.70}
    P0_C3 {set center 14.49}
    P0_C4 {set center 15.42}
    P0_C5 {set center 15.27}
    P1_C4 {set center 10.34}
    P2_C1 {set center 5.39}
    P2_C3 {set center 8.58}
    P2_C4 {set center 8.20}
    P2_C5 {set center 8.68}
    default {error "Unknown configuration"}
}

foreach offset {-0.02 -0.01 0.00 0.01 0.02} {
    set period [format "%.2f" [expr {$center + $offset}]]

    create_clock -name clk \
        -period $period [get_ports clk]

    # Khoi phuc cac rang buoc clock
    set_clock_transition 0.15 [get_clocks clk]
    set_clock_uncertainty 0.25 [get_clocks clk]
    set_propagated_clock [get_clocks clk]

    # Giu nguyen input/output delay 4 ns
    set_input_delay 4.0 -clock clk \
        [get_ports {A* B* rst clear_acc valid_in}]

    set_output_delay 4.0 -clock clk \
        [get_ports {Y* valid_out}]

    puts "PERIOD_NS $period"

    report_worst_slack -max -digits 6
    report_worst_slack -min -digits 6
}

exit
