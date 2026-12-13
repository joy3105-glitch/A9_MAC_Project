import csv
import json
import copy
from pathlib import Path

from analyze_functional_capture import (
    analyze,
    load_vectors,
    COLUMNS,
    WIDTHS,
    ROOT,
    B,
)

OUT = B / "results" / "analyzer_selftest" / "functional"

OUT.mkdir(parents=True, exist_ok=True)

CONFIGS = [
    "P0_C3",
    "P1_C1",
    "P1_C2",
    "P1_C3",
    "P1_C4",
    "P1_C5",
    "P2_C3",
]

results = []


def make_capture(config):
    arch, numeric = config.split("_")

    latency = int(arch[1:]) + 1
    width = WIDTHS[numeric]

    vectors = load_vectors(
        ROOT / "results"
        / f"rtl_vectors_{numeric}.csv"
    )

    start = 128
    first_input = start + 2
    first_output = first_input + latency
    done = first_output + len(vectors) + 2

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


def run_case(name, config, rows, expected):
    capture = OUT / f"{name}.csv"

    with capture.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=COLUMNS
        )

        writer.writeheader()
        writer.writerows(rows)

    result = analyze(config, capture)

    actual = result["status"]

    passed = actual == expected

    result["test_case"] = name
    result["expected_status"] = expected
    result["test_status"] = (
        "PASS" if passed else "FAIL"
    )

    (OUT / f"{name}.json").write_text(
        json.dumps(result, indent=4) + "\n"
    )

    results.append({
        "test_case": name,
        "configuration": config,
        "expected_status": expected,
        "actual_status": actual,
        "input_errors": result["input_errors"],
        "output_errors": result["output_errors"],
        "timing_errors": result["timing_errors"],
        "test_status": result["test_status"],
    })

    print(
        f"{name:25s} | "
        f"expected={expected:4s} | "
        f"actual={actual:4s} | "
        f"TEST={result['test_status']}"
    )

    assert passed, result

    return result


print("========== NORMAL CAPTURES ==========")

for config in CONFIGS:
    result = run_case(
        f"normal_{config}",
        config,
        make_capture(config),
        "PASS"
    )

    assert result["input_vectors"] == 655
    assert result["output_vectors"] == 655

    assert result["measured_latencies"] == [
        int(config[1]) + 1
    ]

    assert result["measured_input_ii"] == [1]
    assert result["measured_output_ii"] == [1]
    assert result["throughput_mmac_s"] == 50.0


print("\n========== FAULT CAPTURES ==========")

config = "P1_C3"
baseline = make_capture(config)

input_positions = [
    i for i, row in enumerate(baseline)
    if row["valid_in"]
]

output_positions = [
    i for i, row in enumerate(baseline)
    if row["valid_out"]
]


# 1. Sai du lieu dau vao
rows = copy.deepcopy(baseline)
rows[input_positions[100]]["A"] ^= 1

result = run_case(
    "fault_input", config, rows, "FAIL"
)

assert result["input_errors"] == 1


# 2. Sai ket qua MAC
rows = copy.deepcopy(baseline)
rows[output_positions[100]]["actual_y"] ^= 1

result = run_case(
    "fault_output", config, rows, "FAIL"
)

assert result["output_errors"] == 1


# 3. Sai latency: dich toan bo output mot cycle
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

result = run_case(
    "fault_latency", config, rows, "FAIL"
)

assert result["measured_latencies"] == [3]
assert result["timing_errors"] > 0


# 4. Sai II: tao mot khoang trong output
rows = copy.deepcopy(baseline)

for i in reversed(output_positions[300:]):
    for key in keys:
        rows[i + 1][key] = baseline[i][key]

for key in keys:
    rows[output_positions[300]][key] = 0

result = run_case(
    "fault_ii", config, rows, "FAIL"
)

assert 2 in result["measured_output_ii"]


# 5. Thieu output
rows = copy.deepcopy(baseline)
rows[output_positions[100]]["valid_out"] = 0

result = run_case(
    "fault_missing_output",
    config, rows, "FAIL"
)

assert result["output_vectors"] == 654


# 6. Sai output index
rows = copy.deepcopy(baseline)
rows[output_positions[100]]["output_index"] += 1

result = run_case(
    "fault_output_index",
    config, rows, "FAIL"
)

assert result["output_errors"] == 1


# 7. Sai expected_valid
rows = copy.deepcopy(baseline)
rows[output_positions[100]]["expected_valid"] = 0

result = run_case(
    "fault_expected_valid",
    config, rows, "FAIL"
)

assert result["timing_errors"] > 0


# 8. Hardware self-test FAIL
rows = copy.deepcopy(baseline)

for row in rows:
    if row["done"]:
        row["pass"] = 0
        row["fail"] = 1

result = run_case(
    "fault_hardware_fail",
    config, rows, "FAIL"
)

assert result["hardware_fail"] == 1


summary = OUT / "selftest_summary.csv"

with summary.open("w", newline="") as f:
    writer = csv.DictWriter(
        f, fieldnames=list(results[0])
    )

    writer.writeheader()
    writer.writerows(results)


assert len(results) == 15

passed = sum(
    row["test_status"] == "PASS"
    for row in results
)

assert passed == 15

print("\n========== FINAL SELFTEST SUMMARY ==========")
print("Normal test cases : 7")
print("Fault test cases  : 8")
print("Total test cases  :", len(results))
print("Passed            :", passed)
print("Failed            :", len(results) - passed)
print("Summary           :", summary)
print("HW-08.7.3 SELFTEST: PASS")
