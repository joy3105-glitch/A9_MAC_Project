module mac_selftest_core #(
    parameter ROM_FILE = "../rom/mac_vectors_C3.hex"
)(
    input  logic clk,
    input  logic rst,
    input  logic start,

    output logic running,
    output logic done,
    output logic pass,
    output logic fail,

    output logic [9:0] checks,
    output logic [9:0] errors
);

    localparam VECTOR_COUNT = 655;

    // ==========================================
    // 1. Controller states
    // ==========================================

    typedef enum logic [2:0] {
        IDLE,
        READ_ROM,
        SEND_MAC,
        WAIT_MAC,
        FINISHED
    } state_t;

    state_t state;

    // ==========================================
    // 2. Verification ROM
    // ==========================================

    logic [9:0] address;
    logic [28:0] rom_data;
    logic rom_read_en;

    assign rom_read_en = (state == READ_ROM);

    mac_vector_rom #(
        .ROM_FILE(ROM_FILE)
    ) u_rom (
        .clk     (clk),
        .read_en (rom_read_en),
        .address (address),
        .data    (rom_data)
    );

    // ==========================================
    // 3. Decode ROM word
    // ==========================================

    logic signed [9:0] A;
    logic signed [9:0] B;
    logic signed [7:0] expected_Y;

    logic clear_acc;
    logic valid_in;

    assign clear_acc  = rom_data[28] & valid_in;
    assign A          = rom_data[27:18];
    assign B          = rom_data[17:8];
    assign expected_Y = rom_data[7:0];

    assign valid_in = (state == SEND_MAC) && !rst;

    // ==========================================
    // 4. Original MAC P1-C3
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
        .clk       (clk),
        .rst       (rst),
        .clear_acc (clear_acc),
        .valid_in  (valid_in),
        .A         (A),
        .B         (B),
        .Y         (Y),
        .valid_out (valid_out)
    );

    // ==========================================
    // 5. Self-test status
    // ==========================================

    assign running = (state == READ_ROM) ||
                     (state == SEND_MAC) ||
                     (state == WAIT_MAC);

    assign done = (state == FINISHED);

    assign pass = done &&
                  (checks == VECTOR_COUNT) &&
                  (errors == 0);

    assign fail = done && !pass;

    // ==========================================
    // 6. Test controller FSM
    // ==========================================

    always_ff @(posedge clk) begin
        if (rst) begin
            state   <= IDLE;
            address <= 0;
            checks  <= 0;
            errors  <= 0;
        end
        else begin
            case (state)

                IDLE: begin
                    if (start) begin
                        address <= 0;
                        checks  <= 0;
                        errors  <= 0;
                        state   <= READ_ROM;
                    end
                end

                READ_ROM: begin
                    state <= SEND_MAC;
                end

                SEND_MAC: begin
                    state <= WAIT_MAC;
                end

                WAIT_MAC: begin
                    if (valid_out) begin

                        checks <= checks + 1'b1;

                        if (Y != expected_Y)
                            errors <= errors + 1'b1;

                        if (address == VECTOR_COUNT-1) begin
                            state <= FINISHED;
                        end
                        else begin
                            address <= address + 1'b1;
                            state   <= READ_ROM;
                        end
                    end
                end

                FINISHED: begin
                    if (start) begin
                        address <= 0;
                        checks  <= 0;
                        errors  <= 0;
                        state   <= READ_ROM;
                    end
                end

                default: begin
                    state <= IDLE;
                end

            endcase
        end
    end

endmodule
