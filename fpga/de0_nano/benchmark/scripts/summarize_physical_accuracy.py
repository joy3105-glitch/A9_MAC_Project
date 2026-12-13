import argparse
import csv
import json
import math
from pathlib import Path

from analyze_functional_capture import B, WIDTHS

from analyze_accuracy_capture import (
    analyze_accuracy,
    calculate_metrics,
)

TOLERANCE = 1e-8

PHYSICAL = B / "results" / "physical_test"

SIMULATION = (
    B / "results" / "accuracy_sweep"
    / "accuracy_final_summary.csv"
)

ROM = B / "rom" / "accuracy"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def write_csv(path, rows):

    path.parent.mkdir(
        parents=True, exist_ok=True
    )

    with path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0])
        )

        writer.writeheader()
        writer.writerows(rows)


def summarize(input_dir, output_dir, selftest=False):

    with SIMULATION.open(newline="") as f:
        simulation = {
            row["config"]: row
            for row in csv.DictReader(f)
        }

    data_source = (
        "SYNTHETIC_SELFTEST"
        if selftest
        else "USER_SUPPLIED_FPGA_CAPTURE"
    )

    batch_rows = []
    final_rows = []
    all_samples = []

    for config in WIDTHS:

        cfg = f"P1_{config}"

        reference = simulation[config]

        require(
            reference["status"] == "PASS",
            "Invalid simulation reference"
        )

        config_samples = []
        completed = 0
        failed = 0
        tested = 0
        mismatches = 0

        print(f"\n========== {cfg} ==========")

        for batch in range(10):

            name = f"batch_{batch:02d}"

            capture = (
                input_dir / config
                / f"{name}_capture.csv"
            )

            record = {
                "configuration": cfg,
                "batch": batch,
                "expected_vectors": 800,
                "expected_samples": 100,
                "captured_samples": 0,
                "golden_mismatches": "",
                "mae": "",
                "mse": "",
                "rmse": "",
                "max_error": "",
                "capture_file": str(capture),
                "data_source": data_source,
                "status": "NOT_TESTED",
                "notes": "",
            }

            if not capture.is_file():

                batch_rows.append(record)

                print(f"{name}: NOT_TESTED")

                continue

            tested += 1

            try:

                summary, samples = analyze_accuracy(
                    config, batch, capture
                )

                require(
                    len(samples) == 100,
                    "Incorrect sample count"
                )

                expected_ids = list(
                    range(batch * 100,
                          batch * 100 + 100)
                )

                require(
                    [s["sample_id"] for s in samples]
                    == expected_ids,
                    "Incorrect sample IDs"
                )

                record["captured_samples"] = len(samples)

                record["golden_mismatches"] = (
                    summary["golden_mismatches"]
                )

                mismatches += summary[
                    "golden_mismatches"
                ]

                for key in (
                    "mae", "mse",
                    "rmse", "max_error"
                ):
                    record[key] = summary[key]

                record["status"] = summary["status"]

                record["notes"] = "; ".join(
                    summary["errors"]
                )

                if summary["status"] == "PASS":

                    completed += 1

                    for sample in samples:
                        sample["data_source"] = data_source

                    config_samples.extend(samples)

                else:

                    failed += 1

            except (
                ValueError,
                AssertionError,
                KeyError,
                OSError,
            ) as exc:

                failed += 1

                record["status"] = "FAIL"

                record["notes"] = (
                    f"{type(exc).__name__}: {exc}"
                )

            batch_rows.append(record)

            print(
                f"{name}: {record['status']} | "
                f"samples={record['captured_samples']}"
            )

        result = {
            "configuration": cfg,
            "expected_batches": 10,
            "tested_batches": tested,
            "passed_batches": completed,
            "failed_batches": failed,
            "expected_samples": 1000,
            "captured_samples": len(config_samples),
            "golden_mismatches": (
                mismatches if tested else ""
            ),
            "data_source": data_source,
        }

        for key in (
            "mae", "mse",
            "rmse", "max_error"
        ):

            result[key] = ""

            result[f"simulation_{key}"] = float(
                reference[key]
            )

            result[f"delta_{key}"] = ""

        if tested == 0:

            status = "NOT_TESTED"

        elif failed > 0:

            status = "FAIL"

        elif completed < 10:

            status = "INCOMPLETE"

        else:

            require(
                len(config_samples) == 1000,
                "Incorrect final sample count"
            )

            require(
                [s["sample_id"] for s in config_samples]
                == list(range(1000)),
                "Incorrect final sample IDs"
            )

            metrics = calculate_metrics([
                s["signed_error"]
                for s in config_samples
            ])

            metric_pass = True

            for key, actual in metrics.items():

                expected = float(reference[key])

                delta = abs(actual - expected)

                result[key] = actual

                result[f"delta_{key}"] = delta

                if delta > TOLERANCE:
                    metric_pass = False

            status = (
                "PASS"
                if metric_pass and mismatches == 0
                else "FAIL"
            )

        result["status"] = status

        final_rows.append(result)

        all_samples.extend(config_samples)

        print(
            f"{cfg}: {status} | "
            f"batches={completed}/10 | "
            f"samples={len(config_samples)}/1000"
        )

    write_csv(
        output_dir / "accuracy_batch_summary.csv",
        batch_rows
    )

    write_csv(
        output_dir / "accuracy_final_summary.csv",
        final_rows
    )

    samples_file = output_dir / "all_samples.csv"

    if all_samples:

        write_csv(samples_file, all_samples)

    elif samples_file.exists():

        # Remove stale output from a previous run
        samples_file.unlink()

    passed = sum(
        r["status"] == "PASS"
        for r in final_rows
    )

    failed = sum(
        r["status"] == "FAIL"
        for r in final_rows
    )

    incomplete = sum(
        r["status"] == "INCOMPLETE"
        for r in final_rows
    )

    not_tested = sum(
        r["status"] == "NOT_TESTED"
        for r in final_rows
    )

    total_batches = sum(
        r["passed_batches"]
        for r in final_rows
    )

    overall = (
        "FAIL" if failed
        else "PASS" if passed == 5
        else "NOT_TESTED" if not_tested == 5
        else "INCOMPLETE"
    )

    summary = {
        "data_source": data_source,
        "expected_configurations": 5,
        "passed_configurations": passed,
        "failed_configurations": failed,
        "incomplete_configurations": incomplete,
        "not_tested_configurations": not_tested,
        "expected_batches": 50,
        "passed_batches": total_batches,
        "expected_samples": 5000,
        "captured_samples": len(all_samples),
        "status": overall,
    }

    (output_dir / "summary.json").write_text(
        json.dumps(summary, indent=4) + "\n"
    )

    print("\n========== FINAL SUMMARY ==========")

    print(json.dumps(summary, indent=4))

    print("Output directory:", output_dir)

    return summary


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--selftest",
        action="store_true",
    )

    args = parser.parse_args()

    if args.selftest:

        input_dir = (
            B / "results" / "analyzer_selftest"
            / "accuracy"
        )

        output_dir = (
            B / "results" / "analyzer_selftest"
            / "accuracy_aggregation"
        )

    else:

        input_dir = PHYSICAL / "accuracy"

        output_dir = (
            PHYSICAL / "accuracy_summary"
        )

    result = summarize(
        input_dir,
        output_dir,
        selftest=args.selftest,
    )

    if args.selftest:

        require(
            result["status"] == "PASS",
            "Aggregation selftest failed"
        )

        print("HW-08.9 SELFTEST: PASS")

    elif result["status"] == "FAIL":

        raise SystemExit(1)


if __name__ == "__main__":
    main()
