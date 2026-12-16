# A9 MAC Datapath – Báo cáo thực nghiệm trên DE0-Nano

## 1. Mục tiêu

Kiểm chứng tính đúng chức năng, độ chính xác số học, Latency và Initiation Interval (II) của Fixed-point MAC Datapath trên board FPGA thực tế. Thực nghiệm gồm hai nội dung: Functional Verification và Unified Accuracy Verification. Kết quả được đối chiếu với Python Golden Model.

## 2. Nền tảng và điều kiện thực nghiệm

| Thông số | Giá trị |
|---|---|
| Board | Terasic DE0-Nano |
| FPGA | Cyclone IV E EP4CE22F17C6 |
| Clock danh định | 50 MHz |
| Clock period | 20 ns |
| Công cụ | Quartus Prime Lite 25.1std |
| Giao tiếp nạp | USB-Blaster JTAG |
| Thu thập dữ liệu | SignalTap Logic Analyzer |
| Mô hình tham chiếu chức năng | Python Fixed-point Golden Model |
| Định dạng output | Signed Q4.4 |

## 3. Functional Verification

### 3.1. Phạm vi lựa chọn cấu hình

Bảy cấu hình đại diện được kiểm thử: P0_C3, P1_C1, P1_C2, P1_C3, P1_C4, P1_C5 và P2_C3. Nhóm P0_C3, P1_C3, P2_C3 dùng để khảo sát ảnh hưởng của Pipeline khi giữ nguyên cấu hình số học C3. Nhóm P1_C1–P1_C5 dùng để khảo sát các Bit-width khác nhau trên cùng kiến trúc P1.

### 3.2. Phương pháp kiểm thử

Nạp file SOF tương ứng vào FPGA qua USB-Blaster JTAG. Sử dụng bộ vector kiểm thử chứa toán hạng, tín hiệu điều khiển và mã output mong đợi từ Golden Model. Reset hệ thống bằng KEY0, chuẩn bị SignalTap và bắt đầu kiểm thử bằng KEY1. Thu thập dữ liệu input, output và tín hiệu valid để kiểm tra số lượng vector, giá trị dữ liệu và Timing. LED 0x0A biểu thị trạng thái hoàn thành và PASS của Benchmark.

Tiêu chí PASS gồm đủ 655 vector input và 655 output cho mỗi cấu hình, không có Input Error, Output Error hoặc Timing Error, Latency đúng theo kiến trúc, II bằng 1 và trạng thái Hardware PASS được xác nhận. LED chỉ là chỉ báo trạng thái; kết luận còn dựa trên dữ liệu SignalTap và kết quả phân tích.

### 3.3. Kết quả

| Cấu hình | Input vectors | Output checks | Latency (cycles) | II (cycles) | Kết quả |
|---|---:|---:|---:|---:|---|
| P0_C3 | 655 | 655 | 1 | 1 | PASS |
| P1_C1 | 655 | 655 | 2 | 1 | PASS |
| P1_C2 | 655 | 655 | 2 | 1 | PASS |
| P1_C3 | 655 | 655 | 2 | 1 | PASS |
| P1_C4 | 655 | 655 | 2 | 1 | PASS |
| P1_C5 | 655 | 655 | 2 | 1 | PASS |
| P2_C3 | 655 | 655 | 3 | 1 | PASS |
| Tổng | 4585 | 4585 | — | — | 7/7 PASS |

Tổng Input Error, Output Error và Timing Error đều bằng 0.

Tại Clock danh định 50 MHz, Latency tương ứng của P0, P1 và P2 là 20 ns, 40 ns và 60 ns. Tất cả cấu hình được kiểm thử duy trì II = 1. Throughput của MAC Datapath trong chế độ Streaming liên tục được xác định bằng Fclk/II = 50 MMAC/s. Giá trị này không bao gồm thời gian nạp dữ liệu, điều khiển JTAG hoặc xuất Capture.

Nguồn dữ liệu: [Functional summary](../../benchmark/results/physical_test/functional_summary.csv), [Hardware Test Guide](../../benchmark/HARDWARE_TEST_GUIDE.md).

## 4. Hệ thống Unified Accuracy Verification

### 4.1. Kiến trúc hệ thống

Hệ thống tích hợp năm MAC core P1 độc lập tương ứng C1–C5, Runtime-editable RAM dùng chung, MAC Configuration Selector, ISSP để lựa chọn cấu hình và điều khiển Start, Benchmark Controller, SignalTap và các script Python tự động hóa, phân tích dữ liệu.

