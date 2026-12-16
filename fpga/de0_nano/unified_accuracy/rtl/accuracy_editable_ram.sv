module accuracy_editable_ram #(
    parameter INIT_FILE = "accuracy_initial.mif"
)(
    input  wire        clk,
    input  wire [9:0]  address,
    output wire [40:0] data
);

    altsyncram #(
        .operation_mode("ROM"),

        .width_a(41),
        .widthad_a(10),
        .numwords_a(800),
        .width_byteena_a(1),

        .outdata_reg_a("UNREGISTERED"),
        .address_aclr_a("NONE"),
        .outdata_aclr_a("NONE"),

        .clock_enable_input_a("BYPASS"),
        .clock_enable_output_a("BYPASS"),

        .intended_device_family("Cyclone IV E"),
        .ram_block_type("M9K"),

        .init_file(INIT_FILE),
        .power_up_uninitialized("FALSE"),

        .lpm_type("altsyncram"),
        .lpm_hint(
            "ENABLE_RUNTIME_MOD=YES, INSTANCE_NAME=ACCV"
        )

    ) ram_inst (
        .clock0(clk),
        .address_a(address),
        .q_a(data)
    );

endmodule
