read_liberty $::env(STA_LIB)
read_verilog $::env(STA_NETLIST)

link_design $::env(STA_TOP)

read_spef $::env(STA_SPEF)
read_sdc $::env(STA_SDC)

puts "========== TIMING SWEEP =========="

foreach period {20 18 16 14 12 10 8 6 4 2} {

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

    report_worst_slack -max
    report_worst_slack -min
}

exit
