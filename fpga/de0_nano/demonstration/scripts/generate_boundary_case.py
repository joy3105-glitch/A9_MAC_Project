#!/usr/bin/env python3

import argparse
import csv
import json
import hashlib

from pathlib import Path

DEMO = Path(__file__).resolve().parents[1]

DEFAULT_SOURCE = (
    Path.home()
    / "A9_Review_A10_20261225_183432"
    / "boundary_C3"
)

DEFAULT_OUTPUT = DEMO / "data/boundary_cases"

CASES = {
    "T01": ("ZERO", 0),
    "T02": ("POSITIVE", 16),
    "T03": ("NEGATIVE", -16),
    "T04": ("POS_SAT", 127),
    "T05": ("NEG_SAT", -128),
    "T06": ("POS_TIE", 1),
    "T07": ("NEG_TIE", -1),
    "T08": ("CANCEL", 0),
    "T09": ("MAX_POS", 127),
    "T10": ("MAX_NEG", -128),
}

VECTOR_LENGTH = 8
SAMPLE_COUNT = 100
VECTOR_COUNT = 800

MEMORY_WIDTH = 41
MEMORY_DEPTH = 800


def require(condition, message):

    if not condition:
        raise RuntimeError(message)


def sha256(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def read_csv(path):

    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):

    with path.open("w", newline="") as f:

        writer = csv.DictWriter(
            f,
            fieldnames=list(rows[0])
        )

        writer.writeheader()
        writer.writerows(rows)


def pack_word(clear, a, b, y):

    return (
        (clear << 40)
        | ((a & 0xFFFF) << 24)
        | ((b & 0xFFFF) << 8)
        | (y & 0xFF)
    )


