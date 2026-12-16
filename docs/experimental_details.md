> Kết quả FPGA chính: Quartus Cyclone IV E. Kết quả ASIC chính: SKY130 post-layout 15 cấu hình. Tài liệu lịch sử: [experimental_history.md](experimental_history.md).

# A9 – Thiết kế và tối ưu datapath Multiply-Accumulate fixed-point cho FPGA và ASIC

**English:** Design and Optimization of a Fixed-Point Multiply-Accumulate Datapath for FPGA and ASIC

## 1. Mục tiêu đề tài

Thiết kế MAC Datapath và khảo sát ảnh hưởng của bit-width và pipeline đến độ chính xác, hiệu năng và chi phí phần cứng.

### Nội dung lõi

- Reference arithmetic model.
- Multiplier + accumulator + register/pipeline.
- Truncation, rounding, saturation.
- 2+ bit-width/pipeline configurations.
- FPGA/ASIC synthesis và comparison.

### Sản phẩm bắt buộc

- Golden model.
- Parameterized RTL MAC.
- Verification vectors.
- PPA/Fmax/latency table.
- Numerical error analysis.

### Đối tượng và phạm vi nghiên cứu

| Nội dung | Phạm vi |
|---|---|
| Đối tượng | Một MAC datapath độc lập, signed fixed-point |
| Độ rộng dữ liệu | C1–C5, input 6–16 bit |
| Phân bổ fractional bits | F1–F5, input cố định 8 bit |
| Kiến trúc | P0, P1, P2 |
| Ma trận tổng hợp | 5 cấu hình bit-width × 3 kiến trúc = 15 cấu hình |
| Xử lý số học | Rounding, truncation, saturation, wrap-around; so sánh sai số bằng Python |
| FPGA | iCE40 HX8K (tham chiếu); Cyclone IV E EP4CE22F17C6 (chính) |
| ASIC | SKY130 HD: 15 cấu hình pre-layout và 15 cấu hình physical design, GDSII |
| Độ chính xác | MAE, MSE, RMSE, Max Error |
| Chi phí và hiệu năng | LE, FF, embedded multiplier, core area, estimated power, Fmax, latency, II; LUT4 và cell area cho khảo sát tham chiếu |

Phạm vi hiện tại không bao gồm MAC array, bộ gia tốc hoàn chỉnh, chế tạo chip hoặc đo công suất thực tế. Các tham số được lựa chọn phục vụ khảo sát, không phải ràng buộc bắt buộc của đề tài.

### Phương pháp và quy trình thực hiện

```mermaid
flowchart TD
    N[Numeric specification] --> F[Floating-point reference]
    N --> G[Fixed-point golden model]
    F --> E[Numerical error analysis]
    G --> E
    G --> V[Verification vectors]
    G --> R[Parameterized RTL: P0, P1, P2]
    R --> T[RTL verification]
    V --> T
    T --> FPGA[FPGA synthesis and place-and-route]
    T --> ASIC[ASIC synthesis and physical design]
    ASIC --> GDS[GDSII and physical verification]
    ASIC --> STA[Post-layout STA and power]
    ASIC --> GLS[Gate-level functional verification]
    E --> P[Accuracy and hardware cost comparison]
    FPGA --> P
    GDS --> P
    STA --> P
    GLS --> P
    P --> O[Pareto analysis and recommendation]
```

Floating-point reference cung cấp kết quả tham chiếu số học; fixed-point golden model cung cấp kết quả mong đợi theo đúng định dạng và chính sách số học. Hai phép so sánh phục vụ hai mục đích khác nhau: đánh giá sai số lượng tử hóa và kiểm chứng tính đúng chức năng của RTL.

## 2. Công cụ và môi trường thực nghiệm

| Công cụ | Mục đích |
|---|---|
| Python 3 | Reference model, golden model và numerical analysis |
| Matplotlib | Biểu đồ phân tích kết quả |
| SystemVerilog | Thiết kế RTL MAC và testbench |
| Icarus Verilog | RTL và gate-level simulation |
| Yosys | Logic synthesis và technology mapping |
| nextpnr | FPGA iCE40 place-and-route và timing analysis |
| Quartus Prime Lite 25.1 | Cyclone IV E synthesis, fitting, STA |
| ModelSim / Questa | RTL simulation |
| OpenSTA | ASIC static timing analysis và power estimation |
| SKY130 HD Liberty | ASIC standard-cell library |
| Ubuntu/WSL | Môi trường phát triển và thực nghiệm |
| Docker | Môi trường chạy OpenSTA và OpenLane |
| OpenLane | ASIC RTL-to-GDSII flow |
| OpenROAD | Floorplan, placement, CTS và routing |
| Magic | Layout và DRC |
| Netgen | LVS |
| KLayout | Quan sát GDSII |

## 3. Đặc tả số học fixed-point

Cấu hình tham chiếu ban đầu:

| Thành phần | Width (bit) | Fixed-point format |
|---|---:|---|
| Input | 8 | Q4.4 |
| Product | 16 | Q8.8 |
| Accumulator | 24 | Q16.8 |
| Output | 8 | Q4.4 |

### Cơ sở lựa chọn cấu hình tham chiếu

Quy ước Qm.n của dự án: m bao gồm bit dấu, n là số bit phần phân số; tổng độ rộng là m + n.

- Input Q4.4 là cấu hình tham chiếu 8 bit, có bước lượng tử 0.0625 và miền biểu diễn từ -8 đến 7.9375.
- Product 16 bit Q8.8 giữ đầy đủ kết quả nhân hai toán hạng signed 8 bit.
- Accumulator 24 bit Q16.8 giữ nguyên 8 fractional bits và mở rộng phần nguyên để hạn chế overflow khi tích lũy.
- Output Q4.4 thống nhất định dạng kết quả và yêu cầu chuyển đổi độ phân giải sau tích lũy.

