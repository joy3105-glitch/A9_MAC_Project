module de0_nano_benchmark_top #(
    parameter integer ARCH = 1,

    parameter integer INPUT_WIDTH  = 10,
    parameter integer INPUT_FRAC   = 6,

    parameter integer ACC_WIDTH    = 23,
    parameter integer ACC_FRAC     = 12,

    parameter integer OUTPUT_WIDTH = 8,
    parameter integer OUTPUT_FRAC  = 4,

    parameter integer VECTOR_COUNT = 655,

    parameter ROM_FILE = "../rom/mac_vectors_C3.hex",

    parameter integer DEBOUNCE_CYCLES = 500000
)(
    input  wire CLOCK_50,
    input  wire [1:0] KEY,

    output wire [7:0] LED
);

    // =========================================
    // Reset synchronization
    // KEY[0] is active low.
    // =========================================

    logic [1:0] reset_sync;

    always_ff @(posedge CLOCK_50 or negedge KEY[0]) begin
        if (!KEY[0])
            reset_sync <= 2'b11;
        else
            reset_sync <= {reset_sync[0], 1'b0};
    end

    wire rst;

    assign rst = reset_sync[1];

    // =========================================
    // KEY[1] synchronization
    // =========================================

    logic [1:0] key_sync;

    always_ff @(posedge CLOCK_50) begin
        if (rst)
            key_sync <= 2'b11;
        else
            key_sync <= {key_sync[0], KEY[1]};
    end

    // =========================================
    // Button debounce
    // =========================================

    localparam integer DB_WIDTH =
        (DEBOUNCE_CYCLES > 1)
        ? $clog2(DEBOUNCE_CYCLES)
        : 1;

    logic [DB_WIDTH-1:0] debounce_count;

    logic key_stable;
    logic key_previous;

    always_ff @(posedge CLOCK_50) begin

        if (rst) begin

            debounce_count <= '0;
            key_stable     <= 1'b1;
            key_previous   <= 1'b1;

        end
        else begin

            key_previous <= key_stable;

            if (key_sync[1] == key_stable) begin

                debounce_count <= '0;

            end
            else if (
                debounce_count == DEBOUNCE_CYCLES - 1
            ) begin

                key_stable     <= key_sync[1];
                debounce_count <= '0;

            end
            else begin

                debounce_count <= debounce_count + 1'b1;

            end

        end

    end

    // Generate one clock pulse on a button press.

    wire start_pulse;

    assign start_pulse =
        key_previous && !key_stable && !rst;

    // =========================================
    // Benchmark status
    // =========================================

    (* keep = "true" *) wire running;
    (* keep = "true" *) wire done;
    (* keep = "true" *) wire pass;
    (* keep = "true" *) wire fail;
    (* keep = "true" *) wire timeout;

    wire start;

    assign start = start_pulse && !running;

    // =========================================
    // Benchmark counters
    // =========================================

    (* keep = "true" *)
    wire [31:0] input_count;

    (* keep = "true" *)
    wire [31:0] output_count;

    (* keep = "true" *)
    wire [31:0] check_count;

    (* keep = "true" *)
    wire [31:0] error_count;

    (* keep = "true" *)
    wire [31:0] timing_error_count;

    (* keep = "true" *)
    wire [31:0] cycle_count;

    (* keep = "true" *)
    wire [31:0] latency_cycles;

    (* keep = "true" *)
    wire [31:0] ii_cycles;

    // =========================================
    // SignalTap debug signals
    // =========================================

    (* keep = "true" *) wire valid_in;
    (* keep = "true" *) wire valid_out;
    (* keep = "true" *) wire clear_acc;

    (* keep = "true" *)
    wire signed [INPUT_WIDTH-1:0] A;

    (* keep = "true" *)
    wire signed [INPUT_WIDTH-1:0] B;

    (* keep = "true" *)
    wire signed [OUTPUT_WIDTH-1:0] actual_y;

    (* keep = "true" *)
    wire signed [OUTPUT_WIDTH-1:0] expected_y;

    (* keep = "true" *)
    wire [31:0] output_index;

    (* keep = "true" *) wire expected_valid;

    // =========================================
    // Parameterized benchmark core
    // =========================================

    mac_benchmark_core #(
        .ARCH(ARCH),

        .INPUT_WIDTH(INPUT_WIDTH),
        .INPUT_FRAC(INPUT_FRAC),

        .ACC_WIDTH(ACC_WIDTH),
        .ACC_FRAC(ACC_FRAC),

        .OUTPUT_WIDTH(OUTPUT_WIDTH),
        .OUTPUT_FRAC(OUTPUT_FRAC),

        .VECTOR_COUNT(VECTOR_COUNT),
        .ROM_FILE(ROM_FILE)

    ) u_benchmark (

        .clk(CLOCK_50),
        .rst(rst),
        .start(start),

        .running(running),
        .done(done),
        .pass(pass),
        .fail(fail),

        .input_count(input_count),
        .output_count(output_count),
        .check_count(check_count),
        .error_count(error_count),
        .timing_error_count(timing_error_count),

        .cycle_count(cycle_count),
        .latency_cycles(latency_cycles),
        .ii_cycles(ii_cycles),

        .timeout(timeout),

        .valid_in(valid_in),
        .valid_out(valid_out),
        .clear_acc(clear_acc),

        .A(A),
        .B(B),

        .actual_y(actual_y),
        .expected_y(expected_y),

        .output_index(output_index),
        .expected_valid(expected_valid)

    );

    // =========================================
    // LED status
    // =========================================

    assign LED[0] = running;
    assign LED[1] = pass;
    assign LED[2] = fail;
    assign LED[3] = done;

    assign LED[4] = timeout;
    assign LED[5] = (error_count != 0);
    assign LED[6] = (timing_error_count != 0);

    assign LED[7] = !running && !done && !rst;

endmodule