def generate(case, source, output):

    name, final_expected = CASES[case]

    full_name = f"{case}_{name}"

    detailed = read_csv(
        source / "boundary_detailed.csv"
    )

    references = read_csv(
        source / "boundary_reference.csv"
    )

    ref_map = {
        int(r["sample_id"]): r
        for r in references
    }

    selected = [
        r for r in detailed
        if r["case_id"] == full_name
    ]

    require(
        len(selected) == 80,
        f"{case}: expected 80 source vectors"
    )

    sample_ids = sorted({
        int(r["sample_id"])
        for r in selected
    })

    require(
        len(sample_ids) == 10,
        f"{case}: expected 10 source samples"
    )

    # Lay chuoi dau tien cua ca bien.
    template_id = sample_ids[0]

    template = sorted(
        [
            r for r in selected
            if int(r["sample_id"]) == template_id
        ],
        key=lambda r: int(r["vector_index"])
    )

    require(
        len(template) == VECTOR_LENGTH,
        "Invalid template length"
    )

    # Kiem tra 10 chuoi nguon giong nhau.
    fields = [
        "clear_acc",
        "A_code",
        "B_code",
        "acc_code",
        "expected_y"
    ]

    signature = [
        tuple(int(r[k]) for k in fields)
        for r in template
    ]

    for sid in sample_ids:

        sequence = sorted(
            [
                r for r in selected
                if int(r["sample_id"]) == sid
            ],
            key=lambda r: int(r["vector_index"])
        )

        require(
            [
                tuple(int(r[k]) for k in fields)
                for r in sequence
            ] == signature,
            f"{case}: source sequence mismatch"
        )

        require(
            int(ref_map[sid]["expected_code"])
            == final_expected,
            f"{case}: reference mismatch"
        )

    require(
        [int(r["clear_acc"]) for r in template]
        == [1] + [0] * 7,
        "Invalid clear_acc pattern"
    )

    require(
        int(template[-1]["expected_y"])
        == final_expected,
        "Unexpected final output"
    )

    target = output / full_name

    target.mkdir(
        parents=True,
        exist_ok=True
    )

    vectors = []
    words = []
    details = []
    final_refs = []

    # Lap lai chuoi da kiem chung 100 lan.
    for sid in range(SAMPLE_COUNT):

        for j, row in enumerate(template):

            clear = int(row["clear_acc"])
            a = int(row["A_code"])
            b = int(row["B_code"])
            y = int(row["expected_y"])

            require(clear in (0, 1), "Invalid clear")
            require(-512 <= a <= 511, "A overflow")
            require(-512 <= b <= 511, "B overflow")
            require(-128 <= y <= 127, "Y overflow")

            vectors.append([clear, a, b, y])

            words.append(
                pack_word(clear, a, b, y)
            )

            detail = dict(row)

            detail["sample_id"] = sid

            detail["vector_index"] = (
                sid * VECTOR_LENGTH + j
            )

            details.append(detail)

        ref = dict(ref_map[template_id])

        ref["sample_id"] = sid

        final_refs.append(ref)

    require(
        len(vectors) == VECTOR_COUNT,
        "Invalid vector count"
    )

    require(
        sum(v[0] for v in vectors) == SAMPLE_COUNT,
        "Invalid clear_acc count"
    )

    # CSV cho analyzer.
    with (target / "batch_00.csv").open(
        "w", newline=""
    ) as f:

        csv.writer(f).writerows(vectors)

    # HEX cho Unified RAM.
    with (target / "batch_00.hex").open("w") as f:

        for word in words:
            f.write(f"{word:011X}\n")

    # MIF cho JTAG Memory Transfer.
    with (target / "batch_00.mif").open("w") as f:

        f.write(
            f"WIDTH={MEMORY_WIDTH};\n"
            f"DEPTH={MEMORY_DEPTH};\n"
            "ADDRESS_RADIX=UNS;\n"
            "DATA_RADIX=HEX;\n"
            "CONTENT BEGIN\n"
        )

        for addr, word in enumerate(words):

            f.write(
                f"    {addr} : {word:011X};\n"
            )

        f.write("END;\n")

    write_csv(
        target / "boundary_detailed.csv",
        details
    )

    write_csv(
        target / "boundary_reference.csv",
        final_refs
    )

    summary = {
        "case": full_name,
        "configuration": "P1_C3",
        "input_width": 10,
        "input_frac": 6,
        "acc_width": 23,
        "acc_frac": 12,
        "output_width": 8,
        "output_frac": 4,
        "vectors": len(vectors),
        "samples": len(final_refs),
        "clear_acc_count": sum(v[0] for v in vectors),
        "memory_width": MEMORY_WIDTH,
        "memory_depth": MEMORY_DEPTH,
        "memory_bits": MEMORY_WIDTH * MEMORY_DEPTH,
        "float_reference": float(
            final_refs[0]["float_reference"]
        ),
        "expected_code": final_expected,
        "expected_fixed": final_expected / 16,
        "scope": "DATA_GENERATION_ONLY",
        "status": "PASS"
    }

    summary["sha256"] = {
        filename: sha256(target / filename)
        for filename in [
            "batch_00.csv",
            "batch_00.hex",
            "batch_00.mif",
            "boundary_detailed.csv",
            "boundary_reference.csv"
        ]
    }

    (target / "generation_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n"
    )

    print(
        f"{full_name:16s} | "
        f"Vectors={len(vectors)} | "
        f"Samples={len(final_refs)} | "
        f"Expected={final_expected:4d} | PASS"
    )

    return summary


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--case",
        choices=["ALL", *CASES],
        default="ALL"
    )

    parser.add_argument(
        "--source",
        type=Path,
        default=DEFAULT_SOURCE
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT
    )

    args = parser.parse_args()

    cases = (
        list(CASES)
        if args.case == "ALL"
        else [args.case]
    )

    summaries = []

    for case in cases:

        summaries.append(
            generate(
                case,
                args.source,
                args.output
            )
        )

    print("\n========== GENERATION SUMMARY ==========")

    print("Cases:", len(summaries))

    print(
        "Total vectors:",
        sum(s["vectors"] for s in summaries)
    )

    print(
        "Total samples:",
        sum(s["samples"] for s in summaries)
    )

    print("BOUNDARY DATA GENERATION: PASS")


if __name__ == "__main__":
    main()
