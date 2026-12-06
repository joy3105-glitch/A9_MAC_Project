# Doc thu vien va final netlist
read_liberty $::env(STA_LIB)
read_verilog $::env(STA_NETLIST)

link_design $::env(STA_TOP)

# Doc parasitic va rang buoc timing
read_spef $::env(STA_SPEF)
read_sdc $::env(STA_SDC)

puts "========== BASELINE TIMING =========="

report_worst_slack -max
report_worst_slack -min

report_tns

puts "========== BASELINE CHECK =========="

check_setup -verbose

puts "========== BASELINE CRITICAL PATH =========="

report_checks -path_delay max

exit