Đây là cấu hình khởi đầu để xây dựng và kiểm chứng mô hình, không phải cấu hình đã được chứng minh tối ưu.

Chính sách số học mặc định:

- Signed fixed-point arithmetic.
- Rounding: nearest, ties away from zero.
- Accumulator overflow: saturate_each_step.
- Input/output conversion: saturation.

Ngoài cấu hình tham chiếu, các thực nghiệm sử dụng nhiều
độ rộng bit và cách phân bổ fractional bits khác nhau.

## 4. Cấu hình bit-width

| Config | Input width | Input frac | Product width | Product frac | Acc width | Acc frac |
|---|---:|---:|---:|---:|---:|---:|
| C1 | 6 | 2 | 12 | 4 | 15 | 4 |
| C2 | 8 | 4 | 16 | 8 | 19 | 8 |
| C3 | 10 | 6 | 20 | 12 | 23 | 12 |
| C4 | 12 | 8 | 24 | 16 | 27 | 16 |
| C5 | 16 | 12 | 32 | 24 | 35 | 24 |

Output được giữ cố định ở Q4.4 trong bit-width sweep.

Cấu hình C2 sử dụng accumulator 19 bit trong thực nghiệm,
khác với accumulator 24 bit của cấu hình tham chiếu ban đầu.

### Cơ sở xây dựng C1–C5

- Giữ 4 bit phần nguyên (bao gồm bit dấu), tăng fractional bits từ 2 đến 12 để khảo sát độ phân giải trong miền biểu diễn gần tương đương.
- Product width và product fractional bits bằng hai lần các thông số tương ứng của input để giữ đầy đủ kết quả nhân.
- Accumulator giữ cùng fractional bits với product và bổ sung 3 bit dự phòng, đủ để chứa tổng 8 tích signed đầy đủ khi bắt đầu từ 0. Đây là quy tắc thiết kế cho chuỗi khảo sát, không phải độ rộng tối thiểu cho mọi workload.
- Output giữ cố định Q4.4 để so sánh cùng định dạng kết quả; lượng tử hóa đầu ra có thể giới hạn lợi ích của việc tăng độ rộng nội bộ.

Vì input, product và accumulator cùng thay đổi, C1–C5 là khảo sát các cấu hình độ rộng datapath, không phải thí nghiệm chỉ thay đổi duy nhất input width. C2 dùng 16 + 3 = 19 bit accumulator theo quy tắc trên, trong khi cấu hình tham chiếu dùng 24 bit.

## 5. Kiến trúc MAC

Ba kiến trúc RTL được triển khai để khảo sát ảnh hưởng
của pipeline đến tài nguyên phần cứng và hiệu năng.

| Architecture | RTL | Latency | II |
|---|---|---:|---:|
| P0 | [mac_parameterized.sv](../rtl/mac_parameterized.sv) | 1 cycle | 1 |
| P1 | [mac_pipeline.sv](../rtl/mac_pipeline.sv) | 2 cycles | 1 |
| P2 | [mac_pipeline2.sv](../rtl/mac_pipeline2.sv) | 3 cycles | 1 |

### Sơ đồ chức năng datapath

```mermaid
flowchart LR
    A[A, B] --> M[Signed multiplier]
    M --> S[Product rescale]
    S --> C[Addition and accumulator saturation]
    R[Accumulator register] --> B[Select zero or accumulator]
    B --> C
    CL[clear_acc] --> B
    C --> R
    C --> O[Output rescale and saturation]
    O --> Y[Output register Y]
```

Sơ đồ chức năng P0 được giản lược từ RTL. Giá trị accumulator kế tiếp (`acc_next`) được dùng đồng thời để cập nhật accumulator và tính đầu ra; không có thêm một chu kỳ riêng giữa hai thanh ghi này. `valid_in`, `valid_out` và reset được lược bỏ khỏi hình.

```mermaid
flowchart TD
    subgraph P0[P0 - 1 cycle]
        A0[Input] --> M0[Multiply and rescale] --> C0[Accumulate and output conversion] --> R0[Accumulator and output registers]
    end
    subgraph P1[P1 - 2 cycles]
        A1[Input] --> M1[Multiply and rescale] --> P11[Product register] --> C1[Accumulate and output conversion] --> R1[Accumulator and output registers]
    end
    subgraph P2[P2 - 3 cycles]
        A2[Input] --> I2[Input registers] --> M2[Multiply and rescale] --> P22[Product register] --> C2[Accumulate and output conversion] --> R2[Accumulator and output registers]
    end
```

Sơ đồ so sánh vị trí thanh ghi bổ sung; đường hồi tiếp accumulator như sơ đồ P0 được lược bỏ. Tín hiệu valid và clear được truyền đồng bộ qua các tầng pipeline tương ứng. P0 không có tầng pipeline bổ sung nhưng vẫn có thanh ghi accumulator và output.

### P0 – Parameterized MAC

Không bổ sung tầng pipeline trung gian.

Multiplier, rescale, accumulation và xử lý đầu ra
được thực hiện theo datapath cơ sở.

### P1 – MAC with one additional pipeline stage

Bổ sung thanh ghi lưu kết quả product đã rescale
trước accumulation.

### P2 – MAC with two additional pipeline stages

Bổ sung tầng thanh ghi đầu vào trước multiplication,
kết hợp với thanh ghi product trước accumulation.

Cả ba kiến trúc hỗ trợ:

