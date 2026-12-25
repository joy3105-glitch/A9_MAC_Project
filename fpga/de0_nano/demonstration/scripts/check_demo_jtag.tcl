package require ::quartus::jtag
package require ::quartus::insystem_memory_edit
package require ::quartus::insystem_source_probe
package require ::quartus::stp

if {$argc != 1} {
    error "Usage: check_demo_jtag.tcl STP_FILE"
}

set stp_file [lindex $argv 0]

puts "========== 1. JTAG DISCOVERY =========="

set hardware_list [get_hardware_names]

puts "Hardware list: $hardware_list"

if {[llength $hardware_list] != 1} {
    error "Expected exactly one JTAG hardware"
}

set hardware [lindex $hardware_list 0]

set device_list \
    [get_device_names -hardware_name $hardware]

puts "Device list: $device_list"

if {[llength $device_list] != 1} {
    error "Expected exactly one JTAG device"
}

set device [lindex $device_list 0]

puts "Hardware: $hardware"
puts "Device  : $device"

puts "\n========== 2. EDITABLE RAM =========="

set memories [get_editable_mem_instances \
    -hardware_name $hardware \
    -device_name $device]

puts "Memory instances: $memories"

set memory_found 0

foreach inst $memories {

    if {[lindex $inst end] eq "ACCV"} {

        set memory_index [lindex $inst 0]
        set depth [lindex $inst 1]
        set width [lindex $inst 2]
        set access [lindex $inst 3]

        puts "Memory index : $memory_index"
        puts "Memory name  : ACCV"
        puts "Memory depth : $depth"
        puts "Memory width : $width"
        puts "Memory access: $access"

        if {$depth != 800 || $width != 41} {
            error "Unexpected ACCV memory geometry"
        }

        if {$access ne "RW"} {
            error "ACCV is not writable"
        }

        set memory_found 1
    }
}

if {!$memory_found} {
    error "ACCV instance not found"
}

puts "ACCV DISCOVERY: PASS"

puts "\n========== 3. ISSP DISCOVERY =========="

set probes [get_insystem_source_probe_instance_info \
    -hardware_name $hardware \
    -device_name $device]

puts "ISSP instances: $probes"

set control_found 0

foreach inst $probes {

    if {[lindex $inst end] eq "ACCT"} {

        set control_index [lindex $inst 0]
        set source_width [lindex $inst 1]
        set probe_width [lindex $inst 2]

        puts "Control index: $control_index"
        puts "Control name : ACCT"
        puts "Source width : $source_width"
        puts "Probe width  : $probe_width"

        if {$source_width != 16 ||
            $probe_width != 128} {
            error "Unexpected ACCT geometry"
        }

        set control_found 1
    }
}

if {!$control_found} {
    error "ACCT instance not found"
}

puts "ACCT DISCOVERY: PASS"

puts "\n========== 4. READ CONTROL STATUS =========="

start_insystem_source_probe \
    -hardware_name $hardware \
    -device_name $device

try {

    set source_bits [read_source_data \
        -instance_index $control_index]

    set probe_bits [read_probe_data \
        -instance_index $control_index]

    puts "Source binary: $source_bits"
    puts "Probe binary : $probe_bits"

    if {![regexp {^[01]{16}$} $source_bits]} {
        error "Invalid source data"
    }

    if {![regexp {^[01]{128}$} $probe_bits]} {
        error "Invalid probe data"
    }

    set status [expr "0b$probe_bits"]

    puts "Running      : [expr {$status & 1}]"
    puts "Done         : [expr {($status >> 1) & 1}]"
    puts "Pass         : [expr {($status >> 2) & 1}]"
    puts "Fail         : [expr {($status >> 3) & 1}]"
    puts "Timeout      : [expr {($status >> 4) & 1}]"
    puts "Config error : [expr {($status >> 5) & 1}]"
    puts "Pending      : [expr {($status >> 6) & 1}]"
    puts "Start ACK    : [expr {($status >> 7) & 1}]"

    puts "Active config: [expr {($status >> 8) & 7}]"
    puts "Active batch : [expr {($status >> 11) & 15}]"
    puts "Reset        : [expr {($status >> 15) & 1}]"

    puts "Input count  : [expr {($status >> 16) & 65535}]"
    puts "Output count : [expr {($status >> 32) & 65535}]"
    puts "Check count  : [expr {($status >> 48) & 65535}]"
    puts "Errors       : [expr {($status >> 64) & 65535}]"
    puts "Timing errors: [expr {($status >> 80) & 65535}]"
    puts "Latency      : [expr {($status >> 96) & 65535}]"
    puts "II           : [expr {($status >> 112) & 65535}]"

    # The ISSP source may retain the previous command.
    # After reset, the controller acknowledges its toggle
    # to prevent unintended command replay.

    set source_value [expr "0b$source_bits"]

    set start_toggle [expr {($source_value >> 3) & 1}]
    set start_ack [expr {($status >> 7) & 1}]

    puts "Start Toggle : $start_toggle"
    puts "Start ACK    : $start_ack"

    # All status bits except Start ACK must be zero.
    set status_without_ack [expr {$status & ~(1 << 7)}]

    if {$status_without_ack != 0} {
        error "System is not idle after reset"
    }

    if {$start_toggle != $start_ack} {
        error "Previous command not acknowledged"
    }

    puts "RESET STATUS: PASS"
    puts "START HANDSHAKE: PASS"
    puts "DEMO READY: PASS"

} finally {

    end_insystem_source_probe
}

puts "\n========== 5. SIGNALTAP SESSION =========="

if {![file exists $stp_file]} {
    error "SignalTap file not found"
}

open_session -name $stp_file

puts "SignalTap session opened"

close_session

puts "SIGNALTAP SESSION: PASS"

puts "\n========== DEMO JTAG DISCOVERY: PASS =========="