```mermaid
flowchart LR
    P[Python automation] --> J[JTAG]
    J --> R[Runtime-editable RAM]
    J --> I[ISSP control]
    I --> C[Benchmark controller]
    C --> R
    R --> S[MAC configuration selector]
    S --> M[P1 C1-C5]
    M --> T[SignalTap capture]
    T --> A[Python verification and analysis]
    R --> T
```

Sơ đồ mô tả luồng chức năng, không biểu diễn đầy đủ tín hiệu RTL. Cấu hình được chọn sử dụng đúng Input Width và Fixed-point parameters ban đầu; các MAC core không được chọn giữ ở trạng thái Reset.

### 4.2. Tổ chức Runtime-editable RAM

RAM chứa 800 word, mỗi word 41 bit.

| Vị trí bit | Nội dung |
|---|---|
| 40 | clear_acc |
| 39:24 | Signed operand A |
| 23:8 | Signed operand B |
| 7:0 | Expected output code |

Các toán hạng có độ rộng nhỏ hơn 16 bit được Sign-extension lên bus chung 16 bit. MAC core được chọn sử dụng độ rộng input gốc tương ứng. Expected output code là dữ liệu tham chiếu phục vụ kiểm chứng, không thay thế phép tính MAC.

## 5. Quy trình kiểm chứng tự động

Mỗi cấu hình và batch được thực hiện theo trình tự:

1. Cập nhật Runtime-editable RAM qua JTAG.
2. Đọc lại RAM bằng Memory Readback.
3. Đối chiếu toàn bộ 800 word với dữ liệu tham chiếu.
4. Chọn cấu hình và batch qua ISSP.
5. Phát lệnh Start và chuẩn bị thu thập SignalTap theo quy trình điều khiển.
6. Thu thập tín hiệu input, output và Timing bằng SignalTap.
7. Chuẩn hóa Raw Capture sang CSV phục vụ phân tích.
8. Kiểm tra dữ liệu input, output và Timing.
9. Đối chiếu mã output FPGA với Fixed-point Golden Model.
10. Lưu Raw Capture, Normalized Capture và kết quả tổng hợp.

Một batch đạt PASS khi Memory Readback khớp dữ liệu tham chiếu, đủ 800 input và 800 output, không có lỗi dữ liệu hoặc Timing, và các mã output kiểm tra khớp Golden Model. Mỗi batch cung cấp 100 kết quả tích lũy cuối chuỗi để đánh giá Numerical Error.

Cùng một Unified Bitstream hỗ trợ toàn bộ 50 batch. Số Bitstream Accuracy khác nhau cần chuẩn bị giảm từ 50 xuống 1, tương ứng 98%. Đây là mức giảm số file Bitstream cần thiết, không phải mức giảm thời gian chạy. Các lần nạp trong quá trình phát triển và khôi phục kết nối không thuộc phép so sánh kiến trúc này.

## 6. Kết quả Accuracy Verification

Mỗi cấu hình P1 có 10 batch; mỗi batch chứa 100 chuỗi, mỗi chuỗi gồm 8 phép MAC. Như vậy mỗi cấu hình có 8000 vector và 1000 kết quả tích lũy cuối chuỗi.

| Chỉ tiêu | Kết quả |
|---|---:|
| Cấu hình số học | 5 |
| Batch PASS | 50/50 |
| Input vectors | 40000 |
| Output vectors | 40000 |
| Final output samples | 5000 |
| Golden Model mismatches | 0 |
| Input errors | 0 |
| Output errors | 0 |
| Timing errors | 0 |
| Memory word errors | 0 |
| Memory bit errors | 0 |
| RAM bits được đối chiếu | 1640000 |

Tổng số bit RAM được đối chiếu bằng 50 × 800 × 41 = 1640000 bit. Đây là tổng dữ liệu cập nhật và kiểm tra qua các batch, không phải dung lượng RAM vật lý.

## 7. Độ chính xác số học

Tập dữ liệu khảo sát gồm 1000 chuỗi cho mỗi cấu hình, độ dài chuỗi 8, toán hạng thực phân bố Uniform trong [-0.75, 0.75], Random seed 42. Output giữ cố định ở Q4.4.

| Config | Width | Fraction | MAE | RMSE | Max Error |
|--------|------:|---------:|----:|-----:|----------:|
| P1_C1 | 6 | 2 | 0.09948110 | 0.12448749 | 0.44791830 |
| P1_C2 | 8 | 4 | 0.02807671 | 0.03527891 | 0.11458170 |
| P1_C3 | 10 | 6 | 0.01652622 | 0.01958046 | 0.04930690 |
| P1_C4 | 12 | 8 | 0.01564879 | 0.01812609 | 0.03625339 |
| P1_C5 | 16 | 12 | 0.01558777 | 0.01802058 | 0.03132426 |

