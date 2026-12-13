module mac_benchmark_dut #(
    parameter integer ARCH = 1,

    parameter integer INPUT_WIDTH  = 10,
    parameter integer INPUT_FRAC   = 6,

    parameter integer ACC_WIDTH    = 23,
    parameter integer ACC_FRAC     = 12,

    parameter integer OUTPUT_WIDTH = 8,
    parameter integer OUTPUT_FRAC  = 4
)(
    input logic clk,
    input logic rst,

    input logic clear_acc,
    input logic valid_in,

    input logic signed [INPUT_WIDTH-1:0] A,
    input logic signed [INPUT_WIDTH-1:0] B,

    output wire signed [OUTPUT_WIDTH-1:0] Y,
    output wire valid_out
);

    generate

        if (ARCH == 0) begin : gen_p0

            mac_parameterized #(
                .INPUT_WIDTH  (INPUT_WIDTH),
                .INPUT_FRAC   (INPUT_FRAC),
                .ACC_WIDTH    (ACC_WIDTH),
                .ACC_FRAC     (ACC_FRAC),
                .OUTPUT_WIDTH (OUTPUT_WIDTH),
                .OUTPUT_FRAC  (OUTPUT_FRAC)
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

        end
        else if (ARCH == 1) begin : gen_p1

            mac_pipeline #(
                .INPUT_WIDTH  (INPUT_WIDTH),
                .INPUT_FRAC   (INPUT_FRAC),
                .ACC_WIDTH    (ACC_WIDTH),
                .ACC_FRAC     (ACC_FRAC),
                .OUTPUT_WIDTH (OUTPUT_WIDTH),
                .OUTPUT_FRAC  (OUTPUT_FRAC)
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

        end
        else if (ARCH == 2) begin : gen_p2

            mac_pipeline2 #(
                .INPUT_WIDTH  (INPUT_WIDTH),
                .INPUT_FRAC   (INPUT_FRAC),
                .ACC_WIDTH    (ACC_WIDTH),
                .ACC_FRAC     (ACC_FRAC),
                .OUTPUT_WIDTH (OUTPUT_WIDTH),
                .OUTPUT_FRAC  (OUTPUT_FRAC)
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

        end
        else begin : gen_invalid

            assign Y = '0;
            assign valid_out = 1'b0;

            initial begin
                $fatal(1, "Invalid MAC architecture");
            end

        end

    endgenerate

endmodule
