# Hướng dẫn tái lập thực nghiệm

## 1. Môi trường thực nghiệm

- Ubuntu WSL.
- Python 3.
- Icarus Verilog.
- Yosys.
- ModelSim Altera.
- Quartus Prime Lite 25.1.
- OpenLane và SKY130 PDK.

## 2. Mã nguồn chính

Các thư mục python/, rtl/ và tb/ chứa mô hình số học,
thiết kế MAC và testbench chính thức.

Dữ liệu kiểm thử theo cấu hình C1-C5 nằm trong results/.
File vectors/rtl_vectors.csv là file đầu vào làm việc
của testbench, cần được chọn đúng theo cấu hình khảo sát.

### 2.1. Mô hình số học và Numerical Error Analysis

Chạy từ thư mục gốc repository trong môi trường Python có Matplotlib:

```sh
python3 python/numeric_spec.py
python3 python/golden_model.py
python3 python/verify_results.py
```

Các script khảo sát gồm `bitwidth_sweep.py`, `fractional_sweep.py`, `rounding_sweep.py`,
`overflow_sweep.py` trong `python/`. Dữ liệu chính thức nằm trong các CSV tương ứng
ở `results/`. Sao lưu trước khi chạy lại các script tạo dữ liệu.

## 3. FPGA

Các script FPGA được lưu tại:

- fpga/modelsim/scripts/
- fpga/quartus/scripts/

Các script được bảo toàn theo môi trường thực nghiệm gốc:

- Windows project: C:/A9_Quartus
- WSL project: /mnt/c/A9_Quartus
- ModelSim: /mnt/c/altera/13.1/modelsim_ase/win32aloem
- Quartus: /mnt/c/altera_lite/25.1std/quartus/bin64

Để tái lập thực nghiệm, chuẩn bị thư mục A9_Quartus
với cấu trúc:

    A9_Quartus/
    ├── rtl/
    ├── tb/
    ├── vectors/
    ├── scripts/
    └── results/
        ├── reference/
        └── quartus/
            └── P0_C2_constrained/
                └── mac.sdc

Sao chép RTL và testbench từ repository chính.
Sao chép các vector C1-C5 từ results/ vào vectors/.
Chọn một bộ vector phù hợp làm vectors/rtl_vectors.csv.

Sao chép các script ModelSim và Quartus vào scripts/.
Sao chép fpga/reference/ vào results/reference/.
Sao chép fpga/quartus/constraints/mac.sdc vào
results/quartus/P0_C2_constrained/mac.sdc.

Điều chỉnh đường dẫn công cụ nếu môi trường cài đặt khác.

Các script lưu trữ chưa được chạy lại từ một môi trường
clone mới sau khi tổ chức repository.

### 3.1. FPGA Power

Script `fpga/quartus/scripts/run_quartus_power_sweep.sh` thực hiện Power Analyzer
trên 15 cấu hình. Kiểm tra đường dẫn project và công cụ trong script trước khi chạy.
Kết quả đã lưu tại `fpga/quartus/results/power/quartus_power_summary.csv`;
15/15 Assembler và Power Analyzer PASS. Không cần chạy lại để tổng hợp bảng PPA.

## 4. ASIC

Physical design sử dụng OpenLane và SKY130.

- Design configurations: asic_physical/designs/
- Automation scripts: asic_physical/scripts/
- Official evidence: asic_physical/evidence/

Cần chuẩn bị OpenLane, Docker, PDK và các đường dẫn
phù hợp với môi trường thực nghiệm trước khi chạy.

Các thư mục runs và database trung gian không được
lưu trên GitHub.

## 5. Kết quả chính thức

Các bảng kết quả, report, verification log, GDSII,
gate-level netlist và FPGA programming file được
liên kết trực tiếp từ README chính.

Không cần chạy lại toàn bộ thực nghiệm để xem
hoặc phân tích các kết quả đã lưu.



## 6. Tái lập bảng kết quả cuối cùng

Chạy từ thư mục gốc repository:

    python3 python/build_final_summary.py
    python3 python/finalize_fpga_ppa.py

Dữ liệu đầu vào:

- results/bitwidth_sweep.csv
- fpga/quartus/results/quartus_summary.csv
- fpga/quartus/results/power/quartus_power_summary.csv
- asic_physical/evidence/summary/asic_postlayout_final_summary_all.csv

Kết quả đầu ra:

- results/final_summary.csv
- results/fpga_ppa_summary.csv
- results/asic_ppa_summary.csv
- results/fpga_ppa_pareto.csv
- results/recommended_config_summary.csv

Kết quả mong đợi:

