module mac_vector_rom #(
    parameter ROM_FILE = "../rom/mac_vectors_C3.hex"
)(
    input  logic        clk,
    input  logic        read_en,
    input  logic [9:0]  address,
    output logic [28:0] data
);

    (* ramstyle = "M9K" *)
    logic [28:0] memory [0:654];

    initial begin
        $readmemh(ROM_FILE, memory);
    end

    always_ff @(posedge clk) begin
        if (read_en)
            data <= memory[address];
    end

endmodule
