import argparse
import csv
import json

from analyze_functional_capture import B, analyze

from summarize_physical_accuracy import (
    summarize as summarize_accuracy,
)

CONFIGS = [
    "P1_C3",
    "P0_C3",
    "P2_C3",
    "P1_C1",
    "P1_C2",
    "P1_C4",
    "P1_C5",
]

PHYSICAL = B / "results" / "physical_test"

SELFTEST = B / "results" / "analyzer_selftest"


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


def summarize_functional(
    input_dir,
    output_dir,
    selftest=False,
):

    output_dir.mkdir(
        parents=True, exist_ok=True
    )

    data_source = (
        "SYNTHETIC_SELFTEST"
        if selftest
        else "USER_SUPPLIED_FPGA_CAPTURE"
    )

    records = []

    print("========== FUNCTIONAL SUMMARY ==========")

    for config in CONFIGS:

        latency = int(config[1]) + 1

        filename = (
            f"normal_{config}.csv"
            if selftest
            else f"{config}_capture.csv"
        )

        capture = input_dir / filename

        record = {
            "configuration": config,
            "clock_mhz": 50,
            "expected_vectors": 655,
            "input_vectors": "",
            "output_vectors": "",
            "expected_latency": latency,
            "measured_latency": "",
            "latency_ns": "",
            "expected_ii": 1,
            "measured_input_ii": "",
            "measured_output_ii": "",
            "throughput_mmac_s": "",
            "input_errors": "",
            "output_errors": "",
            "timing_errors": "",
            "hardware_pass": "",
            "hardware_fail": "",
            "capture_file": str(capture),
            "data_source": data_source,
            "status": "NOT_TESTED",
            "notes": "",
        }

        if capture.is_file():

            try:

                result = analyze(
                    config, capture
                )

                for key in [
                    "input_vectors",
                    "output_vectors",
                    "throughput_mmac_s",
                    "input_errors",
                    "output_errors",
                    "timing_errors",
                    "hardware_pass",
                    "hardware_fail",
                    "status",
                ]:

                    record[key] = result[key]

                record["measured_latency"] = (
                    ",".join(
                        map(
                            str,
                            result["measured_latencies"]
                        )
                    )
                )

                record["measured_input_ii"] = (
                    ",".join(
                        map(
                            str,
                            result["measured_input_ii"]
                        )
                    )
                )

                record["measured_output_ii"] = (
                    ",".join(
                        map(
                            str,
                            result["measured_output_ii"]
                        )
                    )
                )

                if len(
                    result["measured_latencies"]
                ) == 1:

                    record["latency_ns"] = (
                        result["measured_latencies"][0]
                        * 20
                    )

                record["notes"] = "; ".join(
                    result["errors"]
                )

                (
                    output_dir / f"{config}.json"
                ).write_text(
                    json.dumps(result, indent=4)
                    + "\n"
                )

            except (
                ValueError,
                AssertionError,
                KeyError,
                OSError,
            ) as exc:

                record["status"] = "FAIL"

                record["notes"] = (
                    f"{type(exc).__name__}: {exc}"
                )

        records.append(record)

        print(
            f"{config}: {record['status']} | "
            f"latency={record['measured_latency']} | "
            f"II={record['measured_output_ii']}"
        )

    write_csv(
        output_dir / "functional_summary.csv",
        records
    )

    passed = sum(
        r["status"] == "PASS"
        for r in records
    )

    failed = sum(
        r["status"] == "FAIL"
        for r in records
    )

    not_tested = sum(
        r["status"] == "NOT_TESTED"
        for r in records
    )

    status = (
        "FAIL" if failed
        else "PASS" if passed == len(CONFIGS)
        else "NOT_TESTED" if not_tested == len(CONFIGS)
        else "INCOMPLETE"
    )

    return {
        "data_source": data_source,
        "expected_configurations": len(CONFIGS),
        "passed_configurations": passed,
        "failed_configurations": failed,
        "not_tested_configurations": not_tested,
        "expected_vectors": 655 * len(CONFIGS),
        "verified_vectors": sum(
            int(r["output_vectors"])
            for r in records
            if r["status"] == "PASS"
        ),
        "status": status,
    }


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--selftest",
        action="store_true",
    )

    args = parser.parse_args()

    if args.selftest:

        functional_input = SELFTEST / "functional"
        accuracy_input = SELFTEST / "accuracy"

        output = SELFTEST / "physical_aggregation"

    else:

        functional_input = PHYSICAL / "functional"
        accuracy_input = PHYSICAL / "accuracy"

        output = PHYSICAL / "final_summary"

    output.mkdir(
        parents=True, exist_ok=True
    )

    functional = summarize_functional(
        functional_input,
        output / "functional",
        selftest=args.selftest,
    )

    accuracy = summarize_accuracy(
        accuracy_input,
        output / "accuracy",
        selftest=args.selftest,
    )

    statuses = [
        functional["status"],
        accuracy["status"],
    ]

    overall = (
        "FAIL" if "FAIL" in statuses
        else "PASS" if statuses == ["PASS", "PASS"]
        else "NOT_TESTED"
        if statuses == ["NOT_TESTED", "NOT_TESTED"]
        else "INCOMPLETE"
    )

    summary = {
        "data_source": functional["data_source"],
        "functional": functional,
        "accuracy": accuracy,
        "overall_status": overall,
    }

    (output / "physical_test_summary.json").write_text(
        json.dumps(summary, indent=4) + "\n"
    )

    print("\n========== PHYSICAL TEST SUMMARY ==========")

    print(json.dumps(summary, indent=4))

    print("Output directory:", output)

    if args.selftest:

        assert overall == "PASS"

        assert functional[
            "passed_configurations"
        ] == 7

        assert functional[
            "verified_vectors"
        ] == 4585

        assert accuracy[
            "passed_batches"
        ] == 50

        assert accuracy[
            "captured_samples"
        ] == 5000

        print("HW-08.10 SELFTEST: PASS")

    elif overall == "FAIL":

        raise SystemExit(1)


if __name__ == "__main__":
    main()
