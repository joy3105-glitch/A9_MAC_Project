# A9 – Thiết kế và tối ưu Datapath Multiply-Accumulate Fixed-point cho FPGA và ASIC

## 1. Giới thiệu

Đề tài nghiên cứu MAC Datapath sử dụng số học Fixed-point, khảo sát ảnh hưởng của bit-width, fractional bits và pipeline đến độ chính xác số học, hiệu năng và chi phí phần cứng trên FPGA và ASIC.

Phép toán MAC: `S[n] = S[n-1] + A[n] × B[n]`.

Phạm vi nghiên cứu gồm ba kiến trúc và năm cấu hình số học, tạo thành 15 cấu hình MAC độc lập. Kết quả bao gồm Golden Model, RTL, Testbench, phân tích sai số, PPA, thực nghiệm DE0-Nano và đề xuất cấu hình theo tiêu chí nghiên cứu.

## 2. Kiến trúc và đặc tả số học

| Kiến trúc | Mô tả | Latency (cycle) | II (cycle) |
|---|---|---:|---:|
| P0 | [Parameterized MAC](rtl/mac_parameterized.sv) | 1 | 1 |
| P1 | [MAC với một pipeline stage bổ sung](rtl/mac_pipeline.sv) | 2 | 1 |
| P2 | [MAC với hai pipeline stage bổ sung](rtl/mac_pipeline2.sv) | 3 | 1 |

| Cấu hình | Input width | Fractional bits | Product width | Accumulator width | Accumulator fractional bits |
|---|---:|---:|---:|---:|---:|
| C1 | 6 | 2 | 12 | 15 | 4 |
| C2 | 8 | 4 | 16 | 19 | 8 |
| C3 | 10 | 6 | 20 | 23 | 12 |
| C4 | 12 | 8 | 24 | 27 | 16 |
| C5 | 16 | 12 | 32 | 35 | 24 |

Thiết kế sử dụng signed Fixed-point, biểu diễn bù hai. Product có số fractional bits bằng hai lần số fractional bits đầu vào. Output cố định ở Q4.4 (8 bit). Rounding sử dụng nearest, ties away from zero; Accumulator áp dụng Saturation tại mỗi bước tích lũy và Output áp dụng Saturation khi Overflow.

## 3. Golden Model và kiểm chứng chức năng

Golden Model bằng Python tạo kết quả tham chiếu cho Self-checking Testbench. Các kiểm tra bao gồm dữ liệu thông thường, trường hợp biên, tín hiệu điều khiển và tính tương đương RTL với Golden Model.

| Kiểm chứng | Cấu hình PASS | Số lần đối chiếu | Lỗi |
|---|---:|---:|---:|
| ModelSim RTL | 15/15 | 9825 | 0 |
| ASIC Post-layout Functional Verification | 15/15 | 9825 | 0 |

Mã nguồn và bằng chứng: [Numeric specification](python/numeric_spec.py), [Golden Model](python/golden_model.py), [Testbench](tb/), [ModelSim summary](fpga/modelsim/results/summary.csv), [ASIC verification](asic_physical/evidence/verification/).

## 4. Đánh giá độ chính xác số học

Mỗi cấu hình sử dụng 1000 chuỗi dữ liệu, mỗi chuỗi gồm 8 phép MAC, với đầu vào trong khoảng [-0.75, 0.75]. Sai số được tính so với Floating-point reference.

| Cấu hình | MAE | RMSE | Maximum Error |
|---|---:|---:|---:|
| C1 | 0.09948110 | 0.12448749 | 0.44791830 |
| C2 | 0.02807671 | 0.03527891 | 0.11458170 |
| C3 | 0.01652622 | 0.01958046 | 0.04930690 |
| C4 | 0.01564879 | 0.01812609 | 0.03625339 |
| C5 | 0.01558777 | 0.01802058 | 0.03132426 |

Tăng bit-width và fractional bits giúp giảm sai số trong phạm vi khảo sát. Mức cải thiện giảm dần từ C3 đến C5, trong điều kiện Output Q4.4 cố định.

