> Tài liệu lưu trữ quá trình thực nghiệm. Một số bảng và nhận xét phản ánh các giai đoạn sơ bộ. Kết quả chính thức xem tại [README](../README.md).

# A9 – Thiết kế và tối ưu datapath Multiply-Accumulate fixed-point cho FPGA và ASIC

**English:** Design and Optimization of a Fixed-Point Multiply-Accumulate Datapath for FPGA and ASIC

## 1. Mục tiêu đề tài

Xây MAC datapath và khảo sát ảnh hưởng của bit-width/pipeline đến accuracy và hardware cost.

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
| FPGA | iCE40 HX8K, tổng hợp và place-and-route |
| ASIC | SKY130 HD: 15 cấu hình pre-layout và 6 cấu hình physical design, GDSII |
| Độ chính xác | MAE, MSE, RMSE, Max Error |
| Chi phí và hiệu năng | LUT4, FF, Carry, cell area, estimated power, Fmax, latency, II |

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
    T --> ASIC[ASIC mapping, gate-level verification, STA and power]
    E --> P[Accuracy and hardware cost comparison]
    FPGA --> P
    ASIC --> P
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
| nextpnr | FPGA place-and-route và timing analysis |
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

- Target: Lattice iCE40 HX8K.
- Package: CT256.
- Flow: Yosys + nextpnr.
- Target clock frequency: 50 MHz.

### Kết quả FPGA

| Architecture | Config | LUT4 | FF | Carry | Fmax (MHz) | Timing 50 MHz |
|---|---|---:|---:|---:|---:|---|
| P0 | C1 | 225 | 24 | 51 | 51.95 | PASS |
| P0 | C2 | 435 | 28 | 141 | 33.77 | FAIL |
| P0 | C3 | 580 | 32 | 169 | 29.15 | FAIL |
| P0 | C4 | 777 | 36 | 196 | 27.72 | FAIL |
| P0 | C5 | 1176 | 44 | 252 | 24.93 | FAIL |
| P1 | C1 | 189 | 38 | 61 | 66.08 | PASS |
| P1 | C2 | 388 | 46 | 156 | 40.50 | FAIL |
| P1 | C3 | 550 | 54 | 187 | 36.75 | FAIL |
| P1 | C4 | 708 | 62 | 219 | 30.59 | FAIL |
| P1 | C5 | 1110 | 78 | 282 | 28.72 | FAIL |
| P2 | C1 | 189 | 52 | 61 | 66.57 | PASS |
| P2 | C2 | 388 | 64 | 156 | 38.29 | FAIL |
| P2 | C3 | 541 | 76 | 187 | 34.45 | FAIL |
| P2 | C4 | 697 | 88 | 219 | 32.39 | FAIL |
| P2 | C5 | 1104 | 112 | 282 | 29.22 | FAIL |

![FPGA Fmax](../results/report_figures/fpga_fmax_vs_config.png)

P1 và P2 cải thiện Fmax so với P0 tại các cấu hình
bit-width đã khảo sát.

Tăng pipeline depth làm tăng số lượng flip-flops,
trong khi LUT4 và Fmax phụ thuộc vào cấu trúc datapath
và kết quả technology mapping.

Timing FAIL biểu thị thiết kế chưa đáp ứng ràng buộc
50 MHz, không phải lỗi kiểm chứng chức năng.

Kết quả chi tiết:
[fpga_ice40_summary.csv](../results/fpga_ice40/fpga_ice40_summary.csv).

## 9. ASIC synthesis, STA và Power (Pre-layout)

- Technology: SKY130 HD.
- Liberty corner: TT.
- Synthesis: Yosys technology mapping.
- Static timing analysis: OpenSTA.
- Target clock frequency: 50 MHz.

### 9.1. ASIC area và timing

| Architecture | Config | Cell count | FF | Area (um2) | Estimated Fmax (MHz) |
|---|---|---:|---:|---:|---:|
| P0 | C1 | 392 | 24 | 3404.52 | 176.37 |
| P0 | C2 | 724 | 28 | 5763.03 | 99.30 |
| P0 | C3 | 951 | 32 | 7647.33 | 82.30 |
| P0 | C4 | 1273 | 36 | 9964.56 | 76.63 |
| P0 | C5 | 2035 | 44 | 15172.05 | 72.05 |
| P1 | C1 | 371 | 38 | 2904.04 | 141.84 |
| P1 | C2 | 697 | 46 | 5154.94 | 83.68 |
| P1 | C3 | 947 | 54 | 6877.85 | 70.67 |
| P1 | C4 | 1255 | 62 | 8845.98 | 62.85 |
| P1 | C5 | 1955 | 78 | 13857.04 | 52.11 |
| P2 | C1 | 397 | 52 | 3294.41 | 144.30 |
| P2 | C2 | 741 | 64 | 5612.88 | 87.11 |
| P2 | C3 | 994 | 76 | 7483.43 | 74.74 |
| P2 | C4 | 1291 | 88 | 9519.13 | 66.05 |
| P2 | C5 | 2007 | 112 | 14742.89 | 50.43 |

![ASIC area](../results/report_figures/asic_area_vs_config.png)

ASIC mapped-netlist STA tại chu kỳ clock 20 ns:

- 15/15 configurations đáp ứng setup timing.
- Total Negative Slack (TNS) = 0.
- P1 có standard-cell area nhỏ nhất tại cả năm
  cấu hình bit-width.
- P0 có estimated register-to-register Fmax cao hơn
  P1 và P2 trong các cấu hình khảo sát.

ASIC area là tổng diện tích standard cells,
không phải diện tích physical core.

ASIC Fmax được ước tính từ register-to-register timing
trên mapped netlist, không phải signoff Fmax.

Nguồn dữ liệu:

- [ASIC synthesis summary](../results/asic_sky130_filtered/asic_sky130_summary.csv)
- [ASIC timing reports](../results/asic_sky130_filtered/timing/)

### 9.2. ASIC Power estimation

Công suất được ước tính bằng OpenSTA trên mapped netlist
với thông tin power từ SKY130 HD Liberty.

Điều kiện thực nghiệm:

