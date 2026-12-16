`timescale 1ns/1ps

module accuracy_memory_probe_top_tb;

    localparam DEPTH = 800;

    logic CLOCK_50 = 0;
    logic [1:0] KEY = 2'b10;

    wire [7:0] LED;

    logic [40:0] expected [0:DEPTH-1];

    logic [7:0] expected_checksum;

    integer i;
    integer checks = 0;
    integer errors = 0;

    always #10 CLOCK_50 = ~CLOCK_50;

    accuracy_memory_probe_top dut (
        .CLOCK_50(CLOCK_50),
        .KEY(KEY),
        .LED(LED)
    );

    function automatic [7:0] fold_word(
        input logic [40:0] value
    );
        fold_word =
            value[7:0]   ^
            value[15:8]  ^
            value[23:16] ^
            value[31:24] ^
            value[39:32] ^
            {7'b0, value[40]};
    endfunction

    task automatic check_led(
        input logic [7:0] expected_value
    );
        begin
            checks = checks + 1;

            if (LED !== expected_value) begin
                errors = errors + 1;

                $display(
                    "ERROR: LED=%02h EXPECTED=%02h",
                    LED, expected_value
                );
            end
            else begin
                $display(
                    "CHECK PASS: LED=%02h EXPECTED=%02h",
                    LED, expected_value
                );
            end
        end
    endtask

    initial begin

        $readmemh(
            "accuracy_expected.hex",
            expected
        );

        expected_checksum = 8'h00;

        for (i = 0; i < DEPTH; i = i + 1)
            expected_checksum =
                expected_checksum ^
                fold_word(expected[i]);

        $display("====================================");
        $display("MEMORY PROBE TOP SIMULATION");
        $display("====================================");

        $display(
            "Reference checksum: 0x%02h",
            expected_checksum
        );

        if (expected_checksum !== 8'h09)
            $fatal(1, "Unexpected reference checksum");

        // Kiem tra reset ban dau
        repeat (10) @(negedge CLOCK_50);

        check_led(8'h00);

        // Nha nut reset KEY0
        KEY[0] = 1'b1;

        // Cho hoan thanh lan quet bo nho dau tien
        repeat (DEPTH + 20) @(negedge CLOCK_50);

        check_led(expected_checksum);

        // Kiem tra qua cac lan quet tiep theo
        repeat (DEPTH) @(negedge CLOCK_50);
        check_led(expected_checksum);

        repeat (DEPTH) @(negedge CLOCK_50);
        check_led(expected_checksum);

        // Reset lai he thong
        KEY[0] = 1'b0;

        repeat (10) @(negedge CLOCK_50);

        check_led(8'h00);

        // Kiem tra kha nang khoi dong lai
        KEY[0] = 1'b1;

        repeat (DEPTH + 20) @(negedge CLOCK_50);

        check_led(expected_checksum);

        $display("====================================");
        $display("Total checks : %0d", checks);
        $display("Total errors : %0d", errors);
        $display("Final LED    : 0x%02h", LED);

        if (checks == 6 && errors == 0) begin
            $display("MEMORY PROBE TOP: PASS");
            $finish;
        end
        else begin
            $fatal(1, "MEMORY PROBE TOP: FAIL");
        end

    end

endmodule