Nguồn: [Bit-width sweep](results/bitwidth_sweep.csv), [Fractional-bit sweep](results/fractional_sweep.csv), [Rounding và Truncation](results/rounding_sweep.csv), [Overflow](results/overflow_sweep.csv).

## 5. PPA trên FPGA

Nền tảng chính là Cyclone IV E EP4CE22F17C6, sử dụng Quartus Prime Lite 25.1std, tần số mục tiêu 50 MHz. Kết quả iCE40 HX8K được giữ làm tham chiếu lịch sử.

| Chỉ tiêu | Kết quả |
|---|---:|
| Compilation và Timing tại 50 MHz của MAC độc lập | 15/15 PASS |
| Assembler | 15/15 PASS |
| Power Analyzer | 15/15 PASS |
| Total Thermal Power | 104.65–115.02 mW |
| Core Dynamic Power | 1.36–4.51 mW |
| Core Static Power | 77.43–77.47 mW |
| I/O Thermal Power | 25.83–34.47 mW |

Power được ước lượng bằng phương pháp vectorless, với core và input I/O toggle rate mặc định 12.5%, ambient temperature 25°C, junction temperature tự động, confidence Low và không sử dụng board thermal model. Fmax là kết quả STA sau fitting. Cả hai không phải giá trị đo trực tiếp trên board.

Nguồn: [Quartus summary](fpga/quartus/results/quartus_summary.csv), [FPGA Performance và Area](results/fpga_performance_area.csv), [FPGA PPA](results/fpga_ppa_summary.csv), [Power summary](fpga/quartus/results/power/quartus_power_summary.csv), [Implementation reports](fpga/quartus/reports/).

## 6. PPA và kiểm tra vật lý ASIC

ASIC được triển khai bằng OpenLane 1.0.2, SKY130A, thư viện sky130_fd_sc_hd, clock period 20 ns, core utilization mục tiêu 40% và placement density mục tiêu 0.45. Kết quả Post-layout là kết quả ASIC chính thức; Pre-layout được giữ làm tham chiếu.

| Kiểm tra | Kết quả |
|---|---:|
| RTL-to-GDSII | 15/15 |
| Post-layout Functional Verification | 15/15 PASS |
| Typical Timing tại 50 MHz | 15/15 PASS |
| Multicorner Timing tại 50 MHz | 10/15 PASS |
| Routing DRC, Magic DRC và LVS | 0 lỗi trên 15 cấu hình |
| Antenna-clean | 5/15 |

Các cấu hình không đạt Multicorner Timing: P0_C2, P0_C3, P0_C4, P0_C5 và P1_C5.

Các cấu hình Antenna-clean: P0_C1, P1_C1, P1_C2, P2_C1 và P2_C2. Mười cấu hình còn lại có Antenna violation.

Fmax được ước lượng bằng period sweep tại TT, 25°C, 1.8 V, I/O delay 4 ns; Power được ước lượng tại 50 MHz. Functional simulation không sử dụng SDF timing annotation. CVC/ERC và KLayout DRC chưa được xác nhận đầy đủ. Có GDSII không đồng nghĩa với hoàn thành ASIC Sign-off.

Nguồn: [ASIC PPA](results/asic_ppa_summary.csv), [Post-layout summary](asic_physical/evidence/summary/asic_postlayout_final_summary_all.csv), [GDSII](asic_physical/evidence/layouts/), [Netlist](asic_physical/evidence/netlists/), [Reports](asic_physical/evidence/reports/), [OpenLane configurations](asic_physical/designs/).

## 7. Thực nghiệm DE0-Nano

Thực nghiệm sử dụng Terasic DE0-Nano, EP4CE22F17C6, clock danh định 50 MHz, USB-Blaster JTAG và SignalTap. Hai nội dung chính là Functional Verification và Accuracy Verification.

### 7.1. Chuẩn bị và mô phỏng

Demo và Self-test là các thiết kế chuẩn bị ban đầu đã được mô phỏng và biên dịch. Kết quả vật lý chính thức sử dụng Streaming Benchmark và Unified Accuracy Verification, không mặc nhiên xác nhận Demo và Self-test đã chạy trên board.

