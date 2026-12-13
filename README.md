# A9 – Thiết kế và tối ưu datapath Multiply-Accumulate fixed-point cho FPGA và ASIC

## 1. Giới thiệu

Đề tài nghiên cứu thiết kế datapath Multiply-Accumulate (MAC)
sử dụng số học fixed-point và đánh giá ảnh hưởng của bit-width
và pipeline đến độ chính xác, hiệu năng và chi phí phần cứng
trên FPGA và ASIC.

Phép toán MAC:

    S[n] = S[n-1] + A[n] * B[n]

## 2. Kiến trúc thiết kế

| Kiến trúc | Mô tả | Latency | II |
|---|---|---:|---:|
| P0 | Parameterized MAC | 1 cycle | 1 |
| P1 | MAC với một tầng pipeline bổ sung | 2 cycles | 1 |
| P2 | MAC với hai tầng pipeline bổ sung | 3 cycles | 1 |

Mã nguồn SystemVerilog:

- [P0 – Parameterized MAC](rtl/mac_parameterized.sv)
- [P1 – Pipelined MAC](rtl/mac_pipeline.sv)
- [P2 – Two-stage pipelined MAC](rtl/mac_pipeline2.sv)

## 3. Đặc tả số học

Thiết kế sử dụng signed fixed-point, biểu diễn bù hai.

- Rounding: nearest, ties away from zero.
- Accumulator overflow: saturation at each accumulation step.
- Output overflow: saturation.
- Output format: Q4.4, 8 bits.

### Các cấu hình khảo sát

| Config | Input width | Fraction bits | Product width | Accumulator width |
|---|---:|---:|---:|---:|
| C1 | 6 | 2 | 12 | 15 |
| C2 | 8 | 4 | 16 | 19 |
| C3 | 10 | 6 | 20 | 23 |
| C4 | 12 | 8 | 24 | 27 |
| C5 | 16 | 12 | 32 | 35 |

Ba kiến trúc và năm cấu hình bit-width tạo thành
15 cấu hình thực nghiệm.

## 4. Reference model và verification

- Floating-point reference model.
- Fixed-point golden model.
- Parameterized RTL.
- Self-checking testbench.
- Boundary và control verification.
- RTL-to-golden equivalence verification.
- ASIC gate-level functional verification.

| Verification | Configurations | Checks | Errors |
|---|---:|---:|---:|
| ModelSim RTL | 15/15 | 9825 | 0 |
| ASIC post-layout functional | 15/15 | 9825 | 0 |

Mã nguồn và kết quả:

- [Numeric specification](python/numeric_spec.py)
- [Golden model](python/golden_model.py)
- [Testbenches](tb/)
- [ModelSim verification](fpga/modelsim/results/summary.csv)
- [ASIC post-layout verification](asic_physical/evidence/verification/)

## 5. Numerical error analysis

Thực nghiệm sử dụng 1000 mẫu, mỗi mẫu gồm 8 phép MAC,
với dữ liệu đầu vào trong khoảng [-0.75, 0.75].

| Config | MAE | RMSE |
|---|---:|---:|
| C1 | 0.09948110 | 0.12448749 |
| C2 | 0.02807671 | 0.03527891 |
| C3 | 0.01652622 | 0.01958046 |
| C4 | 0.01564879 | 0.01812609 |
| C5 | 0.01558777 | 0.01802058 |

Các khảo sát:

- [Bit-width sweep](results/bitwidth_sweep.csv)
- [Fractional-bit sweep](results/fractional_sweep.csv)
- [Rounding và truncation](results/rounding_sweep.csv)
- [Overflow và saturation](results/overflow_sweep.csv)

## 6. FPGA implementation

### Công cụ và thiết bị

- Quartus Prime Lite 25.1.
- ModelSim Altera.
- Questa Altera FPGA Edition.
- Cyclone IV E – EP4CE22F17C6.
- DE0-Nano.
- Target clock: 50 MHz.

Toàn bộ 15 cấu hình đã hoàn thành synthesis,
fitting và timing evaluation.

| Kết quả | Trạng thái |
|---|---|
| ModelSim verification | 15/15 PASS |
| Quartus compilation | 15/15 hoàn thành |
| Timing tại 50 MHz | 15/15 PASS |
| DE0-Nano Demo | Compilation hoàn thành |
| DE0-Nano Self-test | Compilation hoàn thành |
| Physical board verification | Chưa xác nhận |

iCE40 HX8K (Yosys/nextpnr) is retained as a reference.
Cyclone IV E (Quartus) is the main FPGA target.

### Kết quả FPGA

- [Quartus resource và timing summary](fpga/quartus/results/quartus_summary.csv)
- [Accuracy-hardware comparison](fpga/quartus/results/quartus_accuracy_hardware.csv)
- [Pareto analysis](fpga/quartus/results/quartus_pareto.csv)
- [Optimization recommendation](fpga/quartus/results/quartus_recommendation.csv)
- [Quartus implementation reports](fpga/quartus/reports/)

### DE0-Nano hardware

