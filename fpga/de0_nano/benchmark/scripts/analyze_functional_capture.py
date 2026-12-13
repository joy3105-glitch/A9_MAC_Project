import argparse
import csv
import json
from pathlib import Path

B = Path(__file__).resolve().parents[1]
ROOT = B.parents[2]

WIDTHS = {
    "C1": 6,
    "C2": 8,
    "C3": 10,
    "C4": 12,
    "C5": 16,
}

COLUMNS = [
    "cycle",
    "running",
    "done",
    "pass",
    "fail",
    "valid_in",
    "valid_out",
    "clear_acc",
    "expected_valid",
    "A",
    "B",
    "actual_y",
    "expected_y",
    "output_index",
]


def signed(value, width):
    value = int(value)

    minimum = -(1 << (width - 1))
    maximum = (1 << width) - 1

    assert minimum <= value <= maximum

    if value >= (1 << (width - 1)):
        value -= 1 << width

    return value


def load_vectors(path, expected_count=655):
    with path.open(newline="") as f:
        rows = [
            tuple(map(int, row))
            for row in csv.reader(f)
            if row
        ]

    assert all(len(row) == 4 for row in rows)
    assert len(rows) == expected_count

    return rows


def load_capture(path):
    with path.open(newline="") as f:
        reader = csv.DictReader(f)

        assert set(COLUMNS).issubset(
            reader.fieldnames or []
        ), "Missing capture columns"

        rows = [
            {key: int(row[key]) for key in COLUMNS}
            for row in reader
        ]

    assert rows, "Empty capture"

    for previous, current in zip(rows, rows[1:]):
        assert current["cycle"] == previous["cycle"] + 1

    for row in rows:
        for key in COLUMNS[1:9]:
            assert row[key] in (0, 1), (key, row[key])

    return rows


def analyze(config, capture, vector_file=None, expected_count=655):
    arch, numeric = config.split("_")

    latency = int(arch[1:]) + 1
    width = WIDTHS[numeric]

    if vector_file is None:
        vector_file = (
            ROOT / "results"
            / f"rtl_vectors_{numeric}.csv"
        )

    vectors = load_vectors(
        vector_file, expected_count
    )

    rows = load_capture(capture)

    errors = []

    starts = [
        i for i in range(1, len(rows))
        if rows[i]["running"] == 1
        and rows[i-1]["running"] == 0
    ]

    assert len(starts) == 1, (
        "Expected exactly one complete run"
    )

    start = starts[0]

    end = next(
        (
            i for i in range(start, len(rows))
            if rows[i]["done"] == 1
        ),
        None
    )

    assert end is not None, "Capture missing done"

    run = rows[start:end + 1]

    inputs = [
        row for row in run
        if row["valid_in"] == 1
    ]

    outputs = [
        row for row in run
        if row["valid_out"] == 1
    ]

    if len(inputs) != expected_count:
        errors.append("Incorrect input count")

    if len(outputs) != expected_count:
        errors.append("Incorrect output count")

    input_errors = 0
    output_errors = 0
    timing_errors = 0

    for i, (row, vector) in enumerate(
        zip(inputs, vectors)
    ):
        clear, a, b, expected = vector

        actual = (
            row["clear_acc"],
            signed(row["A"], width),
            signed(row["B"], width),
        )

        if actual != (clear, a, b):
            input_errors += 1
            errors.append(f"Input mismatch: {i}")

    for i, (row, vector) in enumerate(
        zip(outputs, vectors)
    ):
        expected = vector[3]

        actual = signed(row["actual_y"], 8)
        reference = signed(row["expected_y"], 8)

        if (
            actual != expected
            or reference != expected
            or row["output_index"] != i
        ):
            output_errors += 1
            errors.append(f"Output mismatch: {i}")

    latencies = [
        out["cycle"] - inp["cycle"]
        for inp, out in zip(inputs, outputs)
    ]

    input_ii = [
        b["cycle"] - a["cycle"]
        for a, b in zip(inputs, inputs[1:])
    ]

    output_ii = [
        b["cycle"] - a["cycle"]
        for a, b in zip(outputs, outputs[1:])
    ]

    timing_errors += sum(
        x != latency for x in latencies
    )

    timing_errors += sum(
        x != 1 for x in input_ii
    )

    timing_errors += sum(
        x != 1 for x in output_ii
    )

    timing_errors += sum(
        row["valid_out"] != row["expected_valid"]
        for row in run
    )

    if timing_errors:
        errors.append("Timing mismatch")

    final = run[-1]

    if final["pass"] != 1 or final["fail"] != 0:
        errors.append("Hardware self-test failed")

    if any(row["fail"] for row in run):
        errors.append("Fail asserted during run")

    throughput = (
        50.0 * (len(outputs) - 1)
        / (outputs[-1]["cycle"] - outputs[0]["cycle"])
        if len(outputs) > 1 else None
    )

    return {
        "configuration": config,
        "clock_mhz": 50,
        "expected_vectors": expected_count,
        "input_vectors": len(inputs),
        "output_vectors": len(outputs),
        "expected_latency": latency,
        "measured_latencies": sorted(set(latencies)),
        "expected_ii": 1,
        "measured_input_ii": sorted(set(input_ii)),
        "measured_output_ii": sorted(set(output_ii)),
        "throughput_mmac_s": throughput,
        "input_errors": input_errors,
        "output_errors": output_errors,
        "timing_errors": timing_errors,
        "hardware_pass": final["pass"],
        "hardware_fail": final["fail"],
        "capture_file": str(capture),
        "status": "PASS" if not errors else "FAIL",
        "errors": errors,
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--config",
        required=True,
        choices=[
            f"P{arch}_C{c}"
            for arch in range(3)
            for c in range(1, 6)
        ],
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

    result = analyze(args.config, args.capture)

    args.output.parent.mkdir(
        parents=True, exist_ok=True
    )

    args.output.write_text(
        json.dumps(result, indent=4) + "\n"
    )

    print(json.dumps(result, indent=4))

    if result["status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