- Parameterized input, accumulator và output widths.
- Parameterized fractional bits.
- Signed multiplication.
- Accumulation.
- Rounding và saturation.
- Reset, clear_acc, valid_in và valid_out.

Tổng số cấu hình khảo sát:

**5 bit-width configurations × 3 pipeline architectures = 15 configurations.**

## 6. Reference model và verification

### Reference arithmetic model

- [numeric_spec.py](../python/numeric_spec.py)
- [golden_model.py](../python/golden_model.py)
- [verify_results.py](../python/verify_results.py)

Floating-point reference model được sử dụng làm
tham chiếu để đánh giá sai số số học.

Fixed-point golden model mô phỏng quá trình lượng tử hóa,
nhân, rescale, tích lũy, rounding và xử lý overflow.

### Verification

- Self-checking SystemVerilog testbenches.
- RTL equivalence với Python golden model.
- Boundary verification.
- Streaming pipeline verification.
- ASIC mapped gate-level verification.

Các testbench chính:

- [mac_python_equivalence_tb.sv](../tb/mac_python_equivalence_tb.sv)
- [mac_pipeline_equivalence_tb.sv](../tb/mac_pipeline_equivalence_tb.sv)
- [mac_pipeline_stream_tb.sv](../tb/mac_pipeline_stream_tb.sv)
- [mac_pipeline2_stream_tb.sv](../tb/mac_pipeline2_stream_tb.sv)
- [mac_boundary_tb.sv](../tb/mac_boundary_tb.sv)

### Kết quả kiểm chứng

| Architecture | Configurations | Vectors/config | Result |
|---|---:|---:|---|
| P0 | 5 | 655 | PASS |
| P1 | 5 | 655 | PASS |
| P2 | 5 | 655 | PASS |

- RTL verification: 15/15 configurations PASS.
- ASIC gate-level verification: 15/15 configurations PASS.
- Không ghi nhận sai khác với expected results trong
  các bộ vector kiểm chứng tương ứng.

Verification vectors và kết quả mô phỏng được lưu
trong `vectors/` và `results/`.

## 7. Numerical error analysis

Các chỉ số đánh giá:

- Mean Absolute Error (MAE).
- Mean Squared Error (MSE).
- Root Mean Squared Error (RMSE).
- Maximum Absolute Error.

### Điều kiện thực nghiệm

| Tham số | Giá trị |
|---|---|
| Số mẫu | 1000 cặp vector A, B |
| Độ dài mỗi vector | 8 |
| Phân bố đầu vào | Uniform trong [-0.75, 0.75] |
| Random seed | 42 |
| Output | Q4.4 |

Các điều kiện trên áp dụng cho bit-width sweep và fractional-bit sweep. Mỗi mẫu đánh giá kết quả tích lũy cuối chuỗi so với floating-point reference. Cùng bộ dữ liệu được sử dụng cho các cấu hình trong mỗi khảo sát. Tổng trị tuyệt đối của 8 tích thực không vượt quá 4.5 trong miền dữ liệu này, giúp hạn chế ảnh hưởng của overflow. Các trường hợp overflow được khảo sát riêng.

Bộ 1000 mẫu đánh giá sai số khác với bộ 655 vector kiểm chứng RTL cho mỗi cấu hình. MAE là trung bình sai số tuyệt đối, MSE là trung bình bình phương sai số, RMSE là căn bậc hai của MSE và Max Error là sai số tuyệt đối lớn nhất.

### 7.1. Bit-width sweep

| Config | Input width | MAE | RMSE | Max Error |
|---|---:|---:|---:|---:|
| C1 | 6 | 0.099481 | 0.124487 | 0.447918 |
| C2 | 8 | 0.028077 | 0.035279 | 0.114582 |
| C3 | 10 | 0.016526 | 0.019580 | 0.049307 |
| C4 | 12 | 0.015649 | 0.018126 | 0.036253 |
| C5 | 16 | 0.015588 | 0.018021 | 0.031324 |

![Accuracy vs bit-width](../results/ppa_plots/accuracy_vs_bitwidth.png)

Kết quả cho thấy tăng bit-width làm giảm sai số số học.

Mức cải thiện độ chính xác giảm dần từ C3 đến C5
khi output vẫn được giữ cố định ở Q4.4.

Nguồn dữ liệu:
[bitwidth_sweep.csv](../results/bitwidth_sweep.csv).

### 7.2. Fractional-bit allocation

Input width được giữ cố định ở 8 bit,
accumulator width là 24 bit với 8 fractional bits.

| Config | Input format | Fractional bits | MAE | RMSE |
|---|---|---:|---:|---:|
| F1 | Q6.2 | 2 | 0.099481 | 0.124487 |
| F2 | Q5.3 | 3 | 0.050990 | 0.064005 |
| F3 | Q4.4 | 4 | 0.028077 | 0.035279 |
| F4 | Q3.5 | 5 | 0.019685 | 0.024173 |
| F5 | Q2.6 | 6 | 0.016755 | 0.019942 |

Tăng fractional bits cải thiện độ phân giải và giảm
sai số trong tập dữ liệu khảo sát, đồng thời làm giảm
phạm vi biểu diễn của input.

Nguồn dữ liệu:
[fractional_sweep.csv](../results/fractional_sweep.csv).

### 7.3. Rounding và truncation

| Rounding mode | MAE | RMSE | Max Error |
|---|---:|---:|---:|
| Truncate | 0.084635 | 0.100023 | 0.293219 |
| Nearest, ties away from zero | 0.028077 | 0.035279 | 0.114582 |

Rounding giảm MAE khoảng 66.83% so với truncation
trong tập dữ liệu thực nghiệm gồm 1000 mẫu.

Nguồn dữ liệu:
[rounding_sweep.csv](../results/rounding_sweep.csv).

