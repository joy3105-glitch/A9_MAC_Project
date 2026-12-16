import argparse
import csv
from pathlib import Path

WIDTHS = {
    "C1": 6,
    "C2": 8,
    "C3": 10,
    "C4": 12,
    "C5": 16,
}

CONTROL = [
    "running",
    "done",
    "pass",
    "fail",
    "valid_in",
    "valid_out",
    "clear_acc",
    "expected_valid",
]

COLUMNS = [
    "cycle",
    *CONTROL,
    "A",
    "B",
    "actual_y",
    "expected_y",
    "output_index",
    "active_config",
    "active_batch",
    "A_full",
    "B_full",
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def signed(value, width):
    if value & (1 << (width - 1)):
        return value - (1 << width)
    return value


def normalize(raw, output, config, batch, period_ns):

    width = WIDTHS[config]
    config_id = int(config[1:]) - 1
    mask = (1 << width) - 1

    with raw.open(
        newline="", encoding="utf-8-sig"
    ) as f:
        records = [
            [cell.strip() for cell in row]
            for row in csv.reader(f)
        ]

    h = next(
        i for i, row in enumerate(records)
        if row and row[0].lower().startswith(
            "time unit:"
        )
    )

    header = records[h]

    names = {
        name.rsplit("|", 1)[-1]: i
        for i, name in enumerate(header)
        if name
    }

    rows = [
        row for row in records[h + 1:]
        if row and row[0]
    ]

    require(len(rows) > 1, "Empty capture")

    times = [int(row[0]) for row in rows]

    increments = {
        b - a for a, b in zip(times, times[1:])
    }

    if increments == {1}:
        step = 1
        time_mode = "sample_index"

    elif increments == {period_ns}:
        step = period_ns
        time_mode = "nanoseconds"

    else:
        raise ValueError(
            f"Invalid sample increments: {increments}"
        )

    def get(row, name):
        return row[names[name]]

    def bit(row, name):
        value = get(row, name)

        require(
            value in ("0", "1"),
            f"Invalid bit {name}: {value}"
        )

        return int(value)

    def bus(row, name, bits):
        return sum(
            bit(row, f"{name}[{i}]") << i
            for i in range(bits)
        )

    def hex_value(row, name):
        value = get(row, name)
        value = value.removesuffix("h")
        value = value.removesuffix("H")
        return int(value, 16)

    normalized = []
    skipped = 0

    for row in rows:

        if not normalized and any(
            get(row, name) not in ("0", "1")
            for name in CONTROL
        ):
            skipped += 1
            continue

        item = {
            "cycle": (
                int(row[0]) - times[0]
            ) // step
        }

        for name in CONTROL:
            item[name] = bit(row, name)

        item["active_config"] = bus(
            row, "active_config", 3
        )

        item["active_batch"] = bus(
            row, "active_batch", 4
        )

        for name in ("A", "B"):

            full = bus(row, name, 16)
            narrow = full & mask

            if item["valid_in"]:
                require(
                    signed(full, 16)
                    == signed(narrow, width),
                    f"Invalid sign extension: "
                    f"{name}, cycle={item['cycle']}"
                )

            item[f"{name}_full"] = full
            item[name] = narrow

        item["actual_y"] = hex_value(
            row, "actual_y[7..0]"
        )

        item["expected_y"] = hex_value(
            row, "expected_y[7..0]"
        )

        item["output_index"] = hex_value(
            row, "output_index[31..0]"
        )

        # Kiem tra gia tri group va cac bit rieng.
        require(
            item["actual_y"] == bus(row, "actual_y", 8),
            "Actual Y group mismatch"
        )

        require(
            item["expected_y"] == bus(
                row, "expected_y", 8
            ),
            "Expected Y group mismatch"
        )

        require(
            item["output_index"] == bus(
                row, "output_index", 10
            ),
            "Output index group mismatch"
        )

        normalized.append(item)

    require(normalized, "No valid samples")

    require(
        all(
            b["cycle"] == a["cycle"] + 1
            for a, b in zip(
                normalized, normalized[1:]
            )
        ),
        "Non-contiguous capture"
    )

    starts = [
        i for i in range(1, len(normalized))
        if normalized[i]["running"] == 1
        and normalized[i-1]["running"] == 0
    ]

    require(
        len(starts) == 1,
        "Expected exactly one complete run"
    )

    start = starts[0]

    end = next(
        (
            i for i in range(start, len(normalized))
            if normalized[i]["done"] == 1
            and normalized[i]["running"] == 0
        ),
        None
    )

    require(end is not None, "Missing completion")

    run = normalized[start:end + 1]

    for row in run:

        require(
            row["active_config"] == config_id,
            "Active configuration mismatch"
        )

        require(
            row["active_batch"] == batch,
            "Active batch mismatch"
        )

    inputs = [
        r for r in normalized if r["valid_in"]
    ]

    outputs = [
        r for r in normalized if r["valid_out"]
    ]

    require(len(inputs) == 800, "Input count mismatch")
    require(len(outputs) == 800, "Output count mismatch")

    require(
        sum(r["valid_in"] for r in run) == 800,
        "Input outside run"
    )

    require(
        sum(r["valid_out"] for r in run) == 800,
        "Output outside run"
    )

    require(
        [r["output_index"] for r in outputs]
        == list(range(800)),
        "Output index mismatch"
    )

    require(
        run[-1]["pass"] == 1
        and run[-1]["fail"] == 0,
        "Hardware self-test failed"
    )

    output.parent.mkdir(
        parents=True, exist_ok=True
    )

    with output.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=COLUMNS
        )

        writer.writeheader()
        writer.writerows(normalized)

    print("========== UNIFIED NORMALIZATION ==========")
    print("Configuration    :", f"P1_{config}")
    print("Batch            :", batch)
    print("Capture bus      : 16 bits")
    print("MAC input width  :", width)
    print("Time mode        :", time_mode)
    print("Clock period     :", period_ns, "ns")
    print("Raw samples      :", len(rows))
    print("Skipped samples  :", skipped)
    print("Normalized rows  :", len(normalized))
    print("Valid inputs     :", len(inputs))
    print("Valid outputs    :", len(outputs))
    print("Sign extension   : PASS")
    print("Config metadata  : PASS")
    print("Batch metadata   : PASS")
    print("Output index     : PASS")
    print("Output file      :", output)
    print("UNIFIED NORMALIZATION: PASS")


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--config", required=True,
        choices=list(WIDTHS)
    )

    parser.add_argument(
        "--batch", required=True,
        type=int, choices=range(10)
    )

    parser.add_argument(
        "--raw", required=True, type=Path
    )

    parser.add_argument(
        "--output", required=True, type=Path
    )

    parser.add_argument(
        "--period-ns", type=int, default=20
    )

    args = parser.parse_args()

    normalize(
        args.raw,
        args.output,
        args.config,
        args.batch,
        args.period_ns,
    )


if __name__ == "__main__":
    main()
