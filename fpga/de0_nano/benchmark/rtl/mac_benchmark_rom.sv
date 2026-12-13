module mac_benchmark_rom #(
    parameter integer INPUT_WIDTH  = 10,
    parameter integer OUTPUT_WIDTH = 8,
    parameter integer VECTOR_COUNT = 655,

    parameter integer ROM_WIDTH =
        1 + 2 * INPUT_WIDTH + OUTPUT_WIDTH,

    parameter integer ADDR_WIDTH =
        (VECTOR_COUNT > 1) ? $clog2(VECTOR_COUNT) : 1,

    parameter ROM_FILE = "../rom/mac_vectors_C3.hex"
)(
    input  logic clk,
    input  logic read_en,

    input  logic [ADDR_WIDTH-1:0] address,

    output logic [ROM_WIDTH-1:0] data
);

    // Synchronous ROM implemented using FPGA memory blocks.
    (* ramstyle = "M9K" *)
    logic [ROM_WIDTH-1:0] memory [0:VECTOR_COUNT-1];

    initial begin
        $readmemh(ROM_FILE, memory);
    end

    // One ROM word can be read on every clock cycle.
    always_ff @(posedge clk) begin
        if (read_en)
            data <= memory[address];
    end

endmodule
