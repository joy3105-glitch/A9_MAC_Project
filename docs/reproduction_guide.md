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



## 6. Regenerate final summary

From the repository root:

    python3 python/build_final_summary.py

Input files:

- results/bitwidth_sweep.csv
- fpga/quartus/results/quartus_summary.csv
- asic_physical/evidence/summary/asic_postlayout_final_summary_all.csv

Output:

- results/final_summary.csv

Expected results:

- Configurations: 15
- Columns: 50
- FPGA timing PASS: 15
- ASIC multicorner PASS: 10
- ASIC functional checks: 9825
- ASIC functional errors: 0

No new synthesis or physical design run is required.

## 7. DE0-Nano demo and self-test

- Device: EP4CE22F17C6.
- Clock: 50 MHz.
- MAC configuration: P1_C3.

Project directories:

- fpga/de0_nano/demo/
- fpga/de0_nano/selftest/

Open the corresponding Quartus project.
Check RTL sources, pin assignments and SDC constraints.

Use ModelSim or Questa for RTL simulation.
Ensure the self-test ROM file is accessible.

Demo expected LED codes: 4, 12, 16, 8.

Self-test expected result:
655 checks, 0 errors, LED1 and LED3 active.

Programming files are available in output_files/.
Physical board verification remains pending.

## 8. Questa simulation environment

Questa Altera FPGA Edition:

    C:/altera_lite/25.1std/questa_fse/win64

Configure this path in Quartus EDA Tool Options.
A valid Questa license is required.

## Final figure generation

Run from the repository root:

```sh
.venv/bin/python python/build_final_summary.py
.venv/bin/python python/plot_final_fpga.py
.venv/bin/python python/plot_final_asic.py
.venv/bin/python python/plot_final_pareto.py

```

Expected outputs:

- 5 FPGA figures.
- 5 ASIC post-layout figures.
- 5 Pareto figures.
- 1 Pareto summary CSV.

All 15 figures use PNG format at 300 DPI.

Output directory: `results/final_figures/`.

## DE0-Nano streaming benchmark

Run all commands from the repository root.

### Functional benchmark simulation

    bash fpga/de0_nano/benchmark/scripts/run_functional_sweep.sh

### Accuracy benchmark simulation

    bash fpga/de0_nano/benchmark/scripts/run_accuracy_sweep.sh

### Official programming file verification

    python3 fpga/de0_nano/benchmark/scripts/verify_all_bitstreams.py

### Capture analyzer self-tests

    python3 fpga/de0_nano/benchmark/scripts/test_functional_analyzer.py
    python3 fpga/de0_nano/benchmark/scripts/test_accuracy_analyzer.py
    python3 fpga/de0_nano/benchmark/scripts/summarize_physical_accuracy.py --selftest

### Physical FPGA testing

Follow the
[hardware test guide](../fpga/de0_nano/benchmark/HARDWARE_TEST_GUIDE.md).

Use the official SOF and corresponding STP files.

Preserve raw SignalTap captures and convert them
to the normalized CSV schema before analysis.

The exact raw export conversion must be confirmed
using a real SignalTap capture.

Synthetic self-test results are not physical
FPGA measurements.

### Environment limitations

Quartus build scripts may depend on the original
Windows and WSL installation paths.

Configure those paths before rebuilding.

Existing verified programming files can be used
without recompiling the benchmark.

A complete fresh-clone reproduction has not yet
been verified.
