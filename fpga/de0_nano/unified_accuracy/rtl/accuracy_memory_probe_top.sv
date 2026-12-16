module accuracy_memory_probe_top (
    input  logic       CLOCK_50,
    input  logic [1:0] KEY,
    output logic [7:0] LED
);

    logic [1:0] reset_sync;

    always_ff @(posedge CLOCK_50 or negedge KEY[0]) begin
        if (!KEY[0])
            reset_sync <= 2'b00;
        else
            reset_sync <= {reset_sync[0], 1'b1};
    end

    wire rst = !reset_sync[1];

    logic [9:0] address;
    logic [9:0] address_d;
    logic       valid_d;

    wire [40:0] memory_data;

    logic [7:0] checksum;
    logic [7:0] checksum_result;

    // Bo nho co the cap nhat qua JTAG
    accuracy_editable_ram memory_inst (
        .clk(CLOCK_50),
        .address(address),
        .data(memory_data)
    );

    // Nen 41 bit thanh 8 bit bang XOR
    function automatic logic [7:0] fold_word(
        input logic [40:0] value
    );
        begin
            fold_word =
                  value[7:0]
                ^ value[15:8]
                ^ value[23:16]
                ^ value[31:24]
                ^ value[39:32]
                ^ {7'b0, value[40]};
        end
    endfunction

    // Doc lien tuc dia chi 0 den 799
    always_ff @(posedge CLOCK_50) begin
        if (rst) begin
            address   <= 10'd0;
            address_d <= 10'd0;
            valid_d   <= 1'b0;
        end else begin
            address_d <= address;
            valid_d   <= 1'b1;

            if (address == 10'd799)
                address <= 10'd0;
            else
                address <= address + 10'd1;
        end
    end

    // Tinh checksum cua toan bo 800 word
    always_ff @(posedge CLOCK_50) begin
        if (rst) begin
            checksum        <= 8'd0;
            checksum_result <= 8'd0;
        end else if (valid_d) begin

            if (address_d == 10'd0) begin
                checksum <= fold_word(memory_data);

            end else if (address_d == 10'd799) begin
                checksum_result <=
                    checksum ^ fold_word(memory_data);

                checksum <= 8'd0;

            end else begin
                checksum <=
                    checksum ^ fold_word(memory_data);
            end
        end
    end

    // Hien thi checksum cua lan doc hoan chinh
    assign LED = checksum_result;

endmodule