Numerical Error được tính bằng cách so sánh giá trị output FPGA sau chuyển đổi Fixed-point với Floating-point Reference. Functional Error được xác định bằng cách so sánh mã output FPGA với mã output từ Fixed-point Golden Model.

Toàn bộ 5000 mã output cuối chuỗi khớp Bit-exact với Fixed-point Golden Model. Các chỉ số MAE, RMSE và Max Error tính lại độc lập từ dữ liệu FPGA khớp với kết quả Python. Điều này không có nghĩa sai số số học bằng 0: lượng tử hóa Fixed-point vẫn tạo ra sai khác so với Floating-point Reference.

MAE giảm rõ rệt từ C1 đến C3; mức cải thiện từ C3 đến C5 nhỏ hơn do độ phân giải output Q4.4 cố định và đặc điểm tập dữ liệu khảo sát.

## 8. Bằng chứng thực nghiệm và khả năng tái lập

Bằng chứng bao gồm Programming Log, JTAG Discovery Log, Memory Readback, SignalTap Session, Raw Capture CSV, Normalized Capture CSV, Batch Summary, dữ liệu từng mẫu, Configuration Summary, SHA-256 Evidence Manifest và 10 biểu đồ ở cả định dạng PNG và PDF.

Đợt kiểm tra độc lập xác nhận 150 hash của các file Raw Capture, Normalized Capture và Sample CSV.

Các nguồn dữ liệu chính:

- [Raw evidence theo batch](../results/physical/full_sweep/)
- [Hardware accuracy batch summary](../results/physical/final_summary/hardware_accuracy_batch_summary.csv)
- [Hardware accuracy configuration summary](../results/physical/final_summary/hardware_accuracy_config_summary.csv)
- [Python–FPGA accuracy comparison](../results/physical/final_summary/python_fpga_accuracy_comparison.csv)
- [Dữ liệu 5000 mẫu](../results/physical/final_summary/hardware_accuracy_all_samples.csv)
- [Evidence manifest](../results/physical/final_summary/accuracy_evidence_manifest.csv)
- [Hardware Final Acceptance](../results/physical/final_summary/hardware_final_acceptance.json)
- [Biểu đồ thực nghiệm](../results/physical/final_summary/plots/)
- [Unified Bitstream](../bitstreams/unified_accuracy/)
- [Hướng dẫn tái lập](../../../../docs/reproduction_guide.md)

Có thể phân tích lại dữ liệu đã lưu mà không cần kết nối board. Việc chạy lại toàn bộ thực nghiệm vật lý yêu cầu board, USB-Blaster, Quartus, cấu hình JTAG và các đường dẫn môi trường phù hợp. Khả năng tái lập toàn bộ từ Fresh Clone chưa được xác nhận.

## 9. Phạm vi và giới hạn thực nghiệm

- Functional Verification vật lý bao phủ 7/15 cấu hình; Accuracy Verification vật lý bao phủ 5 cấu hình P1. Các cấu hình chưa được kiểm thử trên board không được xem là FAIL chỉ vì chưa có dữ liệu thực nghiệm vật lý.
- Latency và II được kiểm chứng tại Clock danh định 50 MHz; thực nghiệm không đo trực tiếp Fmax cực đại hoặc công suất điện trên board.
- Fmax và Power trên FPGA được trình bày riêng dựa trên Quartus Timing Analysis và Power Analysis. Power là kết quả ước lượng, không phải giá trị đo trực tiếp.
- Unified Accuracy Verification chứa RAM, Controller và tài nguyên Debug bổ sung; mức sử dụng tài nguyên của hệ thống này không thay thế PPA của từng MAC core độc lập.
- ASIC PPA và Physical Verification phải được trình bày riêng với kết quả FPGA. Hardware PASS trên DE0-Nano không đồng nghĩa với ASIC Physical Sign-off.

## 10. Kết luận

Functional Verification đạt 7/7 cấu hình PASS với 4585 vector. Unified Accuracy Verification đạt 50/50 batch PASS với 40000 vector và 5000/5000 kết quả cuối chuỗi khớp Bit-exact với Fixed-point Golden Model.

Tổng cộng hai nội dung thực nghiệm kiểm thử 44585 MAC vector operations. Hardware Final Acceptance: PASS. Kết quả xác nhận tính đúng chức năng, độ chính xác số học và Timing theo phạm vi thực nghiệm đã xác định trên DE0-Nano, không mở rộng thành kết luận về toàn bộ 15 cấu hình trên board hoặc ASIC Sign-off.