| Parameter | Value |
|---|---|
| Clock frequency | 50 MHz |
| Data input activity | 0.1 |
| Data input duty | 0.5 |
| valid_in | Active |
| Reset | Inactive |
| Method | Vectorless pre-layout |

Các thành phần công suất:

- Internal power.
- Switching power.
- Leakage power.
- Total power.

### Kết quả Total Power

Đơn vị: mW.

| Config | P0 | P1 | P2 |
|---|---:|---:|---:|
| C1 | 0.387284 | 0.163406 | 0.172210 |
| C2 | 0.938721 | 0.356497 | 0.281139 |
| C3 | 1.278021 | 0.548259 | 0.419408 |
| C4 | 1.813159 | 0.669364 | 0.554990 |
| C5 | 2.733248 | 1.077934 | 0.836512 |

![ASIC Power vs bit-width](../results/ppa_plots/asic_power_vs_bitwidth.png)

Trong điều kiện switching activity và clock frequency
đã chọn, P1 và P2 có estimated total power thấp hơn P0.

P1 có công suất thấp nhất tại C1.
P2 có công suất thấp nhất tại C2–C5.

Kết quả là công suất ước tính trước physical implementation,
không phải công suất đo thực tế.

Nguồn dữ liệu:

- [ASIC Power summary](../results/asic_sky130_filtered/power/asic_power_summary.csv)
- [ASIC Power reports](../results/asic_sky130_filtered/power/)

## 10. PPA/Fmax/latency comparison (Pre-layout ASIC)

Bảng tổng hợp 15 cấu hình bao gồm:

- Numerical error: MAE, MSE, RMSE, Max Error.
- FPGA resources: LUT4, FF, Carry.
- FPGA Fmax và timing status.
- ASIC standard-cell count và area.
- ASIC estimated internal, switching, leakage và total power.
- ASIC setup slack và estimated register-to-register Fmax.
- Latency và initiation interval.

Bảng kết quả:
[ppa_summary.csv](../results/ppa_summary.csv).

### 10.1. Latency và throughput

| Architecture | Latency (cycles) | II (cycles) |
|---|---:|---:|
| P0 | 1 | 1 |
| P1 | 2 | 1 |
| P2 | 3 | 1 |

Throughput lý thuyết:

$$
Throughput = \frac{F_{clk}}{II}
$$

Latency theo thời gian:

$$
Latency = \frac{Latency_{cycles}}{F_{clk}}
$$

P1 và P2 tăng latency theo số chu kỳ nhưng vẫn duy trì
II = 1, cho phép tiếp nhận một bộ toán hạng mỗi chu kỳ
trong điều kiện streaming liên tục.

### 10.2. FPGA và ASIC comparison

![FPGA vs ASIC Fmax](../results/ppa_plots/fpga_vs_asic_fmax.png)

Kết quả khảo sát cho thấy hiệu quả của pipeline phụ thuộc
vào công nghệ triển khai và cấu trúc datapath.

Pipeline cải thiện Fmax trên FPGA iCE40 trong các cấu hình
khảo sát, nhưng không làm tăng estimated register-to-register
Fmax trên ASIC SKY130 HD so với P0.

FPGA Fmax và ASIC Fmax được xác định bằng các flow khác nhau,
do đó cần xem xét điều kiện thực nghiệm khi so sánh.

Cần lưu ý rằng vị trí thanh ghi khác nhau có thể làm đường nhân thuộc nhóm input-to-register ở P0/P1 nhưng thuộc nhóm register-to-register ở P2. Do đó, chỉ tiêu register-to-register Fmax chưa nhất thiết bao phủ cùng các đường dữ liệu giữa các kiến trúc. Cần rà soát các nhóm timing path trước khi kết luận nguyên nhân chênh lệch hoặc hiệu quả pipeline trên ASIC.

### 10.3. Accuracy và hardware cost

![ASIC area vs MAE](../results/ppa_plots/asic_area_vs_mae.png)

![ASIC power vs MAE](../results/ppa_plots/asic_power_vs_mae.png)

Tăng bit-width làm giảm numerical error nhưng đồng thời
làm tăng tài nguyên FPGA, ASIC area và estimated power.

Mức cải thiện sai số từ C3 đến C5 nhỏ hơn đáng kể
so với mức cải thiện từ C1 đến C3.

### 10.4. Pareto analysis

ASIC Pareto analysis sử dụng bốn tiêu chí:

- Minimize MAE.
- Minimize standard-cell area.
- Minimize estimated total power.
- Maximize estimated register-to-register Fmax.

Kết quả: 15/15 cấu hình không bị chi phối theo
bốn tiêu chí đã chọn.

![ASIC Pareto candidates](../results/ppa_plots/asic_pareto_candidates.png)

Biểu đồ biểu diễn hai trục area và Fmax của các ứng viên
được xác định bằng bốn tiêu chí Pareto.

Việc một cấu hình thuộc Pareto frontier không có nghĩa
cấu hình đó tối ưu đối với mọi mục tiêu thiết kế.

Với bộ tiêu chí hiện tại, Pareto không loại bỏ cấu hình nào trong 15 cấu hình. Việc chọn cấu hình cuối cùng cần thêm ràng buộc ứng dụng; kết quả cũng phụ thuộc vào phương pháp ước lượng timing và power.

Nguồn dữ liệu:
[asic_pareto_summary.csv](../results/asic_pareto_summary.csv).

## 11. Preliminary optimization recommendation

Các cấu hình được lựa chọn dựa trên sự đánh đổi giữa
độ chính xác, tài nguyên phần cứng, diện tích,
công suất và hiệu năng.

Với điều kiện khảo sát MAE <= 0.02,
có 9/15 cấu hình đáp ứng ngưỡng sai số.

| Objective | Configuration | Result |
|---|---|---:|
| Minimum ASIC area | P1-C3 | 6877.85 um2 |
| Minimum ASIC power | P2-C3 | 0.419408 mW |
| Maximum ASIC estimated Fmax | P0-C3 | 82.30 MHz |
| Maximum FPGA Fmax | P1-C3 | 36.75 MHz |
| Minimum latency cycles | P0-C3/C4/C5 | 1 cycle |
| Minimum MAE | P0/P1/P2-C5 | 0.015588 |

