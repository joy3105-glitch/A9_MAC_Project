import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import time

from datetime import datetime
from pathlib import Path

from verify_memory_readback import read_mif


U = Path(__file__).resolve().parents[1]
ROOT = U.parents[2]
B = U.parent / "benchmark"

D = Path(
    "/mnt/c/A9_Quartus/Unified_Accuracy/"
    "Physical_Test/Unified_System"
)

Q = Path(
    "/mnt/c/altera_lite/25.1std/quartus/bin64"
)

RESULTS = U / "results/physical/full_sweep"

CONFIGS = ["C1", "C2", "C3", "C4", "C5"]


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save_json(path, data):
    path.write_text(
        json.dumps(data, indent=2) + "\n"
    )


def run_command(command, cwd, log, marker=None):

    command = [str(x) for x in command]

    print("RUN:", " ".join(command), flush=True)

    with log.open("w") as f:

        result = subprocess.run(
            command,
            cwd=cwd,
            stdout=f,
            stderr=subprocess.STDOUT,
            timeout=120,
        )

    text = log.read_text(errors="replace")

    require(
        result.returncode == 0,
        f"Command failed: {log}"
    )

    if marker:
        require(
            marker in text,
            f"PASS marker missing: {log}"
        )


def verify_memory(config, batch, readback, output):

    reference_file = (
        U / "rom" / config /
        f"batch_{batch:02d}.hex"
    )

    expected = [
        int(line.strip(), 16)
        for line in reference_file.read_text().splitlines()
        if line.strip()
    ]

    actual = read_mif(readback)

    require(
        isinstance(actual, list),
        "Unexpected MIF parser structure"
    )

    require(
        len(expected) == len(actual) == 800,
        "RAM depth mismatch"
    )

    require(
        all(0 <= v < (1 << 41) for v in actual),
        "RAM width mismatch"
    )

    word_errors = sum(
        a != b for a, b in zip(expected, actual)
    )

    bit_errors = sum(
        (a ^ b).bit_count()
        for a, b in zip(expected, actual)
    )

    summary = {
        "configuration": f"P1_{config}",
        "batch": batch,
        "total_words": 800,
        "total_bits": 32800,
        "matched_words": 800 - word_errors,
        "word_errors": word_errors,
        "bit_errors": bit_errors,
        "status": "PASS" if word_errors == 0 else "FAIL",
    }

    save_json(output, summary)

    require(
        word_errors == bit_errors == 0,
        "Memory readback mismatch"
    )

    print("MEMORY: 800/800 words PASS")


def verify_accuracy(summary_file, samples_file, config, batch):

    s = json.loads(summary_file.read_text())

    expected = {
        "configuration": f"P1_{config}",
        "batch": batch,
        "expected_vectors": 800,
        "input_vectors": 800,
        "output_vectors": 800,
        "expected_samples": 100,
        "captured_samples": 100,
        "golden_mismatches": 0,
        "input_errors": 0,
        "output_errors": 0,
        "timing_errors": 0,
        "measured_latencies": [2],
        "measured_output_ii": [1],
        "hardware_pass": 1,
        "hardware_fail": 0,
        "status": "PASS",
    }

    for key, value in expected.items():
        require(
            s.get(key) == value,
            f"Accuracy mismatch: {key} = {s.get(key)}"
        )

    with samples_file.open(newline="") as f:
        samples = list(csv.DictReader(f))

    require(
        len(samples) == 100,
        "Final sample count mismatch"
    )

    require(
        [int(row["sample_id"]) for row in samples]
        == list(range(batch * 100, batch * 100 + 100)),
        "Sample ID mismatch"
    )

    return s


