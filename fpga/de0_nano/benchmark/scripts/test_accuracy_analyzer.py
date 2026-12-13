import csv
import json
import math
import copy

from analyze_functional_capture import (
    B,
    WIDTHS,
    COLUMNS,
    load_vectors,
)

from analyze_accuracy_capture import (
    analyze_accuracy,
    calculate_metrics,
    ROM,
)

OUT = B / "results" / "analyzer_selftest" / "accuracy"

OUT.mkdir(parents=True, exist_ok=True)

TOLERANCE = 1e-8

summary_rows = []
sample_rows = []
fault_rows = []


def require(condition, message):
    if not condition:
        raise ValueError(message)


def write_csv(path, rows):
    require(bool(rows), "Empty CSV data")

    path.parent.mkdir(
        parents=True, exist_ok=True
    )

    with path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)


def make_capture(config, batch):

    width = WIDTHS[config]

    vectors = load_vectors(
        ROM / config / f"batch_{batch:02d}.csv",
        expected_count=800,
    )

    start = 128
    first_input = start + 2
    first_output = first_input + 2
    done = first_output + len(vectors) + 2

    require(done < 1024, "Capture depth exceeded")

    rows = []

    for cycle in range(1024):

        row = {key: 0 for key in COLUMNS}

        row["cycle"] = cycle

        row["running"] = int(
            start <= cycle < done
        )

        row["done"] = int(cycle >= done)
        row["pass"] = int(cycle >= done)

        rows.append(row)

    for i, vector in enumerate(vectors):

        clear, a, b, expected = vector

        inp = rows[first_input + i]

        inp["valid_in"] = 1
        inp["clear_acc"] = clear

        inp["A"] = a & ((1 << width) - 1)
        inp["B"] = b & ((1 << width) - 1)

        out = rows[first_output + i]

        out["valid_out"] = 1
        out["expected_valid"] = 1
        out["actual_y"] = expected & 255
        out["expected_y"] = expected & 255
        out["output_index"] = i

    return rows


def save_capture(path, rows):

    path.parent.mkdir(
        parents=True, exist_ok=True
    )

    with path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=COLUMNS
        )

        writer.writeheader()
        writer.writerows(rows)


# =============================================
# NORMAL ACCURACY CAPTURES
# =============================================

print("========== NORMAL ACCURACY CAPTURES ==========")

count = 0

for config in WIDTHS:

    folder = OUT / config
    folder.mkdir(parents=True, exist_ok=True)

    for batch in range(10):

        name = f"batch_{batch:02d}"

        capture = folder / f"{name}_capture.csv"

        rows = make_capture(config, batch)

        save_capture(capture, rows)

        summary, samples = analyze_accuracy(
            config, batch, capture
        )

        require(
            summary["status"] == "PASS",
            summary
        )

        require(
            summary["input_vectors"] == 800,
            "Incorrect input count"
        )

        require(
            summary["output_vectors"] == 800,
            "Incorrect output count"
        )

        require(
            summary["captured_samples"] == 100,
            "Incorrect sample count"
        )

        require(
            summary["golden_mismatches"] == 0,
            "Golden mismatch"
        )

        require(
            summary["measured_latencies"] == [2],
            "Incorrect latency"
        )

        require(
            summary["measured_output_ii"] == [1],
            "Incorrect II"
        )

        require(
            summary["throughput_mmac_s"] == 50.0,
            "Incorrect throughput"
        )

        require(
            summary["input_errors"] == 0
            and summary["output_errors"] == 0
            and summary["timing_errors"] == 0,
            "Unexpected errors"
        )

        summary["data_source"] = "SYNTHETIC_SELFTEST"

        for sample in samples:
            sample["data_source"] = "SYNTHETIC_SELFTEST"

        (folder / f"{name}_summary.json").write_text(
            json.dumps(summary, indent=4) + "\n"
        )

        write_csv(
            folder / f"{name}_samples.csv",
            samples
        )

        summary_rows.append(summary)
        sample_rows.extend(samples)

        count += 1

        print(
            f"[{count:02d}/50] "
            f"P1_{config} {name}: PASS | "
            f"vectors=800 | samples=100 | "
            f"MAE={summary['mae']:.8f}"
        )


# =============================================
# COMPARE ALL 1000 SAMPLES PER CONFIGURATION
# =============================================

print("\n========== FINAL METRIC COMPARISON ==========")

simulation_file = (
    B / "results" / "accuracy_sweep"
    / "accuracy_final_summary.csv"
)

with simulation_file.open(newline="") as f:
    simulation = {
        row["config"]: row
        for row in csv.DictReader(f)
    }

final_rows = []

for config in WIDTHS:

    samples = [
        row for row in sample_rows
        if row["configuration"] == f"P1_{config}"
    ]

    require(
        len(samples) == 1000,
        "Incorrect final sample count"
    )

    require(
        [row["sample_id"] for row in samples]
        == list(range(1000)),
        "Incorrect sample IDs"
    )

    metrics = calculate_metrics([
        row["signed_error"]
        for row in samples
    ])

    mismatches = sum(
        row["golden_mismatch"]
        for row in samples
    )

    reference = simulation[config]

    require(
        reference["status"] == "PASS",
        "Invalid simulation reference"
    )

    result = {
        "configuration": f"P1_{config}",
        "samples": len(samples),
        "golden_mismatches": mismatches,
        "data_source": "SYNTHETIC_SELFTEST",
    }

    for key in ["mae", "mse", "rmse", "max_error"]:

        actual = metrics[key]
        expected = float(reference[key])
        delta = abs(actual - expected)

        require(
            delta <= TOLERANCE,
            (config, key, actual, expected)
        )

        result[key] = actual
        result[f"simulation_{key}"] = expected
        result[f"delta_{key}"] = delta

    require(mismatches == 0, "Golden mismatch")

    result["status"] = "PASS"

    final_rows.append(result)

    print(
        f"P1_{config}: PASS | "
        f"MAE={metrics['mae']:.8f} | "
        f"RMSE={metrics['rmse']:.8f} | "
        f"MAX={metrics['max_error']:.8f}"
    )


