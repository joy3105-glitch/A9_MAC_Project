# A9 MAC Datapath - Hardware Verification Report

## 1. Objective

Verify the functional correctness, numerical accuracy,
latency and initiation interval of the fixed-point
MAC datapath on a physical FPGA board.

## 2. Experimental Platform

- Board: Terasic DE0-Nano
- FPGA: Cyclone IV E EP4CE22F17C6
- Nominal clock frequency: 50 MHz
- Clock period: 20 ns
- Tool: Quartus Prime Lite 25.1std
- Programming interface: USB-Blaster JTAG
- Data acquisition: SignalTap Logic Analyzer
- Reference model: Python fixed-point Golden Model
- Output format: signed Q4.4

## 3. Functional Verification

Seven representative configurations were tested:

- P0_C3
- P1_C1
- P1_C2
- P1_C3
- P1_C4
- P1_C5
- P2_C3

Each configuration processed 655 test vectors.

Total input vectors: 4585
Total output vectors: 4585
Input errors: 0
Output errors: 0
Timing errors: 0

Measured latency:

- P0: 1 cycle
- P1: 2 cycles
- P2: 3 cycles

All tested configurations achieved II = 1.

At the nominal 50 MHz clock, the sustained MAC
datapath throughput is 50 MMAC/s during streaming.

Result: PASS for all seven tested configurations.

## 4. Unified Accuracy Verification System

The unified verification system integrates:

- Five independent P1 MAC configurations
- Shared runtime-editable RAM
- MAC configuration selector
- ISSP configuration and start control
- Automatic benchmark controller
- SignalTap acquisition
- Python automation and analysis

The editable memory contains 800 words of 41 bits.

Each memory word contains:

- Bit 40: clear_acc
- Bits 39:24: signed operand A
- Bits 23:8: signed operand B
- Bits 7:0: expected output code

Narrower input operands are sign-extended to the
common 16-bit input bus.

The selected MAC configuration uses its original
input width and fixed-point parameters.

Inactive MAC configurations are held in reset.

## 5. Automated Verification Procedure

For each configuration and batch:

1. Update editable RAM through JTAG.
2. Read back the updated memory.
3. Compare all 800 memory words with the reference.
4. Select configuration and batch through ISSP.
5. Issue a start command.
6. Capture input and output signals using SignalTap.
7. Normalize the captured waveform.
8. Verify input data, output data and timing.
9. Compare FPGA output codes with the Golden Model.
10. Save raw captures, normalized data and summaries.

The same unified bitstream supports all 50 batches.

The design reduces the required number of distinct
accuracy bitstreams from 50 to 1.

Development and recovery programming operations are
excluded from this architectural comparison.

## 6. Accuracy Verification Results

Five P1 numeric configurations were evaluated.

Each configuration contains:

- 10 batches
- 800 vectors per batch
- 100 sequences per batch
- 8 MAC operations per sequence
- 1000 final output samples

Overall results:

- Configurations: 5
- Passed batches: 50/50
- Input vectors: 40000
- Output vectors: 40000
- Final output samples: 5000
- Golden Model mismatches: 0
- Input errors: 0
- Output errors: 0
- Timing errors: 0
- Memory word errors: 0
- Memory bit errors: 0

Verified updated memory bits: 1640000.

## 7. Numerical Accuracy

| Config | Width | Fraction | MAE | RMSE | Max Error |
|--------|------:|---------:|----:|-----:|----------:|
| P1_C1 | 6 | 2 | 0.09948110 | 0.12448749 | 0.44791830 |
| P1_C2 | 8 | 4 | 0.02807671 | 0.03527891 | 0.11458170 |
| P1_C3 | 10 | 6 | 0.01652622 | 0.01958046 | 0.04930690 |
| P1_C4 | 12 | 8 | 0.01564879 | 0.01812609 | 0.03625339 |
| P1_C5 | 16 | 12 | 0.01558777 | 0.01802058 | 0.03132426 |

Numerical errors are calculated relative to the
floating-point reference.

All 5000 FPGA final output codes match the
fixed-point Python Golden Model exactly.

The independently recalculated MAE, RMSE and
maximum error match the Python reference metrics.

## 8. Evidence and Reproducibility

The experimental evidence includes:

- FPGA programming logs
- JTAG discovery logs
- Editable memory readback files
- SignalTap session files
- Raw waveform CSV files
- Normalized waveform CSV files
- Per-batch verification summaries
- Per-sample numerical results
- Configuration-level accuracy summaries
- SHA256 evidence manifest
- Ten experimental figures in PNG and PDF formats

The independent verification checks 150 hashes
covering raw captures, normalized captures and
sample CSV files.

## 9. Experimental Scope and Limitations

Physical functional verification covers seven
representative configurations out of fifteen.

Physical numerical accuracy verification covers
the five P1 numeric configurations.

The remaining configurations are not classified
as physical failures merely because they were
not tested on the board.

Latency and initiation interval are verified at
the nominal operating frequency of 50 MHz.

The experiment does not directly measure maximum
operating frequency or electrical power.

FPGA Fmax and power estimates must be reported
separately using Quartus analysis results.

The unified verification system includes additional
RAM, control and debug resources. Its utilization
must not replace the individual MAC datapath PPA.

ASIC PPA and physical verification results must
be reported separately from FPGA board results.

Successful FPGA verification does not imply
ASIC physical sign-off.

## 10. Conclusion

The selected MAC configurations have successfully
passed physical functional verification.

The unified accuracy verification system has
successfully evaluated all 50 batches.

The FPGA results demonstrate bit-exact equivalence
with the fixed-point Golden Model for all tested
final output samples.

Hardware verification is complete within the
defined experimental scope.
