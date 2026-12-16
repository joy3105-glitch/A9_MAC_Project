`timescale 1ns/1ps

module unified_accuracy_top_tb;

    localparam integer VECTOR_COUNT = 800;
    localparam integer START_DELAY = 16;
    localparam integer KEY_DELAY = 4;

    logic CLOCK_50 = 0;
    logic [1:0] KEY = 2'b10;

    wire [7:0] LED;

    wire [127:0] probe_data = dut.probe_data;

    logic [40:0] reference_memory [0:799];

    logic host_toggle = 0;

    integer total_batches = 0;
    integer total_checks = 0;
    integer total_errors = 0;
    integer control_checks = 0;

    integer cfg;
    integer batch_id;

    always #10 CLOCK_50 = ~CLOCK_50;

    unified_accuracy_top #(
        .START_DELAY_CYCLES(START_DELAY),
        .KEY_DEBOUNCE_CYCLES(KEY_DELAY)
    ) dut (
        .CLOCK_50(CLOCK_50),
        .KEY(KEY),
        .LED(LED)
    );

    // =========================================
    // Utility tasks
    // =========================================

    task automatic wait_cycles(
        input integer n
    );
        repeat (n) @(negedge CLOCK_50);
    endtask

    task automatic verify(
        input logic condition,
        input string message
    );
        begin
            if (condition !== 1'b1)
                $fatal(1, "%s: FAIL", message);

            control_checks = control_checks + 1;

            $display("%s: PASS", message);
        end
    endtask

    task automatic load_batch(
        input integer c,
        input integer b
    );

        string filename;

        begin

            if (dut.running || dut.pending || dut.start)
                $fatal(1, "RAM update while busy");

            filename = $sformatf(
                "fpga/de0_nano/unified_accuracy/rom/C%0d/batch_%02d.hex",
                c + 1,
                b
            );

            $readmemh(
                filename,
                reference_memory
            );

            $readmemh(
                filename,
                dut.u_core.u_rom.memory
            );

        end

    endtask

    task automatic send_command(
        input integer c,
        input integer b,
        input logic toggle_value
    );
        begin

            @(negedge CLOCK_50);

            dut.u_control.host_source = {
                8'd0,
                b[3:0],
                toggle_value,
                c[2:0]
            };

        end
    endtask

    task automatic wait_pending;

        integer guard;

        begin

            guard = 0;

            while (probe_data[6] !== 1'b1) begin

                @(negedge CLOCK_50);

                guard = guard + 1;

                if (guard > 100)
                    $fatal(1, "Pending timeout");

            end

        end

    endtask

    task automatic wait_running;

        integer guard;

        begin

            guard = 0;

            while (probe_data[0] !== 1'b1) begin

                @(negedge CLOCK_50);

                guard = guard + 1;

                if (guard > START_DELAY + 100)
                    $fatal(1, "Running timeout");

            end

        end

    endtask

    // =========================================
    // Verify one complete batch
    // =========================================

    task automatic verify_batch(
        input integer c,
        input integer b,
        input logic count_main_batch
    );

        integer guard;
        integer checks;
        integer errors;

        begin

            checks = 0;
            errors = 0;
            guard = 0;

            wait_running();

            if (probe_data[10:8] !== c[2:0])
                $fatal(1, "Active config mismatch");

            if (probe_data[14:11] !== b[3:0])
                $fatal(1, "Active batch mismatch");

            if (LED !== 8'h01)
                $fatal(1, "Running LED mismatch");

            // Independently check actual MAC outputs.

            while (probe_data[0] === 1'b1) begin

                if (dut.valid_out) begin

                    if (checks >= VECTOR_COUNT)
                        $fatal(1, "Unexpected extra output");

                    if (
                        dut.actual_y !==
                        reference_memory[checks][7:0]
                    ) begin

                        errors = errors + 1;

                        $display(
                            "Mismatch C%0d B%0d index=%0d actual=%h expected=%h",
                            c+1,
                            b,
                            checks,
                            dut.actual_y,
                            reference_memory[checks][7:0]
                        );

                    end

                    if (dut.output_index !== checks)
                        $fatal(1, "Output index mismatch");

                    checks = checks + 1;

                end

                @(negedge CLOCK_50);

                guard = guard + 1;

                if (guard > VECTOR_COUNT + 100)
                    $fatal(1, "Batch execution timeout");

            end

            if (checks != VECTOR_COUNT || errors != 0)
                $fatal(1, "Independent MAC check failed");

            // Verify host-visible ISSP status.

            if (
                probe_data[0] !== 1'b0 ||
                probe_data[1] !== 1'b1 ||
                probe_data[2] !== 1'b1 ||
                probe_data[3] !== 1'b0 ||
                probe_data[4] !== 1'b0 ||
                probe_data[5] !== 1'b0 ||
                probe_data[6] !== 1'b0 ||
                probe_data[7] !== host_toggle ||
                probe_data[10:8] !== c[2:0] ||
                probe_data[14:11] !== b[3:0] ||
                probe_data[15] !== 1'b0
            )
                $fatal(1, "ISSP status mismatch");

            if (
                probe_data[31:16]   !== 16'd800 ||
                probe_data[47:32]   !== 16'd800 ||
                probe_data[63:48]   !== 16'd800 ||
                probe_data[79:64]   !== 16'd0 ||
                probe_data[95:80]   !== 16'd0 ||
                probe_data[111:96]  !== 16'd2 ||
                probe_data[127:112] !== 16'd1
            )
                $fatal(1, "ISSP counter mismatch");

            if (LED !== 8'h0A)
                $fatal(1, "Final LED mismatch");

            if (count_main_batch) begin

                total_batches = total_batches + 1;
                total_checks = total_checks + checks;
                total_errors = total_errors + errors;

            end

            $display(
                "C%0d Batch %02d: CHECKS=%0d ERR=%0d LAT=2 II=1 LED=%h PASS",
                c+1,
                b,
                checks,
                errors,
                LED
            );

        end

    endtask

    // =========================================
    // Main test sequence
    // =========================================

    initial begin

        $display("========================================");
        $display("UNIFIED ACCURACY TOP VERIFICATION");
        $display("========================================");

        // Initial hardware reset.

        wait_cycles(5);

        KEY[0] = 1'b1;

        wait_cycles(20);

        verify(
            LED === 8'h00 &&
            !dut.running &&
            !dut.pending &&
            !dut.start,
            "INITIAL RESET"
        );

        // Main experiment:
        // 5 configurations x 10 batches x 800 vectors.

        for (cfg = 0; cfg < 5; cfg = cfg + 1) begin

            for (
                batch_id = 0;
                batch_id < 10;
                batch_id = batch_id + 1
            ) begin

                load_batch(cfg, batch_id);

                host_toggle = ~host_toggle;

                send_command(
                    cfg,
                    batch_id,
                    host_toggle
                );

                wait_pending();

                if (LED !== 8'h80)
                    $fatal(1, "Pending LED mismatch");

                if (probe_data[7] !== host_toggle)
                    $fatal(1, "Start acknowledgement mismatch");

                verify_batch(
                    cfg,
                    batch_id,
                    1'b1
                );

                wait_cycles(5);

                if (dut.running || dut.pending)
                    $fatal(1, "Unexpected batch replay");

            end

            $display(
                "C%0d: ALL 10 BATCHES PASS",
                cfg+1
            );

        end

        verify(
            total_batches == 50 &&
            total_checks == 40000 &&
            total_errors == 0,
            "ALL 50 AUTOMATIC BATCHES"
        );

        // Unchanged command must not restart FPGA.

        wait_cycles(START_DELAY + 30);

        verify(
            !dut.running &&
            !dut.pending &&
            LED === 8'h0A,
            "NO AUTOMATIC REPLAY"
        );

        // Manual KEY1 start.
        // Set configuration without changing toggle.

        load_batch(2, 0);

        send_command(2, 0, host_toggle);

        wait_cycles(10);

        KEY[1] = 1'b0;

        verify_batch(2, 0, 1'b0);

        KEY[1] = 1'b1;

        wait_cycles(15);

        verify(
            !dut.running &&
            !dut.pending &&
            LED === 8'h0A,
            "KEY1 MANUAL START"
        );

        // Reset during pending request.

        load_batch(4, 9);

        host_toggle = ~host_toggle;

        send_command(4, 9, host_toggle);

        wait_pending();

        KEY[0] = 1'b0;

        wait_cycles(5);

        verify(
            !dut.running &&
            !dut.pending &&
            LED === 8'h00,
            "KEY0 CANCELS PENDING"
        );

        KEY[0] = 1'b1;

        wait_cycles(START_DELAY + 30);

        verify(
            !dut.running &&
            !dut.pending &&
            probe_data[7] === host_toggle &&
            LED === 8'h00,
            "RESET WITHOUT COMMAND REPLAY"
        );

        // Recovery after reset.

        load_batch(0, 0);

        host_toggle = ~host_toggle;

        send_command(0, 0, host_toggle);

        wait_pending();

        verify_batch(0, 0, 1'b0);

        verify(
            LED === 8'h0A &&
            probe_data[2] === 1'b1,
            "RESET RECOVERY"
        );

        $display("========================================");
        $display("Configurations : 5");
        $display("Total batches  : %0d", total_batches);
        $display("Total checks   : %0d", total_checks);
        $display("Total errors   : %0d", total_errors);
        $display("Control checks : %0d", control_checks);
        $display("Final LED      : %h", LED);
        $display("========================================");

        if (
            total_batches != 50 ||
            total_checks != 40000 ||
            total_errors != 0 ||
            control_checks != 7
        )
            $fatal(1, "Final summary mismatch");

        $display("UNIFIED ACCURACY TOP: PASS");

        $finish;

    end

    initial begin

        #3000000;

        $fatal(1, "Global simulation timeout");

    end

endmodule