### 7.4. Overflow và saturation

| Experiment | Mode | MAE | Max Error |
|---|---|---:|---:|
| Input overflow | Saturate | 1.020833 | 2.0625 |
| Input overflow | Wrap | 10.666667 | 16.0 |
| Accumulator overflow | Saturate | 0 | 0 |
| Accumulator overflow | Saturate each step | 73 | 73 |
| Accumulator overflow | Wrap | 0 | 0 |
| Output overflow | Saturate | 384.031250 | 384.0625 |
| Output overflow | Wrap | 392.000000 | 400.0 |

Saturation giới hạn giá trị tại biên biểu diễn
và hạn chế sai số do wrap-around trong các trường hợp
input/output overflow được khảo sát.

Saturation từng bước tại accumulator có thể làm mất
thông tin tích lũy khi xảy ra overflow. Vì vậy,
accumulator width cần được lựa chọn phù hợp.

Các thực nghiệm overflow là những trường hợp kiểm tra
biên có chủ đích, không đại diện cho mọi workload.

Nguồn dữ liệu:
[overflow_sweep.csv](../results/overflow_sweep.csv).

## 8. FPGA synthesis và timing

### 8.1. Khảo sát tham chiếu iCE40

Lattice iCE40 HX8K CT256, Yosys + nextpnr, clock mục tiêu 50 MHz. Ba cấu hình C1 đạt timing. Kết quả cũ được bảo toàn trong tài liệu lịch sử và [CSV iCE40](../results/fpga_ice40/fpga_ice40_summary.csv). LUT4 không tương đương trực tiếp với LE.

### 8.2. Khảo sát chính Cyclone IV E

Quartus Prime Lite 25.1, EP4CE22F17C6, clock 50 MHz (20 ns), I/O delay max 1 ns, min 0 ns cho khảo sát lõi. Các ràng buộc này là điều kiện thực nghiệm. Fmax lấy từ STA sau fitting tại Slow 85°C, không phải đo trên board.

| Config | LE | FF | Multiplier 9-bit | Fmax (MHz) | Timing 50 MHz |
| --- | --- | --- | --- | --- | --- |
| P0-C1 | 73 | 24 | 1 | 81.79 | PASS |
| P0-C2 | 183 | 28 | 1 | 58.85 | PASS |
| P0-C3 | 204 | 32 | 2 | 54.61 | PASS |
| P0-C4 | 223 | 36 | 2 | 55.21 | PASS |
| P0-C5 | 263 | 44 | 2 | 53.93 | PASS |
| P1-C1 | 80 | 38 | 1 | 116.71 | PASS |
| P1-C2 | 182 | 46 | 1 | 76.95 | PASS |
| P1-C3 | 202 | 54 | 2 | 72.93 | PASS |
| P1-C4 | 224 | 62 | 2 | 70.86 | PASS |
| P1-C5 | 281 | 78 | 2 | 67.49 | PASS |
| P2-C1 | 94 | 40 | 1 | 120.44 | PASS |
| P2-C2 | 200 | 48 | 1 | 74.31 | PASS |
| P2-C3 | 224 | 56 | 2 | 74.48 | PASS |
| P2-C4 | 249 | 64 | 2 | 66.23 | PASS |
| P2-C5 | 303 | 80 | 2 | 63.77 | PASS |

15/15 compilation và timing PASS. ModelSim: 15/15 PASS, 9825 checks, 0 errors. Pipeline tăng Fmax so với P0 ở cùng bit-width; P2 không luôn nhanh hơn P1.

Nguồn: [Quartus summary](../fpga/quartus/results/quartus_summary.csv), [reports](../fpga/quartus/reports/), [ModelSim](../fpga/modelsim/results/summary.csv).

## 9. DE0-Nano

Hai project sử dụng P1-C3 (input 10/6, product 20/12, accumulator 23/12, output 8/4).

Demo: KEY0 reset, KEY1 thực hiện phép MAC tiếp theo. Các cặp (0.5,0.5), (1,0.5), (0.5,0.5), (-0.5,1) cho kết quả tích lũy 0.25, 0.75, 1, 0.5; mã LED 4, 12, 16, 8.

Self-test: ROM 655 vector, FSM, MAC, comparator, counters và LED. LED0 running, LED1 PASS, LED2 FAIL, LED3 done. PASS dự kiến LED1 và LED3 sáng. FSM kiểm tra tuần tự, không đo throughput streaming.

Cả hai project đã có mô phỏng chức năng và SOF. Chưa xác nhận chạy trực tiếp hai project này trên board. Thực nghiệm vật lý chính thức sử dụng Streaming Benchmark và Unified Accuracy Verification (mục 17). Tài nguyên toàn hệ thống không tương đương tài nguyên lõi MAC.

Nguồn: [Demo](../fpga/de0_nano/demo/), [Self-test](../fpga/de0_nano/selftest/).

### 9.1. Hardware resource và timing

| Metric | MAC P1-C3 | Demo | Self-test |
|---|---:|---:|---:|
| Logic elements | 202 | 182 | 296 |
| Registers | 54 | 65 | 114 |
| Multiplier 9-bit elements | 2 | 1 | 2 |
| Memory bits | 0 | 0 | 18995 |
| Fmax Slow 85 C (MHz) | 72.93 | 75.10 | 71.61 |
| Fmax Slow 0 C (MHz) | 82.20 | 83.87 | 80.57 |
| Fitter status | PASS | PASS | PASS |
| SOF file | - | 688 KB | 688 KB |
| Physical board verification | - | NOT_TESTED | NOT_TESTED |

Fmax là kết quả STA sau fitting, không phải tần số đo trực tiếp trên board.

