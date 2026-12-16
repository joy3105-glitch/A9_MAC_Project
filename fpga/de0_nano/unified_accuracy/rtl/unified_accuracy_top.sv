module unified_accuracy_top #(
    parameter integer START_DELAY_CYCLES = 250000000,
    parameter integer KEY_DEBOUNCE_CYCLES = 500000
)(
    input  wire CLOCK_50,
    input  wire [1:0] KEY,

    output wire [7:0] LED
);

    // =========================================
    // 1. Clock and reset
    // =========================================

    wire clk = CLOCK_50;

    reg [1:0] reset_sync;

    always @(posedge clk or negedge KEY[0]) begin

        if (!KEY[0])
            reset_sync <= 2'b00;
        else
            reset_sync <= {reset_sync[0], 1'b1};

    end

    wire rst = !reset_sync[1];

    // =========================================
    // 2. KEY1 synchronization and debounce
    // =========================================

    localparam integer KEY_COUNT_WIDTH =
        (KEY_DEBOUNCE_CYCLES > 1)
        ? $clog2(KEY_DEBOUNCE_CYCLES)
        : 1;

    reg [1:0] key_sync;

    reg key_stable;
    reg key_previous;

    reg [KEY_COUNT_WIDTH-1:0] key_count;

    always @(posedge clk) begin

        if (rst) begin

            key_sync     <= 2'b11;
            key_stable   <= 1'b1;
            key_previous <= 1'b1;
            key_count    <= '0;

        end
        else begin

            key_sync <= {key_sync[0], KEY[1]};

            key_previous <= key_stable;

            if (key_sync[1] == key_stable) begin

                key_count <= '0;

            end
            else if (
                key_count == KEY_DEBOUNCE_CYCLES-1
            ) begin

                key_stable <= key_sync[1];
                key_count  <= '0;

            end
            else begin

                key_count <= key_count + 1'b1;

            end

        end

    end

    wire manual_start =
        key_previous && !key_stable && !rst;

    // =========================================
    // 3. ISSP control and status interface
    // =========================================

    wire [15:0] source_data;
    wire [127:0] probe_data;

    accuracy_issp_control u_control (
        .clk(clk),
        .probe_data(probe_data),
        .source_data(source_data)
    );

    // =========================================
    // 4. Debug and status signals
    // =========================================

    (* keep = "true" *) wire start;
    (* keep = "true" *) wire pending;
    (* keep = "true" *) wire start_ack;

    (* keep = "true" *) wire [2:0] selected_config;
    (* keep = "true" *) wire [3:0] selected_batch;

    (* keep = "true" *) wire [2:0] active_config;
    (* keep = "true" *) wire config_error;

    (* keep = "true" *) wire running;
    (* keep = "true" *) wire done;
    (* keep = "true" *) wire pass;
    (* keep = "true" *) wire fail;
    (* keep = "true" *) wire timeout;

    (* keep = "true" *) wire [31:0] input_count;
    (* keep = "true" *) wire [31:0] output_count;
    (* keep = "true" *) wire [31:0] check_count;
    (* keep = "true" *) wire [31:0] error_count;
    (* keep = "true" *) wire [31:0] timing_error_count;

    (* keep = "true" *) wire [31:0] cycle_count;
    (* keep = "true" *) wire [31:0] latency_cycles;
    (* keep = "true" *) wire [31:0] ii_cycles;

    (* keep = "true" *) wire valid_in;
    (* keep = "true" *) wire valid_out;
    (* keep = "true" *) wire clear_acc;

    (* keep = "true" *) wire signed [15:0] A;
    (* keep = "true" *) wire signed [15:0] B;

    (* keep = "true" *) wire signed [7:0] actual_y;
    (* keep = "true" *) wire signed [7:0] expected_y;

    (* keep = "true" *) wire [31:0] output_index;
    (* keep = "true" *) wire expected_valid;

    (* preserve *) reg [3:0] active_batch;

    always @(posedge clk) begin

        if (rst)
            active_batch <= 4'd0;
        else if (start && !running)
            active_batch <= selected_batch;

    end

    // =========================================
    // 5. Start controller
    // =========================================

    accuracy_start_controller #(
        .START_DELAY_CYCLES(START_DELAY_CYCLES)
    ) u_start_controller (

        .clk(clk),
        .rst(rst),

        .source_data(source_data),
        .manual_start(manual_start),
        .running(running),

        .selected_config(selected_config),
        .selected_batch(selected_batch),

        .start(start),
        .pending(pending),
        .start_ack(start_ack)

    );

    // =========================================
    // 6. Unified accuracy verification core
    // =========================================

    unified_accuracy_core u_core (

        .clk(clk),
        .rst(rst),
        .start(start),

        .config_id(selected_config),
        .active_config(active_config),
        .config_error(config_error),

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
    // 7. Pack 128-bit ISSP probe
    // =========================================

    assign probe_data[0] = running;
    assign probe_data[1] = done;
    assign probe_data[2] = pass;
    assign probe_data[3] = fail;
    assign probe_data[4] = timeout;
    assign probe_data[5] = config_error;
    assign probe_data[6] = pending;
    assign probe_data[7] = start_ack;

    assign probe_data[10:8] = active_config;
    assign probe_data[14:11] = active_batch;
    assign probe_data[15] = rst;

    assign probe_data[31:16]   = input_count[15:0];
    assign probe_data[47:32]   = output_count[15:0];
    assign probe_data[63:48]   = check_count[15:0];
    assign probe_data[79:64]   = error_count[15:0];
    assign probe_data[95:80]   = timing_error_count[15:0];
    assign probe_data[111:96]  = latency_cycles[15:0];
    assign probe_data[127:112] = ii_cycles[15:0];

    // =========================================
    // 8. Board LED indicators
    // =========================================

    assign LED[0] = running;
    assign LED[1] = pass && !pending && !start;
    assign LED[2] = fail && !pending && !start;
    assign LED[3] = done && !pending && !start;
    assign LED[4] = timeout && !pending && !start;
    assign LED[5] = (error_count != 0) && !pending && !start;
    assign LED[6] = (timing_error_count != 0) && !pending && !start;
    assign LED[7] = pending;

endmodule
