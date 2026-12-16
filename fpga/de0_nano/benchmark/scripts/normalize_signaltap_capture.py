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
]


def normalize(raw, output, config, period_ns):

    numeric = config.split("_")[-1]
    width = WIDTHS[numeric]

    with raw.open(newline="", encoding="utf-8-sig") as f:
        records = [
            [cell.strip() for cell in row]
            for row in csv.reader(f)
        ]

    # Tim dong header cua phan du lieu.
    header_index = next(
        i for i, row in enumerate(records)
        if row and row[0].lower().startswith("time unit:")
    )

    header = records[header_index]

    assert header[0].lower() == "time unit: ns"

    # Bo hierarchy, giu ten tin hieu.
    names = {
        name.rsplit("|", 1)[-1]: i
        for i, name in enumerate(header)
        if name
    }

    def get(row, name):
        return row[names[name]].strip()

    def get_bit(row, name):
        value = get(row, name)

        if value not in ("0", "1"):
            raise ValueError(
                f"Invalid bit {name}: {value}"
            )

        return int(value)

    def get_bus(row, name, bits):
        value = 0

        for bit in range(bits):
            value |= (
                get_bit(row, f"{name}[{bit}]") << bit
            )

        return value

    def get_hex(row, name):
        value = get(row, name)
        value = value.removesuffix("h")
        value = value.removesuffix("H")

        return int(value, 16)

    normalized = []
    skipped = 0
    total_samples = 0

    for row in records[header_index + 1:]:

        if not row or not row[0]:
            continue

        time_ns = int(row[0])
        total_samples += 1

        assert time_ns % period_ns == 0

        # Chi bo qua mau X o dau capture.
        # Khong bo qua mau loi trong qua trinh chay.
        if not normalized:
            if any(
                get(row, name) not in ("0", "1")
                for name in CONTROL
            ):
                skipped += 1
                continue

        try:
            item = {
                "cycle": time_ns // period_ns
            }

            for name in CONTROL:
                item[name] = get_bit(row, name)

            item["A"] = get_bus(row, "A", width)
            item["B"] = get_bus(row, "B", width)

            item["actual_y"] = get_hex(
                row, "actual_y[7..0]"
            )

            item["expected_y"] = get_hex(
                row, "expected_y[7..0]"
            )

            item["output_index"] = get_hex(
                row, "output_index[31..0]"
            )

            normalized.append(item)

        except (ValueError, KeyError, IndexError) as e:
            raise ValueError(
                f"Invalid capture at {time_ns} ns: {e}"
            ) from e

    assert normalized, "No valid samples"

    for previous, current in zip(
        normalized, normalized[1:]
    ):
        assert (
            current["cycle"] ==
            previous["cycle"] + 1
        ), "Non-contiguous capture"

    output.parent.mkdir(
        parents=True, exist_ok=True
    )

    with output.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=COLUMNS
        )

        writer.writeheader()
        writer.writerows(normalized)

    print("========== NORMALIZATION ==========")
    print("Configuration    :", config)
    print("Input width      :", width)
    print("Clock period     :", period_ns, "ns")
    print("Raw samples      :", total_samples)
    print("Skipped samples  :", skipped)
    print("Normalized rows  :", len(normalized))
    print("Valid inputs     :", sum(
        r["valid_in"] for r in normalized
    ))
    print("Valid outputs    :", sum(
        r["valid_out"] for r in normalized
    ))
    print("Output file      :", output)
    print("NORMALIZATION: PASS")


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--config", required=True)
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
        args.period_ns,
    )


if __name__ == "__main__":
    main()