- Configurations: 15
- Columns: 59
- FPGA Power Analyzer PASS: 15
- FPGA timing PASS: 15
- ASIC multicorner PASS: 10
- ASIC functional checks: 9825
- ASIC functional errors: 0

Không cần chạy lại Synthesis hoặc Physical Design. Phải chạy hai script theo đúng thứ tự; nếu chỉ chạy build_final_summary.py thì các trường FPGA Power có thể bị mất.

## 7. DE0-Nano Demo và Self-test

- Device: EP4CE22F17C6.
- Clock: 50 MHz.
- MAC configuration: P1_C3.

Thư mục project:

- fpga/de0_nano/demo/
- fpga/de0_nano/selftest/

Mở project Quartus tương ứng, kiểm tra RTL, Pin Assignment và SDC constraints.

Sử dụng ModelSim hoặc Questa để mô phỏng RTL. Kiểm tra đường dẫn file ROM của Self-test.

Mã LED dự kiến của Demo: 4, 12, 16, 8.

Kết quả dự kiến của Self-test:
655 checks, 0 errors, LED1 and LED3 active.

File nạp nằm trong output_files/. Hai project này chưa được xác nhận chạy trực tiếp trên board; kết quả thực nghiệm vật lý chính thức thuộc Streaming Benchmark và Unified Accuracy Verification.

## 8. Môi trường mô phỏng Questa

Questa Altera FPGA Edition:

    C:/altera_lite/25.1std/questa_fse/win64

Cấu hình đường dẫn trong Quartus EDA Tool Options. Cần license Questa hợp lệ.

## 9. Tái tạo biểu đồ cuối cùng

Chạy từ thư mục gốc repository:

```sh
.venv/bin/python python/build_final_summary.py
.venv/bin/python python/finalize_fpga_ppa.py
.venv/bin/python python/plot_final_fpga.py
.venv/bin/python python/plot_final_asic.py
.venv/bin/python python/plot_final_pareto.py

```

Kết quả mong đợi:

- 5 FPGA figures.
- 5 ASIC post-layout figures.
- 5 Pareto figures.
- 1 Pareto summary CSV.

15 biểu đồ có định dạng PNG, độ phân giải 300 DPI.

Thư mục đầu ra: `results/final_figures/`.

## 10. DE0-Nano Streaming Benchmark

Chạy các lệnh từ thư mục gốc repository.

### 10.1. Mô phỏng Functional Benchmark

    bash fpga/de0_nano/benchmark/scripts/run_functional_sweep.sh

### 10.2. Mô phỏng Accuracy Benchmark

    bash fpga/de0_nano/benchmark/scripts/run_accuracy_sweep.sh

### 10.3. Kiểm tra file nạp chính thức

    python3 fpga/de0_nano/benchmark/scripts/verify_all_bitstreams.py

### 10.4. Self-test các công cụ phân tích capture

    python3 fpga/de0_nano/benchmark/scripts/test_functional_analyzer.py
    python3 fpga/de0_nano/benchmark/scripts/test_accuracy_analyzer.py
    python3 fpga/de0_nano/benchmark/scripts/summarize_physical_accuracy.py --selftest

### 10.5. Functional Verification trên board

Thực hiện theo [Hardware Test Guide](../fpga/de0_nano/benchmark/HARDWARE_TEST_GUIDE.md).
Sử dụng SOF và STP tương ứng, kết nối USB-Blaster, nạp SOF bằng Quartus Programmer.
Chọn đúng device EP4CE22F17C6 và clock danh định 50 MHz.

Bảy cấu hình thực nghiệm chính thức: P0_C3, P1_C1–P1_C5 và P2_C3.
P0/P1/P2 tại C3 dùng để so sánh Pipeline; P1 tại C1–C5 dùng để so sánh Bit-width.

Quy trình: KEY0 reset, mở SignalTap, Run Analysis, đợi Waiting for trigger,
nhấn KEY1 để bắt đầu. LED PASS/DONE dự kiến 0x0A. Lưu raw CSV trước khi chuẩn hóa.
Ví dụ phân tích capture P1_C3 đã lưu (không cần kết nối board):

```sh
B=fpga/de0_nano/benchmark
R="$B/results/physical_test"
C=P1_C3
python3 "$B/scripts/normalize_signaltap_capture.py" --config "$C" \
    --raw "$R/raw/${C}_raw.csv" --output /tmp/A9_functional_capture.csv --period-ns 20
python3 "$B/scripts/analyze_functional_capture.py" --config "$C" \
    --capture /tmp/A9_functional_capture.csv --output /tmp/A9_functional_result.json
```

