`timescale 1ns/1ps

module accuracy_editable_ram_tb;

    localparam DEPTH = 800;
    localparam WIDTH = 41;

    logic clk = 0;

    logic [9:0] address = 0;
    wire [40:0] data;

    logic [40:0] expected [0:DEPTH-1];

    integer checks = 0;
    integer errors = 0;
    integer i;

    always #10 clk = ~clk;

    accuracy_editable_ram #(
        .INIT_FILE("accuracy_initial.mif")
    ) dut (
        .clk(clk),
        .address(address),
        .data(data)
    );

    initial begin

        $readmemh("accuracy_expected.hex", expected);

        $display("========================================");
        $display("EDITABLE RAM FUNCTIONAL SIMULATION");
        $display("========================================");

        repeat (5) @(posedge clk);

        for (i = 0; i < DEPTH; i = i + 1) begin

            @(negedge clk);
            address = i;

            @(posedge clk);
            #1;

            checks = checks + 1;

            if (data !== expected[i]) begin

                errors = errors + 1;

                if (errors <= 20)
                    $display(
                        "ERROR addr=%0d actual=%011h expected=%011h",
                        i, data, expected[i]
                    );

            end

            if (i < 8 || i >= DEPTH-3)
                $display(
                    "ADDR=%0d DATA=%011h EXPECTED=%011h",
                    i, data, expected[i]
                );

        end

        $display("========================================");
        $display("Memory width : %0d", WIDTH);
        $display("Memory depth : %0d", DEPTH);
        $display("Total checks : %0d", checks);
        $display("Total errors : %0d", errors);

        if (checks == DEPTH && errors == 0) begin
            $display("EDITABLE RAM SIMULATION: PASS");
            $finish;
        end
        else begin
            $fatal(1, "EDITABLE RAM SIMULATION: FAIL");
        end

    end

endmodule
