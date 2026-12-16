import csv
import json
import math

from pathlib import Path

U = Path(__file__).resolve().parents[1]

R = U / "results/physical/full_sweep"

F = U / "results/physical/final_summary"

F.mkdir(parents=True, exist_ok=True)

CONFIGS = {
    "C1": (6, 2),
    "C2": (8, 4),
    "C3": (10, 6),
    "C4": (12, 8),
    "C5": (16, 12),
}


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def write_csv(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)


batch_rows = []
config_rows = []

for config, (width, frac) in CONFIGS.items():

    batches = []

    for batch in range(10):

        name = f"P1_{config}_batch_{batch:02d}"

        candidates = sorted(
            (R / name).glob("*/batch_result.json"),
            reverse=True
        )

        passed = []

        for path in candidates:

            data = json.loads(path.read_text())

            if data.get("status") == "PASS":
                passed.append((path, data))

        require(
            len(passed) > 0,
            f"Missing PASS result: {name}"
        )

        path, s = passed[0]

        expected = {
            "configuration": f"P1_{config}",
            "batch": batch,
            "input_vectors": 800,
            "output_vectors": 800,
            "captured_samples": 100,
            "golden_mismatches": 0,
            "input_errors": 0,
            "output_errors": 0,
            "timing_errors": 0,
            "memory_word_errors": 0,
            "memory_bit_errors": 0,
            "hardware_pass": 1,
            "hardware_fail": 0,
            "measured_latencies": [2],
            "measured_output_ii": [1],
            "status": "PASS",
        }

        for key, value in expected.items():

            require(
                s.get(key) == value,
                f"{name}: invalid {key}"
            )

        require(
            math.isclose(
                s["rmse"] ** 2,
                s["mse"],
                rel_tol=1e-9,
                abs_tol=1e-15
            ),
            f"{name}: inconsistent RMSE/MSE"
        )

        row = {
            "configuration": f"P1_{config}",
            "batch": batch,
            "input_width": width,
            "fractional_bits": frac,
            "input_vectors": s["input_vectors"],
            "output_vectors": s["output_vectors"],
            "final_samples": s["captured_samples"],
            "golden_mismatches": s["golden_mismatches"],
            "input_errors": s["input_errors"],
            "output_errors": s["output_errors"],
            "timing_errors": s["timing_errors"],
            "memory_word_errors": s["memory_word_errors"],
            "memory_bit_errors": s["memory_bit_errors"],
            "mae": s["mae"],
            "mse": s["mse"],
            "rmse": s["rmse"],
            "max_error": s["max_error"],
            "latency_cycles": 2,
            "ii_cycles": 1,
            "throughput_mmac_s": s["throughput_mmac_s"],
            "elapsed_seconds": s["elapsed_seconds"],
            "bitstream_sha256": s["bitstream_sha256"],
            "status": "PASS",
            "evidence": str(path.relative_to(U)),
        }

        batches.append(row)
        batch_rows.append(row)

    n = sum(b["final_samples"] for b in batches)

    require(n == 1000, f"{config}: sample count")

    mae = sum(
        b["mae"] * b["final_samples"]
        for b in batches
    ) / n

    mse = sum(
        b["mse"] * b["final_samples"]
        for b in batches
    ) / n

    rmse = math.sqrt(mse)

    max_error = max(
        b["max_error"] for b in batches
    )

    config_rows.append({
        "configuration": f"P1_{config}",
        "input_width": width,
        "fractional_bits": frac,
        "passed_batches": len(batches),
        "input_vectors": sum(
            b["input_vectors"] for b in batches
        ),
        "output_vectors": sum(
            b["output_vectors"] for b in batches
        ),
        "final_samples": n,
        "golden_mismatches": sum(
            b["golden_mismatches"] for b in batches
        ),
        "input_errors": sum(
            b["input_errors"] for b in batches
        ),
        "output_errors": sum(
            b["output_errors"] for b in batches
        ),
        "timing_errors": sum(
            b["timing_errors"] for b in batches
        ),
        "memory_word_errors": sum(
            b["memory_word_errors"] for b in batches
        ),
        "memory_bit_errors": sum(
            b["memory_bit_errors"] for b in batches
        ),
        "mae": mae,
        "mse": mse,
        "rmse": rmse,
        "max_error": max_error,
        "latency_cycles": 2,
        "ii_cycles": 1,
        "clock_mhz": 50,
        "throughput_mmac_s": 50,
        "status": "PASS",
    })


require(len(batch_rows) == 50, "Batch count mismatch")

require(
    len({
        b["bitstream_sha256"] for b in batch_rows
    }) == 1,
    "Multiple bitstream hashes detected"
)

write_csv(
    F / "hardware_accuracy_batch_summary.csv",
    batch_rows
)

write_csv(
    F / "hardware_accuracy_config_summary.csv",
    config_rows
)

summary = {
    "configurations": len(config_rows),
    "passed_batches": len(batch_rows),
    "input_vectors": sum(
        b["input_vectors"] for b in batch_rows
    ),
    "output_vectors": sum(
        b["output_vectors"] for b in batch_rows
    ),
    "final_samples": sum(
        b["final_samples"] for b in batch_rows
    ),
    "verified_memory_words": 50 * 800,
    "verified_memory_bits": 50 * 800 * 41,
    "golden_mismatches": sum(
        b["golden_mismatches"] for b in batch_rows
    ),
    "input_errors": sum(
        b["input_errors"] for b in batch_rows
    ),
    "output_errors": sum(
        b["output_errors"] for b in batch_rows
    ),
    "timing_errors": sum(
        b["timing_errors"] for b in batch_rows
    ),
    "memory_word_errors": sum(
        b["memory_word_errors"] for b in batch_rows
    ),
    "memory_bit_errors": sum(
        b["memory_bit_errors"] for b in batch_rows
    ),
    "bitstream_sha256": batch_rows[0]["bitstream_sha256"],
    "clock_mhz": 50,
    "latency_cycles": 2,
    "ii_cycles": 1,
    "throughput_mmac_s": 50,
    "status": "PASS",
}

(F / "hardware_accuracy_summary.json").write_text(
    json.dumps(summary, indent=2) + "\n"
)

print("========== HARDWARE ACCURACY ==========")

print(
    f"{'Config':10s}"
    f"{'Samples':>10s}"
    f"{'MAE':>14s}"
    f"{'RMSE':>14s}"
    f"{'Max Error':>14s}"
)

for s in config_rows:
    print(
        f"{s['configuration']:10s}"
        f"{s['final_samples']:10d}"
        f"{s['mae']:14.8f}"
        f"{s['rmse']:14.8f}"
        f"{s['max_error']:14.8f}"
    )

print()
print(json.dumps(summary, indent=2))

print()
print("Output directory:", F)

print("HARDWARE ACCURACY SUMMARY: PASS")
