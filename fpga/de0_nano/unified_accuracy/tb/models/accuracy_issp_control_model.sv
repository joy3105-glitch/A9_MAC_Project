module accuracy_issp_control (

    input  wire clk,

    input  wire [127:0] probe_data,

    output wire [15:0] source_data

);

    // Simulated host-side command register.
    // Updated by the self-checking testbench.

    reg [15:0] host_source = 16'd0;

    assign source_data = host_source;

endmodule
