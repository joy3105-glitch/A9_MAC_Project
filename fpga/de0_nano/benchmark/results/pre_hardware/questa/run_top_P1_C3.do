transcript on

if {![file isdirectory work]} {
    vlib work
}

vmap work work

vlog -sv \
    rtl/mac_parameterized.sv \
    rtl/mac_pipeline.sv \
    rtl/mac_pipeline2.sv \
    fpga/de0_nano/benchmark/rtl/mac_benchmark_rom.sv \
    fpga/de0_nano/benchmark/rtl/mac_benchmark_dut.sv \
    fpga/de0_nano/benchmark/rtl/mac_benchmark_core.sv \
    fpga/de0_nano/benchmark/rtl/de0_nano_benchmark_top.sv \
    fpga/de0_nano/benchmark/tb/de0_nano_benchmark_tb.sv

vsim -voptargs=+acc work.de0_nano_benchmark_tb

log -r sim:/de0_nano_benchmark_tb/*

onfinish stop

run -all
