module accuracy_start_controller #(
    parameter integer START_DELAY_CYCLES = 250000000
)(
    input  wire clk,
    input  wire rst,

    input  wire [15:0] source_data,

    input  wire manual_start,
    input  wire running,

    output reg [2:0] selected_config,
    output reg [3:0] selected_batch,

    output reg start,
    output reg pending,

    output reg start_ack
);

    localparam integer DELAY_WIDTH =
        (START_DELAY_CYCLES > 1)
        ? $clog2(START_DELAY_CYCLES)
        : 1;

    reg [DELAY_WIDTH-1:0] delay_count;

    // ISSP source is synchronized by the vendor IP.
    // Require consecutive stable samples before use.

    reg [15:0] command_previous;
    reg [15:0] command_stable;

    reg [2:0] init_count;
    reg initialized;

    always @(posedge clk) begin

        if (rst) begin

            command_previous <= 16'd0;
            command_stable   <= 16'd0;

        end
        else begin

            command_previous <= source_data;

            if (source_data == command_previous)
                command_stable <= source_data;

        end

    end

    always @(posedge clk) begin

        if (rst) begin

            selected_config <= 3'd0;
            selected_batch  <= 4'd0;

            start       <= 1'b0;
            pending     <= 1'b0;
            start_ack   <= 1'b0;

            delay_count <= '0;

            init_count  <= 3'd0;
            initialized <= 1'b0;

        end
        else begin

            // Default: start is a one-cycle pulse.
            start <= 1'b0;

            // Synchronize acknowledgement after reset.
            // Prevent replaying an old JTAG command.

            if (!initialized) begin

                if (init_count == 3'd7) begin

                    start_ack   <= command_stable[3];
                    initialized <= 1'b1;

                end
                else begin

                    init_count <= init_count + 1'b1;

                end

            end

            // Consume requests received while busy.
            // Do not queue unintended additional runs.

            else if (running || start) begin

                start_ack <= command_stable[3];

            end

            else if (pending) begin

                start_ack <= command_stable[3];

                if (delay_count == START_DELAY_CYCLES - 1) begin

                    delay_count <= '0;
                    pending     <= 1'b0;
                    start       <= 1'b1;

                end
                else begin

                    delay_count <= delay_count + 1'b1;

                end

            end

            // New automatic request.

            else if (command_stable[3] != start_ack) begin

                start_ack <= command_stable[3];

                selected_config <= command_stable[2:0];
                selected_batch  <= command_stable[7:4];

                delay_count <= '0;
                pending     <= 1'b1;

            end

            // Manual fallback: start immediately.

            else if (manual_start) begin

                selected_config <= command_stable[2:0];
                selected_batch  <= command_stable[7:4];

                start <= 1'b1;

            end

        end

    end

endmodule
