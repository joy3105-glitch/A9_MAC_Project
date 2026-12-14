onerror {resume}
quietly WaveActivateNextPane {} 0
add wave -noupdate -divider {CLOCK AND CONTROL}
add wave -noupdate -label CLOCK_50 /de0_nano_benchmark_tb/CLOCK_50
add wave -noupdate -label KEY /de0_nano_benchmark_tb/KEY
add wave -noupdate -label RESET /de0_nano_benchmark_tb/dut/rst
add wave -noupdate -label START /de0_nano_benchmark_tb/dut/start
add wave -noupdate -divider {BENCHMARK STATUS}
add wave -noupdate -label RUNNING /de0_nano_benchmark_tb/dut/running
add wave -noupdate -label DONE /de0_nano_benchmark_tb/dut/done
add wave -noupdate -label PASS /de0_nano_benchmark_tb/dut/pass
add wave -noupdate -label FAIL /de0_nano_benchmark_tb/dut/fail
add wave -noupdate -label LED -radix hexadecimal /de0_nano_benchmark_tb/LED
add wave -noupdate -divider {MAC DATAPATH}
add wave -noupdate -label CLEAR_ACC /de0_nano_benchmark_tb/dut/clear_acc
add wave -noupdate -label VALID_IN /de0_nano_benchmark_tb/dut/valid_in
add wave -noupdate -label A -radix decimal /de0_nano_benchmark_tb/dut/A
add wave -noupdate -label B -radix decimal /de0_nano_benchmark_tb/dut/B
add wave -noupdate -label VALID_OUT /de0_nano_benchmark_tb/dut/valid_out
add wave -noupdate -label EXPECTED_VALID /de0_nano_benchmark_tb/dut/expected_valid
add wave -noupdate -label ACTUAL_Y -radix decimal /de0_nano_benchmark_tb/dut/actual_y
add wave -noupdate -label EXPECTED_Y -radix decimal /de0_nano_benchmark_tb/dut/expected_y
add wave -noupdate -divider {VERIFICATION AND PERFORMANCE}
add wave -noupdate -label INPUT_COUNT -radix unsigned /de0_nano_benchmark_tb/dut/input_count
add wave -noupdate -label OUTPUT_COUNT -radix unsigned /de0_nano_benchmark_tb/dut/output_count
add wave -noupdate -label CHECK_COUNT -radix unsigned /de0_nano_benchmark_tb/dut/check_count
add wave -noupdate -label DATA_ERRORS -radix unsigned /de0_nano_benchmark_tb/dut/error_count
add wave -noupdate -label TIMING_ERRORS -radix unsigned /de0_nano_benchmark_tb/dut/timing_error_count
add wave -noupdate -label LATENCY -radix unsigned /de0_nano_benchmark_tb/dut/latency_cycles
add wave -noupdate -label II -radix unsigned /de0_nano_benchmark_tb/dut/ii_cycles
TreeUpdate [SetDefaultTree]
WaveRestoreCursors {{Cursor 1} {0 ps} 0}
quietly wave cursor active 0
configure wave -namecolwidth 180
configure wave -valuecolwidth 100
configure wave -justifyvalue left
configure wave -signalnamewidth 0
configure wave -snapdistance 10
configure wave -datasetprefix 0
configure wave -rowmargin 4
configure wave -childrowmargin 2
configure wave -gridoffset 0
configure wave -gridperiod 1
configure wave -griddelta 40
configure wave -timeline 0
configure wave -timelineunits ns
update
WaveRestoreZoom {42500 ns} {42800 ns}