Kết quả chính thức: 7/7 PASS, 4585 vector đầu vào và 4585 kết quả đầu ra,
không có Input Error, Output Error hoặc Timing Error. Latency P0/P1/P2
lần lượt 1/2/3 cycle, II = 1. Throughput tại clock danh định 50 MHz là 50 MMAC/s.
Xem [Functional summary](../fpga/de0_nano/benchmark/results/physical_test/functional_summary.csv).
Self-test bằng dữ liệu tổng hợp không thay thế kết quả thực nghiệm vật lý.

## 11. Unified Accuracy Verification trên DE0-Nano

Hệ thống dùng năm MAC core P1_C1–P1_C5, RAM 800 × 41 bit có thể cập nhật qua JTAG,
ISMCE instance ACCV, ISSP instance ACCT và SignalTap. Một SOF hỗ trợ toàn bộ 50 batch;
không cần đổi SOF giữa các batch trong một sweep bình thường.

### 11.1. Chuẩn bị và vận hành

- Thư mục RTL, script, bitstream và bằng chứng: `fpga/de0_nano/unified_accuracy/`.
- Môi trường thực nghiệm Windows: `C:/A9_Quartus/Unified_Accuracy/Physical_Test/Unified_System`.
- Sử dụng SOF và STP chính thức trong `bitstreams/unified_accuracy/` của hệ thống.
- Kiểm tra USB-Blaster, JTAG, đường dẫn Quartus và các file MIF/HEX trước khi chạy.
- Không mở đồng thời nhiều phiên JTAG/SignalTap có thể tranh chấp kết nối.

Kiểm tra tùy chọn của script và thử Dry-run trước khi thao tác phần cứng:

```sh
U=fpga/de0_nano/unified_accuracy
python3 "$U/scripts/run_unified_accuracy.py" --help
python3 "$U/scripts/run_unified_accuracy.py" --config C3 --batch 0 --dry-run
```

Sau khi xác nhận đường dẫn và kết nối, chạy một batch:

```sh
python3 "$U/scripts/run_unified_accuracy.py" --config C3 --batch 0
```

Script thực hiện cập nhật RAM, đọc lại để kiểm tra dữ liệu, chọn cấu hình và batch qua ISSP,
kích hoạt hệ thống, thu SignalTap capture, chuẩn hóa CSV và đối chiếu Golden Model.
Tùy chọn `--resume` phục vụ tiếp tục thực nghiệm; kiểm tra hướng dẫn `--help` trước khi sử dụng.
Để chạy lại toàn bộ sweep, thực hiện lần lượt C1–C5, batch 0–9, kiểm tra kết quả từng batch.
Nên sao lưu evidence chính thức và dùng môi trường làm việc riêng trước khi chạy lại.

### 11.2. Phân tích dữ liệu đã lưu

Không cần board để đọc các kết quả chính thức trong
[final_summary](../fpga/de0_nano/unified_accuracy/results/physical/final_summary/).
Raw capture, normalized capture, memory readback và kết quả từng batch nằm trong
[full_sweep](../fpga/de0_nano/unified_accuracy/results/physical/full_sweep/).

Các script tổng hợp và vẽ biểu đồ nằm trong `fpga/de0_nano/unified_accuracy/scripts/`:
`summarize_unified_accuracy.py`, `compare_python_fpga_accuracy.py`, `plot_hardware_accuracy.py`.
Kiểm tra giao diện lệnh và đường dẫn đầu vào/đầu ra trong script trước khi chạy lại;
không ghi đè evidence chính thức khi chỉ cần xem kết quả.

Kết quả mong đợi: 50/50 batch PASS, 40000 phép MAC, 5000/5000 mẫu cuối chuỗi
khớp Fixed-point Golden Model, 1640000 bit RAM được đối chiếu, không có sai khác.
MAE, RMSE và Max Error tính từ kết quả FPGA khớp kết quả Python trên cùng tập dữ liệu.
Xem [Hardware Verification Report](../fpga/de0_nano/unified_accuracy/docs/HARDWARE_VERIFICATION_REPORT.md).

## 12. Giới hạn tái lập

Các script Quartus có thể phụ thuộc đường dẫn Windows/WSL ban đầu. Cần điều chỉnh
trước khi rebuild. Có thể dùng SOF đã kiểm chứng mà không cần compile lại.
FPGA Power là vectorless estimation tại 50 MHz, toggle rate 12.5%, ambient 25°C,
confidence Low; không phải phép đo công suất board. ASIC Power và Fmax là ước lượng
post-layout; GDSII và functional PASS không đồng nghĩa sign-off.
Chưa xác nhận toàn bộ quy trình trên một môi trường Fresh Clone.
