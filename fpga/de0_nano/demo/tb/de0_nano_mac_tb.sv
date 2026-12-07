`timescale 1ns/1ps

module de0_nano_mac_tb;

    logic CLOCK_50 = 1'b0;
    logic [1:0] KEY = 2'b11;
    wire  [7:0] LED;

    integer checks = 0;
    integer errors = 0;
    integer mac_inputs = 0;
    integer mac_outputs = 0;

    always #10 CLOCK_50 = ~CLOCK_50;

    de0_nano_mac_top #(
        .DEBOUNCE_CYCLES(4)
    ) dut (
        .CLOCK_50(CLOCK_50),
        .KEY(KEY),
        .LED(LED)
    );

    always @(posedge CLOCK_50) begin
        if (dut.rst) begin
            mac_inputs  <= 0;
            mac_outputs <= 0;
        end
        else begin
            if (dut.valid_in)
                mac_inputs <= mac_inputs + 1;

            if (dut.valid_out)
                mac_outputs <= mac_outputs + 1;
        end
    end

    task automatic wait_cycles(input integer n);
        repeat (n) @(negedge CLOCK_50);
    endtask

    task automatic check_led(
        input logic [7:0] expected
    );
        begin
            checks = checks + 1;

            if (LED !== expected) begin
                errors = errors + 1;

                $display(
                    "FAIL: LED=%0d expected=%0d",
                    LED, expected
                );
            end
            else begin
                $display(
                    "PASS: LED=%0d binary=%08b",
                    LED, LED
                );
            end
        end
    endtask

    task automatic press_key(
        input logic [7:0] expected
    );
        integer before_inputs;
        integer before_outputs;

        begin
            before_inputs  = mac_inputs;
            before_outputs = mac_outputs;

            @(negedge CLOCK_50);
            KEY[1] = 1'b0;

            wait_cycles(20);

            check_led(expected);

            // Keep holding the button.
            wait_cycles(30);

            check_led(expected);

            checks = checks + 1;

            if ((mac_inputs != before_inputs + 1) ||
                (mac_outputs != before_outputs + 1)) begin

                errors = errors + 1;

                $display(
                    "FAIL: duplicated or missing MAC operation"
                );
            end
            else begin
                $display("PASS: one operation per press");
            end

            KEY[1] = 1'b1;

            wait_cycles(20);
        end
    endtask

    initial begin

        $display("==============================");
        $display("DE0-NANO MAC P1-C3 TEST");
        $display("==============================");

        // Reset
        KEY[0] = 1'b0;
        wait_cycles(10);

        KEY[0] = 1'b1;
        wait_cycles(15);

        check_led(8'd0);

        // Short button glitch: must be ignored.
        KEY[1] = 1'b0;
        wait_cycles(1);

        KEY[1] = 1'b1;
        wait_cycles(20);

        check_led(8'd0);

        checks = checks + 1;

        if (mac_inputs != 0 || mac_outputs != 0) begin
            errors = errors + 1;
            $display("FAIL: button glitch accepted");
        end
        else
            $display("PASS: button glitch rejected");

        // Four consecutive MAC operations.
        press_key(8'd4);
        press_key(8'd12);
        press_key(8'd16);
        press_key(8'd8);

        // Start a new accumulation sequence.
        press_key(8'd4);

        $display("MAC inputs  : %0d", mac_inputs);
        $display("MAC outputs : %0d", mac_outputs);

        // Reset after operation.
        KEY[0] = 1'b0;
        wait_cycles(10);

        KEY[0] = 1'b1;
        wait_cycles(15);

        check_led(8'd0);

        // Verify restart after reset.
        press_key(8'd4);

        $display("==============================");
        $display("Total checks : %0d", checks);
        $display("Errors       : %0d", errors);

        if (errors == 0)
            $display("DE0-NANO TOP-LEVEL TEST: PASS");
        else
            $display("DE0-NANO TOP-LEVEL TEST: FAIL");

        $display("==============================");

        $finish;
    end

endmodule
