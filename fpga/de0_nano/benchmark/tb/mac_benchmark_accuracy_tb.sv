`timescale 1ns/1ps

module mac_benchmark_accuracy_tb #(

    parameter integer INPUT_WIDTH = 10,
    parameter integer INPUT_FRAC  = 6,

    parameter integer ACC_WIDTH = 23,
    parameter integer ACC_FRAC  = 12,

    parameter integer VECTOR_COUNT = 800,

    parameter ROM_FILE =
        "fpga/de0_nano/benchmark/rom/accuracy/C3/batch_00.hex",

    parameter CSV_FILE =
        "fpga/de0_nano/benchmark/rom/accuracy/C3/batch_00.csv"

);

    localparam integer VECTOR_LENGTH = 8;

    localparam integer SAMPLE_COUNT =
        VECTOR_COUNT / VECTOR_LENGTH;

    // Reuse the verified benchmark testbench.

    mac_benchmark_core_tb #(
        .ARCH(1),

        .INPUT_WIDTH(INPUT_WIDTH),
        .INPUT_FRAC(INPUT_FRAC),

        .ACC_WIDTH(ACC_WIDTH),
        .ACC_FRAC(ACC_FRAC),

        .OUTPUT_WIDTH(8),
        .OUTPUT_FRAC(4),

        .VECTOR_COUNT(VECTOR_COUNT),

        .ROM_FILE(ROM_FILE),
        .CSV_FILE(CSV_FILE)

    ) tb ();

    // =========================================
    // Capture actual MAC outputs
    // =========================================

    integer fd;
    integer captured_samples = 0;

    string output_file;

    initial begin

        if (!$value$plusargs(
            "OUTPUT_FILE=%s", output_file
        ))
            $fatal(1, "OUTPUT_FILE argument missing");

        fd = $fopen(output_file, "w");

        if (fd == 0)
            $fatal(1, "Cannot open output CSV");

        $fdisplay(
            fd,
            "sample_index,vector_index,actual_code"
        );

    end

    // Capture only the first complete run.
    // Each sample contains eight MAC operations.

    always @(posedge tb.clk) begin

        if (
            tb.monitor_enable &&
            !tb.rst &&
            tb.completed_runs == 0 &&
            tb.valid_out === 1'b1
        ) begin

            if (
                tb.output_index % VECTOR_LENGTH
                == VECTOR_LENGTH - 1
            ) begin

                if ($isunknown(tb.actual_y))
                    $fatal(1, "Unknown MAC output");

                if (
                    tb.output_index !=
                    captured_samples * VECTOR_LENGTH
                    + VECTOR_LENGTH - 1
                )
                    $fatal(1, "Capture index mismatch");

                $fdisplay(
                    fd,
                    "%0d,%0d,%0d",
                    captured_samples,
                    tb.output_index,
                    $signed(tb.actual_y)
                );

                captured_samples =
                    captured_samples + 1;

                if (captured_samples == SAMPLE_COUNT) begin

                    $fclose(fd);

                    $display(
                        "Captured samples: %0d",
                        captured_samples
                    );

                    $display("ACCURACY CAPTURE: PASS");

                end

            end

        end

    end

endmodule
