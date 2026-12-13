import csv
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parents[2]

RESULTS = ROOT / "results" / "accuracy_sweep"
ROM = ROOT / "rom" / "accuracy"

CONFIGS = {
    "C1": (6, 2),
    "C2": (8, 4),
    "C3": (10, 6),
    "C4": (12, 8),
    "C5": (16, 12),
}

BATCH_COUNT = 10
SAMPLES_PER_BATCH = 100
VECTOR_LENGTH = 8
OUTPUT_FRAC = 4
TOLERANCE = 1e-8


def read_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(rows[0].keys())
        )
        writer.writeheader()
        writer.writerows(rows)


def require(condition, message):
    if not condition:
        raise ValueError(message)


# =============================================
# Load previous numerical research results
# =============================================

old_rows = read_csv(
    PROJECT_ROOT / "results" / "bitwidth_sweep.csv"
)

old_results = {
    row["name"]: row
    for row in old_rows
}

require(
    len(old_rows) == 5
    and set(old_results) == set(CONFIGS),
    "Invalid original bit-width results"
)

# =============================================
# Verify batch execution summary
# =============================================

batch_rows = read_csv(
    RESULTS / "batch_summary.csv"
)

expected_keys = {
    (config, batch)
    for config in CONFIGS
    for batch in range(BATCH_COUNT)
}

actual_keys = {
    (row["config"], int(row["batch"]))
    for row in batch_rows
}

require(
    len(batch_rows) == 50
    and actual_keys == expected_keys,
    "Missing or duplicate batches"
)

for row in batch_rows:

    require(
        row["status"] == "PASS"
        and int(row["vectors"]) == 800
        and int(row["captured_samples"]) == 100
        and int(row["total_errors"]) == 0,
        f"Invalid batch: {row}"
    )


summary_rows = []
all_sample_rows = []

print("======================================")
print("MAC ACCURACY BENCHMARK FINAL SUMMARY")
print("======================================")

