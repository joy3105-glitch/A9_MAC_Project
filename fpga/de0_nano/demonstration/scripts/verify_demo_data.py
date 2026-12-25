#!/usr/bin/env python3

import csv
import json
import hashlib
import math
import re
import sys

from pathlib import Path

DEMO = Path(__file__).resolve().parents[1]
ROOT = DEMO.parents[2]

sys.path.insert(0, str(ROOT / "python"))

from golden_model import mac_fixed

DATA = DEMO / "data/boundary_cases"
RESULTS = DEMO / "results"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def signed(value, width):
    value = int(value) & ((1 << width) - 1)

    if value >= (1 << (width - 1)):
        value -= 1 << width

    return value


def sha256(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def verify_case(folder):

    with (folder / "batch_00.csv").open() as f:
        vectors = [
            list(map(int, row))
            for row in csv.reader(f)
        ]

    with (folder / "boundary_reference.csv").open() as f:
        references = list(csv.DictReader(f))

    require(
        len(vectors) == 800,
        "Invalid vector count"
    )

    require(
        len(references) == 100,
        "Invalid reference count"
    )

    manifest = folder / "generation_summary.json"

    if manifest.exists():

        metadata = json.loads(
            manifest.read_text()
        )

        for name, digest in metadata["sha256"].items():

            require(
                sha256(folder / name) == digest,
                f"SHA256 mismatch: {name}"
            )

    hex_words = [
        int(line, 16)
        for line in (
            folder / "batch_00.hex"
        ).read_text().splitlines()
        if line.strip()
    ]

    mif_text = (
        folder / "batch_00.mif"
    ).read_text()

    require(
        re.search(r"WIDTH\s*=\s*41\s*;", mif_text),
        "Invalid MIF width"
    )

    require(
        re.search(r"DEPTH\s*=\s*800\s*;", mif_text),
        "Invalid MIF depth"
    )

    mif_rows = re.findall(
        r"^\s*(\d+)\s*:\s*([0-9A-Fa-f]+)\s*;",
        mif_text,
        re.MULTILINE
    )

    require(
        len(hex_words) == 800,
        "Invalid HEX count"
    )

    require(
        len(mif_rows) == 800,
        "Invalid MIF count"
    )

    require(
        [int(addr) for addr, _ in mif_rows]
        == list(range(800)),
        "Invalid MIF addresses"
    )

    a_sequence = []
    b_sequence = []

    errors = 0
    final_errors = 0
    absolute_errors = []

    for i, (clear, a, b, expected) in enumerate(vectors):

        require(
            clear == int(i % 8 == 0),
            f"Invalid clear_acc at {i}"
        )

        require(
            -512 <= a <= 511,
            f"A overflow at {i}"
        )

        require(
            -512 <= b <= 511,
            f"B overflow at {i}"
        )

        require(
            -128 <= expected <= 127,
            f"Y overflow at {i}"
        )

        if clear:
            a_sequence = []
            b_sequence = []

        a_sequence.append(a / 64)
        b_sequence.append(b / 64)

        actual = mac_fixed(
            a_sequence,
            b_sequence,
            input_width=10,
            input_frac=6,
            product_width=20,
            product_frac=12,
            acc_width=23,
            acc_frac=12,
            output_width=8,
            output_frac=4,
            acc_overflow_mode="saturate_each_step"
        )

        actual = signed(actual, 8)

        if actual != expected:

            errors += 1

            print(
                f"Mismatch {folder.name} "
                f"index={i} "
                f"actual={actual} "
                f"expected={expected}"
            )

        packed = (
            (clear << 40)
            | ((a & 0xFFFF) << 24)
            | ((b & 0xFFFF) << 8)
            | (expected & 0xFF)
        )

        require(
            packed == hex_words[i],
            f"CSV/HEX mismatch at {i}"
        )

        require(
            packed == int(mif_rows[i][1], 16),
            f"CSV/MIF mismatch at {i}"
        )

        if i % 8 == 7:

            sample = i // 8
            ref = references[sample]

            float_ref = sum(
                x * y
                for x, y in zip(
                    a_sequence,
                    b_sequence
                )
            )

            valid = (
                int(ref["sample_id"]) == sample
                and int(ref["expected_code"]) == actual
                and math.isclose(
                    float(ref["float_reference"]),
                    float_ref,
                    abs_tol=1e-12
                )
                and math.isclose(
                    float(ref["expected_fixed"]),
                    actual / 16,
                    abs_tol=1e-12
                )
            )

            if not valid:
                final_errors += 1

            absolute_errors.append(
                abs(actual / 16 - float_ref)
            )

    status = (
        "PASS"
        if errors == 0 and final_errors == 0
        else "FAIL"
    )

    result = {
        "case": folder.name,
        "vectors": len(vectors),
        "final_samples": len(references),
        "golden_mismatches": errors,
        "reference_errors": final_errors,
        "memory_bits": 800 * 41,
        "mae": sum(absolute_errors) / 100,
        "rmse": math.sqrt(
            sum(e * e for e in absolute_errors) / 100
        ),
        "max_error": max(absolute_errors),
        "status": status
    }

    print(
        f"{folder.name:16s} | "
        f"Vectors=800 | "
        f"Errors={errors} | "
        f"Ref errors={final_errors} | "
        f"MAE={result['mae']:.8f} | "
        f"{status}"
    )

    return result


def main():

    folders = sorted(
        p for p in DATA.iterdir()
        if p.is_dir()
    )

    require(
        len(folders) == 11,
        "Expected 10 cases and ALL"
    )

    results = [
        verify_case(folder)
        for folder in folders
    ]

    RESULTS.mkdir(
        parents=True,
        exist_ok=True
    )

    with (
        RESULTS / "demo_golden_summary.csv"
    ).open("w", newline="") as f:

        writer = csv.DictWriter(
            f,
            fieldnames=list(results[0])
        )

        writer.writeheader()
        writer.writerows(results)

    total_errors = sum(
        r["golden_mismatches"]
        + r["reference_errors"]
        for r in results
    )

    print("\n========== FINAL SUMMARY ==========")

    print("Datasets:", len(results))

    print(
        "Total vectors:",
        sum(r["vectors"] for r in results)
    )

    print(
        "Total final samples:",
        sum(r["final_samples"] for r in results)
    )

    print("Total errors:", total_errors)

    require(
        total_errors == 0,
        "Golden verification failed"
    )

    print("DEMO GOLDEN VERIFICATION: PASS")


if __name__ == "__main__":
    main()
