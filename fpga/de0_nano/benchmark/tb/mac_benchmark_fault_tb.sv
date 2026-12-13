`timescale 1ns/1ps

module mac_benchmark_fault_tb;

    localparam integer VECTOR_COUNT = 655;

    logic CLOCK_50 = 0;
    logic [1:0] KEY = 2'b11;

    wire [7:0] LED;

    always #10 CLOCK_50 = ~CLOCK_50;

    integer checks = 0;
    integer errors = 0;
    integer completed_cases = 0;

    logic signed [7:0] corrupted_y;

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

        .DEBOUNCE_CYCLES(4)

    ) dut (
        .CLOCK_50(CLOCK_50),
        .KEY(KEY),
        .LED(LED)
    );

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
    // Reset and start
    // =========================================

    task automatic reset_board;
        begin

            @(negedge CLOCK_50);

            KEY = 2'b10;

            repeat (6) @(negedge CLOCK_50);

            KEY = 2'b11;

            repeat (10) @(negedge CLOCK_50);

            check_condition(
                LED === 8'h80,
                "Board not ready after reset"
            );

        end
    endtask

    task automatic start_benchmark;
        begin

            @(negedge CLOCK_50);

            KEY[1] = 1'b0;

            repeat (10) @(negedge CLOCK_50);

            check_condition(
                dut.running === 1'b1,
                "Benchmark did not start"
            );

            KEY[1] = 1'b1;

            repeat (10) @(negedge CLOCK_50);

        end
    endtask

    // =========================================
    // Wait for a specific valid output
    // =========================================

    task automatic wait_output(
        input integer index
    );

        integer wait_cycles;

        begin

            wait_cycles = 0;

            while (
                !(
                    dut.valid_out === 1'b1 &&
                    dut.output_index === index
                ) &&
                wait_cycles < VECTOR_COUNT + 50
            ) begin

                @(negedge CLOCK_50);

                wait_cycles = wait_cycles + 1;

            end

            if (
                dut.valid_out !== 1'b1 ||
                dut.output_index !== index
            )
                $fatal(
                    1,
                    "Target output not found: %0d",
                    index
                );

        end
    endtask

    // =========================================
    // Wait for benchmark completion
    // =========================================

    task automatic wait_done;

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
                dut.running === 1'b0,
                "Running remains asserted"
            );

        end
    endtask

    // =========================================
    // Print case results
    // =========================================

    task automatic report_case(
        input string case_name
    );
        begin

            completed_cases = completed_cases + 1;

            $display("");
            $display(
                "========== %s ==========",
                case_name
            );

            $display("Input count   : %0d",
                     dut.input_count);

            $display("Output count  : %0d",
                     dut.output_count);

            $display("Check count   : %0d",
                     dut.check_count);

            $display("Data errors   : %0d",
                     dut.error_count);

            $display("Timing errors : %0d",
                     dut.timing_error_count);

            $display("Timeout       : %0d",
                     dut.timeout);

            $display("Hardware PASS : %0d",
                     dut.pass);

            $display("Hardware FAIL : %0d",
                     dut.fail);

            $display("LED           : %02h",
                     LED);

        end
    endtask

    // =========================================
    // Check normal benchmark
    // =========================================

    task automatic check_normal;
        begin

            check_condition(
                dut.pass === 1'b1 &&
                dut.fail === 1'b0 &&
                dut.timeout === 1'b0,
                "Normal benchmark status incorrect"
            );

            check_condition(
                dut.input_count === VECTOR_COUNT &&
                dut.output_count === VECTOR_COUNT &&
                dut.check_count === VECTOR_COUNT,
                "Normal benchmark count mismatch"
            );

            check_condition(
                dut.error_count === 32'd0 &&
                dut.timing_error_count === 32'd0,
                "Normal benchmark contains errors"
            );

            check_condition(
                LED === 8'h0A,
                "Normal PASS LED incorrect"
            );

        end
    endtask

    // =========================================
    // Main test sequence
    // =========================================

    initial begin

        $dumpfile(
            "fpga/de0_nano/benchmark/results/benchmark_fault.vcd"
        );

        $dumpvars(0, mac_benchmark_fault_tb);

        $display("======================================");
        $display("MAC BENCHMARK FAULT INJECTION TEST");
        $display("Configuration: P1-C3");
        $display("======================================");

        // -------------------------------------
        // CASE 1: Normal operation
        // -------------------------------------

        reset_board();
        start_benchmark();
        wait_done();

        check_normal();
        report_case("NORMAL");

        // -------------------------------------
        // CASE 2: Corrupt one output
        // -------------------------------------

        start_benchmark();

        wait_output(100);

        corrupted_y = dut.actual_y ^ 8'h01;

        force dut.u_benchmark.actual_y = corrupted_y;

        @(negedge CLOCK_50);

        release dut.u_benchmark.actual_y;

        wait_done();

        check_condition(
            dut.error_count === 32'd1,
            "Single data fault not detected correctly"
        );

        check_condition(
            dut.timing_error_count === 32'd0,
            "Unexpected timing error"
        );

        check_condition(
            dut.output_count === VECTOR_COUNT &&
            dut.check_count === VECTOR_COUNT,
            "Data fault changed vector counts"
        );

        check_condition(
            dut.pass === 1'b0 &&
            dut.fail === 1'b1 &&
            dut.timeout === 1'b0,
            "Incorrect data fault status"
        );

        check_condition(
            LED === 8'h2C,
            "Incorrect data fault LED"
        );

        report_case("DATA FAULT");

        // -------------------------------------
        // CASE 3: Suppress one valid output
        // -------------------------------------

        start_benchmark();

        wait_output(100);

        force dut.u_benchmark.valid_out = 1'b0;

        @(negedge CLOCK_50);

        release dut.u_benchmark.valid_out;

        wait_done();

        check_condition(
            dut.output_count === VECTOR_COUNT - 1,
            "Missing output count incorrect"
        );

        check_condition(
            dut.check_count === VECTOR_COUNT - 1,
            "Missing output check count incorrect"
        );

        check_condition(
            dut.timing_error_count > 0,
            "Missing output timing error not detected"
        );

        check_condition(
            dut.error_count === 32'd0,
            "Unexpected data error"
        );

        check_condition(
            dut.timeout === 1'b1 &&
            dut.fail === 1'b1 &&
            dut.pass === 1'b0,
            "Missing output did not cause FAIL"
        );

        check_condition(
            LED === 8'h5C,
            "Incorrect missing output LED"
        );

        report_case("MISSING OUTPUT");

        // -------------------------------------
        // CASE 4: Inject one extra valid output
        // -------------------------------------

        start_benchmark();

        wait_output(VECTOR_COUNT - 1);

        // Move beyond the final valid output.
        @(negedge CLOCK_50);

        check_condition(
            dut.valid_out === 1'b0 &&
            dut.expected_valid === 1'b0,
            "Pipeline not empty before extra output"
        );

        force dut.u_benchmark.valid_out = 1'b1;

        @(negedge CLOCK_50);

        release dut.u_benchmark.valid_out;

        wait_done();

        check_condition(
            dut.output_count === VECTOR_COUNT + 1,
            "Extra output count incorrect"
        );

        check_condition(
            dut.check_count === VECTOR_COUNT,
            "Extra output check count incorrect"
        );

        check_condition(
            dut.timing_error_count > 0,
            "Extra output timing error not detected"
        );

        check_condition(
            dut.error_count === 32'd0,
            "Unexpected data error"
        );

        check_condition(
            dut.timeout === 1'b1 &&
            dut.fail === 1'b1 &&
            dut.pass === 1'b0,
            "Extra output did not cause FAIL"
        );

        check_condition(
            LED === 8'h5C,
            "Incorrect extra output LED"
        );

        report_case("EXTRA OUTPUT");

        // -------------------------------------
        // CASE 5: Recovery without global reset
        // -------------------------------------

        start_benchmark();

        wait_done();

        check_normal();
        report_case("RECOVERY");

        // -------------------------------------
        // Final summary
        // -------------------------------------

        $display("");
        $display("========== FINAL SUMMARY ==========");

        $display("Completed cases : %0d",
                 completed_cases);

        $display("Total checks    : %0d",
                 checks);

        $display("Total errors    : %0d",
                 errors);

        if (errors == 0 && completed_cases == 5) begin

            $display("FAULT INJECTION TEST: PASS");

        end
        else begin

            $display("FAULT INJECTION TEST: FAIL");

            $fatal(1, "Fault verification failed");

        end

        $finish;

    end

    // Global simulation watchdog.
    initial begin

        #200000;

        $fatal(1, "FAULT TEST WATCHDOG TIMEOUT");

    end

endmodule