## 10. ASIC pre-layout

Giữ kết quả technology mapping SKY130 HD của 15 cấu hình làm tham chiếu. Standard-cell area không tương đương physical core area. Xem [PPA sơ bộ](../results/ppa_summary.csv) và tài liệu lịch sử.

## 11. ASIC physical design và post-layout

OpenLane 1.0.2, SKY130A, sky130_fd_sc_hd, clock 20 ns, core utilization target 40%, placement density target 0.45. Flow: synthesis, floorplan, placement, CTS, routing, extraction, GDSII và verification.

| Config | Core area (um²) | Power at 50 MHz (mW) | Estimated Fmax (MHz) | Multicorner 50 MHz | Antenna pins |
| --- | --- | --- | --- | --- | --- |
| P0-C1 | 11861.38 | 0.567 | 103.09 | PASS | 0 |
| P0-C2 | 21620.74 | 1.540 | 73.10 | FAIL | 1 |
| P0-C3 | 28547.38 | 2.780 | 68.97 | FAIL | 1 |
| P0-C4 | 37399.62 | 3.330 | 64.81 | FAIL | 1 |
| P0-C5 | 58796.39 | 5.580 | 65.49 | FAIL | 1 |
| P1-C1 | 10887.94 | 0.354 | 124.84 | PASS | 0 |
| P1-C2 | 18768.00 | 0.641 | 115.21 | PASS | 0 |
| P1-C3 | 25689.64 | 0.872 | 100.10 | PASS | 1 |
| P1-C4 | 32618.78 | 1.140 | 96.62 | PASS | 2 |
| P1-C5 | 53388.70 | 2.040 | 85.25 | FAIL | 3 |
| P2-C1 | 11861.38 | 0.338 | 185.53 | PASS | 0 |
| P2-C2 | 20234.41 | 0.597 | 125.00 | PASS | 0 |
| P2-C3 | 27552.68 | 0.724 | 116.41 | PASS | 1 |
| P2-C4 | 35223.78 | 0.935 | 121.80 | PASS | 1 |
| P2-C5 | 56168.87 | 1.610 | 115.07 | PASS | 5 |

15/15 GDSII và gate-level functional PASS (9825 checks, 0 errors). Typical timing 15/15 PASS, multicorner 10/15 PASS tại 50 MHz. Routing DRC, Magic DRC và LVS: 0 lỗi theo báo cáo. Antenna-free: 5/15 (P0-C1, P1-C1, P1-C2, P2-C1, P2-C2). Các cấu hình không đạt multicorner timing gồm P0-C2, P0-C3, P0-C4, P0-C5 và P1-C5. GDSII không đồng nghĩa với Sign-off. Fmax ước lượng bằng period sweep tại TT 25°C 1.8 V, I/O delay 4 ns; không phải multicorner signoff. Power ước lượng tại 50 MHz. Không có SDF timing simulation. CVC/ERC và KLayout DRC chưa xác nhận đầy đủ; chưa sẵn sàng tape-out.

Nguồn: [ASIC final summary](../asic_physical/evidence/summary/asic_postlayout_final_summary_all.csv), [evidence](../asic_physical/evidence/).

## 12. Tổng hợp kết quả cuối cùng

| Config | MAE | FPGA LE | FPGA Fmax (MHz) | ASIC core area (um²) | ASIC power (mW) | ASIC Fmax (MHz) |
| --- | --- | --- | --- | --- | --- | --- |
| P0-C1 | 0.099481 | 73 | 81.79 | 11861.38 | 0.567 | 103.09 |
| P0-C2 | 0.028077 | 183 | 58.85 | 21620.74 | 1.540 | 73.10 |
| P0-C3 | 0.016526 | 204 | 54.61 | 28547.38 | 2.780 | 68.97 |
| P0-C4 | 0.015649 | 223 | 55.21 | 37399.62 | 3.330 | 64.81 |
| P0-C5 | 0.015588 | 263 | 53.93 | 58796.39 | 5.580 | 65.49 |
| P1-C1 | 0.099481 | 80 | 116.71 | 10887.94 | 0.354 | 124.84 |
| P1-C2 | 0.028077 | 182 | 76.95 | 18768.00 | 0.641 | 115.21 |
| P1-C3 | 0.016526 | 202 | 72.93 | 25689.64 | 0.872 | 100.10 |
| P1-C4 | 0.015649 | 224 | 70.86 | 32618.78 | 1.140 | 96.62 |
| P1-C5 | 0.015588 | 281 | 67.49 | 53388.70 | 2.040 | 85.25 |
| P2-C1 | 0.099481 | 94 | 120.44 | 11861.38 | 0.338 | 185.53 |
| P2-C2 | 0.028077 | 200 | 74.31 | 20234.41 | 0.597 | 125.00 |
| P2-C3 | 0.016526 | 224 | 74.48 | 27552.68 | 0.724 | 116.41 |
| P2-C4 | 0.015649 | 249 | 66.23 | 35223.78 | 0.935 | 121.80 |
| P2-C5 | 0.015588 | 303 | 63.77 | 56168.87 | 1.610 | 115.07 |

Nguồn: [final_summary.csv](../results/final_summary.csv), 15 cấu hình, 59 trường. Tái tạo từ dữ liệu hiện có bằng `python3 python/build_final_summary.py`, sau đó chạy `python3 python/finalize_fpga_ppa.py` để bổ sung FPGA Power. Bảng trên chỉ trích các chỉ tiêu chính; FPGA Power được trình bày tại mục 18.