Cấu hình đại diện: P1_C3.

- [MAC Demo](fpga/de0_nano/demo/)
- [MAC Self-test – 655 vectors](fpga/de0_nano/selftest/)
- [Demo programming file](fpga/de0_nano/demo/quartus/output_files/de0_nano_mac.sof)
- [Self-test programming file](fpga/de0_nano/selftest/quartus/output_files/de0_nano_selftest.sof)

Hai thiết kế đã được mô phỏng và biên dịch thành công.
Kết quả hoạt động trên board thực tế chưa được xác nhận.

### DE0-Nano streaming benchmark

A complete FPGA benchmark system has been developed
for the Cyclone IV E EP4CE22F17C6 device.

The benchmark includes:

- Parameterized P0, P1 and P2 MAC datapaths.
- ROM-based input and golden reference vectors.
- Continuous streaming with initiation interval II = 1.
- Automatic output comparison.
- Latency, throughput and error monitoring.
- Reset, start, completion and timeout control.
- Onboard LED status indication.
- SignalTap internal signal capture.

#### Pre-hardware verification

| Experiment | Result |
|---|---|
| Functional benchmark simulation | 15/15 PASS |
| Accuracy benchmark simulation | 50/50 batches PASS |
| Final numerical samples | 5000 |
| Golden mismatches | 0 |
| Benchmark Quartus compilation | 15/15 completed |
| Benchmark timing at 50 MHz | 14/15 PASS |
| Functional SignalTap builds | 7/7 completed |
| Accuracy SignalTap builds | 50/50 completed |
| Functional capture analyzer self-test | PASS |
| Accuracy capture analyzer self-test | PASS |
| Result aggregation self-test | PASS |
| Physical FPGA verification | NOT_TESTED |

The P0_C5 benchmark does not meet the 50 MHz
timing constraint.

The benchmark resource results include ROM, control,
comparison and monitoring logic. They must not be
confused with the standalone MAC resource results.

#### Accuracy experiment

The same floating-point dataset is used for all
five bit-width configurations.

Each configuration contains 1000 samples, with
8 MAC operations per sample.

| Configuration | Samples | MAE | RMSE | Maximum error |
|---|---:|---:|---:|---:|
| P1_C1 | 1000 | 0.09948110 | 0.12448749 | 0.44791830 |
| P1_C2 | 1000 | 0.02807671 | 0.03527891 | 0.11458170 |
| P1_C3 | 1000 | 0.01652622 | 0.01958046 | 0.04930690 |
| P1_C4 | 1000 | 0.01564879 | 0.01812609 | 0.03625339 |
| P1_C5 | 1000 | 0.01558777 | 0.01802058 | 0.03132426 |

These are verified simulation results, not
measurements from the physical FPGA board.

#### Hardware programming package

| Programming file group | SOF files |
|---|---:|
| Functional benchmark | 15 |
| Accuracy benchmark | 50 |
| Functional benchmark with SignalTap | 7 |
| Accuracy benchmark with SignalTap | 50 |
| Total | 122 |

The planned SignalTap hardware experiment uses
7 functional and 50 accuracy programming files.

All official programming files have passed
the pre-hardware inventory verification.

The nominal onboard clock is 50 MHz.
At II = 1, the expected steady-state throughput
is 50 MMAC/s.

#### Benchmark source and evidence

- [Benchmark RTL](fpga/de0_nano/benchmark/rtl/)
- [Benchmark testbenches](fpga/de0_nano/benchmark/tb/)
- [Benchmark scripts](fpga/de0_nano/benchmark/scripts/)
- [ROM datasets](fpga/de0_nano/benchmark/rom/)
- [Functional simulation](fpga/de0_nano/benchmark/results/functional_sweep/)
- [Accuracy simulation](fpga/de0_nano/benchmark/results/accuracy_sweep/)
- [Quartus benchmark results](fpga/de0_nano/benchmark/results/quartus_sweep/)
- [Implementation reports](fpga/de0_nano/benchmark/reports/)
- [Programming files](fpga/de0_nano/benchmark/bitstreams/)
- [Bitstream verification](fpga/de0_nano/benchmark/results/bitstream_verification/)
- [Physical test results](fpga/de0_nano/benchmark/results/physical_test/)
- [Hardware test guide](fpga/de0_nano/benchmark/HARDWARE_TEST_GUIDE.md)

Synthetic analyzer self-tests are stored separately
from physical FPGA captures.

No physical hardware PASS is claimed before
actual board testing and capture verification.

## 7. ASIC implementation

### Công nghệ và công cụ

- SKY130 – 130 nm.
- OpenLane.
- Yosys.
- OpenROAD.
- OpenSTA.
- Magic, Netgen và KLayout.
- Target clock: 50 MHz.

Pre-layout synthesis is retained as a reference.
Post-layout results are the main ASIC results.

### Physical design results

