`timescale 1ns/1ps

module mac_benchmark_core_tb #(
    parameter integer ARCH = 1,

    parameter integer INPUT_WIDTH  = 10,
    parameter integer INPUT_FRAC   = 6,

    parameter integer ACC_WIDTH    = 23,
    parameter integer ACC_FRAC     = 12,

    parameter integer OUTPUT_WIDTH = 8,
    parameter integer OUTPUT_FRAC  = 4,

    parameter integer VECTOR_COUNT = 655,

    parameter ROM_FILE =
        "fpga/de0_nano/benchmark/rom/mac_vectors_C3.hex",

    parameter CSV_FILE =
        "results/rtl_vectors_C3.csv"
);

    localparam integer LATENCY = ARCH + 1;

    logic clk = 0;
    logic rst = 1;
    logic start = 0;

    always #10 clk = ~clk;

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
    wire expected_valid;

    wire signed [INPUT_WIDTH-1:0] A;
    wire signed [INPUT_WIDTH-1:0] B;

    wire signed [OUTPUT_WIDTH-1:0] actual_y;
    wire signed [OUTPUT_WIDTH-1:0] expected_y;

    wire [31:0] output_index;

    // =========================================
    // Device under test
    // =========================================

    mac_benchmark_core #(
        .ARCH(ARCH),

        .INPUT_WIDTH(INPUT_WIDTH),
        .INPUT_FRAC(INPUT_FRAC),

        .ACC_WIDTH(ACC_WIDTH),
        .ACC_FRAC(ACC_FRAC),

        .OUTPUT_WIDTH(OUTPUT_WIDTH),
        .OUTPUT_FRAC(OUTPUT_FRAC),

        .VECTOR_COUNT(VECTOR_COUNT),
        .ROM_FILE(ROM_FILE)

    ) dut (

        .clk(clk),
        .rst(rst),
        .start(start),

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
    // Independent CSV reference
    // =========================================

    integer csv_clear [0:VECTOR_COUNT-1];
    integer csv_a     [0:VECTOR_COUNT-1];
    integer csv_b     [0:VECTOR_COUNT-1];
    integer csv_y     [0:VECTOR_COUNT-1];

    integer accepted_cycle [0:VECTOR_COUNT-1];

    integer fd;
    integer scan_result;
    integer extra_clear;
    integer extra_a;
    integer extra_b;
    integer extra_y;

    integer i;

    integer tb_errors = 0;
    integer tb_checks = 0;

    integer observed_inputs = 0;
    integer observed_outputs = 0;

    integer tb_cycle = 0;
    integer last_input_cycle = -1;
    integer last_output_cycle = -1;

    integer completed_runs = 0;

    logic monitor_enable = 0;

    // =========================================
    // Generic assertion task
    // =========================================

    task automatic check_condition(
        input logic condition,
        input string description
    );
        begin
            tb_checks = tb_checks + 1;

            if (condition !== 1'b1) begin
                tb_errors = tb_errors + 1;

                if (tb_errors <= 20)
                    $display(
                        "ERROR: %s at time %0t",
                        description, $time
                    );
            end
        end
    endtask

    // =========================================
    // Independent streaming monitor
    // Sample signals at rising clock edges.
    // =========================================

    always @(posedge clk) begin

        if (monitor_enable && !rst) begin

            tb_cycle = tb_cycle + 1;

            check_condition(
                !$isunknown(valid_in),
                "valid_in contains X/Z"
            );

            check_condition(
                !$isunknown(valid_out),
                "valid_out contains X/Z"
            );

            if (valid_in === 1'b1) begin

                check_condition(
                    observed_inputs < VECTOR_COUNT,
                    "Unexpected extra input"
                );

                if (observed_inputs < VECTOR_COUNT) begin

                    check_condition(
                        $signed(A) === csv_a[observed_inputs],
                        "Input A mismatch"
                    );

                    check_condition(
                        $signed(B) === csv_b[observed_inputs],
                        "Input B mismatch"
                    );

                    check_condition(
                        clear_acc ===
                        (csv_clear[observed_inputs] != 0),
                        "clear_acc mismatch"
                    );

                    accepted_cycle[observed_inputs] =
                        tb_cycle;

                end

                if (observed_inputs > 0) begin

                    check_condition(
                        tb_cycle - last_input_cycle == 1,
                        "Input II is not 1"
                    );

                end

                last_input_cycle = tb_cycle;

                observed_inputs = observed_inputs + 1;

            end
            else begin

                check_condition(
                    clear_acc === 1'b0,
                    "clear_acc asserted without valid_in"
                );

            end

            if (valid_out === 1'b1) begin

                check_condition(
                    observed_outputs < VECTOR_COUNT,
                    "Unexpected extra output"
                );

                if (observed_outputs < VECTOR_COUNT) begin

                    check_condition(
                        observed_outputs < observed_inputs,
                        "Output without accepted input"
                    );

                    check_condition(
                        $signed(actual_y) ===
                        csv_y[observed_outputs],
                        "MAC output mismatch"
                    );

                    check_condition(
                        $signed(expected_y) ===
                        csv_y[observed_outputs],
                        "Reference alignment mismatch"
                    );

                    check_condition(
                        expected_valid === 1'b1,
                        "Expected valid missing"
                    );

                    check_condition(
                        output_index === observed_outputs,
                        "Output index mismatch"
                    );

                    check_condition(
                        tb_cycle -
                        accepted_cycle[observed_outputs]
                        == LATENCY,
                        "MAC latency mismatch"
                    );

                end

                if (observed_outputs > 0) begin

                    check_condition(
                        tb_cycle - last_output_cycle == 1,
                        "Output II is not 1"
                    );

                end

                last_output_cycle = tb_cycle;

                observed_outputs = observed_outputs + 1;

            end

        end

    end

    // =========================================
    // Start a new benchmark run
    // =========================================

    task automatic start_benchmark;
        begin

            @(negedge clk);

            observed_inputs  = 0;
            observed_outputs = 0;

            tb_cycle = 0;

            last_input_cycle  = -1;
            last_output_cycle = -1;

            monitor_enable = 1;

            start = 1;

            @(negedge clk);

            start = 0;

            check_condition(
                running === 1'b1,
                "Benchmark did not start"
            );

            check_condition(
                done === 1'b0,
                "Done was not cleared"
            );

        end
    endtask

    // =========================================
    // Wait for completion and check results
    // =========================================

    task automatic finish_benchmark;

        integer wait_cycles;

        begin

            wait_cycles = 0;

            while (
                done !== 1'b1 &&
                wait_cycles < VECTOR_COUNT + LATENCY + 32
            ) begin

                @(negedge clk);

                wait_cycles = wait_cycles + 1;

            end

            // Observe extra cycles after completion.
            repeat (4) @(negedge clk);

            monitor_enable = 0;

            check_condition(
                done === 1'b1,
                "Benchmark did not finish"
            );

            check_condition(
                running === 1'b0,
                "Running remains asserted"
            );

            check_condition(
                pass === 1'b1,
                "Hardware PASS not asserted"
            );

            check_condition(
                fail === 1'b0,
                "Hardware FAIL asserted"
            );

            check_condition(
                timeout === 1'b0,
                "Hardware timeout"
            );

            check_condition(
                observed_inputs == VECTOR_COUNT,
                "Independent input count mismatch"
            );

            check_condition(
                observed_outputs == VECTOR_COUNT,
                "Independent output count mismatch"
            );

            check_condition(
                input_count === VECTOR_COUNT,
                "Hardware input count mismatch"
            );

            check_condition(
                output_count === VECTOR_COUNT,
                "Hardware output count mismatch"
            );

            check_condition(
                check_count === VECTOR_COUNT,
                "Hardware check count mismatch"
            );

            check_condition(
                error_count === 32'd0,
                "Hardware data errors"
            );

            check_condition(
                timing_error_count === 32'd0,
                "Hardware timing errors"
            );

            check_condition(
                latency_cycles === LATENCY,
                "Hardware latency mismatch"
            );

            check_condition(
                ii_cycles === 32'd1,
                "Hardware II mismatch"
            );

            completed_runs = completed_runs + 1;

            $display("");
            $display("========== RUN %0d ==========",
                     completed_runs);

            $display("Observed inputs  : %0d",
                     observed_inputs);

            $display("Observed outputs : %0d",
                     observed_outputs);

            $display("Input count      : %0d",
                     input_count);

            $display("Output count     : %0d",
                     output_count);

            $display("Check count      : %0d",
                     check_count);

            $display("Data errors      : %0d",
                     error_count);

            $display("Timing errors    : %0d",
                     timing_error_count);

            $display("Latency cycles   : %0d",
                     latency_cycles);

            $display("II cycles        : %0d",
                     ii_cycles);

            $display("Total run cycles : %0d",
                     cycle_count);

            $display("Timeout          : %0d",
                     timeout);

            $display("Hardware PASS    : %0d",
                     pass);

        end

    endtask

    // =========================================
    // Main test sequence
    // =========================================

    initial begin

        $display("======================================");
        $display("MAC BENCHMARK CORE TEST");
        $display("======================================");

        $display("ARCH         : P%0d", ARCH);
        $display("INPUT_WIDTH  : %0d", INPUT_WIDTH);
        $display("INPUT_FRAC   : %0d", INPUT_FRAC);
        $display("ACC_WIDTH    : %0d", ACC_WIDTH);
        $display("ACC_FRAC     : %0d", ACC_FRAC);
        $display("VECTOR_COUNT : %0d", VECTOR_COUNT);
        $display("ROM_FILE     : %s", ROM_FILE);
        $display("CSV_FILE     : %s", CSV_FILE);

        fd = $fopen(CSV_FILE, "r");

        if (fd == 0)
            $fatal(1, "Cannot open CSV reference");

        for (i = 0; i < VECTOR_COUNT; i = i + 1) begin

            scan_result = $fscanf(
                fd,
                "%d,%d,%d,%d\n",
                csv_clear[i],
                csv_a[i],
                csv_b[i],
                csv_y[i]
            );

            if (scan_result != 4)
                $fatal(1, "Invalid CSV row %0d", i);

        end

        scan_result = $fscanf(
            fd,
            "%d,%d,%d,%d\n",
            extra_clear,
            extra_a,
            extra_b,
            extra_y
        );

        if (scan_result != -1)
            $fatal(1, "Unexpected extra CSV content");

        $fclose(fd);

        $display("CSV vectors loaded: %0d", VECTOR_COUNT);

        // Reset.
        repeat (4) @(negedge clk);

        check_condition(
            running === 1'b0 &&
            done === 1'b0 &&
            pass === 1'b0 &&
            fail === 1'b0,
            "Invalid reset status"
        );

        rst = 0;

        // Test 1: Normal benchmark.
        start_benchmark();
        finish_benchmark();

        // Test 2: Restart without global reset.
        start_benchmark();
        finish_benchmark();

        // Test 3: Reset during active streaming.
        start_benchmark();

        repeat (20) @(negedge clk);

        check_condition(
            running === 1'b1,
            "Benchmark not running before reset"
        );

        monitor_enable = 0;

        rst = 1;

        repeat (3) @(negedge clk);

        check_condition(
            running === 1'b0 &&
            done === 1'b0 &&
            pass === 1'b0 &&
            fail === 1'b0,
            "Reset during streaming failed"
        );

        check_condition(
            input_count === 32'd0 &&
            output_count === 32'd0 &&
            check_count === 32'd0 &&
            error_count === 32'd0 &&
            timing_error_count === 32'd0,
            "Counters not cleared by reset"
        );

        rst = 0;

        // Test 4: Run again after interrupted run.
        start_benchmark();
        finish_benchmark();

        $display("");
        $display("========== FINAL SUMMARY ==========");

        $display("Completed runs : %0d", completed_runs);
        $display("Total checks   : %0d", tb_checks);
        $display("Total errors   : %0d", tb_errors);

        if (tb_errors == 0 && completed_runs == 3) begin

            $display("BENCHMARK CORE TEST: PASS");

        end
        else begin

            $display("BENCHMARK CORE TEST: FAIL");

            $fatal(1, "Benchmark verification failed");

        end

        $finish;

    end

    // Global simulation watchdog.
    initial begin

        #((4 * (VECTOR_COUNT + 100)) * 20);

        $fatal(1, "TESTBENCH WATCHDOG TIMEOUT");

    end

endmodule
