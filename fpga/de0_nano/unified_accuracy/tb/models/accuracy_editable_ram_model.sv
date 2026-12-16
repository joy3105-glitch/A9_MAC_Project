`timescale 1ns/1ps

// Simulation-only model.
// Do not include this file in the Quartus project.

module accuracy_editable_ram #(
    parameter INIT_FILE = ""
)(
    input wire clk,
    input wire [9:0] address,
    output reg [40:0] data
);

    reg [40:0] memory [0:799];

    integer i;

    initial begin

        data = 0;

        for (i = 0; i < 800; i = i+1)
            memory[i] = 0;

    end

    always @(posedge clk) begin

        if (address < 800)
            data <= memory[address];
        else
            data <= 41'bx;

    end

endmodule
