`timescale 1ns/1ps

module unified_accuracy_core_tb;

    localparam integer VECTOR_COUNT = 800;
    localparam integer BATCH_COUNT = 10;

    logic clk = 0;
    logic rst = 1;
    logic start = 0;

    logic [2:0] config_id = 0;

    wire [2:0] active_config;
    wire config_error;

    wire running;
    wire done;
    wire pass;
    wire fail;
    wire timeout;

    wire [31:0] input_count;
    wire [31:0] output_count;
    wire [31:0] check_count;
    wire [31:0] error_count;
    wire [31:0] timing_error_count;

    wire [31:0] cycle_count;
    wire [31:0] latency_cycles;
    wire [31:0] ii_cycles;

    wire valid_in;
    wire valid_out;
    wire clear_acc;

    wire signed [15:0] A;
    wire signed [15:0] B;

    wire signed [7:0] actual_y;
    wire signed [7:0] expected_y;

    wire [31:0] output_index;
    wire expected_valid;

    logic [40:0] reference [0:799];

    integer total_batches = 0;
    integer total_checks = 0;
    integer total_errors = 0;

    integer observed_inputs = 0;
    integer observed_outputs = 0;

    integer monitor_cycle = 0;
    integer first_input = -1;
    integer last_output = -1;

    integer control_checks = 0;

    logic monitor_enable = 0;

    integer c;
    integer b;
    integer i;

    string filename;

    always #10 clk = ~clk;

    unified_accuracy_core dut (
        .clk(clk),
        .rst(rst),
        .start(start),

        .config_id(config_id),
        .active_config(active_config),
        .config_error(config_error),

        .running(running),
        .done(done),
        .pass(pass),
        .fail(fail),

        .input_count(input_count),
        .output_count(output_count),
        .check_count(check_count),
        .error_count(error_count),
        .timing_error_count(timing_error_count),

        .cycle_count(cycle_count),
        .latency_cycles(latency_cycles),
        .ii_cycles(ii_cycles),

        .timeout(timeout),

        .valid_in(valid_in),
        .valid_out(valid_out),
        .clear_acc(clear_acc),

        .A(A),
        .B(B),

        .actual_y(actual_y),
        .expected_y(expected_y),

        .output_index(output_index),
        .expected_valid(expected_valid)
    );

    // =========================================
    // 1. Independent input/output monitor
    // =========================================

    always @(posedge clk) begin

        if (monitor_enable && !rst) begin

            monitor_cycle = monitor_cycle + 1;

            if (valid_in) begin

                if (observed_inputs >= VECTOR_COUNT)
                    $fatal(1, "Extra input vector");

                if (
                    {clear_acc, A, B} !==
                    reference[observed_inputs][40:8]
                )
                    $fatal(
                        1,
                        "Input mismatch at index %0d",
                        observed_inputs
                    );

                if (observed_inputs == 0)
                    first_input = monitor_cycle;

                observed_inputs = observed_inputs + 1;

            end

            if (valid_out !== expected_valid)
                $fatal(1, "Reference valid mismatch");

            if (valid_out) begin

                if (observed_outputs >= VECTOR_COUNT)
                    $fatal(1, "Extra output vector");

                if (output_index !== observed_outputs)
                    $fatal(
                        1,
                        "Output index mismatch: %0d",
                        observed_outputs
                    );

                if (
                    actual_y !==
                    reference[observed_outputs][7:0]
                ) begin

                    total_errors = total_errors + 1;

                    $fatal(
                        1,
                        "Golden mismatch at index %0d",
                        observed_outputs
                    );

                end

                if (
                    expected_y !==
                    reference[observed_outputs][7:0]
                )
                    $fatal(1, "Reference data mismatch");

                if (observed_outputs == 0) begin

                    if (
                        monitor_cycle-first_input != 2
                    )
                        $fatal(1, "Latency mismatch");

                end
                else begin

                    if (
                        monitor_cycle-last_output != 1
                    )
                        $fatal(1, "II mismatch");

                end

                last_output = monitor_cycle;

                observed_outputs =
                    observed_outputs + 1;

            end

        end

    end

    // =========================================
    // 2. Reset system
    // =========================================

    task automatic reset_system;

        begin

            @(negedge clk);

            monitor_enable = 0;
            rst = 1;
            start = 0;
            config_id = 0;

            repeat (4) @(negedge clk);

            if (
                running !== 0 ||
                done !== 0 ||
                pass !== 0 ||
                fail !== 0 ||
                input_count !== 0 ||
                output_count !== 0
            )
                $fatal(1, "Reset state mismatch");

            rst = 0;

        end

    endtask

    // =========================================
    // 3. Update simulated editable memory
    // =========================================

    task automatic load_batch(
        input integer cfg,
        input integer batch_id
    );

        begin

            @(negedge clk);

            if (running)
                $fatal(1, "Memory update while running");

            filename = $sformatf(
                "fpga/de0_nano/unified_accuracy/rom/C%0d/batch_%02d.hex",
                cfg+1,
                batch_id
            );

            $readmemh(filename, reference);

            $readmemh(
                filename,
                dut.u_rom.memory
            );

        end

    endtask

    // =========================================
    // 4. Start pulse
    // =========================================

    task automatic pulse_start(
        input integer cfg
    );

        begin

            @(negedge clk);

            config_id = cfg[2:0];
            start = 1;

            @(negedge clk);

            start = 0;

        end

    endtask

    // =========================================
    // 5. Wait for completion
    // =========================================

    task automatic wait_completion;

        integer guard;

        begin

            guard = 0;

            while (done !== 1'b1) begin

                @(negedge clk);

                guard = guard + 1;

                if (guard > 900)
                    $fatal(1, "Testbench timeout");

            end

        end

    endtask

    // =========================================
    // 6. Verify successful completion
    // =========================================

    task automatic check_pass(
        input integer cfg
    );

        begin

            if (
                running !== 0 ||
                done !== 1 ||
                pass !== 1 ||
                fail !== 0 ||
                timeout !== 0 ||
                config_error !== 0 ||

                active_config !== cfg[2:0] ||

                input_count !== 800 ||
                output_count !== 800 ||
                check_count !== 800 ||

                error_count !== 0 ||
                timing_error_count !== 0 ||

                latency_cycles !== 2 ||
                ii_cycles !== 1
            ) begin

                $display(
                    "running=%b done=%b pass=%b fail=%b",
                    running, done, pass, fail
                );

                $display(
                    "input=%0d output=%0d check=%0d",
                    input_count,
                    output_count,
                    check_count
                );

                $display(
                    "errors=%0d timing_errors=%0d",
                    error_count,
                    timing_error_count
                );

                $display(
                    "latency=%0d II=%0d timeout=%b",
                    latency_cycles,
                    ii_cycles,
                    timeout
                );

                $fatal(1, "Core final status mismatch");

            end

        end

    endtask

    // =========================================
    // 7. Run complete accuracy batch
    // =========================================

    task automatic run_batch(
        input integer cfg,
        input integer batch_id,
        input logic inject_busy_start
    );

        begin

            load_batch(cfg, batch_id);

            observed_inputs = 0;
            observed_outputs = 0;

            monitor_cycle = 0;
            first_input = -1;
            last_output = -1;

            monitor_enable = 1;

            pulse_start(cfg);

            if (
                running !== 1 ||
                active_config !== cfg[2:0]
            )
                $fatal(1, "Start/config latch failed");

            // Change configuration and send another
            // start request while the core is busy.
            if (inject_busy_start) begin

                repeat (20) @(negedge clk);

                config_id = 3'd7;
                start = 1;

                @(negedge clk);

                start = 0;

                if (
                    running !== 1 ||
                    active_config !== cfg[2:0] ||
                    config_error !== 0
                )
                    $fatal(1, "Busy protection failed");

                control_checks = control_checks + 1;

                $display(
                    "BUSY START/CONFIG PROTECTION: PASS"
                );

            end

            wait_completion();

            monitor_enable = 0;

            check_pass(cfg);

            if (
                observed_inputs != 800 ||
                observed_outputs != 800
            )
                $fatal(1, "Independent count mismatch");

            total_batches = total_batches + 1;

            total_checks =
                total_checks + observed_outputs;

            $display(
                "C%0d Batch %02d: IN=%0d OUT=%0d ERR=%0d LAT=%0d II=%0d PASS",
                cfg+1,
                batch_id,
                input_count,
                output_count,
                error_count,
                latency_cycles,
                ii_cycles
            );

        end

    endtask

    // =========================================
    // 8. Main verification
    // =========================================

    initial begin

        $display(
            "========================================"
        );

        $display(
            "UNIFIED ACCURACY CORE VERIFICATION"
        );

        $display(
            "========================================"
        );

        reset_system();

        // All 50 batches without global reset.
        for (c = 0; c < 5; c = c+1) begin

            for (b = 0; b < BATCH_COUNT; b = b+1)

                run_batch(
                    c,
                    b,
                    (c == 0 && b == 0)
                );

            $display(
                "C%0d: ALL 10 BATCHES PASS",
                c+1
            );

        end

        // Invalid configuration IDs.
        for (i = 5; i < 8; i = i+1) begin

            pulse_start(i);

            if (
                running !== 0 ||
                done !== 1 ||
                pass !== 0 ||
                fail !== 1 ||
                config_error !== 1 ||
                timeout !== 0 ||
                input_count !== 0 ||
                output_count !== 0
            )
                $fatal(1, "Invalid config test failed");

            control_checks = control_checks + 1;

            $display(
                "INVALID CONFIG %0d: PASS",
                i
            );

        end

        // Recovery without global reset.
        load_batch(2, 0);

        pulse_start(2);
        wait_completion();
        check_pass(2);

        control_checks = control_checks + 1;

        $display("INVALID CONFIG RECOVERY: PASS");

        // Reset during active execution.
        load_batch(1, 0);

        pulse_start(1);

        repeat (20) @(negedge clk);

        if (running !== 1)
            $fatal(1, "Expected active execution");

        reset_system();

        pulse_start(1);
        wait_completion();
        check_pass(1);

        control_checks = control_checks + 1;

        $display("RESET AND RECOVERY: PASS");

        // Fault injection: suppress MAC valid_out.
        load_batch(4, 0);

        force dut.valid_out = 1'b0;

        pulse_start(4);
        wait_completion();

        if (
            done !== 1 ||
            pass !== 0 ||
            fail !== 1 ||
            timeout !== 1 ||
            output_count !== 0 ||
            timing_error_count == 0
        )
            $fatal(1, "Timeout protection failed");

        release dut.valid_out;

        control_checks = control_checks + 1;

        $display("MISSING OUTPUT/TIMEOUT: PASS");

        // Recovery after timeout.
        pulse_start(4);
        wait_completion();
        check_pass(4);

        control_checks = control_checks + 1;

        $display("TIMEOUT RECOVERY: PASS");

        // Final summary.
        $display(
            "========================================"
        );

        $display("Configurations : 5");
        $display("Total batches  : %0d", total_batches);
        $display("Total checks   : %0d", total_checks);
        $display("Total errors   : %0d", total_errors);
        $display("Control checks : %0d", control_checks);

        if (
            total_batches == 50 &&
            total_checks == 40000 &&
            total_errors == 0 &&
            control_checks == 8
        ) begin

            $display(
                "UNIFIED ACCURACY CORE: PASS"
            );

            $finish;

        end
        else
            $fatal(1, "UNIFIED ACCURACY CORE: FAIL");

    end

    // Global simulation watchdog.
    initial begin

        #2000000;

        $fatal(1, "Global simulation timeout");

    end

endmodule
