`timescale 1ns/1ps

module accuracy_start_controller_tb;

    localparam integer DELAY = 16;

    logic clk = 0;
    logic rst = 1;

    logic [15:0] source_data = 0;

    logic manual_start = 0;
    logic running = 0;

    wire [2:0] selected_config;
    wire [3:0] selected_batch;

    wire start;
    wire pending;
    wire start_ack;

    integer checks = 0;
    integer start_count = 0;
    integer before_count;
    integer elapsed;
    integer guard;

    logic previous_start = 0;

    always #10 clk = ~clk;

    accuracy_start_controller #(
        .START_DELAY_CYCLES(DELAY)
    ) dut (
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

    // Independent start pulse monitor.
    always @(posedge clk) begin

        if (rst) begin

            previous_start = 0;

        end
        else begin

            if (start) begin

                start_count = start_count + 1;

                if (previous_start)
                    $fatal(1, "Start pulse exceeds one cycle");

            end

            previous_start = start;

        end

    end

    task automatic verify(
        input logic condition,
        input string message
    );

        begin

            if (condition !== 1'b1)
                $fatal(1, "%s: FAIL", message);

            checks = checks + 1;

            $display("%s: PASS", message);

        end

    endtask

    task automatic wait_cycles(
        input integer count
    );

        repeat (count) @(negedge clk);

    endtask

    task automatic send_command(
        input logic [2:0] cfg,
        input logic [3:0] batch_id,
        input logic toggle
    );

        begin

            @(negedge clk);

            source_data = {
                8'd0,
                batch_id,
                toggle,
                cfg
            };

        end

    endtask

    task automatic wait_pending;

        integer n;

        begin

            n = 0;

            while (pending !== 1'b1) begin

                @(negedge clk);

                n = n + 1;

                if (n > 30)
                    $fatal(1, "Pending timeout");

            end

        end

    endtask

    task automatic wait_start;

        integer n;

        begin

            n = 0;

            while (start !== 1'b1) begin

                @(negedge clk);

                n = n + 1;

                if (n > DELAY + 30)
                    $fatal(1, "Start timeout");

            end

        end

    endtask

    initial begin

        $display("========================================");
        $display("ACCURACY START CONTROLLER VERIFICATION");
        $display("========================================");

        // T01: Initial reset.

        wait_cycles(4);

        rst = 0;

        wait_cycles(15);

        verify(
            !start && !pending && start_count == 0,
            "T01 INITIAL RESET"
        );

        // T02: Automatic command.

        send_command(3'd2, 4'd4, 1'b1);

        wait_pending();

        verify(
            selected_config == 3'd2 &&
            selected_batch == 4'd4 &&
            start_ack == 1'b1 &&
            !start,
            "T02 START TOGGLE"
        );

        // T03: Exact delayed start.

        elapsed = 0;

        while (!start) begin

            @(negedge clk);

            elapsed = elapsed + 1;

            if (elapsed > DELAY + 2)
                $fatal(1, "Delayed start timeout");

        end

        verify(
            elapsed == DELAY && !pending,
            "T03 EXACT START DELAY"
        );

        // T04: Single-cycle start.

        wait_cycles(1);

        verify(
            !start && start_count == 1,
            "T04 SINGLE CYCLE START"
        );

        // T05: No replay of unchanged command.

        wait_cycles(DELAY + 10);

        verify(
            start_count == 1 &&
            !pending && !start,
            "T05 NO COMMAND REPLAY"
        );

        // T06: Latch config and batch while pending.

        send_command(3'd4, 4'd9, 1'b0);

        wait_pending();

        send_command(3'd1, 4'd3, 1'b0);

        wait_cycles(5);

        verify(
            pending &&
            selected_config == 3'd4 &&
            selected_batch == 4'd9,
            "T06 PENDING CONFIG PROTECTION"
        );

        wait_start();

        running = 1;

        wait_cycles(1);

        // T07: Ignore new request while running.

        before_count = start_count;

        send_command(3'd0, 4'd2, 1'b1);

        wait_cycles(DELAY + 10);

        running = 0;

        wait_cycles(DELAY + 10);

        verify(
            start_count == before_count &&
            !pending &&
            selected_config == 3'd4 &&
            selected_batch == 4'd9 &&
            start_ack == 1'b1,
            "T07 BUSY START PROTECTION"
        );

        // T08: Start next batch.

        send_command(3'd1, 4'd5, 1'b0);

        wait_pending();
        wait_start();

        verify(
            selected_config == 3'd1 &&
            selected_batch == 4'd5,
            "T08 NEXT BATCH"
        );

        wait_cycles(2);

        // T09: Manual start.

        send_command(3'd3, 4'd7, 1'b0);

        wait_cycles(6);

        manual_start = 1;

        wait_cycles(1);

        verify(
            start &&
            !pending &&
            selected_config == 3'd3 &&
            selected_batch == 4'd7,
            "T09 MANUAL START"
        );

        manual_start = 0;

        wait_cycles(2);

        // T10: Reset cancels pending start.

        send_command(3'd2, 4'd8, 1'b1);

        wait_pending();

        before_count = start_count;

        rst = 1;

        wait_cycles(4);

        verify(
            !pending &&
            !start &&
            start_count == before_count,
            "T10 RESET CANCELS PENDING"
        );

        // T11: Old toggle must not replay.

        rst = 0;

        wait_cycles(DELAY + 20);

        verify(
            !pending &&
            !start &&
            start_ack == 1'b1 &&
            start_count == before_count,
            "T11 RESET NO REPLAY"
        );

        // T12: Recovery after reset.

        send_command(3'd0, 4'd0, 1'b0);

        wait_pending();
        wait_start();

        wait_cycles(1);

        verify(
            start_count == before_count + 1 &&
            selected_config == 3'd0 &&
            selected_batch == 4'd0 &&
            !start,
            "T12 RESET RECOVERY"
        );

        $display("========================================");
        $display("Total checks : %0d", checks);
        $display("Start pulses : %0d", start_count);
        $display("Total errors : 0");

        if (checks != 12 || start_count != 5)
            $fatal(1, "Unexpected final counts");

        $display("ACCURACY START CONTROLLER: PASS");

        $finish;

    end

    initial begin

        #100000;

        $fatal(1, "Global simulation timeout");

    end

endmodule