def run_batch(config, batch):

    start = time.monotonic()

    name = f"P1_{config}_batch_{batch:02d}"

    attempt = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    r = RESULTS / name / attempt

    r.mkdir(parents=True, exist_ok=False)

    e = Path("evidence/full_sweep") / name / attempt

    (D / e).mkdir(parents=True, exist_ok=False)

    print("\n" + "=" * 60)
    print("BATCH:", name)
    print("ATTEMPT:", attempt)
    print("=" * 60, flush=True)

    try:

        # 1. Cap nhat RAM va doc lai.
        run_command(
            [
                Q / "quartus_stp.exe",
                "-t",
                "scripts/test_memory_jtag.tcl",
                f"data/{config}/batch_{batch:02d}.mif",
                (e / "before.mif").as_posix(),
                (e / "after.mif").as_posix(),
            ],
            D,
            r / "memory_transfer.log",
            "JTAG MEMORY TRANSFER: PASS",
        )

        for filename in ("before.mif", "after.mif"):
            shutil.copy2(D / e / filename, r / filename)

        # 2. Doi chieu bit-exact du lieu sau cap nhat.
        verify_memory(
            config,
            batch,
            r / "after.mif",
            r / "memory_readback_summary.json",
        )

        # 3. Chuan bi SignalTap session rieng.
        shutil.copy2(
            D / "bitstream/unified_accuracy.stp",
            D / e / "capture_session.stp",
        )

        # 4. ISSP START va capture tu dong.
        run_command(
            [
                Q / "quartus_stp.exe",
                "-t",
                "scripts/capture_unified_accuracy.tcl",
                CONFIGS.index(config),
                batch,
                (e / "capture_session.stp").as_posix(),
                (e / "raw_capture.csv").as_posix(),
            ],
            D,
            r / "capture.log",
            "UNIFIED SIGNALTAP CAPTURE: PASS",
        )

        for filename in (
            "raw_capture.csv",
            "capture_session.stp",
        ):
            shutil.copy2(D / e / filename, r / filename)

        # 5. Chuan hoa waveform.
        run_command(
            [
                sys.executable,
                U / "scripts/normalize_unified_capture.py",
                "--config", config,
                "--batch", batch,
                "--raw", r / "raw_capture.csv",
                "--output", r / "normalized_capture.csv",
                "--period-ns", 20,
            ],
            ROOT,
            r / "normalization.log",
            "UNIFIED NORMALIZATION: PASS",
        )

        # 6. Phan tich Accuracy.
        analysis = r / "analysis"
        analysis.mkdir()

        run_command(
            [
                sys.executable,
                B / "scripts/analyze_accuracy_capture.py",
                "--config", config,
                "--batch", batch,
                "--capture", r / "normalized_capture.csv",
                "--output", analysis,
            ],
            ROOT,
            r / "accuracy_analysis.log",
            "ACCURACY CAPTURE RESULT: PASS",
        )

        summary_file = (
            analysis / f"batch_{batch:02d}_summary.json"
        )

        samples_file = (
            analysis / f"batch_{batch:02d}_samples.csv"
        )

        # 7. Xac minh tieu chi nghiem thu.
        s = verify_accuracy(
            summary_file,
            samples_file,
            config,
            batch,
        )

        elapsed = time.monotonic() - start

        result = {
            **s,
            "attempt": attempt,
            "elapsed_seconds": round(elapsed, 3),
            "memory_word_errors": 0,
            "memory_bit_errors": 0,
            "raw_capture_sha256": sha256(
                r / "raw_capture.csv"
            ),
            "normalized_capture_sha256": sha256(
                r / "normalized_capture.csv"
            ),
            "samples_sha256": sha256(samples_file),
            "bitstream_sha256": sha256(
                D / "bitstream/unified_accuracy.sof"
            ),
        }

        # Chi ghi PASS sau khi tat ca buoc hoan thanh.
        save_json(r / "batch_result.json", result)

        print(
            f"{name}: PASS | "
            f"800 vectors | 100 samples | "
            f"MAE={s['mae']:.8f} | "
            f"RMSE={s['rmse']:.8f} | "
            f"{elapsed:.2f}s",
            flush=True,
        )

        return result

    except Exception as exc:

        save_json(
            r / "failure.json",
            {
                "configuration": config,
                "batch": batch,
                "attempt": attempt,
                "status": "FAIL",
                "error": str(exc),
            }
        )

        print("FAILED:", name)
        print("EVIDENCE:", r)
        raise