### So sánh các kiến trúc tại C3

| Metric | P0-C3 | P1-C3 | P2-C3 |
|---|---:|---:|---:|
| Input width (bit) | 10 | 10 | 10 |
| Input fractional bits | 6 | 6 | 6 |
| Accumulator width (bit) | 23 | 23 | 23 |
| MAE | 0.016526 | 0.016526 | 0.016526 |
| RMSE | 0.019580 | 0.019580 | 0.019580 |
| FPGA LUT4 | 580 | 550 | 541 |
| FPGA FF | 32 | 54 | 76 |
| FPGA Fmax (MHz) | 29.15 | 36.75 | 34.45 |
| ASIC area (um2) | 7647.33 | 6877.85 | 7483.43 |
| ASIC power (mW) | 1.278021 | 0.548259 | 0.419408 |
| ASIC estimated Fmax (MHz) | 82.30 | 70.67 | 74.74 |
| Latency (cycles) | 1 | 2 | 3 |
| II (cycles) | 1 | 1 | 1 |

P1-C3 là ứng viên cân bằng giữa độ chính xác,
ASIC area và FPGA Fmax trong nhóm cấu hình
đáp ứng MAE <= 0.02.

P2-C3 phù hợp với mục tiêu giảm estimated ASIC power.

P0-C3 phù hợp với mục tiêu giảm latency theo chu kỳ
và tăng estimated ASIC register-to-register Fmax.

Ngưỡng MAE <= 0.02 được sử dụng làm điều kiện khảo sát
lựa chọn cấu hình, không phải ràng buộc chính thức
của đề tài.

Việc lựa chọn kiến trúc phụ thuộc vào các yêu cầu
và ràng buộc cụ thể của ứng dụng.

P1-C3 đạt FPGA Fmax 36.75 MHz, chưa đáp ứng mục tiêu khảo sát 50 MHz. Nếu đồng thời yêu cầu MAE <= 0.02 và FPGA Fmax >= 50 MHz thì không có cấu hình nào trong ma trận hiện tại đáp ứng cả hai. Các đề xuất trên vì vậy là lựa chọn sơ bộ theo từng tiêu chí, không phải kết luận tối ưu chung.

Kết quả chi tiết:
[optimization_recommendation.csv](../results/optimization_recommendation.csv).

## 12. Cấu trúc dự án

```text
A9_MAC_Project/
├── python/
│   ├── numeric_spec.py
│   ├── golden_model.py
│   ├── verify_results.py
│   ├── generate_rtl_vectors.py
│   ├── error_analysis.py
│   ├── bitwidth_sweep.py
│   ├── fractional_sweep.py
│   ├── rounding_sweep.py
│   ├── overflow_sweep.py
│   ├── summarize_asic_power.py
│   ├── build_ppa_summary.py
│   ├── plot_ppa_pareto.py
│   └── select_optimal_config.py
├── rtl/
│   ├── mac_parameterized.sv
│   ├── mac_pipeline.sv
│   └── mac_pipeline2.sv
├── tb/
├── vectors/
├── scripts/
│   ├── run_fpga_ice40_sweep.sh
│   ├── run_asic_sky130_sweep.sh
│   ├── run_asic_p0_equivalence.sh
│   ├── run_asic_p1_equivalence.sh
│   ├── run_asic_p2_equivalence.sh
│   ├── run_asic_sta_sweep.sh
│   ├── run_asic_power_sweep.sh
│   └── sta/
├── asic_physical/
│   ├── designs/
│   ├── scripts/
│   └── evidence/
│       ├── layouts/
│       ├── netlists/
│       ├── reports/
│       ├── summary/
│       └── verification/
├── liberty/
├── results/
│   ├── fpga_ice40/
│   ├── asic_sky130_filtered/
│   │   ├── timing/
│   │   └── power/
│   ├── ppa_plots/
│   ├── report_figures/
│   ├── bitwidth_sweep.csv
│   ├── fractional_sweep.csv
│   ├── rounding_sweep.csv
│   ├── overflow_sweep.csv
│   ├── ppa_summary.csv
│   ├── asic_pareto_summary.csv
│   └── optimization_recommendation.csv
└── README.md
```

Sơ đồ trên thể hiện các thành phần chính của dự án.

## 13. Hướng dẫn tái lập thực nghiệm

Các lệnh được thực hiện từ thư mục gốc dự án.

