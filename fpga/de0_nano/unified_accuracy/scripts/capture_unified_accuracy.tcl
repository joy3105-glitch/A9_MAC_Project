package require ::quartus::jtag
package require ::quartus::insystem_source_probe
package require ::quartus::stp

if {$argc != 4} {
    error "Usage: capture_unified_accuracy.tcl CONFIG_ID BATCH_ID STP_FILE CSV_FILE"
}

set config_id [lindex $argv 0]
set batch_id [lindex $argv 1]
set stp_file [lindex $argv 2]
set csv_file [lindex $argv 3]

if {![file exists $stp_file]} {
    error "STP file not found"
}

if {[file exists $csv_file]} {
    error "CSV already exists; refusing to overwrite"
}

if {![string is integer -strict $config_id] ||
    $config_id < 0 || $config_id > 4} {
    error "Invalid config ID"
}

if {![string is integer -strict $batch_id] ||
    $batch_id < 0 || $batch_id > 9} {
    error "Invalid batch ID"
}

proc read_status {index} {

    set bits [read_probe_data \
        -instance_index $index]

    if {![regexp {^[01]{128}$} $bits]} {
        error "Invalid probe data: $bits"
    }

    return [expr "0b$bits"]
}

proc field {value offset width} {
    return [expr {
        ($value >> $offset) & ((1 << $width) - 1)
    }]
}

proc show_status {s} {

    puts "Running       : [field $s 0 1]"
    puts "Done          : [field $s 1 1]"
    puts "Pass          : [field $s 2 1]"
    puts "Fail          : [field $s 3 1]"
    puts "Timeout       : [field $s 4 1]"
    puts "Config error  : [field $s 5 1]"
    puts "Pending       : [field $s 6 1]"
    puts "Start ACK     : [field $s 7 1]"
    puts "Active config : [field $s 8 3]"
    puts "Active batch  : [field $s 11 4]"
    puts "Reset         : [field $s 15 1]"
    puts "Input count   : [field $s 16 16]"
    puts "Output count  : [field $s 32 16]"
    puts "Check count   : [field $s 48 16]"
    puts "Errors        : [field $s 64 16]"
    puts "Timing errors : [field $s 80 16]"
    puts "Latency       : [field $s 96 16]"
    puts "II            : [field $s 112 16]"
}

proc write_command {index value} {

    set bits [format %016b $value]

    puts "Write source: [format 0x%04X $value]"
    puts "Binary      : $bits"

    write_source_data \
        -instance_index $index \
        -value $bits

    set actual [read_source_data \
        -instance_index $index]

    if {$actual ne $bits} {
        error "Source readback mismatch"
    }
}

puts "========== 1. JTAG DISCOVERY =========="

set hardware_list [get_hardware_names]

if {[llength $hardware_list] != 1} {
    error "Expected one JTAG hardware"
}

set hardware [lindex $hardware_list 0]

set devices [get_device_names \
    -hardware_name $hardware]

if {[llength $devices] != 1} {
    error "Expected one JTAG device"
}

set device [lindex $devices 0]

set instances \
    [get_insystem_source_probe_instance_info \
        -hardware_name $hardware \
        -device_name $device]

set index -1

foreach inst $instances {

    if {[lindex $inst end] eq "ACCT"} {

        if {[lindex $inst 1] != 16 ||
            [lindex $inst 2] != 128} {
            error "Unexpected ACCT geometry"
        }

        set index [lindex $inst 0]
    }
}

if {$index < 0} {
    error "ACCT not found"
}

puts "Hardware: $hardware"
puts "Device  : $device"
puts "ACCT index: $index"

puts "\n========== 2. START ISSP SESSION =========="

start_insystem_source_probe \
    -hardware_name $hardware \
    -device_name $device

set issp_open 1
set stp_open 0

