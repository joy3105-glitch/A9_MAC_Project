module mac_config_selector (
    input  wire clk,
    input  wire rst,

    input  wire [2:0] config_id,

    input  wire clear_acc,
    input  wire valid_in,

    input  wire signed [15:0] A,
    input  wire signed [15:0] B,

    output reg signed [7:0] Y,
    output reg valid_out,

    output wire config_valid
);

    // =========================================
    // 1. Configuration validation
    // =========================================

    assign config_valid = (config_id <= 3'd4);

    wire signed [7:0] mac_y [0:4];
    wire [4:0] mac_valid;

    // =========================================
    // 2. Instantiate five original P1 datapaths
    // =========================================

    genvar g;

    generate
        for (g = 0; g < 5; g = g + 1)
        begin : gen_mac

            localparam integer IW =
                (g == 0) ? 6  :
                (g == 1) ? 8  :
                (g == 2) ? 10 :
                (g == 3) ? 12 : 16;

            localparam integer IF =
                (g == 0) ? 2  :
                (g == 1) ? 4  :
                (g == 2) ? 6  :
                (g == 3) ? 8  : 12;

            localparam integer AW = 2 * IW + 3;
            localparam integer AF = 2 * IF;

            localparam [2:0] ID = g;

            wire selected;
            wire local_rst;
            wire local_valid;
            wire local_clear;

            wire signed [IW-1:0] local_a;
            wire signed [IW-1:0] local_b;

            assign selected =
                config_valid && (config_id == ID);

            assign local_rst =
                rst || !selected;

            assign local_valid =
                valid_in && selected && !rst;

            assign local_clear =
                clear_acc && selected && !rst;

            assign local_a =
                selected ? A[IW-1:0] : {IW{1'b0}};

            assign local_b =
                selected ? B[IW-1:0] : {IW{1'b0}};

            mac_pipeline #(
                .INPUT_WIDTH(IW),
                .INPUT_FRAC(IF),

                .ACC_WIDTH(AW),
                .ACC_FRAC(AF),

                .OUTPUT_WIDTH(8),
                .OUTPUT_FRAC(4)
            ) u_mac (
                .clk(clk),
                .rst(local_rst),

                .clear_acc(local_clear),
                .valid_in(local_valid),

                .A(local_a),
                .B(local_b),

                .Y(mac_y[g]),
                .valid_out(mac_valid[g])
            );

        end
    endgenerate

    // =========================================
    // 3. Output multiplexer
    // =========================================

    always @(*) begin

        Y = 8'sd0;
        valid_out = 1'b0;

        if (!rst) begin

            case (config_id)

                3'd0: begin
                    Y = mac_y[0];
                    valid_out = mac_valid[0];
                end

                3'd1: begin
                    Y = mac_y[1];
                    valid_out = mac_valid[1];
                end

                3'd2: begin
                    Y = mac_y[2];
                    valid_out = mac_valid[2];
                end

                3'd3: begin
                    Y = mac_y[3];
                    valid_out = mac_valid[3];
                end

                3'd4: begin
                    Y = mac_y[4];
                    valid_out = mac_valid[4];
                end

                default: begin
                    Y = 8'sd0;
                    valid_out = 1'b0;
                end

            endcase

        end

    end

endmodule