def find_passed(config, batch):

    folder = RESULTS / f"P1_{config}_batch_{batch:02d}"

    for p in sorted(
        folder.glob("*/batch_result.json"),
        reverse=True,
    ):

        s = json.loads(p.read_text())

        if s.get("status") != "PASS":
            continue

        r = p.parent

        summary = (
            r / "analysis" /
            f"batch_{batch:02d}_summary.json"
        )

        samples = (
            r / "analysis" /
            f"batch_{batch:02d}_samples.csv"
        )

        verify_accuracy(
            summary, samples, config, batch
        )

        verify_memory(
            config,
            batch,
            r / "after.mif",
            r / "memory_readback_summary.json",
        )

        require(
            sha256(r / "raw_capture.csv")
            == s["raw_capture_sha256"],
            "Raw capture hash mismatch"
        )

        require(
            sha256(r / "normalized_capture.csv")
            == s["normalized_capture_sha256"],
            "Normalized capture hash mismatch"
        )

        require(
            sha256(samples) == s["samples_sha256"],
            "Samples hash mismatch"
        )

        require(
            sha256(D / "bitstream/unified_accuracy.sof")
            == s["bitstream_sha256"],
            "Bitstream hash mismatch"
        )

        return s

    return None


def preflight():

    print("========== PREFLIGHT ==========")

    for path in (
        Q / "quartus_stp.exe",
        Q / "jtagconfig.exe",
        D / "bitstream/unified_accuracy.sof",
        D / "bitstream/unified_accuracy.stp",
        U / "scripts/test_memory_jtag.tcl",
        U / "scripts/capture_unified_accuracy.tcl",
        U / "scripts/normalize_unified_capture.py",
        B / "scripts/analyze_accuracy_capture.py",
    ):
        require(path.is_file(), f"Missing file: {path}")

    (D / "scripts").mkdir(exist_ok=True)

    for filename in (
        "test_memory_jtag.tcl",
        "capture_unified_accuracy.tcl",
    ):
        shutil.copy2(
            U / "scripts" / filename,
            D / "scripts" / filename,
        )

    for config in CONFIGS:
        for batch in range(10):

            mif = (
                D / "data" / config /
                f"batch_{batch:02d}.mif"
            )

            hex_file = (
                U / "rom" / config /
                f"batch_{batch:02d}.hex"
            )

            require(mif.is_file(), f"Missing {mif}")
            require(hex_file.is_file(), f"Missing {hex_file}")

    print("Data inventory: 50 batches")
    print("PREFLIGHT: PASS")


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--config",
        choices=CONFIGS,
    )

    parser.add_argument(
        "--batch",
        type=int,
        choices=range(10),
    )

    parser.add_argument(
        "--resume",
        action="store_true",
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
    )

    args = parser.parse_args()

    require(
        args.batch is None or args.config is not None,
        "--batch requires --config"
    )

    preflight()

    plan = [
        (c, b)
        for c in CONFIGS
        for b in range(10)
        if (args.config is None or c == args.config)
        and (args.batch is None or b == args.batch)
    ]

    print("Planned batches:", len(plan))

    if args.dry_run:

        for c, b in plan:
            print(f"P1_{c} batch_{b:02d}")

        print("DRY RUN: PASS")
        return

    RESULTS.mkdir(parents=True, exist_ok=True)

    start = time.monotonic()
    results = []

    for i, (config, batch) in enumerate(plan, 1):

        print(
            f"\nPROGRESS: {i}/{len(plan)}",
            flush=True,
        )

        previous = (
            find_passed(config, batch)
            if args.resume else None
        )

        if previous is not None:
            print("SKIP: verified previous PASS")
            results.append(previous)

        else:
            results.append(
                run_batch(config, batch)
            )

        save_json(
            RESULTS / "latest_progress.json",
            {
                "planned_batches": len(plan),
                "passed_batches": len(results),
                "results": results,
            }
        )

    summary = {
        "total_batches": len(plan),
        "passed_batches": len(results),
        "input_vectors": sum(
            s["input_vectors"] for s in results
        ),
        "output_vectors": sum(
            s["output_vectors"] for s in results
        ),
        "final_samples": sum(
            s["captured_samples"] for s in results
        ),
        "golden_mismatches": sum(
            s["golden_mismatches"] for s in results
        ),
        "input_errors": sum(
            s["input_errors"] for s in results
        ),
        "output_errors": sum(
            s["output_errors"] for s in results
        ),
        "timing_errors": sum(
            s["timing_errors"] for s in results
        ),
        "elapsed_seconds": round(
            time.monotonic() - start, 3
        ),
        "status": "PASS",
    }

    save_json(
        RESULTS / "latest_run_summary.json",
        summary,
    )

    print("\n========== SWEEP SUMMARY ==========")
    print(json.dumps(summary, indent=2))
    print("UNIFIED ACCURACY SWEEP: PASS")


if __name__ == "__main__":
    main()