try {

    puts "\n========== 3. INITIAL STATUS =========="

    set initial [read_status $index]

    show_status $initial

    if {[field $initial 0 1] ||
        [field $initial 6 1] ||
        [field $initial 15 1]} {
        error "System is busy or in reset"
    }

    set source_bits [read_source_data \
        -instance_index $index]

    if {![regexp {^[01]{16}$} $source_bits]} {
        error "Invalid source register"
    }

    set source_value [expr "0b$source_bits"]

    set old_toggle [field $source_value 3 1]
    set old_ack [field $initial 7 1]

    if {$old_toggle != $old_ack} {
        error "Previous command not acknowledged"
    }

    puts "\n========== 4. SELECT CONFIG AND BATCH =========="

    puts "Config ID: $config_id"
    puts "Batch ID : $batch_id"

    set select_command [expr {
        ($batch_id << 4) |
        ($old_toggle << 3) |
        $config_id
    }]

    write_command $index $select_command

    after 100

    set selected_status [read_status $index]

    if {[field $selected_status 0 1] ||
        [field $selected_status 6 1]} {
        error "Unexpected execution during selection"
    }

    puts "CONFIG SELECTION: PASS"

    puts "\n========== 5. ISSUE START COMMAND =========="

    set new_toggle [expr {1 - $old_toggle}]

    set start_command [expr {
        ($batch_id << 4) |
        ($new_toggle << 3) |
        $config_id
    }]

    write_command $index $start_command

    set pending_seen 0

    set deadline [expr {
        [clock milliseconds] + 3000
    }]

    while {[clock milliseconds] < $deadline} {

        set s [read_status $index]

        if {[field $s 6 1] &&
            [field $s 7 1] == $new_toggle} {

            set pending_seen 1
            break
        }

        after 50
    }

    if {!$pending_seen} {
        error "Pending or START ACK not observed"
    }

    puts "START ACK: PASS"
    puts "PENDING STATUS: PASS"


    puts "\n========== 6A. RELEASE ISSP =========="

    end_insystem_source_probe
    set issp_open 0

    puts "ISSP released"

    puts "\n========== 6B. SIGNALTAP ACQUISITION =========="

    open_session -name $stp_file
    set stp_open 1

    set capture_start [clock milliseconds]

    run \
        -hardware_name $hardware \
        -device_name $device \
        -timeout 20

    puts "SignalTap run returned successfully"

    puts "Capture elapsed ms: [expr {
        [clock milliseconds] - $capture_start
    }]"

    puts "\n========== 6C. EXPORT WAVEFORM =========="

    export_data_log \
        -filename $csv_file \
        -format csv

    if {![file exists $csv_file] ||
        [file size $csv_file] == 0} {
        error "Waveform CSV missing or empty"
    }

    puts "CSV file: $csv_file"
    puts "CSV size: [file size $csv_file] bytes"

    close_session
    set stp_open 0

    puts "SIGNALTAP EXPORT: PASS"

    puts "\n========== 6D. REOPEN ISSP =========="

    start_insystem_source_probe \
        -hardware_name $hardware \
        -device_name $device

    set issp_open 1

    puts "\n========== 6E. WAIT FOR COMPLETION =========="


    set deadline [expr {
        [clock milliseconds] + 15000
    }]

    set completed 0

    while {[clock milliseconds] < $deadline} {

        set final [read_status $index]

        if {![field $final 0 1] &&
            ![field $final 6 1] &&
            [field $final 1 1] &&
            [field $final 7 1] == $new_toggle} {

            set completed 1
            break
        }

        after 100
    }

    if {!$completed} {
        error "Execution completion timeout"
    }

    puts "\n========== 7. FINAL HARDWARE STATUS =========="

    show_status $final

    set final_bits [read_probe_data         -instance_index $index]

    if {![regexp {^[01]{128}$} $final_bits]} {
        error "Invalid final probe binary"
    }

    if {[expr "0b$final_bits"] != $final} {
        error "Final probe status changed"
    }

    puts "Final probe binary: $final_bits"

    set checks [list \
        [expr {[field $final 0 1] == 0}] \
        [expr {[field $final 1 1] == 1}] \
        [expr {[field $final 2 1] == 1}] \
        [expr {[field $final 3 1] == 0}] \
        [expr {[field $final 4 1] == 0}] \
        [expr {[field $final 5 1] == 0}] \
        [expr {[field $final 6 1] == 0}] \
        [expr {[field $final 7 1] == $new_toggle}] \
        [expr {[field $final 8 3] == $config_id}] \
        [expr {[field $final 11 4] == $batch_id}] \
        [expr {[field $final 15 1] == 0}] \
        [expr {[field $final 16 16] == 800}] \
        [expr {[field $final 32 16] == 800}] \
        [expr {[field $final 48 16] == 800}] \
        [expr {[field $final 64 16] == 0}] \
        [expr {[field $final 80 16] == 0}] \
        [expr {[field $final 96 16] == 2}] \
        [expr {[field $final 112 16] == 1}] \
    ]

    set errors 0

    foreach check $checks {
        if {!$check} {
            incr errors
        }
    }

    puts "\n========== 8. EXECUTION SUMMARY =========="

    puts "Total status checks: [llength $checks]"
    puts "Status check errors: $errors"

    if {$errors != 0} {
        error "Hardware execution verification failed"
    }

    puts "ISSP EXECUTION: PASS"
    puts "UNIFIED SIGNALTAP CAPTURE: PASS" 

} finally {

    if {$stp_open} {
        catch {close_session}
    }

    if {$issp_open} {
        catch {end_insystem_source_probe}
    }
}