### 13.1. Python environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install matplotlib
```

### 13.2. Reference model

```bash
python3 python/numeric_spec.py
python3 python/golden_model.py
python3 python/verify_results.py
```

### 13.3. Numerical error analysis

```bash
python3 python/error_analysis.py
python3 python/bitwidth_sweep.py
python3 python/fractional_sweep.py
python3 python/rounding_sweep.py
python3 python/overflow_sweep.py
```

### 13.4. FPGA synthesis và timing

Yêu cầu Yosys, nextpnr-ice40 và các công cụ
hỗ trợ FPGA iCE40.

```bash
bash scripts/run_fpga_ice40_sweep.sh
```

### 13.5. ASIC synthesis

Yêu cầu Yosys và SKY130 HD Liberty tương ứng.

```bash
bash scripts/run_asic_sky130_sweep.sh
```

### 13.6. ASIC gate-level verification

Yêu cầu mapped netlists, standard-cell simulation models
và verification vectors tương ứng.

```bash
bash scripts/run_asic_p0_equivalence.sh
bash scripts/run_asic_p1_equivalence.sh
bash scripts/run_asic_p2_equivalence.sh
```

### 13.7. ASIC static timing analysis

Yêu cầu Docker, OpenSTA, mapped netlists và Liberty.

```bash
bash scripts/run_asic_sta_sweep.sh
```

### 13.8. ASIC Power estimation

```bash
bash scripts/run_asic_power_sweep.sh
python3 python/summarize_asic_power.py
```

### 13.9. PPA, Pareto và optimization

```bash
python3 python/build_ppa_summary.py
python3 python/plot_ppa_pareto.py
python3 python/select_optimal_config.py
```

Các flow synthesis, verification, STA và Power cần
được cấu hình đúng thư viện công nghệ, công cụ,
đường dẫn và dữ liệu đầu vào tương ứng.

Các bảng tổng hợp và biểu đồ đã lưu trong `results/`
có thể được xem trực tiếp mà không cần chạy lại synthesis.

## 14. Giới hạn thực nghiệm

- Numerical error phụ thuộc vào tập dữ liệu,
  độ dài chuỗi MAC và fixed-point format.
- Output được giữ cố định ở Q4.4 trong các khảo sát
  bit-width và fractional bits.
- Rounding, truncation và saturation được so sánh
  về numerical error; chưa có đánh giá hardware cost
  riêng cho từng chế độ.
- FPGA Fmax được xác định từ kết quả place-and-route
  trên iCE40 HX8K.
- ASIC area và timing được đánh giá trên mapped netlist
  với SKY130 HD TT Liberty.
- ASIC Fmax là estimated register-to-register Fmax,
  chưa phải physical signoff Fmax.
- ASIC Power sử dụng vectorless switching activity
  giả định tại 50 MHz, chưa bao gồm đầy đủ ảnh hưởng
  của parasitics và physical implementation.
- Chưa đánh giá FPGA Power.
- P1-C3 chưa đáp ứng timing 50 MHz trên FPGA iCE40.
- Pareto và optimization recommendation phụ thuộc
  vào tập tiêu chí và ràng buộc thiết kế được lựa chọn.

## 15. Kết quả thực hiện

| Nội dung | Kết quả |
|---|---|
| Reference arithmetic model | Floating-point và fixed-point golden model |
| Parameterized RTL MAC | P0, P1 và P2 |
| Bit-width configurations | C1–C5 |
| Fractional-bit configurations | F1–F5 |
| Truncation, rounding, saturation | Numerical error analysis |
| Verification vectors | 655 vectors cho mỗi cấu hình kiểm chứng |
| RTL verification | 15/15 configurations PASS |
| ASIC gate-level verification | 15/15 configurations PASS |
| FPGA synthesis và timing | 15 configurations |
| ASIC synthesis và STA | 15 configurations |
| ASIC Power estimation | 15 configurations |
| ASIC Physical Design | 6 representative configurations |
| GDSII generation | 6/6 configurations |
| Post-layout functional verification | 3930 checks, 0 errors |
| Post-layout PPA/Fmax | 6 configurations |
| PPA/Fmax/latency comparison | Bảng tổng hợp 15 configurations |
| Pareto analysis | MAE, area, power và estimated Fmax |
| Optimization recommendation | Lựa chọn theo từng mục tiêu thiết kế |

Mã nguồn, testbench, verification vectors, synthesis reports,
timing reports, power reports, bảng số liệu và biểu đồ
được lưu trong các thư mục tương ứng của dự án.

### Đối chiếu tiến độ theo các mốc đề tài

| Mốc | Nội dung | Trạng thái hiện tại |
|---|---|---|
| Tuần 2 | Numeric specification | Đã có đặc tả và mô hình số học |
| Tuần 5 | MAC baseline | Đã có RTL và kiểm chứng |
| Tuần 8 | Parameter sweep | Đã có kết quả bit-width, fractional bits, pipeline và khảo sát số học |
| Tuần 11 | FPGA/ASIC metrics | Đã có kết quả tổng hợp, timing và ASIC power ước lượng |
| Tuần 15 | Optimization recommendation | Đã có đề xuất sơ bộ, cần rà soát và hoàn thiện |

### Nội dung tiếp tục thực hiện

- Rà soát điều kiện thực nghiệm và khả năng tái lập kết quả.
- Triển khai và kiểm chứng MAC trên board FPGA DE0-Nano.
- Hoàn thiện tiêu chí lựa chọn cấu hình và kết luận đánh đổi accuracy – hardware cost – performance.
- Hoàn thiện báo cáo đồ án, cơ sở lý thuyết và tài liệu tham khảo.

## 16. ASIC Physical Design và GDSII

### 16.1. Experimental setup

| Parameter | Value |
|---|---|
| Technology | SKY130A |
| Standard-cell library | sky130_fd_sc_hd |
| Flow | OpenLane 1.0.2 |
| Clock period | 20 ns |
| Clock frequency | 50 MHz |
| Core utilization target | 40% |
| Placement density target | 0.45 |
| Typical corner | TT, 25 C, 1.8 V |
| Input/output delay | 4 ns |

### 16.2. Experimental scope

ASIC synthesis và pre-layout evaluation được thực hiện
trên toàn bộ 15 cấu hình.

Physical Design được thực hiện trên 6 cấu hình đại diện:

- Pipeline sweep: P0-C2, P1-C2, P2-C2.
- Bit-width sweep: P1-C1, P1-C2, P1-C3, P1-C5.
- P1-C3: ứng viên khuyến nghị tối ưu sơ bộ.

### 16.3. RTL-to-GDSII flow

RTL synthesis, floorplan, placement, clock tree synthesis,
routing, parasitic extraction, GDSII generation,
physical verification và post-layout analysis.

### 16.4. GDSII deliverables

| Config | Layout |
|---|---|
| P0-C2 | [GDSII](../asic_physical/evidence/layouts/P0_C2/mac_parameterized.gds) |
| P1-C1 | [GDSII](../asic_physical/evidence/layouts/P1_C1/mac_pipeline.gds) |
| P1-C2 | [GDSII](../asic_physical/evidence/layouts/P1_C2/mac_pipeline.gds) |
| P1-C3 | [GDSII](../asic_physical/evidence/layouts/P1_C3/mac_pipeline.gds) |
| P1-C5 | [GDSII](../asic_physical/evidence/layouts/P1_C5/mac_pipeline.gds) |
| P2-C2 | [GDSII](../asic_physical/evidence/layouts/P2_C2/mac_pipeline2.gds) |

### 16.5. Post-layout PPA

| Config | MAE | Core area (um2) | Power (mW) | Estimated Fmax (MHz) | Latency (cycles) |
|---|---:|---:|---:|---:|---:|
| P0-C2 | 0.028077 | 21620.74 | 1.540 | 73.10 | 1 |
| P1-C1 | 0.099481 | 10887.94 | 0.354 | 124.84 | 2 |
| P1-C2 | 0.028077 | 18768.00 | 0.641 | 115.21 | 2 |
| P1-C3 | 0.016526 | 25689.64 | 0.872 | 100.10 | 2 |
| P1-C5 | 0.015588 | 53388.70 | 2.040 | 85.25 | 2 |
| P2-C2 | 0.028077 | 20234.41 | 0.597 | 125.00 | 3 |

Core area là diện tích vùng core vật lý,
khác với standard-cell area trước layout.

Power được ước tính tại 50 MHz, không phải
công suất đo thực tế hoặc công suất tại Fmax.

Fmax được ước tính bằng clock-period sweep trên
final netlist và SPEF tại TT corner, với I/O delay
cố định 4 ns và setup/hold slack không âm.


### 16.6. Latency and throughput

| Config | Minimum tested period (ns) | Latency (ns) | II | Throughput (MMAC/s) |
|---|---:|---:|---:|---:|
| P0-C2 | 13.68 | 13.68 | 1 | 73.10 |
| P1-C1 | 8.01 | 16.02 | 1 | 124.84 |
| P1-C2 | 8.68 | 17.36 | 1 | 115.21 |
| P1-C3 | 9.99 | 19.98 | 1 | 100.10 |
| P1-C5 | 11.73 | 23.46 | 1 | 85.25 |
| P2-C2 | 8.00 | 24.00 | 1 | 125.00 |

Các giá trị trên được tính tại Fmax ước tính
trong điều kiện streaming liên tục.

### 16.7. Post-layout functional verification

| Config | Checks | Errors | Result |
|---|---:|---:|---|
| P0-C2 | 655 | 0 | PASS |
| P1-C1 | 655 | 0 | PASS |
| P1-C2 | 655 | 0 | PASS |
| P1-C3 | 655 | 0 | PASS |
| P1-C5 | 655 | 0 | PASS |
| P2-C2 | 655 | 0 | PASS |
| Total | 3930 | 0 | PASS |

Kiểm chứng sử dụng final gate-level netlist,
SKY130 simulation models và golden model vectors.

Đây là functional simulation, không phải
SDF-annotated timing simulation.

### 16.8. Physical verification

| Config | Magic DRC errors | LVS errors | Antenna pin violations | TT timing 50 MHz | Multi-corner timing 50 MHz |
|---|---:|---:|---:|---|---|
| P0-C2 | 0 | 0 | 1 | PASS | FAIL |
| P1-C1 | 0 | 0 | 0 | PASS | PASS |
| P1-C2 | 0 | 0 | 0 | PASS | PASS |
| P1-C3 | 0 | 0 | 1 | PASS | PASS |
| P1-C5 | 0 | 0 | 3 | PASS | FAIL |
| P2-C2 | 0 | 0 | 0 | PASS | PASS |

CVC/ERC và KLayout DRC chưa được xác nhận hoàn tất.

Fmax tại TT corner không phải multi-corner signoff Fmax.

Kết quả phục vụ nghiên cứu, không phải chứng nhận
thiết kế đủ điều kiện tapeout.

### 16.9. Experimental findings

Tại C2, pipeline cải thiện estimated post-layout Fmax
nhưng làm tăng latency theo số chu kỳ.

Với kiến trúc P1, tăng bit-width giúp giảm numerical
error nhưng tăng core area và estimated power.

P1-C3 là ứng viên cân bằng giữa accuracy và hardware
cost trong phạm vi khảo sát.

Chưa thể khẳng định tối ưu toàn cục ở cấp post-layout
do chỉ triển khai 6 trong tổng số 15 cấu hình.

### 16.10. Experimental evidence

- [Final PPA summary](../asic_physical/evidence/summary/preliminary/asic_postlayout_final_summary.csv)
- [GDSII layouts](../asic_physical/evidence/layouts/)
- [Final netlists](../asic_physical/evidence/netlists/)
- [Physical reports](../asic_physical/evidence/reports/)
- [Verification logs](../asic_physical/evidence/verification/)
- [Fmax logs](../asic_physical/evidence/verification/fmax/)
- [Design configurations](../asic_physical/designs/)
- [Experiment scripts](../asic_physical/scripts/)

OpenLane runs, PDK và dữ liệu trung gian được lưu
riêng tại máy thực nghiệm.

Để tái lập flow cần cài đặt OpenLane, SKY130 PDK
và cấu hình các đường dẫn môi trường tương ứng.

## 17. Final ASIC Physical Design Results (15 Configurations)

The ASIC physical design evaluation covers all 15 MAC
configurations (P0-P2, C1-C5).

### 17.1. Final verification results

| Metric | Result |
|---|---:|
| ASIC physical design | 15/15 |
| GDSII generation | 15/15 |
| Post-layout functional verification | 15/15 PASS |
| Total output checks | 9825 |
| Functional errors | 0 |
| Post-layout Fmax evaluation | 15/15 |
| Typical timing at 50 MHz | 15/15 PASS |
| Multicorner timing at 50 MHz | 10/15 PASS |
| Routing DRC errors | 0 for all configurations |
| Magic DRC errors | 0 for all configurations |
| LVS errors | 0 for all configurations |
| Antenna-free configurations | 5/15 |

### 17.2. Final result files

- [Post-layout PPA summary](../asic_physical/evidence/summary/asic_postlayout_summary_all.csv)
- [Final PPA and Fmax summary](../asic_physical/evidence/summary/asic_postlayout_final_summary_all.csv)
- [Optimization recommendation](../asic_physical/evidence/summary/asic_postlayout_recommendation.csv)
- [GDSII layouts](../asic_physical/evidence/layouts/)
- [Gate-level netlists](../asic_physical/evidence/netlists/)
- [Physical design reports](../asic_physical/evidence/reports/)
- [Functional verification logs](../asic_physical/evidence/verification/)
- [Post-layout Fmax logs](../asic_physical/evidence/verification/fmax/)

### 17.3. Optimization recommendation

The experimental selection criteria are MAE <= 0.02,
functional verification PASS, and multicorner timing
PASS at 50 MHz.

Five configurations satisfy these conditions.

| Criterion | Configuration | Result |
|---|---|---:|
| Minimum core area | P1_C3 | 25689.64 um2 |
| Minimum power | P2_C3 | 0.724 mW |
| Maximum estimated Fmax | P2_C4 | 121.80 MHz |
| Minimum latency at estimated Fmax | P1_C3 | 19.98 ns |
| Minimum MAE | P2_C5 | 0.015588 |

P1_C3 is recommended as a balanced configuration,
prioritizing accuracy, core area, and latency.

P2_C3 is an alternative when power and throughput
are prioritized at the same numerical accuracy.

### 17.4. Evaluation limitations

- ASIC technology: SKY130.
- Nominal implementation frequency: 50 MHz.
- Reported area represents physical core area.
- Reported power is estimated at 50 MHz.
- Fmax is estimated using post-layout STA at
  the TT corner with fixed 4 ns I/O delays.
- Post-layout functional simulation does not
  include SDF timing annotation.
- Five configurations fail multicorner timing
  at 50 MHz.
- Ten configurations retain antenna violations.
- The MAE threshold is an experimental selection criterion.
- These layouts are academic evaluation products,
  not tape-out-ready designs.

### 17.5. Complete local deliverables

Archive: A9_ASIC_Deliverables_15Configs.tar.gz

The archive contains all 15 configurations,
physical design outputs, reports, verification logs,
and experiment scripts.

The complete archive is stored locally and is not
included in the Git repository.

SHA256:

de1c9df19376bb4ce6502d4d47203bbfb900b6f5cbfadb23551670ffbd6fa1f7

## 18. Hoàn thiện FPGA Implementation và Power Sweep (tháng 12/2026)

Các kết quả iCE40 tại mục 8 được giữ làm kết quả tham chiếu lịch sử. Nền tảng FPGA chính thức được chuyển sang Cyclone IV E EP4CE22F17C6 trên DE0-Nano, sử dụng Quartus Prime Lite 25.1std.

### 18.1. FPGA Performance và Area

Khảo sát MAC core độc lập trên toàn bộ 15 cấu hình P0–P2 × C1–C5, với target clock 50 MHz. Cả 15 cấu hình hoàn thành compilation và đáp ứng timing tại tần số mục tiêu.

| Config | LE | Registers | 9-bit multiplier elements | Fmax (MHz) |
|---|---:|---:|---:|---:|
| P0_C1 | 73 | 24 | 1 | 81.79 |
| P0_C2 | 183 | 28 | 1 | 58.85 |
| P0_C3 | 204 | 32 | 2 | 54.61 |
| P0_C4 | 223 | 36 | 2 | 55.21 |
| P0_C5 | 263 | 44 | 2 | 53.93 |
| P1_C1 | 80 | 38 | 1 | 116.71 |
| P1_C2 | 182 | 46 | 1 | 76.95 |
| P1_C3 | 202 | 54 | 2 | 72.93 |
| P1_C4 | 224 | 62 | 2 | 70.86 |
| P1_C5 | 281 | 78 | 2 | 67.49 |
| P2_C1 | 94 | 40 | 1 | 120.44 |
| P2_C2 | 200 | 48 | 1 | 74.31 |
| P2_C3 | 224 | 56 | 2 | 74.48 |
| P2_C4 | 249 | 64 | 2 | 66.23 |
| P2_C5 | 303 | 80 | 2 | 63.77 |

### 18.2. FPGA Power

Assembler và Power Analyzer hoàn thành 15/15 cấu hình. Điều kiện ước lượng: clock 50 MHz, vectorless, core và input I/O toggle rate mặc định 12.5%, ambient temperature 25°C, junction temperature tự động, confidence Low, không có board thermal model.

- Total thermal power: 104.65–115.02 mW.
- Core dynamic power: 1.36–4.51 mW.
- Core static power: 77.43–77.47 mW.
- P1_C3: total thermal power 112.32 mW, core dynamic 1.92 mW, core static 77.45 mW, I/O thermal power 32.95 mW.

Đây là kết quả ước lượng bằng công cụ, không phải công suất đo trực tiếp trên board. Không so sánh trực tiếp FPGA total thermal power với ASIC estimated power như hai phép đo cùng điều kiện.

Nguồn: [FPGA Performance và Area](../results/fpga_performance_area.csv), [FPGA Power](../fpga/quartus/results/power/quartus_power_summary.csv), [FPGA PPA](../results/fpga_ppa_summary.csv).

## 19. Hoàn thiện ASIC Physical Verification

Kết quả chính thức mở rộng phạm vi Physical Design từ 6 cấu hình đại diện lên toàn bộ 15 cấu hình, như đã ghi tại mục 17. Post-layout functional simulation đạt 9825 checks, 0 errors; không sử dụng SDF timing annotation.

| Config | Multicorner timing 50 MHz | Antenna pin violations |
|---|---|---:|
| P0_C1 | PASS | 0 |
| P0_C2 | FAIL | 1 |
| P0_C3 | FAIL | 1 |
| P0_C4 | FAIL | 1 |
| P0_C5 | FAIL | 1 |
| P1_C1 | PASS | 0 |
| P1_C2 | PASS | 0 |
| P1_C3 | PASS | 1 |
| P1_C4 | PASS | 2 |
| P1_C5 | FAIL | 3 |
| P2_C1 | PASS | 0 |
| P2_C2 | PASS | 0 |
| P2_C3 | PASS | 1 |
| P2_C4 | PASS | 1 |
| P2_C5 | PASS | 5 |

Routing DRC, Magic DRC và LVS ghi nhận 0 lỗi cho cả 15 cấu hình. Typical timing đạt 15/15; multicorner timing đạt 10/15; antenna-clean đạt 5/15. CVC/ERC và KLayout DRC chưa được xác nhận đầy đủ. Có GDSII không đồng nghĩa đã hoàn thành sign-off.

ASIC Fmax là giá trị ước lượng bằng clock-period sweep tại TT, 25°C, 1.8 V, I/O delay 4 ns; power được ước lượng tại 50 MHz. Core area khác với standard-cell area ở giai đoạn Pre-layout.

Nguồn: [ASIC PPA](../results/asic_ppa_summary.csv), [Post-layout final summary](../asic_physical/evidence/summary/asic_postlayout_final_summary_all.csv).

## 20. Chuẩn bị thực nghiệm DE0-Nano

### 20.1. Streaming Benchmark

Xây dựng hệ thống kiểm thử tích hợp MAC core, bộ dữ liệu kiểm thử, bộ điều khiển, bộ đếm và tín hiệu quan sát SignalTap. Mô phỏng trước khi nạp board đạt 15 cấu hình × 3 lần chạy, tổng cộng 45 lần chạy, 29475 kết quả đầu ra và 448560 checks, không ghi nhận lỗi.

Benchmark compilation đạt 15/15; timing đạt 14/15 tại 50 MHz. Riêng P0_C5 có Fmax 46.87 MHz, setup slack -1.334 ns và TNS -8.555 ns. Đây là kết quả của hệ thống Benchmark, không phải MAC core độc lập tại mục 18.

### 20.2. Chuẩn bị Bitstream

Giai đoạn chuẩn bị ban đầu có 122 file SOF: 15 Functional, 50 Accuracy, 7 Functional tích hợp SignalTap và 50 Accuracy tích hợp SignalTap. Các file này được giữ làm bằng chứng lịch sử. Hệ thống Unified Accuracy phát triển sau đó thay thế nhu cầu sử dụng 50 Accuracy Bitstream riêng trong quy trình kiểm thử chính thức.

Nguồn: [Hardware Test Guide](../fpga/de0_nano/benchmark/HARDWARE_TEST_GUIDE.md).

## 21. Thực nghiệm vật lý trên DE0-Nano (hoàn thành ngày 16/12/2026)

### 21.1. Functional Verification

Thực nghiệm tại clock danh định 50 MHz trên 7 cấu hình: P0_C3, P1_C1–P1_C5 và P2_C3. Nhóm C3 khảo sát ảnh hưởng Pipeline; nhóm P1 khảo sát ảnh hưởng Bit-width.

Mỗi cấu hình sử dụng 655 vector, nạp SOF qua USB-Blaster/JTAG, reset và khởi động bằng nút nhấn, quan sát LED và thu SignalTap capture. Dữ liệu capture được chuẩn hóa và đối chiếu với Fixed-point Golden Model, đồng thời kiểm tra số lượng dữ liệu, Latency và II.

| Chỉ tiêu | Kết quả |
|---|---:|
| Cấu hình kiểm thử vật lý | 7/7 PASS |
| Input vectors | 4585 |
| Output checks | 4585 |
| Input errors | 0 |
| Output errors | 0 |
| Timing errors trong capture | 0 |
| II | 1 cycle |

Latency P0/P1/P2 lần lượt là 1/2/3 cycles, tương ứng 20/40/60 ns tại clock danh định 50 MHz. Throughput trong điều kiện streaming liên tục là 50 MMAC/s. Tám cấu hình còn lại không thuộc tập Functional Verification vật lý đã chọn, không được coi là FAIL.

Nguồn: [Functional summary](../fpga/de0_nano/benchmark/results/physical_test/functional_summary.csv).

### 21.2. Phát triển Unified Accuracy Verification

Unified Accuracy là hệ thống phục vụ thực nghiệm DE0-Nano, không phải kiến trúc MAC thứ tư. Hệ thống tích hợp năm MAC core P1_C1–P1_C5, RAM có thể cập nhật qua JTAG, ISSP để điều khiển và SignalTap để thu dữ liệu.

RAM có 800 word × 41 bit; mỗi word gồm clear_acc (1 bit), A (16 bit), B (16 bit) và expected output (8 bit). Bộ chọn cấu hình đưa dữ liệu tới MAC core tương ứng. Python automation thực hiện cập nhật RAM, đọc lại đối chiếu, điều khiển bắt đầu, thu capture, chuẩn hóa và phân tích kết quả.

Một Unified Bitstream hỗ trợ toàn bộ 50 batch, giảm số Bitstream riêng cần thiết từ 50 xuống 1 (98%). Đây là mức giảm số file cần dùng, không phải mức giảm thời gian thực nghiệm. Trong quá trình phát triển và khôi phục kết nối vẫn có các lần nạp lại Bitstream.

### 21.3. Kết quả Unified Accuracy Verification

Mỗi cấu hình có 10 batch; mỗi batch gồm 100 chuỗi MAC, mỗi chuỗi 8 vector. Tổng cộng 50 batch, 40000 vector và 5000 kết quả tích lũy cuối chuỗi.

| Chỉ tiêu | Kết quả |
|---|---:|
| Cấu hình P1 | 5/5 PASS |
| Batch | 50/50 PASS |
| MAC vector operations | 40000 |
| Final samples | 5000 |
| Bit-exact matches với Golden Model | 5000/5000 |
| Golden Model mismatches | 0 |
| RAM bits đối chiếu | 1640000 |
| RAM readback errors | 0 |
| Evidence hashes kiểm tra | 150 |

| Config | MAE | RMSE | Max Error |
|---|---:|---:|---:|
| C1 | 0.099481 | 0.124487 | 0.447918 |
| C2 | 0.028077 | 0.035279 | 0.114582 |
| C3 | 0.016526 | 0.019580 | 0.049307 |
| C4 | 0.015649 | 0.018126 | 0.036253 |
| C5 | 0.015588 | 0.018021 | 0.031324 |

Các chỉ số sai số được tính so với Floating-point Reference; kết quả từ board khớp các chỉ số tính lại bằng Python trên cùng tập dữ liệu. Bit-exact equivalence với Fixed-point Golden Model không có nghĩa sai số so với Floating-point Reference bằng 0.

Tổng thời gian ghi nhận cho 50 batch là 603.571 s (gồm batch đầu 12.107 s và 49 batch còn lại 591.464 s). Không dùng giá trị này làm thời gian xử lý riêng của MAC core.

### 21.4. Tổng kết và bằng chứng

Hai nội dung thực nghiệm vật lý có tổng cộng 44585 MAC vector operations. Hardware Final Acceptance: PASS. Tài nguyên hệ thống kiểm thử không thay thế PPA của MAC core độc lập. Thực nghiệm không đo trực tiếp Power hoặc Fmax cực đại trên board.

- [Hardware Verification Report](../fpga/de0_nano/unified_accuracy/docs/HARDWARE_VERIFICATION_REPORT.md)
- [Hardware final acceptance](../fpga/de0_nano/unified_accuracy/results/physical/final_summary/hardware_final_acceptance.json)
- [Accuracy configuration summary](../fpga/de0_nano/unified_accuracy/results/physical/final_summary/hardware_accuracy_config_summary.csv)
- [Python–FPGA comparison](../fpga/de0_nano/unified_accuracy/results/physical/final_summary/python_fpga_accuracy_comparison.csv)
- [Evidence manifest](../fpga/de0_nano/unified_accuracy/results/physical/final_summary/accuracy_evidence_manifest.csv)
- [Hardware figures](../fpga/de0_nano/unified_accuracy/results/physical/final_summary/plots/)

## 22. Tổng hợp kết quả và lựa chọn cấu hình cuối cùng

### 22.1. Final Summary và Pareto

Bảng final_summary.csv được hoàn thiện với 15 cấu hình và 59 trường dữ liệu. Quy trình tổng hợp sử dụng build_final_summary.py rồi finalize_fpga_ppa.py theo đúng thứ tự.

Pareto chính thức trên FPGA sử dụng ba mục tiêu: minimize MAE, minimize LE và maximize Fmax. Trong 15 cấu hình đáp ứng compilation và timing 50 MHz, có 10 cấu hình không bị chi phối. Khảo sát bổ sung thêm minimize total thermal power có 13/15 cấu hình không bị chi phối; cần lưu ý confidence Low của Power Analyzer.

Pareto ASIC Post-layout sử dụng bốn mục tiêu: minimize MAE, minimize core area, minimize power và maximize estimated Fmax. Trong 10 cấu hình đáp ứng functional verification và multicorner timing 50 MHz, có 9 cấu hình không bị chi phối. Antenna và Latency không phải mục tiêu hoặc điều kiện lọc của các phân tích Pareto này.

Nguồn: [Final summary](../results/final_summary.csv), [Pareto summary](../results/final_figures/pareto/pareto_summary.csv), [FPGA Pareto bổ sung](../results/fpga_ppa_pareto.csv).

### 22.2. Cấu hình đề xuất

Áp dụng MAE <= 0.02, functional simulation PASS, FPGA timing 50 MHz PASS và ASIC multicorner timing 50 MHz PASS, thu được năm ứng viên: P1_C3, P1_C4, P2_C3, P2_C4, P2_C5. Ngưỡng MAE là tiêu chí thực nghiệm, không phải yêu cầu bắt buộc của đề tài.

P1_C3 được đề xuất theo ưu tiên giảm ASIC core area trong nhóm ứng viên, đồng thời có FPGA LE thấp nhất trong nhóm và Latency 2 cycles.

| Metric | P1_C3 | P2_C3 |
|---|---:|---:|
| MAE | 0.016526 | 0.016526 |
| FPGA LE | 202 | 224 |
| FPGA Fmax (MHz) | 72.93 | 74.48 |
| ASIC core area (um2) | 25689.64 | 27552.68 |
| ASIC power tại 50 MHz (mW) | 0.872 | 0.724 |
| ASIC estimated Fmax (MHz) | 100.10 | 116.41 |
| Latency (cycles) | 2 | 3 |
| II (cycles) | 1 | 1 |

P2_C3 là lựa chọn thay thế khi ưu tiên ASIC power và estimated Fmax. P2_C4 có ASIC estimated Fmax cao nhất trong nhóm; P2_C5 có MAE thấp nhất. Cả năm ứng viên còn Antenna violations; P1_C3 có một Antenna pin violation. Nếu bổ sung điều kiện antenna-clean, không còn ứng viên nào thỏa toàn bộ tiêu chí trên. Không kết luận P1_C3 tối ưu tuyệt đối hoặc đủ điều kiện tape-out.

## 23. Tổng kết giai đoạn kỹ thuật và hoàn thiện tài liệu

Tại thời điểm hoàn thành thực nghiệm ngày 16/12/2026, các nội dung thiết kế, kiểm chứng, khảo sát số học, FPGA/ASIC PPA, Physical Verification, thực nghiệm DE0-Nano, Pareto và lựa chọn cấu hình đã có kết quả trong phạm vi nghiên cứu.

Mã nguồn và bằng chứng kỹ thuật được đồng bộ tại commit `0a26a6c5ae82e3e1c1522c4a43b198d59d7894bc` (Complete DE0-Nano functional and unified accuracy verification).

Giai đoạn tiếp theo tập trung chuẩn hóa README, Experimental Details, Reproduction Guide, Experimental History và Hardware Verification Report; sau đó hoàn thiện báo cáo đồ án và slide bảo vệ. Chưa xác nhận tái lập toàn bộ flow từ Fresh Clone, chưa chế tạo chip và chưa đo trực tiếp công suất phần cứng. Các giới hạn này cần được trình bày trong báo cáo cuối cùng.

Các mục 1–17 được giữ nguyên như hồ sơ lịch sử. Khi có khác biệt về phạm vi, trạng thái hoặc số liệu giữa các giai đoạn, sử dụng các kết quả chính thức ở mục 18–23 và [README](../README.md), [Experimental Details](experimental_details.md). Hướng dẫn vận hành hiện hành xem [Reproduction Guide](reproduction_guide.md). Giá trị SHA256 của archive ASIC ghi ở mục 17.5 được bảo toàn theo lịch sử nhưng cần đối chiếu trực tiếp với archive trước khi sử dụng làm bằng chứng toàn vẹn.