P0/P1/P2 có latency 1/2/3 chu kỳ (20/40/60 ns tại 50 MHz), II=1, throughput lý thuyết 50 MMAC/s khi timing đáp ứng và dữ liệu liên tục. Tăng bit-width giảm sai số nhưng tăng chi phí; lợi ích độ chính xác giảm dần từ C3 đến C5 với output Q4.4 cố định.

## 13. Pareto

Kết quả Pareto FPGA trước đây được lưu tại [quartus_pareto.csv](../fpga/quartus/results/quartus_pareto.csv). Kết quả chính thức cuối cùng sử dụng [pareto_summary.csv](../results/final_figures/pareto/pareto_summary.csv).

- FPGA: tối thiểu MAE và LE, tối đa Fmax; 10/15 cấu hình không bị chi phối. Khi bổ sung Total Thermal Power vào hàm mục tiêu, 13/15 cấu hình không bị chi phối; P2-C2 và P2-C4 bị chi phối. Kết quả phụ thuộc ước lượng công suất có Confidence Level: Low.
- ASIC post-layout: tối thiểu MAE, core area và power, tối đa Fmax ước lượng; 9/10 cấu hình khả thi không bị chi phối. Tập khả thi gồm các cấu hình đạt multicorner timing tại 50 MHz.
- P1-C3 là cấu hình đề xuất theo tiêu chí MAE <= 0.02, timing 50 MHz trên cả FPGA và ASIC, ưu tiên chi phí phần cứng.
- Các biểu đồ cuối cùng được lưu tại [final_figures](../results/final_figures/).

## 14. Đề xuất cấu hình

Tiêu chí khảo sát: MAE <= 0.02, functional PASS, FPGA và ASIC multicorner timing PASS tại 50 MHz. Ngưỡng MAE không phải yêu cầu bắt buộc của giảng viên.

Ứng viên: P1-C3, P1-C4, P2-C3, P2-C4, P2-C5.

P1-C3 có LE và core area nhỏ nhất trong nhóm, là phương án cân bằng. P2-C3 ưu tiên power ASIC thấp hơn; P2-C4 ưu tiên Fmax ASIC; P2-C5 ưu tiên MAE. Cả năm còn antenna violations. Đây không phải lựa chọn tối ưu cho mọi ứng dụng hoặc chứng nhận tape-out.

## 15. Repository và tái lập

Xem [README](../README.md), [reproduction guide](reproduction_guide.md) và [tài liệu lịch sử](experimental_history.md). Không cần chạy lại synthesis để tạo final_summary.csv. Fresh clone reproduction chưa xác nhận đầy đủ.

## 16. Giới hạn và công việc còn lại

Sai số phụ thuộc tập dữ liệu và output Q4.4 cố định. Chưa khảo sát riêng chi phí phần cứng theo rounding/overflow. FPGA Power là kết quả ước lượng, không phải đo điện trực tiếp. ASIC Power và Fmax là ước lượng; 5/15 cấu hình không đạt multicorner timing và 10/15 còn Antenna violation. Chưa xác nhận đầy đủ Sign-off và chưa chế tạo chip.

Thực nghiệm DE0-Nano đã hoàn thành trong phạm vi 7 cấu hình Functional Verification và 5 cấu hình Accuracy Verification thuộc P1. Các cấu hình chưa thử trực tiếp không được coi là FAIL. Công việc còn lại là hoàn thiện tài liệu, báo cáo và slide bảo vệ.

## 17. Thực nghiệm trên DE0-Nano

### 17.1. Mục tiêu thực nghiệm

Kiểm chứng khả năng triển khai MAC datapath trên
FPGA Cyclone IV E EP4CE22F17C6, sử dụng clock
50 MHz của board DE0-Nano.

Thực nghiệm tập trung vào:

- Tính đúng đắn của kết quả MAC.
- Ảnh hưởng của bit-width đến độ chính xác.
- Ảnh hưởng của pipeline đến latency và timing.
- Khả năng xử lý dữ liệu liên tục với II = 1.
- Khả năng kiểm chứng bằng phần cứng thực tế.

### 17.2. Kiến trúc benchmark

Hệ thống gồm ROM, MAC DUT, bộ điều khiển,
bộ so sánh kết quả, bộ đếm và LED trạng thái.

ROM cung cấp A, B, clear_acc và expected_y.

MAC DUT hỗ trợ ba kiến trúc P0, P1, P2
và năm cấu hình bit-width C1-C5.

SignalTap được sử dụng để quan sát dữ liệu,
tín hiệu valid, latency và initiation interval.

### 17.3. Mô phỏng Functional Verification

15 cấu hình benchmark đã vượt qua mô phỏng.

Mỗi cấu hình sử dụng 655 vector và thực hiện
3 lần chạy trong functional sweep.

| Metric | Result |
|---|---:|
| Configurations | 15 |
| Completed runs | 45 |
| Output vectors | 29475 |
| Testbench checks | 448560 |
| Errors | 0 |

### 17.4. Mô phỏng Accuracy Verification

Thực nghiệm sử dụng kiến trúc P1 với C1-C5.

Mỗi cấu hình gồm 10 batch, mỗi batch gồm
100 mẫu và 800 vector MAC.

Tổng cộng 50 batch, 40000 vector dữ liệu
và 5000 kết quả tích lũy cuối.

| Config | MAE | RMSE | Maximum error |
|---|---:|---:|---:|
| C1 | 0.09948110 | 0.12448749 | 0.44791830 |
| C2 | 0.02807671 | 0.03527891 | 0.11458170 |
| C3 | 0.01652622 | 0.01958046 | 0.04930690 |
| C4 | 0.01564879 | 0.01812609 | 0.03625339 |
| C5 | 0.01558777 | 0.01802058 | 0.03132426 |