for config, (iw, inf) in CONFIGS.items():

    reference = read_csv(
        ROM / config / "final_reference.csv"
    )

    require(
        len(reference) == 1000,
        f"{config}: incorrect reference count"
    )

    sample_rows = []
    absolute_errors = []
    mismatches = 0

    # =========================================
    # Read actual MAC outputs from all batches
    # =========================================

    for batch in range(BATCH_COUNT):

        actual = read_csv(
            RESULTS / config
            / f"batch_{batch:02d}_actual.csv"
        )

        require(
            len(actual) == SAMPLES_PER_BATCH,
            f"{config} batch {batch}: invalid count"
        )

        for i, a in enumerate(actual):

            sample_id = (
                batch * SAMPLES_PER_BATCH + i
            )

            r = reference[sample_id]

            require(
                int(a["sample_index"]) == i,
                "Local sample index mismatch"
            )

            require(
                int(a["vector_index"])
                == i * VECTOR_LENGTH + 7,
                "Vector index mismatch"
            )

            require(
                int(r["sample_id"]) == sample_id,
                "Reference sample index mismatch"
            )

            actual_code = int(a["actual_code"])
            expected_code = int(r["expected_code"])

            require(
                -128 <= actual_code <= 127,
                "Invalid actual output code"
            )

            mismatch = int(
                actual_code != expected_code
            )

            mismatches += mismatch

            actual_fixed = (
                actual_code / (2 ** OUTPUT_FRAC)
            )

            float_reference = float(
                r["float_reference"]
            )

            require(
                math.isfinite(float_reference),
                "Invalid floating-point reference"
            )

            error = abs(
                actual_fixed - float_reference
            )

            absolute_errors.append(error)

            sample_rows.append({
                "config": config,
                "architecture": "P1",
                "sample_id": sample_id,
                "batch": batch,
                "vector_index": int(
                    a["vector_index"]
                ),
                "actual_code": actual_code,
                "expected_code": expected_code,
                "actual_fixed": actual_fixed,
                "float_reference": float_reference,
                "absolute_error": error,
                "golden_mismatch": mismatch,
            })

    # =========================================
    # Calculate metrics over all 1000 samples
    # =========================================

    n = len(absolute_errors)

    require(
        n == 1000,
        f"{config}: invalid final sample count"
    )

    mae = sum(absolute_errors) / n

    mse = sum(
        e * e for e in absolute_errors
    ) / n

    rmse = math.sqrt(mse)

    max_error = max(absolute_errors)

    # =========================================
    # Compare with original numerical results
    # =========================================

    old = old_results[config]

    require(
        int(old["input_width"]) == iw
        and int(old["input_frac"]) == inf,
        f"{config}: configuration mismatch"
    )

    old_mae = float(old["mae"])
    old_rmse = float(old["rmse"])
    old_max = float(old["max_error"])

    delta_mae = abs(mae - old_mae)
    delta_rmse = abs(rmse - old_rmse)
    delta_max = abs(max_error - old_max)

    status = "PASS" if (
        mismatches == 0
        and delta_mae <= TOLERANCE
        and delta_rmse <= TOLERANCE
        and delta_max <= TOLERANCE
    ) else "FAIL"

    summary_rows.append({
        "config": config,
        "architecture": "P1",
        "input_width": iw,
        "input_frac": inf,
        "acc_width": 2 * iw + 3,
        "acc_frac": 2 * inf,
        "output_width": 8,
        "output_frac": OUTPUT_FRAC,
        "batches": BATCH_COUNT,
        "samples": n,
        "vectors": n * VECTOR_LENGTH,
        "golden_mismatches": mismatches,
        "mae": mae,
        "mse": mse,
        "rmse": rmse,
        "max_error": max_error,
        "reference_mae": old_mae,
        "reference_rmse": old_rmse,
        "reference_max_error": old_max,
        "delta_mae": delta_mae,
        "delta_rmse": delta_rmse,
        "delta_max_error": delta_max,
        "status": status,
    })

    all_sample_rows.extend(sample_rows)

    write_csv(
        RESULTS / config / "actual_samples.csv",
        sample_rows
    )

    print()
    print(f"========== P1-{config} ==========")
    print(f"Samples          : {n}")
    print(f"Golden mismatches: {mismatches}")
    print(f"Actual MAE       : {mae:.10f}")
    print(f"Reference MAE    : {old_mae:.10f}")
    print(f"Actual RMSE      : {rmse:.10f}")
    print(f"Reference RMSE   : {old_rmse:.10f}")
    print(f"Actual Max Error : {max_error:.10f}")
    print(f"Reference Max    : {old_max:.10f}")
    print(f"Delta MAE        : {delta_mae:.3e}")
    print(f"Delta RMSE       : {delta_rmse:.3e}")
    print(f"Delta Max Error  : {delta_max:.3e}")
    print(f"Comparison       : {status}")


# =============================================
# Save final result files
# =============================================

write_csv(
    RESULTS / "accuracy_final_summary.csv",
    summary_rows
)

write_csv(
    RESULTS / "all_actual_samples.csv",
    all_sample_rows
)

passed = sum(
    row["status"] == "PASS"
    for row in summary_rows
)

total_mismatches = sum(
    row["golden_mismatches"]
    for row in summary_rows
)

print()
print("========== FINAL SUMMARY ==========")
print(f"Configurations   : {len(summary_rows)}")
print(f"Passed configs   : {passed}")
print(f"Total samples    : {len(all_sample_rows)}")
print(f"Golden mismatches: {total_mismatches}")

if (
    passed == 5
    and len(all_sample_rows) == 5000
    and total_mismatches == 0
):
    print("ACCURACY FINAL COMPARISON: PASS")
else:
    print("ACCURACY FINAL COMPARISON: FAIL")
    raise SystemExit(1)
