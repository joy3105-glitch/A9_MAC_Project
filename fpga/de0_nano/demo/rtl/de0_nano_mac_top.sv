module de0_nano_mac_top #(
    parameter DEBOUNCE_CYCLES = 500000
)(
    input  logic       CLOCK_50,
    input  logic [1:0] KEY,
    output logic [7:0] LED
);

    // ==========================================
    // 1. Reset synchronization
    // ==========================================

    logic [1:0] reset_sync = 2'b11;
    logic rst;

    always_ff @(posedge CLOCK_50 or negedge KEY[0]) begin
        if (!KEY[0])
            reset_sync <= 2'b11;
        else
            reset_sync <= {reset_sync[0], 1'b0};
    end

    assign rst = reset_sync[1];

    // ==========================================
    // 2. KEY1 synchronization
    // ==========================================

    logic key_meta;
    logic key_sync;

    always_ff @(posedge CLOCK_50) begin
        if (rst) begin
            key_meta <= 1'b1;
            key_sync <= 1'b1;
        end
        else begin
            key_meta <= KEY[1];
            key_sync <= key_meta;
        end
    end

    // ==========================================
    // 3. Button debounce
    // ==========================================

    localparam COUNTER_WIDTH =
        (DEBOUNCE_CYCLES <= 1) ?
        1 : $clog2(DEBOUNCE_CYCLES);

    logic [COUNTER_WIDTH-1:0] debounce_count;
    logic key_stable;
    logic key_previous;
    logic start_pulse;

    always_ff @(posedge CLOCK_50) begin
        if (rst) begin
            debounce_count <= '0;
            key_stable     <= 1'b1;
        end
        else if (key_sync == key_stable) begin
            debounce_count <= '0;
        end
        else if (debounce_count ==
                 DEBOUNCE_CYCLES - 1) begin

            key_stable     <= key_sync;
            debounce_count <= '0;
        end
        else begin
            debounce_count <= debounce_count + 1'b1;
        end
    end

    always_ff @(posedge CLOCK_50) begin
        if (rst)
            key_previous <= 1'b1;
        else
            key_previous <= key_stable;
    end

    assign start_pulse = key_previous & ~key_stable;

    // ==========================================
    // 4. Fixed-point test operands
    // ==========================================

    logic [1:0] vector_index;

    logic signed [9:0] A;
    logic signed [9:0] B;

    logic clear_acc;
    logic valid_in;

    always_comb begin
        A = 10'sd0;
        B = 10'sd0;

        case (vector_index)

            2'd0: begin
                A = 10'sd32;
                B = 10'sd32;
            end

            2'd1: begin
                A = 10'sd64;
                B = 10'sd32;
            end

            2'd2: begin
                A = 10'sd32;
                B = 10'sd32;
            end

            2'd3: begin
                A = -10'sd32;
                B = 10'sd64;
            end

            default: begin
                A = 10'sd0;
                B = 10'sd0;
            end

        endcase
    end

    assign valid_in  = start_pulse & ~rst;
    assign clear_acc = (vector_index == 2'd0);

    always_ff @(posedge CLOCK_50) begin
        if (rst)
            vector_index <= 2'd0;
        else if (valid_in)
            vector_index <= vector_index + 1'b1;
    end

    // ==========================================
    // 5. MAC P1-C3 datapath
    // ==========================================

    logic signed [7:0] Y;
    logic valid_out;

    mac_pipeline #(
        .INPUT_WIDTH  (10),
        .INPUT_FRAC   (6),
        .ACC_WIDTH    (23),
        .ACC_FRAC     (12),
        .OUTPUT_WIDTH (8),
        .OUTPUT_FRAC  (4)
    ) u_mac (
        .clk       (CLOCK_50),
        .rst       (rst),
        .clear_acc (clear_acc),
        .valid_in  (valid_in),
        .A         (A),
        .B         (B),
        .Y         (Y),
        .valid_out (valid_out)
    );

    // ==========================================
    // 6. LED output register
    // ==========================================

    always_ff @(posedge CLOCK_50) begin
        if (rst)
            LED <= 8'd0;
        else if (valid_out)
            LED <= Y;
    end

endmodule