50/50 batch simulation PASS.

Trong mô phỏng, 5000/5000 kết quả cuối khớp Golden Model.

### 17.5. Latency và throughput

| Architecture | Latency (cycles) | Latency at 50 MHz | II |
|---|---:|---:|---:|
| P0 | 1 | 20 ns | 1 |
| P1 | 2 | 40 ns | 1 |
| P2 | 3 | 60 ns | 1 |

Throughput lý thuyết tại 50 MHz và II = 1
là 50 MMAC/s trong trạng thái streaming ổn định.

Latency được xác định theo quy ước lấy mẫu
tín hiệu tại cạnh clock của testbench.

### 17.6. FPGA implementation

15/15 cấu hình benchmark đã hoàn thành
Quartus compilation.

14/15 cấu hình đáp ứng timing tại 50 MHz.

P0_C5 không đáp ứng timing:

- Fmax: 46.87 MHz.
- Setup slack: -1.334 ns.
- TNS: -8.555 ns.

Kết quả tài nguyên benchmark bao gồm cả ROM,
controller và monitoring logic, không sử dụng
thay thế kết quả tài nguyên MAC độc lập.

### 17.7. SignalTap và bộ file nạp

Trong giai đoạn chuẩn bị ban đầu, đã tạo 7 cấu hình functional SignalTap
và 50 accuracy SignalTap bitstream.

Bộ file chuẩn bị ban đầu gồm 122 SOF, bao gồm cả
các phiên bản không tích hợp SignalTap.

Bộ phân tích capture và tổng hợp kết quả
đã vượt qua self-test bằng dữ liệu tổng hợp.

### 17.8. Kết quả thực nghiệm vật lý

#### 17.8.1. Functional Verification

Board DE0-Nano sử dụng Clock danh định 50 MHz. Bảy cấu hình được lựa chọn gồm P0_C3, P1_C1–P1_C5 và P2_C3. Cách lựa chọn này cho phép so sánh pipeline tại C3 và bit-width trên P1.

Nạp SOF qua USB-Blaster/JTAG, reset bằng KEY0, kích hoạt SignalTap và bắt đầu kiểm thử bằng KEY1. ROM cung cấp A, B, clear_acc và expected_y. Comparator kiểm tra kết quả; LED 0x0A biểu thị PASS và DONE. Dữ liệu SignalTap được xuất CSV, chuẩn hóa và phân tích bằng Python để kiểm tra đầu vào, đầu ra, Latency và II. Tiêu chí PASS gồm đủ vector, không có lỗi dữ liệu hoặc timing và trạng thái hardware_pass được xác nhận.

| Chỉ tiêu | Kết quả |
|---|---:|
| Cấu hình | 7/7 PASS |
| Vector đầu vào và đầu ra (mỗi loại) | 4585 |
| Input Error | 0 |
| Output Error | 0 |
| Timing Error | 0 |
| II | 1 cycle |
| Latency P0/P1/P2 | 1/2/3 cycles |

Throughput suy ra từ II = 1 và Clock danh định 50 MHz là 50 MMAC/s trong trạng thái streaming ổn định. Không phải phép đo Fmax trên board.

#### 17.8.2. Unified Accuracy Verification

Hệ thống này thuộc thực nghiệm DE0-Nano, không phải kiến trúc MAC mới. Năm MAC core P1_C1–P1_C5 dùng chung RAM 800 × 41 bit có khả năng cập nhật qua JTAG. RAM sử dụng In-System Memory Content Editor với instance ACCV. In-System Sources and Probes (ACCT) cung cấp tín hiệu lựa chọn cấu hình, batch và start toggle. SignalTap thu dữ liệu phục vụ kiểm chứng.

| Bit RAM | Nội dung |
|---|---|
| 40 | clear_acc |
| 39:24 | A signed 16 bit |
| 23:8 | B signed 16 bit |
| 7:0 | expected_y signed 8 bit |

A và B được sign-extend khi đóng gói, sau đó chọn bit-width tương ứng với MAC core. Cấu hình được giữ ổn định trong mỗi lần chạy. Start Controller tạo khoảng chờ 5 giây để giải phóng JTAG và chuẩn bị SignalTap.

Quy trình tự động hóa bằng Python: chọn cấu hình và batch, cập nhật RAM, thực hiện Memory Readback và đối chiếu dữ liệu, kích hoạt kiểm thử, thu SignalTap capture, chuẩn hóa CSV, đối chiếu Golden Model và lưu kết quả. Mỗi cấu hình gồm 10 batch, mỗi batch có 100 chuỗi dài 8 phép MAC.

Hệ thống giảm số bitstream riêng biệt cần thiết cho Accuracy Verification từ 50 xuống 1 (98%). Không cần nạp lại bitstream giữa các batch khi kết nối hoạt động liên tục. Con số này không phải mức giảm thời gian chạy hoặc số lần nạp thực tế trong toàn bộ quá trình phát triển và khôi phục kết nối.

#### 17.8.3. Kết quả Accuracy Verification trên board

| Chỉ tiêu | Kết quả |
|---|---:|
| Cấu hình P1 | 5 |
| Batch | 50/50 PASS |
| Phép MAC kiểm thử | 40000 |
| Mẫu cuối chuỗi | 5000 |
| Mẫu khớp Fixed-point Golden Model | 5000/5000 |
| Golden Model Mismatch | 0 |
| Bit RAM được đối chiếu | 1640000 |
| Lỗi Memory Readback | 0 |

