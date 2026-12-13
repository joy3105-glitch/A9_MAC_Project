import argparse
import csv
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

VECTOR_LENGTH = 8
SAMPLES_PER_BATCH = 100
OUTPUT_FRAC = 4


def analyze_batch(config, batch):

    batch_name = f"batch_{batch:02d}"

    actual_file = (
        ROOT / "results" / "accuracy_sweep"
        / config / f"{batch_name}_actual.csv"
    )

    reference_file = (
        ROOT / "rom" / "accuracy"
        / config / "final_reference.csv"
    )

    with actual_file.open() as f:
        actual = list(csv.DictReader(f))

    with reference_file.open() as f:
        all_reference = list(csv.DictReader(f))

    start = batch * SAMPLES_PER_BATCH
    end = start + SAMPLES_PER_BATCH

    reference = all_reference[start:end]

    if len(actual) != SAMPLES_PER_BATCH:
        raise ValueError("Incorrect actual sample count")

    if len(reference) != SAMPLES_PER_BATCH:
        raise ValueError("Incorrect reference sample count")

    mismatches = 0
    absolute_errors = []

    print("======================================")
    print("MAC ACCURACY BATCH VERIFICATION")
    print("======================================")
    print(f"Configuration : P1-{config}")
    print(f"Batch         : {batch:02d}")
    print()

    for i, (a, r) in enumerate(zip(actual, reference)):

        sample_index = int(a["sample_index"])
        vector_index = int(a["vector_index"])
        sample_id = int(r["sample_id"])

        actual_code = int(a["actual_code"])
        expected_code = int(r["expected_code"])

        if sample_index != i:
            raise ValueError("Local sample index mismatch")

        if sample_id != start + i:
            raise ValueError("Global sample index mismatch")

        if vector_index != i * VECTOR_LENGTH + 7:
            raise ValueError("Vector index mismatch")

        if not -128 <= actual_code <= 127:
            raise ValueError("Invalid output code")

        if actual_code != expected_code:
            mismatches += 1

        actual_fixed = actual_code / (2 ** OUTPUT_FRAC)

        float_reference = float(r["float_reference"])

        error = abs(actual_fixed - float_reference)

        absolute_errors.append(error)

        if i < 5:
            print(
                f"Sample {sample_id:4d}: "
                f"actual={actual_code:4d}, "
                f"expected={expected_code:4d}, "
                f"fixed={actual_fixed:.6f}, "
                f"float={float_reference:.6f}, "
                f"error={error:.8f}"
            )

    count = len(absolute_errors)

    mae = sum(absolute_errors) / count

    rmse = math.sqrt(
        sum(e * e for e in absolute_errors) / count
    )

    max_error = max(absolute_errors)

    print()
    print("========== FINAL SUMMARY ==========")
    print(f"Captured samples : {count}")
    print(f"Golden mismatches: {mismatches}")
    print(f"MAE              : {mae:.10f}")
    print(f"RMSE             : {rmse:.10f}")
    print(f"Max Error        : {max_error:.10f}")

    if mismatches == 0:
        print("ACCURACY BATCH VERIFICATION: PASS")
    else:
        print("ACCURACY BATCH VERIFICATION: FAIL")
        raise SystemExit(1)


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--config",
        choices=["C1", "C2", "C3", "C4", "C5"],
        required=True
    )

    parser.add_argument(
        "--batch",
        type=int,
        choices=range(10),
        required=True
    )

    args = parser.parse_args()

    analyze_batch(args.config, args.batch)
