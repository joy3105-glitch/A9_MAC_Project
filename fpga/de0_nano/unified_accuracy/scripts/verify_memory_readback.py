import argparse
import json
import re
from pathlib import Path

WIDTH = 41
DEPTH = 800

RADIX = {
    "BIN": 2,
    "OCT": 8,
    "DEC": 10,
    "UNS": 10,
    "HEX": 16,
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_hex(path):
    words = [
        int(line.strip(), 16)
        for line in path.read_text().splitlines()
        if line.strip()
    ]

    require(
        len(words) == DEPTH,
        f"{path}: invalid word count"
    )

    require(
        all(0 <= w < (1 << WIDTH) for w in words),
        f"{path}: invalid word width"
    )

    return words


def read_mif(path):
    text = path.read_text(errors="replace")

    # Loai bo comment MIF
    text = re.sub(r"%.*?%", "", text, flags=re.S)
    text = re.sub(r"--[^\n]*", "", text)

    def header(name):
        match = re.search(
            rf"\b{name}\s*=\s*(\w+)\s*;",
            text,
            re.I
        )

        require(
            match is not None,
            f"{path}: missing {name}"
        )

        return match.group(1).upper()

    width = int(header("WIDTH"))
    depth = int(header("DEPTH"))

    require(width == WIDTH, "Incorrect MIF width")
    require(depth == DEPTH, "Incorrect MIF depth")

    addr_base = RADIX[header("ADDRESS_RADIX")]
    data_radix = header("DATA_RADIX")
    data_base = RADIX[data_radix]

    match = re.search(
        r"\bCONTENT\s+BEGIN\b(.*?)\bEND\s*;",
        text,
        flags=re.I | re.S
    )

    require(
        match is not None,
        f"{path}: missing CONTENT BEGIN"
    )

    words = [None] * DEPTH

    def put(address, value):
        require(
            0 <= address < DEPTH,
            f"Invalid address: {address}"
        )

        require(
            0 <= value < (1 << WIDTH),
            f"Invalid data at address {address}"
        )

        require(
            words[address] is None,
            f"Duplicate address: {address}"
        )

        words[address] = value

    for entry in match.group(1).split(";"):
        entry = entry.strip()

        if not entry:
            continue

        require(
            ":" in entry,
            f"Invalid MIF entry: {entry}"
        )

        address, data = entry.split(":", 1)

        address = address.strip()

        values = [
            int(v.replace("_", ""), data_base)
            for v in data.split()
        ]

        require(values, "Missing MIF data")

        if data_radix == "DEC":
            values = [
                v + (1 << WIDTH) if v < 0 else v
                for v in values
            ]

        # Xu ly khoang dia chi
        interval = re.fullmatch(
            r"\[\s*(\w+)\s*\.\.\s*(\w+)\s*\]",
            address
        )

        if interval:
            start = int(interval.group(1), addr_base)
            end = int(interval.group(2), addr_base)

            require(start <= end, "Invalid range")

            for a in range(start, end + 1):
                value = values[(a - start) % len(values)]
                put(a, value)

        else:
            start = int(address, addr_base)

            for offset, value in enumerate(values):
                put(start + offset, value)

    require(
        all(w is not None for w in words),
        f"{path}: missing memory addresses"
    )

    return words


def checksum(words):
    result = 0

    for word in words:
        for shift in range(0, WIDTH, 8):
            result ^= (word >> shift) & 0xFF

    return result


def verify(name, reference, readback):
    expected = read_hex(reference)
    actual = read_mif(readback)

    mismatches = [
        {
            "address": i,
            "expected": f"{e:011X}",
            "actual": f"{a:011X}",
        }
        for i, (e, a) in enumerate(
            zip(expected, actual)
        )
        if e != a
    ]

    bit_errors = sum(
        (e ^ a).bit_count()
        for e, a in zip(expected, actual)
    )

    result = {
        "test": name,
        "width": WIDTH,
        "depth": DEPTH,
        "total_words": DEPTH,
        "matched_words": DEPTH - len(mismatches),
        "word_errors": len(mismatches),
        "bit_errors": bit_errors,
        "expected_checksum": f"0x{checksum(expected):02X}",
        "actual_checksum": f"0x{checksum(actual):02X}",
        "status": "PASS" if not mismatches else "FAIL",
        "mismatches": mismatches,
    }

    print("=" * 45)
    print(name)
    print("=" * 45)

    for key, value in result.items():
        if key != "mismatches":
            print(f"{key:20s}: {value}")

    for mismatch in mismatches[:10]:
        print("MISMATCH:", mismatch)

    return result


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--initial-reference", type=Path,
                        required=True)
    parser.add_argument("--initial-readback", type=Path,
                        required=True)
    parser.add_argument("--updated-reference", type=Path,
                        required=True)
    parser.add_argument("--updated-readback", type=Path,
                        required=True)
    parser.add_argument("--output", type=Path,
                        required=True)

    args = parser.parse_args()

    initial = verify(
        "INITIAL MEMORY - C1/batch_00",
        args.initial_reference,
        args.initial_readback
    )

    updated = verify(
        "UPDATED MEMORY - C5/batch_09",
        args.updated_reference,
        args.updated_readback
    )

    results = [initial, updated]

    summary = {
        "total_words": 2 * DEPTH,
        "total_bits": 2 * DEPTH * WIDTH,
        "matched_words": sum(
            r["matched_words"] for r in results
        ),
        "word_errors": sum(
            r["word_errors"] for r in results
        ),
        "bit_errors": sum(
            r["bit_errors"] for r in results
        ),
        "status": (
            "PASS"
            if all(r["status"] == "PASS" for r in results)
            else "FAIL"
        ),
        "results": results,
    }

    args.output.parent.mkdir(
        parents=True, exist_ok=True
    )

    args.output.write_text(
        json.dumps(summary, indent=2) + "\n"
    )

    print("=" * 45)
    print("FINAL MEMORY READBACK SUMMARY")
    print("=" * 45)

    for key, value in summary.items():
        if key != "results":
            print(f"{key:20s}: {value}")

    print(
        "MEMORY READBACK VERIFICATION:",
        summary["status"]
    )

    if summary["status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
