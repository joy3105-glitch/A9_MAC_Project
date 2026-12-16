module accuracy_issp_control (
    input  wire clk,

    input  wire [127:0] probe_data,

    output wire [15:0] source_data
);

    altsource_probe #(
        .lpm_type("altsource_probe"),

        .instance_id("ACCT"),

        .sld_auto_instance_index("YES"),

        .source_width(16),
        .probe_width(128),

        .source_initial_value("0"),

        .enable_metastability("YES")

    ) u_issp (

        .source_clk(clk),
        .source_ena(1'b1),

        .source(source_data),
        .probe(probe_data)

    );

endmodule