| Hạng mục | Kết quả |
|---|---:|
| RTL-to-GDSII flow | 15/15 |
| GDSII layouts | 15/15 |
| Post-layout functional verification | 15/15 PASS |
| Typical timing tại 50 MHz | 15/15 PASS |
| Multi-corner timing tại 50 MHz | 10/15 PASS |
| Routing DRC | 15/15 không có lỗi |
| Magic DRC | 15/15 không có lỗi |
| LVS | 15/15 không có lỗi |
| Antenna-clean configurations | 5/15 |

### Sản phẩm ASIC

- [GDSII layouts](asic_physical/evidence/layouts/)
- [Gate-level netlists](asic_physical/evidence/netlists/)
- [Physical design reports](asic_physical/evidence/reports/)
- [Final post-layout PPA summary](asic_physical/evidence/summary/asic_postlayout_final_summary_all.csv)
- [Optimization recommendation](asic_physical/evidence/summary/asic_postlayout_recommendation.csv)
- [Verification logs](asic_physical/evidence/verification/)
- [OpenLane configurations](asic_physical/designs/)

### Final experimental results

- [Final summary - 15 configurations](results/final_summary.csv)
- [Summary generation script](python/build_final_summary.py)

The final summary contains 15 configurations and 50 fields,
combining numerical accuracy, FPGA Quartus results
and ASIC post-layout results.

## 8. Optimization recommendation

P1_C3 được đề xuất là cấu hình cân bằng giữa độ chính xác
và chi phí phần cứng trong phạm vi khảo sát.

| Metric | P1_C3 |
|---|---:|
| Input width | 10 bits |
| Input fractional bits | 6 bits |
| MAE | 0.01652622 |
| Latency | 2 cycles |
| Initiation interval | 1 cycle |
| FPGA logic elements | 202 |
| FPGA registers | 54 |
| FPGA Fmax | 72.93 MHz |
| ASIC post-layout core area | 25689.64 um2 |
| ASIC estimated power at 50 MHz | 0.872 mW |
| ASIC estimated post-layout Fmax | 100.10 MHz |

Điều kiện lựa chọn MAE <= 0.02 là tiêu chí thực nghiệm
được sử dụng để phân tích trade-off, không phải giới hạn
bắt buộc của mọi ứng dụng MAC.

Selection criteria:

- MAE <= 0.02.
- Functional verification PASS.
- FPGA timing PASS at 50 MHz.
- ASIC multicorner timing PASS at 50 MHz.

Eligible configurations:
P1_C3, P1_C4, P2_C3, P2_C4, P2_C5.

P1_C3 has the lowest FPGA LE count and ASIC core area
among these candidates. P2_C3 is an alternative
with lower estimated ASIC power and higher ASIC Fmax.

All five candidates have antenna violations.

## 9. Repository structure

    A9_MAC_Project/
    ├── python/          # Reference model và numerical analysis
    ├── rtl/             # MAC datapath
    ├── tb/              # Verification testbenches
    ├── vectors/         # Working test vectors
    ├── scripts/         # Experiment automation
    ├── results/         # Numerical, RTL, reference and final results
    ├── fpga/
    │   ├── modelsim/
    │   ├── quartus/
    │   └── de0_nano/
    │       ├── demo/
    │       ├── selftest/
    │       └── benchmark/
    ├── asic_physical/
    │   ├── designs/
    │   ├── scripts/
    │   └── evidence/
    ├── docs/
    └── README.md

## 10. Giới hạn thực nghiệm

- FPGA board verification chưa được xác nhận.
- ASIC power là giá trị ước lượng, không phải kết quả đo chip.
- ASIC Fmax được ước lượng tại typical corner,
  với điều kiện I/O delay cố định.
- Một số cấu hình còn vi phạm multi-corner timing
  hoặc antenna.
- Kết quả GDSII phục vụ nghiên cứu và đánh giá thiết kế,
  chưa phải tape-out sign-off.
- Một số script phụ thuộc môi trường thực nghiệm gốc
  và cần cấu hình lại đường dẫn khi tái lập.

## 11. Tài liệu

- [Experimental details](docs/experimental_details.md)

- [Hướng dẫn tái lập thực nghiệm](docs/reproduction_guide.md)

- [Experimental history](docs/experimental_history.md)

## Final experimental figures

The final figures are generated from
`results/final_summary.csv`.

All figures are exported as PNG images at 300 DPI.

| Figure group | Directory | Figures |
|---|---|---:|
| FPGA Quartus | [FPGA figures](results/final_figures/fpga/) | 5 |
| ASIC post-layout | [ASIC figures](results/final_figures/asic/) | 5 |
| Pareto analysis | [Pareto figures](results/final_figures/pareto/) | 5 |

The final Pareto analysis identifies:

- FPGA: 10 Pareto-optimal configurations out of 15.
- ASIC: 9 Pareto-optimal configurations out of 10
  multicorner timing-feasible configurations.
- Cross-platform eligible configurations: 5.
- Recommended configuration: P1-C3.

Pareto results:
[pareto_summary.csv](results/final_figures/pareto/pareto_summary.csv).

The ASIC recommendation is for research evaluation,
not tape-out readiness, due to remaining antenna violations.
