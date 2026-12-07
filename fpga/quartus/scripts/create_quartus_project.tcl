package require ::quartus::project

if {$argc != 7} {
    error "Usage: project_name top_module input_width input_frac acc_width acc_frac seed"
}

lassign $argv project_name top_module iw ifrac aw afrac seed

set root "C:/A9_Quartus"
set project_dir "$root/quartus_sweep/$project_name"

file mkdir $project_dir
cd $project_dir

project_new $project_name -overwrite

set_global_assignment -name FAMILY "Cyclone IV E"
set_global_assignment -name DEVICE EP4CE22F17C6
set_global_assignment -name TOP_LEVEL_ENTITY $top_module

set_global_assignment -name SYSTEMVERILOG_FILE \
    "$root/rtl/${top_module}.sv"

set_parameter -name INPUT_WIDTH $iw
set_parameter -name INPUT_FRAC $ifrac
set_parameter -name ACC_WIDTH $aw
set_parameter -name ACC_FRAC $afrac
set_parameter -name OUTPUT_WIDTH 8
set_parameter -name OUTPUT_FRAC 4

set_global_assignment -name SDC_FILE mac.sdc
set_global_assignment -name PROJECT_OUTPUT_DIRECTORY output_files

set_global_assignment -name NUM_PARALLEL_PROCESSORS 4
set_global_assignment -name SEED $seed

export_assignments
project_close

puts "PROJECT $project_name CREATED SUCCESSFULLY"