| Config | MAE | RMSE | Maximum Error |
|---|---:|---:|---:|
| C1 | 0.09948110 | 0.12448749 | 0.44791830 |
| C2 | 0.02807671 | 0.03527891 | 0.11458170 |
| C3 | 0.01652622 | 0.01958046 | 0.04930690 |
| C4 | 0.01564879 | 0.01812609 | 0.03625339 |
| C5 | 0.01558777 | 0.01802058 | 0.03132426 |

Các chỉ tiêu sai số tính lại từ dữ liệu FPGA khớp kết quả Python. Đối chiếu bit-exact với Fixed-point Golden Model xác nhận tính đúng chức năng; sai số so với Floating-point reference vẫn tồn tại do Quantization. Hai phép so sánh không đồng nhất.

Tổng cộng 44585 phép MAC được kiểm thử trong hai nội dung thực nghiệm. Hardware Final Acceptance: PASS. Tài nguyên của hệ thống kiểm thử không được dùng thay cho PPA của MAC core độc lập.

### 17.9. Bằng chứng thực nghiệm

- [Functional sweep](../fpga/de0_nano/benchmark/results/functional_sweep/)
- [Accuracy sweep](../fpga/de0_nano/benchmark/results/accuracy_sweep/)
- [Quartus benchmark](../fpga/de0_nano/benchmark/results/quartus_sweep/)
- [SignalTap reports](../fpga/de0_nano/benchmark/reports/)
- [Bitstream verification](../fpga/de0_nano/benchmark/results/bitstream_verification/)
- [Physical test](../fpga/de0_nano/benchmark/results/physical_test/)
- [Hardware guide](../fpga/de0_nano/benchmark/HARDWARE_TEST_GUIDE.md)

- [Unified Accuracy RTL](../fpga/de0_nano/unified_accuracy/rtl/)
- [Automation scripts](../fpga/de0_nano/unified_accuracy/scripts/)
- [Functional summary](../fpga/de0_nano/benchmark/results/physical_test/functional_summary.csv)
- [Accuracy summary](../fpga/de0_nano/unified_accuracy/results/physical/final_summary/hardware_accuracy_config_summary.csv)
- [Python-FPGA comparison](../fpga/de0_nano/unified_accuracy/results/physical/final_summary/python_fpga_accuracy_comparison.csv)
- [Hardware Final Acceptance](../fpga/de0_nano/unified_accuracy/results/physical/final_summary/hardware_final_acceptance.json)
- [Biểu đồ thực nghiệm](../fpga/de0_nano/unified_accuracy/results/physical/final_summary/plots/)

## 18. Đánh giá FPGA Power

- Công cụ: Quartus Prime 25.1std Lite Edition.
- Device: Cyclone IV E EP4CE22F17C6.
- Cấu hình: P0-P2, C1-C5 (15 cấu hình).
- Clock mục tiêu: 50 MHz.
- Phương pháp ước lượng: Vectorless Estimation.
- Default core and input I/O toggle rate: 12.5%.
- Ambient Temperature: 25°C.
- Junction Temperature: xác định tự động.
- Assembler: PASS 15/15.
- Power Analyzer: PASS 15/15.
- Confidence Level: Low đối với toàn bộ cấu hình.
- Không sử dụng Board Thermal Model.

### 18.1. Kết quả FPGA Power

- Total thermal power: 104.65-115.02 mW.
- Core dynamic power: 1.36-4.51 mW.
- Core static power: 77.43-77.47 mW.
- I/O thermal power: 25.83-34.47 mW.

### 18.2. Phân tích Pareto bổ sung

Phân tích bổ sung tối thiểu hóa MAE, Logic Elements và Total Thermal Power, đồng thời tối đa hóa Fmax. Cả 15 cấu hình đạt timing 50 MHz; 13/15 thuộc tập Pareto, P2-C2 và P2-C4 bị chi phối. Phân tích ba hàm mục tiêu trước đó vẫn được giữ lại.

### 18.3. Cấu hình đề xuất P1-C3

- MAE: 0.016526219274487042.
- RMSE: 0.01958046247826434.
- Maximum error: 0.04930690207828825.
- FPGA logic elements: 202.
- FPGA registers: 54.
- FPGA Fmax: 72.93 MHz.
- FPGA total thermal power: 112.32 mW.
- FPGA core dynamic power: 1.92 mW.
- FPGA core static power: 77.45 mW.
- FPGA I/O thermal power: 32.95 mW.
- ASIC estimated power at 50 MHz: 0.872 mW.
- ASIC estimated Fmax: 100.1001 MHz.
- ASIC core area: 25689.6384 um2.
- Latency: 2 cycles.
- Initiation interval: 1 cycle.
- Throughput at 50 MHz: 50 MMAC/s.
- FPGA timing at 50 MHz: PASS.
- ASIC multicorner timing at 50 MHz: PASS.

### 18.4. Nguồn dữ liệu

- results/final_summary.csv
- results/asic_ppa_summary.csv
- results/fpga_ppa_summary.csv
- results/fpga_ppa_pareto.csv
- results/recommended_config_summary.csv
- fpga/quartus/results/power/quartus_power_summary.csv

### 18.5. Giới hạn

FPGA Power là kết quả ước lượng sau fitting, không phải đo trực tiếp trên board. Vectorless Estimation có Confidence Level: Low do không cung cấp switching activity từ mô phỏng.

Total Thermal Power bao gồm công suất tĩnh của device và I/O Power; không được diễn giải là Core Dynamic Power riêng của MAC hoặc so sánh trực tiếp với ASIC Power như phép đo đã chuẩn hóa công nghệ.

Kết quả Pareto phụ thuộc giá trị công suất ước lượng và các hàm mục tiêu đã chọn. Thực nghiệm vật lý DE0-Nano đã hoàn thành theo phạm vi mục 17, nhưng không xác nhận công suất đo trực tiếp.
