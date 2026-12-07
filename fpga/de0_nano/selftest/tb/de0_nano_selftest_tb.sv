`timescale 1ns/1ps

module de0_nano_selftest_tb;

    logic CLOCK_50 = 1'b0;
    logic [1:0] KEY = 2'b11;
    wire [7:0] LED;

    integer tb_checks = 0;
    integer tb_errors = 0;

    integer mac_inputs = 0;
    integer mac_outputs = 0;

    integer run_cycles = 0;

    always #10 CLOCK_50 = ~CLOCK_50;

    de0_nano_selftest_top #(
        .DEBOUNCE_CYCLES(4),
        .ROM_FILE("../rom/mac_vectors_C3.hex")
    ) dut (
        .CLOCK_50(CLOCK_50),
        .KEY(KEY),
        .LED(LED)
    );

    // ==========================================
    // 1. Monitor MAC transactions
    // ==========================================

    always @(posedge CLOCK_50) begin
        if (dut.rst) begin
            mac_inputs  <= 0;
            mac_outputs <= 0;
        end
        else begin
            if (dut.u_selftest.valid_in)
                mac_inputs <= mac_inputs + 1;

            if (dut.u_selftest.valid_out)
                mac_outputs <= mac_outputs + 1;
        end
    end

    // ==========================================
    // 2. Verification tasks
    // ==========================================

    task automatic wait_cycles(input integer n);
        repeat (n) @(negedge CLOCK_50);
    endtask

    task automatic check_condition(
        input logic condition,
        input string description
    );
        begin
            tb_checks = tb_checks + 1;

            if (condition !== 1'b1) begin
                tb_errors = tb_errors + 1;
                $display("FAIL: %s", description);
            end
            else begin
                $display("PASS: %s", description);
            end
        end
    endtask

    task automatic reset_board;
        begin
            @(negedge CLOCK_50);

            KEY[0] = 1'b0;
            KEY[1] = 1'b1;

            wait_cycles(10);

            KEY[0] = 1'b1;

            wait_cycles(15);
        end
    endtask

    task automatic start_test;
        begin
            @(negedge CLOCK_50);

            KEY[1] = 1'b0;
            wait_cycles(20);

            KEY[1] = 1'b1;
            wait_cycles(20);
        end
    endtask

    task automatic wait_for_completion;
        begin
            run_cycles = 0;

            while ((dut.done !== 1'b1) &&
                   (run_cycles < 10000)) begin

                @(negedge CLOCK_50);
                run_cycles = run_cycles + 1;
            end

            check_condition(
                dut.done === 1'b1,
                "Self-test completed before timeout"
            );
        end
    endtask

    task automatic verify_run(
        input integer expected_total
    );
        begin
            check_condition(
                dut.checks == 655,
                "655 output checks"
            );

            check_condition(
                dut.errors == 0,
                "Zero MAC errors"
            );

            check_condition(
                mac_inputs == expected_total,
                "Correct MAC input count"
            );

            check_condition(
                mac_outputs == expected_total,
                "Correct MAC output count"
            );

            check_condition(
                dut.pass && !dut.fail,
                "PASS status asserted"
            );

            check_condition(
                !dut.running,
                "RUN status cleared"
            );

            check_condition(
                LED == 8'h0A,
                "LED indicates DONE + PASS"
            );

            $display("--------------------------------");
            $display("Vector checks : %0d", dut.checks);
            $display("MAC errors    : %0d", dut.errors);
            $display("MAC inputs    : %0d", mac_inputs);
            $display("MAC outputs   : %0d", mac_outputs);
            $display("LED           : %08b", LED);
            $display("--------------------------------");
        end
    endtask

    // ==========================================
    // 3. Main verification sequence
    // ==========================================

    initial begin

        $display("================================");
        $display("DE0-NANO MAC P1-C3 SELF-TEST");
        $display("================================");

        // Reset and idle verification.
        reset_board();

        check_condition(
            LED == 8'h00,
            "Reset LED status"
        );

        check_condition(
            dut.checks == 0 && dut.errors == 0,
            "Counters cleared after reset"
        );

        // First complete run.
        $display("========== RUN 1 ==========");

        start_test();

        check_condition(
            dut.running && !dut.done,
            "Self-test running"
        );

        wait_for_completion();
        verify_run(655);

        // Ensure completion status is stable.
        wait_cycles(20);

        check_condition(
            dut.done && dut.pass &&
            dut.checks == 655 &&
            mac_inputs == 655 &&
            mac_outputs == 655,
            "Completion status remains stable"
        );

        // Restart without reset.
        $display("========== RUN 2 ==========");

        start_test();

        check_condition(
            dut.running && !dut.done,
            "Restart without reset"
        );

        wait_for_completion();
        verify_run(1310);

        // Final reset.
        reset_board();

        check_condition(
            LED == 8'h00,
            "Final reset LED status"
        );

        check_condition(
            dut.checks == 0 &&
            dut.errors == 0 &&
            mac_inputs == 0 &&
            mac_outputs == 0,
            "Final reset clears counters"
        );

        $display("================================");
        $display("Testbench checks : %0d", tb_checks);
        $display("Testbench errors : %0d", tb_errors);

        if (tb_errors == 0)
            $display("DE0-NANO SELF-TEST: PASS");
        else
            $display("DE0-NANO SELF-TEST: FAIL");

        $display("================================");

        $finish;
    end


    // Debug monitor: inspect every MAC transaction.
    always @(posedge CLOCK_50) begin
        if (!dut.rst) begin

            if (dut.u_selftest.valid_in) begin
                $display(
                    "INPUT idx=%0d CLR=%0d A=%0d B=%0d EXP=%0d ACC=%0d",
                    dut.u_selftest.address,
                    dut.u_selftest.clear_acc,
                    $signed(dut.u_selftest.A),
                    $signed(dut.u_selftest.B),
                    $signed(dut.u_selftest.expected_Y),
                    $signed(dut.u_selftest.u_mac.accumulator)
                );
            end

            if (dut.u_selftest.valid_out) begin
                $display(
                    "OUTPUT idx=%0d Y=%0d EXP=%0d ACC=%0d",
                    dut.u_selftest.address,
                    $signed(dut.u_selftest.Y),
                    $signed(dut.u_selftest.expected_Y),
                    $signed(dut.u_selftest.u_mac.accumulator)
                );

                if (dut.u_selftest.Y !==
                    dut.u_selftest.expected_Y) begin

                    $display(
                        "MISMATCH idx=%0d CLR=%0d A=%0d B=%0d Y=%0d EXP=%0d ACC=%0d",
                        dut.u_selftest.address,
                        dut.u_selftest.clear_acc,
                        $signed(dut.u_selftest.A),
                        $signed(dut.u_selftest.B),
                        $signed(dut.u_selftest.Y),
                        $signed(dut.u_selftest.expected_Y),
                        $signed(dut.u_selftest.u_mac.accumulator)
                    );
                end
            end
        end
    end

    // Global simulation watchdog.
    initial begin
        #1000000;
        $display("FAIL: Global simulation timeout");
        $finish;
    end

endmodule