# =============================================
# FAULT INJECTION TESTS
# =============================================

print("\n========== FAULT CAPTURES ==========")

config = "C3"
batch = 0

baseline = make_capture(config, batch)

input_positions = [
    i for i, row in enumerate(baseline)
    if row["valid_in"]
]

output_positions = [
    i for i, row in enumerate(baseline)
    if row["valid_out"]
]


def run_fault(name, rows, check=None,
              expected_exception=None):

    folder = OUT / "faults"
    folder.mkdir(parents=True, exist_ok=True)

    capture = folder / f"{name}.csv"

    save_capture(capture, rows)

    try:
        summary, samples = analyze_accuracy(
            config, batch, capture
        )

    except ValueError as exc:

        require(
            expected_exception is not None
            and expected_exception in str(exc),
            f"Unexpected exception: {exc}"
        )

        result = {
            "test_case": name,
            "expected": "FAIL",
            "actual": "REJECTED",
            "test_status": "PASS",
            "reason": str(exc),
        }

    else:

        require(
            expected_exception is None,
            "Expected capture rejection"
        )

        require(
            summary["status"] == "FAIL",
            f"Undetected fault: {name}"
        )

        if check is not None:
            require(
                check(summary),
                f"Incorrect fault detection: {name}"
            )

        result = {
            "test_case": name,
            "expected": "FAIL",
            "actual": "FAIL",
            "test_status": "PASS",
            "reason": "; ".join(summary["errors"]),
        }

        (folder / f"{name}_summary.json").write_text(
            json.dumps(summary, indent=4) + "\n"
        )

    fault_rows.append(result)

    print(
        f"{name:30s} | "
        f"actual={result['actual']} | TEST=PASS"
    )


# 1. Incorrect input data

rows = copy.deepcopy(baseline)

rows[input_positions[100]]["A"] ^= 1

run_fault(
    "fault_input",
    rows,
    lambda s: s["input_errors"] == 1
)


# 2. Incorrect intermediate MAC output

rows = copy.deepcopy(baseline)

rows[output_positions[0]]["actual_y"] ^= 1

run_fault(
    "fault_intermediate_output",
    rows,
    lambda s: (
        s["output_errors"] == 1
        and s["golden_mismatches"] == 0
    )
)


# 3. Incorrect final MAC output

rows = copy.deepcopy(baseline)

rows[output_positions[7]]["actual_y"] ^= 1

run_fault(
    "fault_final_output",
    rows,
    lambda s: (
        s["output_errors"] == 1
        and s["golden_mismatches"] == 1
    )
)


# 4. Incorrect latency

rows = copy.deepcopy(baseline)

keys = [
    "valid_out",
    "expected_valid",
    "actual_y",
    "expected_y",
    "output_index",
]

for i in reversed(output_positions):

    for key in keys:
        rows[i + 1][key] = baseline[i][key]

for key in keys:
    rows[output_positions[0]][key] = 0

run_fault(
    "fault_latency",
    rows,
    lambda s: (
        s["measured_latencies"] == [3]
        and s["timing_errors"] > 0
    )
)


# 5. Missing final sample

rows = copy.deepcopy(baseline)

rows[output_positions[7]]["valid_out"] = 0

run_fault(
    "fault_missing_final_sample",
    rows,
    expected_exception="Incorrect final output count"
)


# 6. Incorrect final sample index

rows = copy.deepcopy(baseline)

rows[output_positions[7]]["output_index"] = 15

run_fault(
    "fault_sample_index",
    rows,
    expected_exception="Output index mismatch"
)


# 7. Hardware self-test failure

rows = copy.deepcopy(baseline)

for row in rows:

    if row["done"]:
        row["pass"] = 0
        row["fail"] = 1

run_fault(
    "fault_hardware_fail",
    rows,
    lambda s: s["hardware_fail"] == 1
)


# =============================================
# SAVE SELFTEST RESULTS
# =============================================

write_csv(
    OUT / "batch_selftest_summary.csv",
    summary_rows
)

write_csv(
    OUT / "all_synthetic_samples.csv",
    sample_rows
)

write_csv(
    OUT / "final_metric_comparison.csv",
    final_rows
)

write_csv(
    OUT / "fault_selftest_summary.csv",
    fault_rows
)

require(len(summary_rows) == 50, "Missing batches")
require(len(sample_rows) == 5000, "Missing samples")
require(len(final_rows) == 5, "Missing configurations")
require(len(fault_rows) == 7, "Missing fault tests")

total_vectors = sum(
    row["output_vectors"]
    for row in summary_rows
)

total_mismatches = sum(
    row["golden_mismatches"]
    for row in summary_rows
)

require(total_vectors == 40000, "Incorrect vector total")
require(total_mismatches == 0, "Unexpected mismatch")

print("\n========== FINAL SELFTEST SUMMARY ==========")
print("Data source        : SYNTHETIC_SELFTEST")
print("Normal batches     : 50/50 PASS")
print("Fault test cases   : 7/7 PASS")
print("Configurations     : 5/5 PASS")
print("Total vectors      :", total_vectors)
print("Total samples      :", len(sample_rows))
print("Golden mismatches  :", total_mismatches)
print("Metric comparison  : 5/5 PASS")
print("HW-08.8.5 SELFTEST: PASS")
