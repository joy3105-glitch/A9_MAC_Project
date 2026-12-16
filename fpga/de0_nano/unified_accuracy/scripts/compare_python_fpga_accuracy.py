import csv
import json
import math
import hashlib

from pathlib import Path

U = Path(__file__).resolve().parents[1]
B = U.parent / "benchmark"

R = U / "results/physical/full_sweep"
F = U / "results/physical/final_summary"

F.mkdir(parents=True, exist_ok=True)

CONFIGS = ["C1", "C2", "C3", "C4", "C5"]


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def read_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)


def sha256(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def close(a, b):
    return math.isclose(
        float(a),
        float(b),
        rel_tol=1e-12,
        abs_tol=1e-15
    )


python_summary = {
    r["config"]: r
    for r in read_csv(
        B / "rom/accuracy/accuracy_summary.csv"
    )
}

hardware_summary = {
    r["configuration"]: r
    for r in read_csv(
        F / "hardware_accuracy_config_summary.csv"
    )
}

batch_summary = read_csv(
    F / "hardware_accuracy_batch_summary.csv"
)

require(
    len(batch_summary) == 50,
    "Expected 50 batches"
)

batch_index = {
    (r["configuration"], int(r["batch"])): r
    for r in batch_summary
}

require(
    len(batch_index) == 50,
    "Duplicate batch detected"
)

comparison = []
all_samples = []
manifest = []

for config in CONFIGS:

    name = f"P1_{config}"

    references = read_csv(
        B / "rom/accuracy" /
        config / "final_reference.csv"
    )

    ref = {
        int(r["sample_id"]): r
        for r in references
    }

    require(
        len(references) == len(ref) == 1000,
        f"{config}: invalid reference count"
    )

    require(
        set(ref) == set(range(1000)),
        f"{config}: reference ID mismatch"
    )

    samples = []

    for batch in range(10):

        row = batch_index[(name, batch)]

        result_file = U / row["evidence"]

        result = json.loads(
            result_file.read_text()
        )

        require(
            result["status"] == "PASS",
            f"{name}: batch not PASS"
        )

        require(
            result["configuration"] == name
            and result["batch"] == batch,
            "Batch metadata mismatch"
        )

        folder = result_file.parent

        sample_file = (
            folder / "analysis" /
            f"batch_{batch:02d}_samples.csv"
        )

        checks = {
            "raw_capture.csv":
                result["raw_capture_sha256"],

            "normalized_capture.csv":
                result["normalized_capture_sha256"],

            f"analysis/batch_{batch:02d}_samples.csv":
                result["samples_sha256"],
        }

        for filename, expected_hash in checks.items():

            path = folder / filename

            actual_hash = sha256(path)

            require(
                actual_hash == expected_hash,
                f"SHA256 mismatch: {path}"
            )

            manifest.append({
                "configuration": name,
                "batch": batch,
                "file": str(path.relative_to(U)),
                "sha256": actual_hash,
                "status": "PASS"
            })

        rows = read_csv(sample_file)

        require(
            len(rows) == 100,
            f"{name}: batch sample count"
        )

        for i, s in enumerate(rows):

            sample_id = batch * 100 + i

            require(
                s["configuration"] == name
                and int(s["batch"]) == batch
                and int(s["sample_id"]) == sample_id
                and int(s["sample_index"]) == i
                and int(s["vector_index"]) == i * 8 + 7,
                f"{name}: sample metadata mismatch"
            )

            p = ref[sample_id]

            actual_code = int(s["actual_code"])
            expected_code = int(p["expected_code"])

            require(
                -128 <= actual_code <= 127,
                "Output code outside signed 8-bit range"
            )

            require(
                actual_code == expected_code
                and int(s["expected_code"]) == expected_code
                and int(s["golden_mismatch"]) == 0,
                f"{name}: Golden mismatch at {sample_id}"
            )

            actual_fixed = actual_code / 16.0

            float_reference = float(
                p["float_reference"]
            )

            signed_error = (
                actual_fixed - float_reference
            )

            absolute_error = abs(signed_error)

            require(
                close(actual_fixed, s["actual_fixed"])
                and close(actual_fixed, p["expected_fixed"])
                and close(float_reference, s["float_reference"])
                and close(signed_error, s["signed_error"])
                and close(absolute_error, s["absolute_error"])
                and close(absolute_error, p["absolute_error"]),
                f"{name}: numerical mismatch at {sample_id}"
            )

            samples.append({
                "configuration": name,
                "batch": batch,
                "sample_id": sample_id,
                "fpga_code": actual_code,
                "python_code": expected_code,
                "fpga_fixed": actual_fixed,
                "python_fixed": float(p["expected_fixed"]),
                "float_reference": float_reference,
                "signed_error": signed_error,
                "absolute_error": absolute_error,
                "code_difference": actual_code - expected_code,
                "status": "PASS"
            })

    require(
        len(samples) == 1000,
        f"{name}: total sample count"
    )

    require(
        [s["sample_id"] for s in samples]
        == list(range(1000)),
        f"{name}: duplicate or missing sample"
    )

    errors = [
        s["signed_error"]
        for s in samples
    ]

    n = len(errors)

    mae = math.fsum(
        abs(e) for e in errors
    ) / n

    mse = math.fsum(
        e * e for e in errors
    ) / n

    rmse = math.sqrt(mse)

    max_error = max(
        abs(e) for e in errors
    )

    p = python_summary[config]
    h = hardware_summary[name]

    for key, value in {
        "mae": mae,
        "rmse": rmse,
        "max_error": max_error
    }.items():

        require(
            close(value, p[key]),
            f"{name}: Python {key} mismatch"
        )

        require(
            close(value, h[key]),
            f"{name}: FPGA {key} mismatch"
        )

    require(
        close(mse, h["mse"]),
        f"{name}: MSE mismatch"
    )

    comparison.append({
        "configuration": name,
        "samples": n,
        "matched_codes": n,
        "golden_mismatches": 0,

        "python_mae": float(p["mae"]),
        "fpga_mae": mae,
        "mae_difference": abs(
            mae - float(p["mae"])
        ),

        "python_rmse": float(p["rmse"]),
        "fpga_rmse": rmse,
        "rmse_difference": abs(
            rmse - float(p["rmse"])
        ),

        "python_max_error": float(p["max_error"]),
        "fpga_max_error": max_error,
        "max_error_difference": abs(
            max_error - float(p["max_error"])
        ),

        "status": "PASS"
    })

    all_samples.extend(samples)

    print(
        f"{name}: 1000/1000 samples matched | "
        f"MAE={mae:.8f} | "
        f"RMSE={rmse:.8f} | "
        f"MAX={max_error:.8f} | PASS"
    )

require(
    len(all_samples) == 5000,
    "Expected 5000 samples"
)

require(
    len(manifest) == 150,
    "Expected 150 verified file hashes"
)

write_csv(
    F / "python_fpga_accuracy_comparison.csv",
    comparison
)

write_csv(
    F / "hardware_accuracy_all_samples.csv",
    all_samples
)

write_csv(
    F / "accuracy_evidence_manifest.csv",
    manifest
)

summary = {
    "configurations": 5,
    "batches": 50,
    "compared_samples": 5000,
    "matched_codes": 5000,
    "golden_mismatches": 0,
    "verified_file_hashes": 150,
    "max_mae_difference": max(
        r["mae_difference"] for r in comparison
    ),
    "max_rmse_difference": max(
        r["rmse_difference"] for r in comparison
    ),
    "max_error_difference": max(
        r["max_error_difference"] for r in comparison
    ),
    "status": "PASS"
}

(F / "python_fpga_comparison_summary.json").write_text(
    json.dumps(summary, indent=2) + "\n"
)

print()
print(json.dumps(summary, indent=2))
print()
print("PYTHON-FPGA ACCURACY COMPARISON: PASS")