Streaming Benchmark tích hợp ROM chứa Test vector, MAC DUT, Controller, Comparator, bộ đếm và LED trạng thái. Mô phỏng chức năng đạt 15/15 cấu hình, 45 lượt chạy, 29475 output vector và 448560 lần kiểm tra, không có lỗi. Mô phỏng Accuracy đạt 50/50 batch.

Benchmark compilation đạt 15/15, nhưng Timing tại 50 MHz đạt 14/15; P0_C5 có Fmax 46.87 MHz, setup slack -1.334 ns và TNS -8.555 ns. Đây là kết quả toàn hệ thống Benchmark, khác với MAC độc lập.

Bộ file chuẩn bị ban đầu gồm 122 SOF: 15 Functional, 50 Accuracy, 7 Functional có SignalTap và 50 Accuracy có SignalTap. Hệ thống Unified Accuracy được phát triển sau đó.

Nguồn: [Demo](fpga/de0_nano/demo/), [Self-test](fpga/de0_nano/selftest/), [Benchmark RTL](fpga/de0_nano/benchmark/rtl/), [Testbench](fpga/de0_nano/benchmark/tb/), [ROM](fpga/de0_nano/benchmark/rom/), [Functional simulation](fpga/de0_nano/benchmark/results/functional_sweep/), [Accuracy simulation](fpga/de0_nano/benchmark/results/accuracy_sweep/), [Benchmark Quartus](fpga/de0_nano/benchmark/results/quartus_sweep/), [Bitstream](fpga/de0_nano/benchmark/bitstreams/).

### 7.2. Functional Verification trên board

Bảy cấu hình được chọn: P0_C3, P1_C1–P1_C5 và P2_C3. Cách lựa chọn cho phép khảo sát pipeline tại C3 và bit-width trên P1. Mỗi cấu hình xử lý 655 Test vector. Sau khi nạp SOF, reset và khởi động Benchmark, kết quả được thu bằng SignalTap, chuẩn hóa và đối chiếu với Golden Model.

| Chỉ tiêu | Kết quả |
|---|---:|
| Cấu hình PASS | 7/7 |
| Input / Output vector | 4585 / 4585 |
| Input / Output / Timing Error | 0 / 0 / 0 |
| II | 1 cycle |
| Throughput tại clock danh định 50 MHz | 50 MMAC/s |

| Kiến trúc | Latency (cycle) | Latency tại 50 MHz |
|---|---:|---:|
| P0 | 1 | 20 ns |
| P1 | 2 | 40 ns |
| P2 | 3 | 60 ns |

Nguồn: [Functional summary](fpga/de0_nano/benchmark/results/physical_test/functional_summary.csv), [Physical evidence](fpga/de0_nano/benchmark/results/physical_test/), [Hardware guide](fpga/de0_nano/benchmark/HARDWARE_TEST_GUIDE.md).

### 7.3. Unified Accuracy Verification

Hệ thống thuộc thực nghiệm DE0-Nano, không phải kiến trúc MAC mới. Hệ thống tích hợp năm MAC P1 độc lập, Configuration Selector, RAM có thể cập nhật qua JTAG, ISSP, Controller, SignalTap và chương trình Python tự động hóa.

RAM dùng chung gồm 800 word, mỗi word 41 bit: bit 40 là clear_acc, bit 39:24 là A, bit 23:8 là B và bit 7:0 là expected output. Các operand có bit-width nhỏ hơn được sign-extend lên 16 bit khi lưu trữ; MAC được chọn sử dụng đúng tham số số học ban đầu.

Mỗi batch được cập nhật qua JTAG, thực hiện Memory Readback, lựa chọn cấu hình qua ISSP, khởi động, thu SignalTap Capture, chuẩn hóa dữ liệu và đối chiếu input, output, timing với dữ liệu tham chiếu. Một bitstream chung hỗ trợ toàn bộ 50 batch, giảm số bitstream Accuracy riêng biệt cần thiết từ 50 xuống 1; không tính các lần nạp phục vụ phát triển và khôi phục kết nối.

