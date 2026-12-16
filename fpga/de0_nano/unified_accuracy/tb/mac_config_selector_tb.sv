`timescale 1ns/1ps

module mac_config_selector_tb;

    localparam integer VECTOR_COUNT = 800;
    localparam integer BATCH_COUNT = 10;

    logic clk = 0;
    logic rst = 1;

    logic [2:0] config_id = 0;

    logic clear_acc = 0;
    logic valid_in = 0;

    logic signed [15:0] A = 0;
    logic signed [15:0] B = 0;

    wire signed [7:0] Y;
    wire valid_out;
    wire config_valid;

    logic [40:0] memory [0:VECTOR_COUNT-1];

    integer total_checks = 0;
    integer total_errors = 0;
    integer total_batches = 0;

    integer config_checks;
    integer config_errors;

    integer c;
    integer b;
    integer i;

    integer invalid_checks = 0;
    integer invalid_errors = 0;

    string filename;

    always #10 clk = ~clk;

    mac_config_selector dut (
        .clk(clk),
        .rst(rst),

        .config_id(config_id),

        .clear_acc(clear_acc),
        .valid_in(valid_in),

        .A(A),
        .B(B),

        .Y(Y),
        .valid_out(valid_out),
        .config_valid(config_valid)
    );

    // =========================================
    // 1. Reset and select configuration
    // =========================================

    task automatic reset_dut(
        input integer cfg
    );

        begin

            @(negedge clk);

            rst = 1;
            config_id = cfg[2:0];

            valid_in = 0;
            clear_acc = 0;

            A = 0;
            B = 0;

            repeat (3) @(negedge clk);

            rst = 0;

        end

    endtask

    // =========================================
    // 2. Check pipeline output
    // =========================================

    task automatic check_output(
        input logic expected_valid,
        input logic [7:0] expected_data,
        input integer vector_index
    );

        begin

            if (expected_valid)
                total_checks = total_checks + 1;

            if (
                (valid_out !== expected_valid) ||
                (
                    expected_valid &&
                    (Y !== expected_data)
                )
            ) begin

                total_errors = total_errors + 1;

                if (total_errors <= 20) begin

                    $display(
                        "ERROR C%0d batch=%0d index=%0d",
                        c+1, b, vector_index
                    );

                    $display(
                        "Valid actual=%b expected=%b",
                        valid_out, expected_valid
                    );

                    $display(
                        "Y actual=%h expected=%h",
                        Y, expected_data
                    );

                end

            end

        end

    endtask

    // =========================================
    // 3. Test one complete batch
    // =========================================

    task automatic run_batch(
        input integer cfg,
        input integer batch_id
    );

        integer k;
        integer checks_before;
        integer errors_before;

        begin

            filename = $sformatf(
                "fpga/de0_nano/unified_accuracy/rom/C%0d/batch_%02d.hex",
                cfg+1, batch_id
            );

            $readmemh(filename, memory);

            checks_before = total_checks;
            errors_before = total_errors;

            reset_dut(cfg);

            #1;

            if (config_valid !== 1'b1)
                $fatal(1, "Valid configuration rejected");

            // Send 800 consecutive input vectors.
            for (k = 0; k < VECTOR_COUNT; k = k+1)
            begin

                @(negedge clk);

                valid_in = 1;

                clear_acc = memory[k][40];

                A = memory[k][39:24];
                B = memory[k][23:8];

                @(posedge clk);
                #1;

                // First input is still in stage 1.
                if (k == 0)
                    check_output(0, 0, -1);

                // Following outputs correspond to
                // the previously accepted input.
                else
                    check_output(
                        1,
                        memory[k-1][7:0],
                        k-1
                    );

            end

            // Drain the final pipeline output.
            @(negedge clk);

            valid_in = 0;
            clear_acc = 0;

            A = 0;
            B = 0;

            @(posedge clk);
            #1;

            check_output(
                1,
                memory[VECTOR_COUNT-1][7:0],
                VECTOR_COUNT-1
            );

            // Detect unexpected additional outputs.
            repeat (3) begin

                @(posedge clk);
                #1;

                check_output(0, 0, -1);

            end

            total_batches = total_batches + 1;

            $display(
                "C%0d Batch %02d: Checks=%0d Errors=%0d",
                cfg+1,
                batch_id,
                total_checks-checks_before,
                total_errors-errors_before
            );

            if (
                (total_checks-checks_before)
                    != VECTOR_COUNT ||
                (total_errors-errors_before) != 0
            )
                $fatal(1, "Batch verification failed");

        end

    endtask

    // =========================================
    // 4. Main verification
    // =========================================

    initial begin

        $display(
            "========================================"
        );

        $display(
            "MAC CONFIGURATION SELECTOR VERIFICATION"
        );

        $display(
            "========================================"
        );

        for (c = 0; c < 5; c = c+1)
        begin

            config_checks = total_checks;
            config_errors = total_errors;

            for (b = 0; b < BATCH_COUNT; b = b+1)
                run_batch(c, b);

            $display(
                "C%0d SUMMARY: Checks=%0d Errors=%0d",
                c+1,
                total_checks-config_checks,
                total_errors-config_errors
            );

        end

        // Invalid configuration IDs: 5, 6, 7.
        for (i = 5; i < 8; i = i+1)
        begin

            reset_dut(i);

            @(negedge clk);

            valid_in = 1;
            clear_acc = 1;

            A = 16'sd10;
            B = 16'sd20;

            repeat (4) begin

                @(posedge clk);
                #1;

                invalid_checks = invalid_checks + 1;

                if (
                    config_valid !== 1'b0 ||
                    valid_out !== 1'b0 ||
                    Y !== 8'sd0
                )
                    invalid_errors =
                        invalid_errors + 1;

            end

        end

        $display(
            "========================================"
        );

        $display("Configurations : 5");
        $display("Total batches  : %0d", total_batches);
        $display("Total checks   : %0d", total_checks);
        $display("Total errors   : %0d", total_errors);
        $display("Invalid checks : %0d", invalid_checks);
        $display("Invalid errors : %0d", invalid_errors);

        if (
            total_batches == 50 &&
            total_checks == 40000 &&
            total_errors == 0 &&
            invalid_checks == 12 &&
            invalid_errors == 0
        ) begin

            $display(
                "MAC CONFIGURATION SELECTOR: PASS"
            );

            $finish;

        end
        else
            $fatal(
                1,
                "MAC CONFIGURATION SELECTOR: FAIL"
            );

    end

endmodule
