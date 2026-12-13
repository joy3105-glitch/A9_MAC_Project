import argparse
import csv
import json
import math
from pathlib import Path

from analyze_functional_capture import (
    B,
    WIDTHS,
    analyze,
    load_capture,
    load_vectors,
    signed,
)

ROM = B / "rom" / "accuracy"

VECTOR_COUNT = 800
VECTOR_LENGTH = 8
SAMPLES_PER_BATCH = 100
OUTPUT_FRAC = 4


def require(condition, message):
    if not condition:
        raise ValueError(message)


def calculate_metrics(errors):
    require(len(errors) > 0, "Empty error list")

    require(
        all(math.isfinite(e) for e in errors),
        "Invalid numerical error"
    )

    n = len(errors)

    mae = sum(abs(e) for e in errors) / n
    mse = sum(e * e for e in errors) / n

    return {
        "mae": mae,
        "mse": mse,
        "rmse": math.sqrt(mse),
        "max_error": max(abs(e) for e in errors),
    }


def analyze_accuracy(config, batch, capture):

    require(config in WIDTHS, "Invalid configuration")
    require(0 <= batch < 10, "Invalid batch")

    vector_file = (
        ROM / config / f"batch_{batch:02d}.csv"
    )

    reference_file = (
        ROM / config / "final_reference.csv"
    )

    vectors = load_vectors(
        vector_file, VECTOR_COUNT
    )

    # Verify every MAC operation and timing
    functional = analyze(
        f"P1_{config}",
        capture,
        vector_file=vector_file,
        expected_count=VECTOR_COUNT,
    )

    # Read floating-point reference
    with reference_file.open(newline="") as f:
        reference = list(csv.DictReader(f))

    require(
        len(reference) == 1000,
        "Incorrect reference sample count"
    )

    start = batch * SAMPLES_PER_BATCH

    reference = reference[
        start:start + SAMPLES_PER_BATCH
    ]

    # Locate the captured benchmark run
    rows = load_capture(capture)

    starts = [
        i for i in range(1, len(rows))
        if rows[i]["running"] == 1
        and rows[i - 1]["running"] == 0
    ]

    require(
        len(starts) == 1,
        "Expected one complete run"
    )

    begin = starts[0]

    end = next(
        (
            i for i in range(begin, len(rows))
            if rows[i]["done"] == 1
        ),
        None
    )

    require(end is not None, "Missing done")

    run = rows[begin:end + 1]

    outputs = [
        row for row in run
        if row["valid_out"] == 1
    ]

    # Extract only final MAC output of each sequence
    final_outputs = [
        row for row in outputs
        if row["output_index"] % VECTOR_LENGTH == 7
    ]

    require(
        len(final_outputs) == SAMPLES_PER_BATCH,
        "Incorrect final output count"
    )

    samples = []
    errors = []
    mismatches = 0

    for i, (row, ref) in enumerate(
        zip(final_outputs, reference)
    ):
        sample_id = start + i
        vector_index = i * VECTOR_LENGTH + 7

        require(
            row["output_index"] == vector_index,
            "Output index mismatch"
        )

        require(
            int(ref["sample_id"]) == sample_id,
            "Reference sample ID mismatch"
        )

        actual_code = signed(
            row["actual_y"], 8
        )

        expected_code = int(
            ref["expected_code"]
        )

        require(
            expected_code == vectors[vector_index][3],
            "Inconsistent reference data"
        )

        actual_fixed = (
            actual_code / (2 ** OUTPUT_FRAC)
        )

        float_reference = float(
            ref["float_reference"]
        )

        require(
            math.isfinite(float_reference),
            "Invalid floating-point reference"
        )

        error = actual_fixed - float_reference

        mismatch = int(
            actual_code != expected_code
        )

        mismatches += mismatch
        errors.append(error)

        samples.append({
            "configuration": f"P1_{config}",
            "batch": batch,
            "sample_index": i,
            "sample_id": sample_id,
            "vector_index": vector_index,
            "actual_code": actual_code,
            "expected_code": expected_code,
            "actual_fixed": actual_fixed,
            "float_reference": float_reference,
            "signed_error": error,
            "absolute_error": abs(error),
            "golden_mismatch": mismatch,
        })

    metrics = calculate_metrics(errors)

    status = (
        "PASS"
        if functional["status"] == "PASS"
        and mismatches == 0
        else "FAIL"
    )

    summary = {
        "configuration": f"P1_{config}",
        "batch": batch,
        "expected_vectors": VECTOR_COUNT,
        "input_vectors": functional["input_vectors"],
        "output_vectors": functional["output_vectors"],
        "expected_samples": SAMPLES_PER_BATCH,
        "captured_samples": len(samples),
        "golden_mismatches": mismatches,
        "input_errors": functional["input_errors"],
        "output_errors": functional["output_errors"],
        "timing_errors": functional["timing_errors"],
        "measured_latencies": functional[
            "measured_latencies"
        ],
        "measured_output_ii": functional[
            "measured_output_ii"
        ],
        "throughput_mmac_s": functional[
            "throughput_mmac_s"
        ],
        "hardware_pass": functional["hardware_pass"],
        "hardware_fail": functional["hardware_fail"],
        **metrics,
        "capture_file": str(capture),
        "status": status,
        "errors": functional["errors"],
    }

    return summary, samples


def write_results(summary, samples, output):

    output.mkdir(parents=True, exist_ok=True)

    batch = summary["batch"]

    summary_file = (
        output / f"batch_{batch:02d}_summary.json"
    )

    samples_file = (
        output / f"batch_{batch:02d}_samples.csv"
    )

    summary_file.write_text(
        json.dumps(summary, indent=4) + "\n"
    )

    with samples_file.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(samples[0])
        )
        writer.writeheader()
        writer.writerows(samples)

    print(json.dumps(summary, indent=4))

    print("Summary file:", summary_file)
    print("Samples file:", samples_file)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--config",
        required=True,
        choices=list(WIDTHS),
    )

    parser.add_argument(
        "--batch",
        required=True,
        type=int,
        choices=range(10),
    )

    parser.add_argument(
        "--capture",
        required=True,
        type=Path,
    )

    parser.add_argument(
        "--output",
        required=True,
        type=Path,
    )

    args = parser.parse_args()

    summary, samples = analyze_accuracy(
        args.config,
        args.batch,
        args.capture,
    )

    write_results(
        summary,
        samples,
        args.output,
    )

    print(
        "ACCURACY CAPTURE RESULT:",
        summary["status"]
    )

    if summary["status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