| Chỉ tiêu | Kết quả |
|---|---:|
| Cấu hình số học P1 | 5 |
| Batch PASS | 50/50 |
| Input / Output vector | 40000 / 40000 |
| Mẫu cuối chuỗi MAC | 5000 |
| Mẫu khớp Golden Model | 5000/5000 |
| Golden Model Mismatch | 0 |
| Input / Output / Timing Error | 0 / 0 / 0 |
| Memory Word / Bit Error | 0 / 0 |
| Số bit RAM được đối chiếu sau cập nhật | 1640000 |

Mỗi cấu hình gồm 10 batch, mỗi batch gồm 100 chuỗi với 8 phép MAC/chuỗi. Kết quả đầu ra khớp Golden Model ở mức mã Fixed-point; MAE, RMSE và Maximum Error tính lại từ dữ liệu FPGA khớp kết quả Python tại mục 4.

Tổng cộng hai nội dung thực nghiệm xử lý 44585 phép MAC, không phải 44585 mẫu độc lập tính MAE. Hardware Final Acceptance: **PASS**. Manifest xác nhận 150 hash bằng chứng.

Nguồn: [Unified RTL](fpga/de0_nano/unified_accuracy/rtl/), [Automation scripts](fpga/de0_nano/unified_accuracy/scripts/), [Bitstream](fpga/de0_nano/unified_accuracy/bitstreams/unified_accuracy/), [Accuracy summary](fpga/de0_nano/unified_accuracy/results/physical/final_summary/hardware_accuracy_config_summary.csv), [Python–FPGA comparison](fpga/de0_nano/unified_accuracy/results/physical/final_summary/python_fpga_accuracy_comparison.csv), [Hardware acceptance](fpga/de0_nano/unified_accuracy/results/physical/final_summary/hardware_final_acceptance.json), [Hardware report](fpga/de0_nano/unified_accuracy/docs/HARDWARE_VERIFICATION_REPORT.md).

## 8. Phân tích Pareto và lựa chọn cấu hình

| Phân tích | Hàm mục tiêu | Kết quả |
|---|---|---:|
| FPGA chính | Min MAE, LE; Max Fmax | 10/15 |
| FPGA bổ sung | Min MAE, LE, Total Thermal Power; Max Fmax | 13/15 |
| ASIC | Min MAE, Core Area, Power; Max Fmax | 9/10 khả thi |

Tập khả thi FPGA gồm 15 cấu hình đạt Timing tại 50 MHz. Tập khả thi ASIC gồm 10 cấu hình đạt Functional Verification và Multicorner Timing tại 50 MHz. Latency và Antenna không thuộc các hàm mục tiêu Pareto hiện tại. Phân tích FPGA có Power mang tính bổ sung do confidence Low.

Tiêu chí lựa chọn đa nền tảng gồm MAE ≤ 0.02, Functional Verification PASS, FPGA Timing PASS và ASIC Multicorner Timing PASS tại 50 MHz; ưu tiên Core Area ASIC nhỏ nhất. Ngưỡng MAE là tiêu chí thực nghiệm, không phải yêu cầu bắt buộc của mọi ứng dụng.

| Ứng viên | MAE | FPGA LE | ASIC Core Area (µm²) |
|---|---:|---:|---:|
| P1_C3 | 0.016526 | 202 | 25689.64 |
| P1_C4 | 0.015649 | 224 | 32618.78 |
| P2_C3 | 0.016526 | 224 | 27552.68 |
| P2_C4 | 0.015649 | 249 | 35223.78 |
| P2_C5 | 0.015588 | 303 | 56168.87 |

**P1_C3 là cấu hình đề xuất** theo tiêu chí trên, có Core Area ASIC và LE FPGA nhỏ nhất trong nhóm ứng viên.

| Chỉ tiêu | P1_C3 |
|---|---:|
| FPGA LE / Register / 9-bit multiplier | 202 / 54 / 2 |
| FPGA Fmax | 72.93 MHz |
| FPGA Total Thermal Power | 112.32 mW |
| FPGA Core Dynamic Power | 1.92 mW |
| ASIC Core Area | 25689.64 µm² |
| ASIC Estimated Power tại 50 MHz | 0.872 mW |
| ASIC Estimated Fmax tại TT | 100.10 MHz |
| Latency / II | 2 / 1 cycle |
| Physical Functional Verification | PASS |
| Physical Accuracy Verification | 10/10 batch PASS |
| ASIC Antenna pin violation | 1 |

