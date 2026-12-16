module unified_accuracy_core #(
    parameter INIT_FILE = "accuracy_initial.mif"
)(
    input logic clk,
    input logic rst,
    input logic start,

    input logic [2:0] config_id,

    output logic [2:0] active_config,
    output logic config_error,

    output logic running,
    output logic done,
    output wire pass,
    output wire fail,

    output logic [31:0] input_count,
    output logic [31:0] output_count,
    output logic [31:0] check_count,
    output logic [31:0] error_count,
    output logic [31:0] timing_error_count,

    output logic [31:0] cycle_count,
    output logic [31:0] latency_cycles,
    output logic [31:0] ii_cycles,

    output logic timeout,

    // Debug signals for SignalTap.
    output wire valid_in,
    output wire valid_out,
    output wire clear_acc,

    output wire signed [15:0] A,
    output wire signed [15:0] B,

    output wire signed [7:0] actual_y,
    output wire signed [7:0] expected_y,

    output wire [31:0] output_index,
    output wire expected_valid
);

    localparam integer VECTOR_COUNT = 800;
    localparam integer LATENCY = 2;

    localparam integer ROM_WIDTH = 41;

    localparam integer ADDR_WIDTH =
        (VECTOR_COUNT > 1) ? $clog2(VECTOR_COUNT) : 1;

    localparam integer RUN_CYCLES =
        VECTOR_COUNT + LATENCY + 4;

    localparam integer TIMEOUT_CYCLES =
        VECTOR_COUNT + LATENCY + 16;

    // =========================================
    // ROM controller
    // =========================================

    logic [31:0] read_count;

    wire rom_read_en;
    wire [ADDR_WIDTH-1:0] rom_address;
    wire [ROM_WIDTH-1:0] rom_data;

    logic rom_valid;

    assign rom_read_en =
        running && !rst && (read_count < VECTOR_COUNT);

    assign rom_address =
        rom_read_en ?
        read_count[ADDR_WIDTH-1:0] : 10'd0;

    accuracy_editable_ram #(
        .INIT_FILE(INIT_FILE)
    ) u_rom (
        .clk(clk),
        .address(rom_address),
        .data(rom_data)
    );

    // =========================================
    // Decode ROM word
    // =========================================

    wire signed [7:0] rom_expected;

    assign valid_in =
        running && rom_valid && !rst;

    assign clear_acc =
        rom_data[ROM_WIDTH-1] && valid_in;

    assign A = rom_data[39:24];

    assign B = rom_data[23:8];

    assign rom_expected = rom_data[7:0];

    // =========================================
    // MAC datapath
    // =========================================

    wire mac_rst;

    assign mac_rst = rst || !running;

    wire selected_config_valid;

    mac_config_selector u_dut (
        .clk(clk),
        .rst(mac_rst),

        .config_id(active_config),

        .clear_acc(clear_acc),
        .valid_in(valid_in),

        .A(A),
        .B(B),

        .Y(actual_y),
        .valid_out(valid_out),

        .config_valid(selected_config_valid)
    );

    // =========================================
    // Reference pipeline
    // =========================================

    logic [LATENCY-1:0] ref_valid;

    logic signed [7:0]
        ref_y [0:LATENCY-1];

    logic [31:0]
        ref_index [0:LATENCY-1];

    integer i;

    assign expected_valid =
        ref_valid[LATENCY-1];

    assign expected_y =
        ref_y[LATENCY-1];

    assign output_index =
        ref_index[LATENCY-1];

    always_ff @(posedge clk) begin

        if (rst || !running) begin

            ref_valid <= '0;

            for (i = 0; i < LATENCY; i = i + 1) begin
                ref_y[i]     <= '0;
                ref_index[i] <= '0;
            end

        end
        else begin

            ref_valid[0] <= valid_in;

            if (valid_in) begin
                ref_y[0]     <= rom_expected;
                ref_index[0] <= input_count;
            end

            for (i = 1; i < LATENCY; i = i + 1) begin

                ref_valid[i] <= ref_valid[i-1];
                ref_y[i]     <= ref_y[i-1];
                ref_index[i] <= ref_index[i-1];

            end

        end

    end

    // =========================================
    // Performance and verification monitor
    // =========================================

    logic [31:0] first_input_cycle;
    logic [31:0] last_output_cycle;

    wire valid_mismatch;
    wire ii_mismatch;

    assign valid_mismatch =
        (valid_out != expected_valid);

    assign ii_mismatch =
        valid_out &&
        (output_count != 0) &&
        ((cycle_count - last_output_cycle) != 1);

    always_ff @(posedge clk) begin

        if (rst) begin

            running <= 1'b0;
            done    <= 1'b0;
            timeout <= 1'b0;

            active_config <= 3'd0;
            config_error  <= 1'b0;

            read_count <= 0;
            rom_valid  <= 1'b0;

            input_count        <= 0;
            output_count       <= 0;
            check_count        <= 0;
            error_count        <= 0;
            timing_error_count <= 0;

            cycle_count       <= 0;
            latency_cycles    <= 0;
            ii_cycles         <= 0;
            first_input_cycle <= 0;
            last_output_cycle <= 0;

        end
        else if (!running) begin

            rom_valid <= 1'b0;

            if (start && config_id > 3'd4) begin

                running <= 1'b0;
                done <= 1'b1;
                timeout <= 1'b0;
                config_error <= 1'b1;

                input_count <= 0;
                output_count <= 0;
                check_count <= 0;
                error_count <= 0;
                timing_error_count <= 0;

                cycle_count <= 0;
                latency_cycles <= 0;
                ii_cycles <= 0;

            end
            else if (start) begin

                active_config <= config_id;
                config_error <= 1'b0;

                running <= 1'b1;
                done    <= 1'b0;
                timeout <= 1'b0;

                read_count <= 0;

                input_count        <= 0;
                output_count       <= 0;
                check_count        <= 0;
                error_count        <= 0;
                timing_error_count <= 0;

                cycle_count       <= 0;
                latency_cycles    <= 0;
                ii_cycles         <= 0;
                first_input_cycle <= 0;
                last_output_cycle <= 0;

            end

        end
        else begin

            cycle_count <= cycle_count + 1'b1;

            // ROM read enable delayed by one cycle.
            rom_valid <= rom_read_en;

            if (rom_read_en)
                read_count <= read_count + 1'b1;

            // Count accepted input vectors.
            if (valid_in) begin

                if (input_count == 0)
                    first_input_cycle <= cycle_count;

                input_count <= input_count + 1'b1;

            end

            // Observe actual output timing.
            if (valid_out) begin

                if (output_count == 0) begin

                    latency_cycles <=
                        cycle_count - first_input_cycle;

                end
                else begin

                    ii_cycles <=
                        cycle_count - last_output_cycle;

                end

                last_output_cycle <= cycle_count;

                output_count <= output_count + 1'b1;

            end

            // Check every aligned output.
            if (valid_out && expected_valid) begin

                check_count <= check_count + 1'b1;

                if (actual_y != expected_y)
                    error_count <= error_count + 1'b1;

            end

            // Detect missing, early or extra outputs.
            if (valid_mismatch || ii_mismatch)
                timing_error_count <=
                    timing_error_count + 1'b1;

            // Finish after all expected outputs and
            // several additional guard cycles.
            if (cycle_count >= RUN_CYCLES) begin

                if ((input_count == VECTOR_COUNT) &&
                    (output_count == VECTOR_COUNT) &&
                    (check_count == VECTOR_COUNT)) begin

                    running <= 1'b0;
                    done    <= 1'b1;

                end
                else if (cycle_count >= TIMEOUT_CYCLES) begin

                    running <= 1'b0;
                    done    <= 1'b1;
                    timeout <= 1'b1;

                end

            end

        end

    end

    // =========================================
    // Final benchmark status
    // =========================================

    assign pass =
        done &&
        !timeout &&
        !config_error &&
        selected_config_valid &&
        (input_count == VECTOR_COUNT) &&
        (output_count == VECTOR_COUNT) &&
        (check_count == VECTOR_COUNT) &&
        (error_count == 0) &&
        (timing_error_count == 0) &&
        (latency_cycles == LATENCY) &&
        ((VECTOR_COUNT == 1) || (ii_cycles == 1));

    assign fail = done && !pass;

endmodule
