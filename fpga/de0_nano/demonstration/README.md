# A9 MAC Datapath - Hardware Demonstration

## 1. Purpose

Interactive hardware verification of the P1_C3
fixed-point MAC datapath on the Terasic DE0-Nano.

The demonstration reuses the Unified Accuracy
bitstream without modifying the MAC RTL.

## 2. Hardware and numerical configuration

- FPGA: Cyclone IV E EP4CE22F17C6
- Board clock: 50 MHz
- Architecture: P1
- Configuration: C3
- Input: Q4.6, 10 bits
- Product: Q8.12, 20 bits
- Accumulator: Q11.12, 23 bits
- Output: Q4.4, 8 bits
- Latency: 2 clock cycles
- Initiation interval: 1 clock cycle
- Rounding: nearest, ties away from zero
- Overflow handling: saturation

## 3. Start the demonstration

From the project root:

    python3 -u fpga/de0_nano/demonstration/scripts/hardware_demo.py

## 4. Menu

1. Run selected C3 batch (00-09)
2. Run random C3 batch
3. Run selected boundary case
4. Run all boundary cases
5. Check FPGA connection
6. Program Unified Accuracy bitstream
0. Exit

## 5. Operating procedure

1. Connect and power the DE0-Nano.
2. Check the JTAG connection using option 5.
3. Program the FPGA using option 6 if required.
4. Select a C3 batch or boundary case.
5. Press and release KEY0 when requested.
6. Press Enter to start verification.
7. Wait for the hardware result.
8. Select another test without reprogramming.

Do not press KEY1 during automatic verification.

## 6. Boundary cases

- T01: Zero
- T02: Positive
- T03: Negative
- T04: Positive saturation
- T05: Negative saturation
- T06: Positive rounding tie
- T07: Negative rounding tie
- T08: Cancellation
- T09: Maximum positive input products
- T10: Maximum negative input products

Each individual boundary batch contains 100
repetitions of an eight-operation test sequence.

The ALL batch contains ten boundary types,
with ten sequences per type.

## 7. Verification procedure

- Verify SOF and master STP integrity.
- Verify reset status and Start Toggle/ACK.
- Transfer and read back 800 RAM words.
- Capture actual hardware signals using SignalTap.
- Normalize the raw capture.
- Compare all valid outputs with the Golden Model.
- Calculate MAE and RMSE using actual_y.
- Save the evidence for each execution.

## 8. Acceptance criteria

- Input vectors: 800
- Output vectors: 800
- Final samples: 100
- Golden mismatches: 0
- Input and output errors: 0
- Timing errors: 0
- Memory word and bit errors: 0
- Latency: 2 cycles
- II: 1 cycle

## 9. Verified hardware results

Verification date: 2026-12-25

- Successful hardware runs: 17/17
- Individual boundary cases: 10/10
- Total input vectors: 13600
- Total output vectors: 13600
- Total final samples: 1700
- Golden mismatches: 0
- Status: PASS

## 10. Evidence

Hardware evidence is saved under:

    demonstration/results/

The summary file is:

    demonstration/results/demo_hardware_summary.csv

The demonstration uses isolated working copies.
Official Unified Accuracy datasets and results
must not be overwritten.

These additional demonstration runs are excluded
from the official 44585 MAC operations reported
in the thesis hardware acceptance results.

## 11. Environment

The current implementation uses Ubuntu WSL,
Python 3 and Quartus Prime Lite 25.1std on Windows.

The Windows Quartus and hardware package paths
are defined in hardware_demo.py.

Update these paths when moving to another computer.

## Hardware Verification Evidence

Physical DE0-Nano tests performed on 2026-12-25:

- Board: Terasic DE0-Nano (EP4CE22F17C6)
- Architecture: P1_C3
- Nominal clock: 50 MHz
- Hardware runs: 17/17 PASS
- Verified MAC outputs: 13,600
- Final accumulation samples: 1,700
- Golden model mismatches: 0
- Input/output/timing errors: 0
- Memory word/bit errors: 0
- Latency: 2 clock cycles
- Initiation Interval: 1 clock cycle

The 17 runs include ten individual boundary tests,
one combined boundary test and six C3 batch runs.
C3 Batch 04 was executed twice.

### Published evidence

- [Hardware summary](results/demo_hardware_summary.csv)
- [Raw and normalized captures](results/)
- [SHA256 manifest](results/hardware_evidence_SHA256SUMS.txt)

Each run includes the original SignalTap CSV,
normalized capture, input vectors, reference data,
analysis results and memory readback summary.

The 154 evidence files were verified before publication.
Dry-run results and temporary workspace files are excluded.

These additional demonstration runs are separate
from the official 44,585 MAC operations.

Boundary tests intentionally exercise saturation.
Their numerical errors do not indicate functional
verification failures when the outputs match
the fixed-point golden model.

### Integrity verification

From the repository root, run:

    sha256sum -c fpga/de0_nano/demonstration/results/hardware_evidence_SHA256SUMS.txt

Expected result: 154/154 files OK.
