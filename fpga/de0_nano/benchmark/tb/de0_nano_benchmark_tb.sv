`timescale 1ns/1ps

module de0_nano_benchmark_tb;

    localparam integer VECTOR_COUNT = 655;
    localparam integer DEBOUNCE_CYCLES = 4;

    logic CLOCK_50 = 0;
    logic [1:0] KEY = 2'b11;

    wire [7:0] LED;

    always #10 CLOCK_50 = ~CLOCK_50;

    integer checks = 0;
    integer errors = 0;

    integer start_events = 0;
    integer input_events = 0;
    integer output_events = 0;

    integer completed_runs = 0;

    de0_nano_benchmark_top #(
        .ARCH(1),

        .INPUT_WIDTH(10),
        .INPUT_FRAC(6),

        .ACC_WIDTH(23),
        .ACC_FRAC(12),

        .OUTPUT_WIDTH(8),
        .OUTPUT_FRAC(4),

        .VECTOR_COUNT(VECTOR_COUNT),

        .ROM_FILE(
            "fpga/de0_nano/benchmark/rom/mac_vectors_C3.hex"
        ),

        .DEBOUNCE_CYCLES(DEBOUNCE_CYCLES)

    ) dut (
        .CLOCK_50(CLOCK_50),
        .KEY(KEY),
        .LED(LED)
    );

    // =========================================
    // Independent event counters
    // =========================================

    always @(posedge CLOCK_50) begin

        if (!dut.rst) begin

            if (dut.start === 1'b1)
                start_events = start_events + 1;

            if (dut.valid_in === 1'b1)
                input_events = input_events + 1;

            if (dut.valid_out === 1'b1)
                output_events = output_events + 1;

        end

    end

    // =========================================
    // Assertion task
    // =========================================

    task automatic check_condition(
        input logic condition,
        input string description
    );
        begin

            checks = checks + 1;

            if (condition !== 1'b1) begin

                errors = errors + 1;

                $display(
                    "ERROR: %s at %0t",
                    description, $time
                );

            end

        end
    endtask

    // =========================================
    // Reset board
    // =========================================

    task automatic reset_board;
        begin

            @(negedge CLOCK_50);

            KEY = 2'b10;

            repeat (6) @(negedge CLOCK_50);

            check_condition(
                LED === 8'h00,
                "LED must be zero during reset"
            );

            check_condition(
                dut.input_count === 32'd0 &&
                dut.output_count === 32'd0 &&
                dut.check_count === 32'd0,
                "Counters not cleared by reset"
            );

            KEY = 2'b11;

            repeat (10) @(negedge CLOCK_50);

            check_condition(
                LED === 8'h80,
                "Board not ready after reset"
            );

        end
    endtask

    // =========================================
    // Press start button
    // =========================================

    task automatic press_start;
        begin

            @(negedge CLOCK_50);

            KEY[1] = 1'b0;

            repeat (10) @(negedge CLOCK_50);

            check_condition(
                dut.running === 1'b1,
                "Benchmark did not start"
            );

            check_condition(
                LED === 8'h01,
                "Incorrect RUN LED"
            );

        end
    endtask

    // =========================================
    // Release start button
    // =========================================

    task automatic release_start;
        begin

            @(negedge CLOCK_50);

            KEY[1] = 1'b1;

            repeat (10) @(negedge CLOCK_50);

        end
    endtask

    // =========================================
    // Wait for PASS
    // =========================================

    task automatic wait_for_pass;

        integer wait_cycles;

        begin

            wait_cycles = 0;

            while (
                dut.done !== 1'b1 &&
                wait_cycles < VECTOR_COUNT + 50
            ) begin

                @(negedge CLOCK_50);

                wait_cycles = wait_cycles + 1;

            end

            check_condition(
                dut.done === 1'b1,
                "Benchmark did not finish"
            );

            check_condition(
                LED === 8'h0A,
                "Incorrect final PASS LED"
            );

            check_condition(
                dut.pass === 1'b1 &&
                dut.fail === 1'b0 &&
                dut.timeout === 1'b0,
                "Invalid benchmark status"
            );

            check_condition(
                dut.input_count === VECTOR_COUNT,
                "Incorrect input count"
            );

            check_condition(
                dut.output_count === VECTOR_COUNT,
                "Incorrect output count"
            );

            check_condition(
                dut.check_count === VECTOR_COUNT,
                "Incorrect check count"
            );

            check_condition(
                dut.error_count === 32'd0,
                "Data errors detected"
            );

            check_condition(
                dut.timing_error_count === 32'd0,
                "Timing errors detected"
            );

            check_condition(
                dut.latency_cycles === 32'd2,
                "Incorrect P1 latency"
            );

            check_condition(
                dut.ii_cycles === 32'd1,
                "Incorrect initiation interval"
            );

            completed_runs = completed_runs + 1;

            $display("");
            $display(
                "========== RUN %0d ==========",
                completed_runs
            );

            $display("LED           : %02h", LED);
            $display("Input count   : %0d", dut.input_count);
            $display("Output count  : %0d", dut.output_count);
            $display("Check count   : %0d", dut.check_count);
            $display("Data errors   : %0d", dut.error_count);

            $display(
                "Timing errors : %0d",
                dut.timing_error_count
            );

            $display(
                "Latency       : %0d",
                dut.latency_cycles
            );

            $display("II            : %0d", dut.ii_cycles);

            $display(
                "Run cycles    : %0d",
                dut.cycle_count
            );

        end

    endtask

    // =========================================
    // Main test sequence
    // =========================================

    initial begin

        $dumpfile(
            "fpga/de0_nano/benchmark/results/de0_nano_benchmark.vcd"
        );

        $dumpvars(0, de0_nano_benchmark_tb);

        $display("======================================");
        $display("DE0-NANO BENCHMARK TOP TEST");
        $display("Configuration: P1-C3");
        $display("======================================");

        // T1-T2: Reset and ready.
        reset_board();

        $display("RESET AND READY TEST COMPLETE");

        // T3: Short button bounce.
        KEY[1] = 1'b0;

        @(negedge CLOCK_50);

        KEY[1] = 1'b1;

        repeat (12) @(negedge CLOCK_50);

        check_condition(
            start_events == 0,
            "Short button bounce triggered start"
        );

        check_condition(
            LED === 8'h80,
            "Board left READY after button bounce"
        );

        $display("BUTTON BOUNCE TEST COMPLETE");

        // T4-T5: Normal benchmark.
        press_start();

        // Keep KEY pressed until completion.
        wait_for_pass();

        check_condition(
            start_events == 1,
            "Unexpected start event count"
        );

        // T6: Holding the button must not restart.
        repeat (30) @(negedge CLOCK_50);

        check_condition(
            start_events == 1,
            "Held button triggered another start"
        );

        check_condition(
            LED === 8'h0A,
            "PASS LED not retained"
        );

        release_start();

        $display("HELD BUTTON TEST COMPLETE");

        // T7: Restart without reset.
        press_start();

        release_start();

        wait_for_pass();

        check_condition(
            start_events == 2,
            "Restart event count mismatch"
        );

        check_condition(
            input_events == 2 * VECTOR_COUNT,
            "Independent total input count mismatch"
        );

        check_condition(
            output_events == 2 * VECTOR_COUNT,
            "Independent total output count mismatch"
        );

        $display("RESTART TEST COMPLETE");

        // T8: Reset during streaming.
        press_start();

        release_start();

        repeat (20) @(negedge CLOCK_50);

        check_condition(
            dut.running === 1'b1,
            "Not running before reset test"
        );

        reset_board();

        $display("ACTIVE RESET TEST COMPLETE");

        // T9: Recovery after reset.
        press_start();

        release_start();

        wait_for_pass();

        check_condition(
            start_events == 4,
            "Final start event count mismatch"
        );

        check_condition(
            completed_runs == 3,
            "Completed run count mismatch"
        );

        $display("");
        $display("========== FINAL SUMMARY ==========");

        $display("Start events   : %0d", start_events);
        $display("Completed runs : %0d", completed_runs);
        $display("Total checks   : %0d", checks);
        $display("Total errors   : %0d", errors);
        $display("Final LED      : %02h", LED);

        if (errors == 0) begin

            $display("DE0-NANO BENCHMARK TOP TEST: PASS");

        end
        else begin

            $display("DE0-NANO BENCHMARK TOP TEST: FAIL");

            $fatal(1, "Top verification failed");

        end

        $finish;

    end

    // Global watchdog.
    initial begin

        #100000;

        $fatal(1, "TOP TESTBENCH WATCHDOG TIMEOUT");

    end

endmodule
