# A9 MAC – DE0-Nano Hardware Test Guide

## 1. Hardware and software

- Terasic DE0-Nano
- FPGA: Cyclone IV E EP4CE22F17C6
- Onboard clock: 50 MHz
- USB-Blaster
- Quartus Prime Lite 25.1
- SignalTap Logic Analyzer
- Python 3

No external LCD, keypad or LED is required.

## 2. Onboard controls

KEY0: Reset, active low.
KEY1: Start benchmark, active low.

LED[0]: Running
LED[1]: Pass
LED[2]: Fail
LED[3]: Done
LED[4]: Timeout
LED[5]: Data error
LED[6]: Timing error
LED[7]: Ready

Expected LED patterns:

0x80: Ready
0x01: Running
0x0A: PASS
0x2C: Data failure example
0x5C: Timeout example

Running may be too short to observe visually.

## 3. Initial hardware test

1. Connect DE0-Nano to the computer.
2. Open Quartus Programmer.
3. Select USB-Blaster in Hardware Setup.
4. Select JTAG mode.
5. Auto Detect the FPGA device.
6. Confirm the device matches EP4CE22.
7. Load the P1_C3 SignalTap SOF.
8. Enable Program/Configure.
9. Click Start.
10. Confirm programming reaches 100%.
11. Press and release KEY0.
12. Verify Ready LED.
13. Press and release KEY1.
14. Verify PASS and DONE LEDs.

Programming success alone does not prove MAC correctness.

## 4. Functional SignalTap test

Bitstream directory:

bitstreams/signaltap/<configuration>/

Each configuration has a matching SOF and STP.

Test order:

P1_C3
P0_C3
P2_C3
P1_C1
P1_C2
P1_C4
P1_C5

For each configuration:

1. Program the matching SOF.
2. Open the matching STP in SignalTap.
3. Select USB-Blaster and FPGA device.
4. Verify the SignalTap instance is detected.
5. Press and release KEY0.
6. Arm SignalTap using Run Analysis.
7. Press and release KEY1.
8. Wait for acquisition to complete.
9. Verify PASS and DONE LEDs.
10. Save the captured waveform.
11. Export the original acquisition data.
12. Save a screenshot and board photo.

SignalTap settings:

Clock: CLOCK_50
Sample depth: 1024
Trigger: rising edge of running
Storage qualifier: Continuous

The acquisition must include:

- running rising edge
- all 655 valid inputs
- all 655 valid outputs
- done and pass signals

If the acquisition is incomplete, do not mark PASS.

## 5. Expected functional results

Configuration   Vectors   Latency   II
P0_C3           655       1         1
P1_C1           655       2         1
P1_C2           655       2         1
P1_C3           655       2         1
P1_C4           655       2         1
P1_C5           655       2         1
P2_C3           655       3         1

Nominal clock period: 20 ns.
Expected steady-state throughput: 50 MMAC/s.

## 6. Accuracy test

Bitstream directory:

bitstreams/accuracy_signaltap_final/<C1-C5>/

Each configuration has:

- batch_00.sof through batch_09.sof
- P1_<configuration>_accuracy.stp

Use the same matching STP for all ten batches
of a configuration.

Each batch contains:

- 800 MAC operations
- 100 sequences
- 8 operations per sequence
- 100 final MAC outputs

Each configuration contains 1000 final samples.

Total:

- 50 batches
- 40000 MAC operations
- 5000 final samples

Repeat the programming and capture procedure
for every batch.

## 7. Evidence and capture storage

Store original SignalTap exports separately
from normalized CSV files.

results/physical_test/raw/
results/physical_test/waveforms/
results/physical_test/photos/
results/physical_test/logs/

Normalized functional capture:

results/physical_test/functional/P1_C3_capture.csv

Normalized accuracy capture:

results/physical_test/accuracy/C3/batch_00_capture.csv

Required normalized CSV columns:

cycle,running,done,pass,fail,valid_in,valid_out,clear_acc,expected_valid,A,B,actual_y,expected_y,output_index

The exact raw SignalTap export format must be
checked on the first real hardware capture.

Never substitute synthetic captures for FPGA data.

## 8. Analyze functional capture

Run from the repository root:

B=fpga/de0_nano/benchmark

python3 "$B/scripts/analyze_functional_capture.py" \
    --config P1_C3 \
    --capture "$B/results/physical_test/functional/P1_C3_capture.csv" \
    --output "$B/results/physical_test/logs/P1_C3.json"

## 9. Analyze accuracy capture

python3 "$B/scripts/analyze_accuracy_capture.py" \
    --config C3 \
    --batch 0 \
    --capture "$B/results/physical_test/accuracy/C3/batch_00_capture.csv" \
    --output "$B/results/physical_test/accuracy_analysis/C3"

## 10. Aggregate physical results

python3 "$B/scripts/summarize_physical_test.py"

Final output:

results/physical_test/final_summary/

Status definitions:

NOT_TESTED: No capture available.
INCOMPLETE: Only part of the test plan completed.
FAIL: Capture or numerical verification failed.
PASS: All required captures passed verification.

## 11. Important limitations

- Physical tests are NOT_TESTED until real captures exist.
- Synthetic analyzer selftests are not hardware evidence.
- Fmax is obtained from static timing analysis.
- Latency in ns uses the nominal 50 MHz clock.
- P0_C5 benchmark fails timing at 50 MHz.
- Do not use P0_C5 as a reliable 50 MHz test.
- SignalTap instrumentation adds hardware overhead.
- Report isolated MAC resources separately.
- Preserve original captures and programming logs.
- Do not recompile unless troubleshooting requires it.
