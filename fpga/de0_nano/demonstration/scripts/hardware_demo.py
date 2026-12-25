#!/usr/bin/env python3

import argparse
import csv
import json
import hashlib
import random
import shutil
import subprocess
import sys

from datetime import datetime
from pathlib import Path

from generate_boundary_case import CASES

DEMO = Path(__file__).resolve().parents[1]
ROOT = DEMO.parents[2]

U = Path("fpga/de0_nano/unified_accuracy")
B = Path("fpga/de0_nano/benchmark")

DATA = DEMO / "data/boundary_cases"
WORK = DEMO / "workspace"
RESULTS = DEMO / "results"

WIN = Path(
    "/mnt/c/A9_Quartus/Unified_Accuracy/Physical_Test"
)

WIN_SOURCE = WIN / "Unified_System"
WIN_DEMO = WIN / "Hardware_Demo"

Q = Path(
    "/mnt/c/altera_lite/25.1std/quartus/bin64"
)

SOF_HASH = (
    "906b5e047558ca613252ff143fd2c18c"
    "0280e52f266b1c531e309675441caa40"
)

RUNNER = U / "scripts/run_unified_accuracy.py"


def require(condition, message):

    if not condition:
        raise RuntimeError(message)


def sha256(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def copy_file(src, dst):

    dst.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    shutil.copy2(src, dst)


def copy_dir(src, dst):

    shutil.copytree(
        src,
        dst,
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns(
            "__pycache__", "*.pyc"
        )
    )


def read_csv(path):

    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def execute(command, cwd):

    print("\nCOMMAND:", " ".join(map(str, command)))

    subprocess.run(
        list(map(str, command)),
        cwd=cwd,
        check=True
    )


STP_HASH = (
    "0cd5eb092058642ab0911f26370207ff7"
    "ce2a1ccad2573b4c2f8bef8dd018d84"
)

MASTER_STP = (
    ROOT / U
    / "bitstreams/unified_accuracy"
    / "unified_accuracy.stp"
)


def verify_bitstream():

    sof = WIN_DEMO / "bitstream/unified_accuracy.sof"

    require(
        sha256(sof) == SOF_HASH,
        "Unexpected SOF SHA256"
    )

    require(
        sha256(MASTER_STP) == STP_HASH,
        "Original STP integrity failure"
    )

    stp = (
        WIN_DEMO
        / "bitstream/unified_accuracy.stp"
    )

    # Quartus may rewrite a working STP session.
    # Restore only the demonstration copy.

    if not stp.exists() or sha256(stp) != STP_HASH:

        copy_file(MASTER_STP, stp)

        print("STP SESSION RESTORED")

    require(
        sha256(stp) == STP_HASH,
        "Cannot restore STP session"
    )

    print("BITSTREAM INTEGRITY: PASS")


def prepare_workspace():

    print("\n========== PREPARE DEMO WORKSPACE ==========")

    WORK.mkdir(
        parents=True,
        exist_ok=True
    )

    RESULTS.mkdir(
        parents=True,
        exist_ok=True
    )

    for path in [
        Path("python"),
        Path("rtl"),
        U / "scripts",
        U / "rom",
        B / "scripts",
        B / "rom"
    ]:

        copy_dir(
            ROOT / path,
            WORK / path
        )

    for folder in [
        "bitstream",
        "scripts",
        "data"
    ]:

        copy_dir(
            WIN_SOURCE / folder,
            WIN_DEMO / folder
        )

    # Chi sua runner trong workspace rieng.
    runner = WORK / RUNNER

    source = runner.read_text()

    old = "Physical_Test/Unified_System"
    new = "Physical_Test/Hardware_Demo"

    require(
        source.count(old) == 1,
        "Cannot locate runner hardware directory"
    )

    runner.write_text(
        source.replace(old, new, 1)
    )

    verify_bitstream()

    print("DEMO WORKSPACE: PASS")


def restore_c3_batch_zero():

    # Khoi phuc du lieu C3 goc trong workspace.
    # Khong thay doi Project chinh.

    for ext in ["hex", "mif"]:

        path = U / "rom/C3" / f"batch_00.{ext}"

        copy_file(
            ROOT / path,
            WORK / path
        )

    for ext in ["csv", "hex"]:

        path = (
            B / "rom/accuracy/C3"
            / f"batch_00.{ext}"
        )

        copy_file(
            ROOT / path,
            WORK / path
        )

    ref = B / "rom/accuracy/C3/final_reference.csv"

    copy_file(
        ROOT / ref,
        WORK / ref
    )

    copy_file(
        WIN_SOURCE / "data/C3/batch_00.mif",
        WIN_DEMO / "data/C3/batch_00.mif"
    )


def prepare_boundary(case):

    restore_c3_batch_zero()

    if case == "ALL":
        name = "ALL"
    else:
        name = f"{case}_{CASES[case][0]}"

    source = DATA / name

    require(
        source.is_dir(),
        f"Missing boundary data: {source}"
    )

    # Xac minh du lieu ca bien rieng.
    manifest = source / "generation_summary.json"

    if manifest.exists():

        summary = json.loads(
            manifest.read_text()
        )

        for filename, digest in summary["sha256"].items():

            require(
                sha256(source / filename) == digest,
                f"Boundary hash mismatch: {filename}"
            )

    with (source / "batch_00.csv").open() as f:

        vectors = [
            list(map(int, row))
            for row in csv.reader(f)
        ]

    require(
        len(vectors) == 800,
        "Invalid boundary vector count"
    )

    require(
        [i for i, row in enumerate(vectors) if row[0]]
        == list(range(0, 800, 8)),
        "Invalid boundary clear_acc pattern"
    )

    words = [
        int(line, 16)
        for line in (
            source / "batch_00.hex"
        ).read_text().splitlines()
        if line.strip()
    ]

    packed = [
        (c << 40)
        | ((a & 0xFFFF) << 24)
        | ((b & 0xFFFF) << 8)
        | (y & 0xFF)
        for c, a, b, y in vectors
    ]

    require(
        words == packed,
        "Boundary CSV/HEX mismatch"
    )

    for ext in ["hex", "mif"]:

        copy_file(
            source / f"batch_00.{ext}",
            WORK / U / "rom/C3"
            / f"batch_00.{ext}"
        )

    copy_file(
        source / "batch_00.csv",
        WORK / B / "rom/accuracy/C3/batch_00.csv"
    )

    copy_file(
        source / "batch_00.mif",
        WIN_DEMO / "data/C3/batch_00.mif"
    )

    # Analyzer hien tai yeu cau 1000 reference rows.
    # Chi thay 100 mau cua batch 00 trong workspace.

    ref_path = (
        WORK / B / "rom/accuracy/C3"
        / "final_reference.csv"
    )

    original = read_csv(ref_path)

    selected = read_csv(
        source / "boundary_reference.csv"
    )

    require(
        len(original) == 1000,
        "Invalid original reference count"
    )

    require(
        len(selected) == 100,
        "Invalid boundary reference count"
    )

    for i, row in enumerate(selected):

        require(
            int(row["sample_id"]) == i,
            "Invalid sample ID"
        )

        require(
            int(row["expected_code"])
            == vectors[i * 8 + 7][3],
            "Final reference mismatch"
        )

    merged = selected + original[100:]

    with ref_path.open("w", newline="") as f:

        writer = csv.DictWriter(
            f,
            fieldnames=list(original[0])
        )

        writer.writeheader()
        writer.writerows(merged)

    print("Selected boundary:", name)
    print("Vectors:", len(vectors))
    print("Final samples:", len(selected))
    print("BOUNDARY PREPARATION: PASS")

    return source


def check_connection():

    execute(
        [Q / "jtagconfig.exe"],
        WIN_DEMO
    )


def program_fpga():

    verify_bitstream()

    execute(
        [
            Q / "quartus_pgm.exe",
            "-c", "USB-Blaster [USB-0]",
            "-m", "JTAG",
            "-o",
            "p;bitstream/unified_accuracy.sof@1"
        ],
        WIN_DEMO
    )

    print("FPGA PROGRAMMING: PASS")


def reset_and_check():

    input(
        "\nNhan va tha KEY0 tren KIT, "
        "sau do nhan Enter..."
    )

    verify_bitstream()

    # Install the demo-specific JTAG checker.
    check_script = (
        DEMO / "scripts/check_demo_jtag.tcl"
    )

    copy_file(
        check_script,
        WIN_DEMO / "scripts/check_demo_jtag.tcl"
    )

    # Use a temporary SignalTap session.
    check_stp = (
        WIN_DEMO
        / "bitstream/jtag_check_session.stp"
    )

    copy_file(MASTER_STP, check_stp)

    require(
        sha256(check_stp) == STP_HASH,
        "JTAG check STP integrity failure"
    )

    try:

        execute(
            [
                Q / "quartus_stp.exe",
                "-t",
                "scripts/check_demo_jtag.tcl",
                "bitstream/jtag_check_session.stp"
            ],
            WIN_DEMO
        )

    finally:

        if check_stp.exists():
            check_stp.unlink()

    verify_bitstream()


def display_result(attempt):

    result = json.loads(
        (attempt / "batch_result.json").read_text()
    )

    require(
        result["status"] == "PASS",
        "Hardware verification failed"
    )

    print("\n========== HARDWARE RESULT ==========")

    for key in [
        "input_vectors",
        "output_vectors",
        "captured_samples",
        "golden_mismatches",
        "input_errors",
        "output_errors",
        "timing_errors",
        "memory_word_errors",
        "memory_bit_errors",
        "measured_latencies",
        "measured_output_ii",
        "mae",
        "rmse",
        "status"
    ]:

        print(f"{key:25s}: {result[key]}")

    capture = read_csv(
        attempt / "normalized_capture.csv"
    )

    outputs = [
        row for row in capture
        if int(row["valid_out"]) == 1
    ]

    require(
        len(outputs) == 800,
        "Unexpected valid_out count"
    )

    def signed8(value):

        value = int(value) & 0xFF

        return value - 256 if value >= 128 else value

    print("\nFirst 8 valid outputs:")

    print(
        f"{'Index':>6} "
        f"{'Actual':>8} "
        f"{'Expected':>8} "
        f"{'Actual Q4.4':>12} "
        f"{'Result':>8}"
    )

    for row in outputs[:8]:

        actual = signed8(row["actual_y"])
        expected = signed8(row["expected_y"])

        status = (
            "PASS"
            if actual == expected
            else "FAIL"
        )

        print(
            f"{int(row['output_index']):6d} "
            f"{actual:8d} "
            f"{expected:8d} "
            f"{actual / 16:12.4f} "
            f"{status:>8}"
        )


def run_test(batch, case=None, dry_run=False):

    require(
        0 <= batch <= 9,
        "Batch must be 0..9"
    )

    if case is not None:

        require(
            batch == 0,
            "Boundary must use batch 00"
        )

        prepare_boundary(case)

        label = f"Boundary_{case}"

    else:

        restore_c3_batch_zero()

        label = f"C3_Batch_{batch:02d}"

    verify_bitstream()

    command = [
        sys.executable,
        WORK / RUNNER,
        "--config", "C3",
        "--batch", str(batch)
    ]

    if dry_run:

        command.append("--dry-run")

        execute(command, WORK)

        print(label, "DRY RUN: PASS")

        return

    reset_and_check()

    parent = (
        WORK / U / "results/physical/full_sweep"
        / f"P1_C3_batch_{batch:02d}"
    )

    before = (
        set(parent.iterdir())
        if parent.exists()
        else set()
    )

    execute(command, WORK)

    after = set(parent.iterdir())

    attempts = [
        path for path in after - before
        if (path / "batch_result.json").is_file()
    ]

    require(
        len(attempts) == 1,
        "Cannot identify new hardware attempt"
    )

    attempt = attempts[0]

    stamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    target = RESULTS / label / stamp

    copy_dir(
        attempt,
        target
    )

    # Luu dung du lieu da nap cua lan chay.
    for ext in ["hex", "mif"]:

        copy_file(
            WORK / U / "rom/C3"
            / f"batch_{batch:02d}.{ext}",
            target / "input_data"
            / f"batch_{batch:02d}.{ext}"
        )

    copy_file(
        WORK / B / "rom/accuracy/C3"
        / f"batch_{batch:02d}.csv",
        target / "input_data"
        / f"batch_{batch:02d}.csv"
    )

    copy_file(
        WORK / B / "rom/accuracy/C3"
        / "final_reference.csv",
        target / "input_data/final_reference.csv"
    )

    metadata = {
        "test": label,
        "configuration": "P1_C3",
        "batch": batch,
        "boundary_case": case,
        "bitstream_sha256": SOF_HASH,
        "scope": "ADDITIONAL_DEMONSTRATION"
    }

    (target / "demo_metadata.json").write_text(
        json.dumps(metadata, indent=2) + "\n"
    )

    display_result(target)

    print("\nEvidence:", target)

    print("HARDWARE DEMONSTRATION: PASS")


def show_cases():

    print("\n========== BOUNDARY CASES ==========")

    for case, (name, expected) in CASES.items():

        print(
            f"{case} - {name:12s} "
            f"Expected={expected:4d} "
            f"({expected / 16:.4f})"
        )


def menu():

    while True:

        print("""
================================================
       A9 MAC DATAPATH - HARDWARE DEMO
          DE0-Nano | P1_C3 | 50 MHz
================================================

1. Run selected C3 batch (00-09)
2. Run random C3 batch
3. Run selected boundary case
4. Run all boundary cases
5. Check FPGA connection
6. Program Unified Accuracy bitstream
0. Exit
""")

        choice = input("Select option: ").strip()

        try:

            if choice == "0":
                break

            elif choice == "1":

                batch = int(
                    input("Batch ID (0-9): ")
                )

                run_test(batch)

            elif choice == "2":

                batch = random.randrange(10)

                print(
                    f"Randomly selected batch: {batch:02d}"
                )

                run_test(batch)

            elif choice == "3":

                show_cases()

                case = input(
                    "Select case T01-T10: "
                ).strip().upper()

                require(
                    case in CASES,
                    "Invalid boundary case"
                )

                run_test(0, case)

            elif choice == "4":

                run_test(0, "ALL")

            elif choice == "5":

                check_connection()

            elif choice == "6":

                program_fpga()

            else:

                print("Invalid option")

        except (
            RuntimeError,
            ValueError,
            OSError,
            subprocess.CalledProcessError
        ) as error:

            print("\nDEMO FAILED:", error)

            print(
                "Check the error details, FPGA connection and reset "
                "before retrying."
            )

        except KeyboardInterrupt:

            print("\nOperation interrupted.")


def main():

    parser = argparse.ArgumentParser()

    group = parser.add_mutually_exclusive_group()

    group.add_argument(
        "--batch",
        type=int,
        choices=range(10)
    )

    group.add_argument(
        "--boundary",
        choices=["ALL", *CASES]
    )

    group.add_argument(
        "--random",
        action="store_true"
    )

    group.add_argument(
        "--prepare-only",
        action="store_true"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true"
    )

    args = parser.parse_args()

    prepare_workspace()

    if args.prepare_only:

        return

    if args.batch is not None:

        run_test(
            args.batch,
            dry_run=args.dry_run
        )

    elif args.boundary:

        run_test(
            0,
            args.boundary,
            dry_run=args.dry_run
        )

    elif args.random:

        batch = random.randrange(10)

        print("Randomly selected batch:", batch)

        run_test(
            batch,
            dry_run=args.dry_run
        )

    elif args.dry_run:

        parser.error(
            "--dry-run requires a test selection"
        )

    else:

        menu()


if __name__ == "__main__":
    main()