P2_C3 là phương án thay thế nếu ưu tiên Power ASIC thấp hơn và Fmax ASIC cao hơn. Cả năm ứng viên còn Antenna violation, do đó không có ứng viên đáp ứng đồng thời tiêu chí hiện tại và yêu cầu Antenna-clean. P1_C3 không phải cấu hình tối ưu tuyệt đối hoặc thiết kế đã hoàn thành Sign-off.

Nguồn: [Pareto chính](results/final_figures/pareto/pareto_summary.csv), [FPGA Pareto bổ sung](results/fpga_ppa_pareto.csv), [Cấu hình đề xuất](results/recommended_config_summary.csv).

## 9. Kết quả tổng hợp và tái lập

[Bảng tổng hợp cuối cùng](results/final_summary.csv) chứa 15 cấu hình và 59 trường dữ liệu. Để tái tạo từ kết quả đã lưu, thực hiện từ thư mục gốc:

```sh
python3 python/build_final_summary.py
python3 python/finalize_fpga_ppa.py
```

Script thứ hai bổ sung các trường FPGA Power; không bỏ qua bước này khi tái tạo bảng hoàn chỉnh. Không cần chạy lại synthesis hoặc physical design để tổng hợp kết quả hiện có.

| Nhóm biểu đồ | Thư mục | Số biểu đồ |
|---|---|---:|
| FPGA | [FPGA figures](results/final_figures/fpga/) | 5 |
| ASIC | [ASIC figures](results/final_figures/asic/) | 5 |
| Pareto | [Pareto figures](results/final_figures/pareto/) | 5 |
| Thực nghiệm board | [Hardware figures](fpga/de0_nano/unified_accuracy/results/physical/final_summary/plots/) | 10 |

## 10. Cấu trúc repository

```text
A9_MAC_Project/
├── python/          # Golden Model và phân tích số học
├── rtl/             # MAC Datapath
├── tb/              # Testbench
├── vectors/         # Test vector làm việc
├── scripts/         # Script thực nghiệm
├── results/         # Bảng kết quả và biểu đồ
├── fpga/
│   ├── modelsim/
│   ├── quartus/
│   └── de0_nano/
│       ├── demo/
│       ├── selftest/
│       ├── benchmark/
│       └── unified_accuracy/
├── asic_physical/
│   ├── designs/
│   ├── scripts/
│   └── evidence/
├── docs/
└── README.md
```

## 11. Giới hạn nghiên cứu

- Sai số phụ thuộc tập dữ liệu và Output Q4.4; chưa khảo sát riêng chi phí phần cứng theo từng phương pháp Rounding và Overflow.
- Functional Verification vật lý bao phủ 7/15 cấu hình; Accuracy Verification bao phủ năm cấu hình P1. Các cấu hình chưa thử trên board không được xem là FAIL.
- Thực nghiệm board xác nhận chức năng và timing theo chu kỳ tại clock danh định, không đo trực tiếp Fmax hoặc công suất điện. Tài nguyên Benchmark và Unified Accuracy không thay thế PPA MAC độc lập.
- FPGA Total Thermal Power bao gồm công suất tĩnh và I/O của device, không so sánh trực tiếp với ASIC Power như phép đo chuẩn hóa công nghệ.
- ASIC PPA là kết quả ước lượng Post-layout; chưa chế tạo chip, chưa hoàn thành Sign-off.
- Một số script phụ thuộc đường dẫn môi trường gốc; chưa xác nhận đầy đủ khả năng tái lập từ fresh clone.

## 12. Tài liệu

- [Điều kiện và phương pháp thực nghiệm](docs/experimental_details.md)
- [Hướng dẫn tái lập thực nghiệm](docs/reproduction_guide.md)
- [Lịch sử thực nghiệm](docs/experimental_history.md)
- [Báo cáo kiểm chứng phần cứng](fpga/de0_nano/unified_accuracy/docs/HARDWARE_VERIFICATION_REPORT.md)
