package require ::quartus::insystem_memory_edit
package require ::quartus::jtag

if {$argc != 3} {
    error "Usage: test_memory_jtag.tcl UPDATE_MIF INITIAL_OUT UPDATED_OUT"
}

set update_mif  [lindex $argv 0]
set initial_out [lindex $argv 1]
set updated_out [lindex $argv 2]

puts "========== 1. HARDWARE DISCOVERY =========="

set hardware_list [get_hardware_names]

puts "Hardware: $hardware_list"

if {[llength $hardware_list] != 1} {
    error "Expected exactly one JTAG hardware interface"
}

set hardware [lindex $hardware_list 0]

set devices [get_device_names -hardware_name $hardware]

puts "Devices: $devices"

if {[llength $devices] != 1} {
    error "Expected exactly one JTAG device"
}

set device [lindex $devices 0]

puts "\n========== 2. MEMORY DISCOVERY =========="

set instances [get_editable_mem_instances \
    -hardware_name $hardware \
    -device_name $device]

puts "Memory instances: $instances"

set found 0

foreach inst $instances {
    if {[lindex $inst end] eq "ACCV"} {
        set index [lindex $inst 0]
        set depth [lindex $inst 1]
        set width [lindex $inst 2]
        set access [lindex $inst 3]
        set found 1
        break
    }
}

if {!$found} {
    error "ACCV memory instance not found"
}

if {$depth != 800 || $width != 41 || $access ne "RW"} {
    error "Unexpected ACCV memory configuration"
}

puts "Index: $index"
puts "Depth: $depth"
puts "Width: $width"
puts "Access: $access"

puts "\n========== 3. BEGIN MEMORY EDIT =========="

begin_memory_edit \
    -hardware_name $hardware \
    -device_name $device

try {
    puts "\n========== 4. INITIAL READBACK =========="

    save_content_from_memory_to_file \
        -instance_index $index \
        -mem_file_path $initial_out \
        -mem_file_type mif \
        -timeout 60000

    puts "Initial readback saved: $initial_out"

    puts "\n========== 5. UPDATE MEMORY =========="

    update_content_to_memory_from_file \
        -instance_index $index \
        -mem_file_path $update_mif \
        -mem_file_type mif \
        -timeout 60000

    puts "Memory updated from: $update_mif"

    puts "\n========== 6. UPDATED READBACK =========="

    save_content_from_memory_to_file \
        -instance_index $index \
        -mem_file_path $updated_out \
        -mem_file_type mif \
        -timeout 60000

    puts "Updated readback saved: $updated_out"

} finally {
    end_memory_edit
}

puts "\n========== JTAG MEMORY TRANSFER: PASS =========="
