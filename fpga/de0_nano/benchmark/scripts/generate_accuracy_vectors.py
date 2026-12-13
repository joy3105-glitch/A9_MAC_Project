import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parents[2]

sys.path.insert(0, str(PROJECT_ROOT / "python"))

from golden_model import (
    mac_fixed,
    mac_float,
    float_to_fixed,
    fixed_to_float,
)

from bitwidth_sweep import (
    CONFIGS,
    generate_dataset,
    NUM_SAMPLES,
    VECTOR_LENGTH,
    OUTPUT_WIDTH,
    OUTPUT_FRAC,
)

OUTPUT_DIR = ROOT / "rom" / "accuracy"
REFERENCE_FILE = PROJECT_ROOT / "results" / "bitwidth_sweep.csv"

BATCH_SIZE = 100


def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    dataset = generate_dataset()

    assert len(dataset) == NUM_SAMPLES == 1000
    assert VECTOR_LENGTH == 8
    assert NUM_SAMPLES % BATCH_SIZE == 0

    with REFERENCE_FILE.open(newline="") as f:
        previous = {
            row["name"]: row
            for row in csv.DictReader(f)
        }

    total_vectors = 0
    summary = []

    # Luu du lieu so thuc dung chung.
    with (OUTPUT_DIR / "float_dataset.csv").open(
        "w", newline=""
    ) as f:

        writer = csv.writer(f)

        writer.writerow([
            "sample_id",
            "step",
            "a_float",
            "b_float",
            "float_reference",
        ])

        for sample_id, (A, B) in enumerate(dataset):

            reference = mac_float(A, B)

            for step, (a, b) in enumerate(zip(A, B)):
                writer.writerow([
                    sample_id,
                    step,
                    a,
                    b,
                    reference,
                ])

    for config in CONFIGS:

        name = config["name"]
        iw = config["input_width"]
        inf = config["input_frac"]

        pw = 2 * iw
        pf = 2 * inf
        aw = pw + 3
        af = pf

        config_dir = OUTPUT_DIR / name
        config_dir.mkdir(parents=True, exist_ok=True)

        errors = []
        vector_count = 0

        with (config_dir / "final_reference.csv").open(
            "w", newline=""
        ) as ref_file:

            ref_writer = csv.writer(ref_file)

            ref_writer.writerow([
                "sample_id",
                "float_reference",
                "expected_code",
                "expected_fixed",
                "absolute_error",
            ])

            for batch_id in range(NUM_SAMPLES // BATCH_SIZE):

                start = batch_id * BATCH_SIZE
                stop = start + BATCH_SIZE

                csv_path = (
                    config_dir / f"batch_{batch_id:02d}.csv"
                )

                with csv_path.open("w", newline="") as f:

                    writer = csv.writer(f)

                    for sample_id in range(start, stop):

                        A, B = dataset[sample_id]

                        assert len(A) == len(B) == VECTOR_LENGTH

                        for step in range(VECTOR_LENGTH):

                            a_code = float_to_fixed(
                                A[step], inf, iw
                            )

                            b_code = float_to_fixed(
                                B[step], inf, iw
                            )

                            expected = mac_fixed(
                                A[:step + 1],
                                B[:step + 1],
                                input_width=iw,
                                input_frac=inf,
                                product_width=pw,
                                product_frac=pf,
                                acc_width=aw,
                                acc_frac=af,
                                output_width=OUTPUT_WIDTH,
                                output_frac=OUTPUT_FRAC,
                            )

                            clear = int(step == 0)

                            writer.writerow([
                                clear,
                                a_code,
                                b_code,
                                expected,
                            ])

                            vector_count += 1

                        reference = mac_float(A, B)

                        fixed_result = fixed_to_float(
                            expected, OUTPUT_FRAC
                        )

                        error = abs(reference - fixed_result)
                        errors.append(error)

                        ref_writer.writerow([
                            sample_id,
                            reference,
                            expected,
                            fixed_result,
                            error,
                        ])

        mae = sum(errors) / len(errors)
        rmse = math.sqrt(
            sum(e * e for e in errors) / len(errors)
        )
        max_error = max(errors)

        metrics = {
            "mae": mae,
            "rmse": rmse,
            "max_error": max_error,
        }

        # So sanh voi ket qua bit-width sweep cu.
        for key, value in metrics.items():

            old_value = float(previous[name][key])

            if not math.isclose(
                value,
                old_value,
                rel_tol=0,
                abs_tol=1e-8,
            ):
                raise RuntimeError(
                    f"{name} {key}: "
                    f"new={value}, old={old_value}"
                )

        assert vector_count == NUM_SAMPLES * VECTOR_LENGTH
        assert len(errors) == NUM_SAMPLES

        total_vectors += vector_count

        summary.append({
            "config": name,
            "input_width": iw,
            "input_frac": inf,
            "samples": len(errors),
            "vectors": vector_count,
            "batches": NUM_SAMPLES // BATCH_SIZE,
            **metrics,
            "status": "PASS",
        })

        print(f"\n========== {name} ==========")
        print(f"Samples      : {len(errors)}")
        print(f"Vectors      : {vector_count}")
        print(f"Batches      : {NUM_SAMPLES // BATCH_SIZE}")
        print(f"MAE          : {mae:.8f}")
        print(f"RMSE         : {rmse:.8f}")
        print(f"Max Error    : {max_error:.8f}")
        print("MATCH OLD SWEEP: PASS")

    with (OUTPUT_DIR / "accuracy_summary.csv").open(
        "w", newline=""
    ) as f:

        writer = csv.DictWriter(
            f, fieldnames=list(summary[0])
        )

        writer.writeheader()
        writer.writerows(summary)

    print("\n========== FINAL SUMMARY ==========")
    print(f"Configurations : {len(CONFIGS)}")
    print(f"Total vectors  : {total_vectors}")
    print("ACCURACY VECTOR GENERATION: PASS")


if __name__ == "__main__":
    main()
