module de0_nano_selftest_top #(
    parameter DEBOUNCE_CYCLES = 500000,
    parameter ROM_FILE = "../rom/mac_vectors_C3.hex"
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
    
    // 4. MAC self-test core
    // ==========================================

    logic running;
    logic done;
    logic pass;
    logic fail;

    logic [9:0] checks;
    logic [9:0] errors;

    mac_selftest_core #(
        .ROM_FILE(ROM_FILE)
    ) u_selftest (
        .clk     (CLOCK_50),
        .rst     (rst),
        .start   (start_pulse),
        .running (running),
        .done    (done),
        .pass    (pass),
        .fail    (fail),
        .checks  (checks),
        .errors  (errors)
    );

    assign LED = {4'b0000, done, fail, pass, running};

endmodule
