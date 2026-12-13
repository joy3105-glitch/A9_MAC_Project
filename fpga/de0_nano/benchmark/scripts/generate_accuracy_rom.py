import csv
from pathlib import Path

from generate_benchmark_rom import (
    CONFIGS,
    OUTPUT_WIDTH,
    encode_signed,
    decode_signed,
)

ROOT = Path(__file__).resolve().parents[1]
ACCURACY_DIR = ROOT / "rom" / "accuracy"

BATCH_COUNT = 10
BATCH_VECTORS = 800
VECTOR_LENGTH = 8


def generate_batch_rom(config, input_width, batch_id):

    config_dir = ACCURACY_DIR / config

    source = config_dir / f"batch_{batch_id:02d}.csv"
    target = config_dir / f"batch_{batch_id:02d}.hex"

    rom_width = 1 + 2 * input_width + OUTPUT_WIDTH
    hex_digits = (rom_width + 3) // 4

    input_mask = (1 << input_width) - 1
    output_mask = (1 << OUTPUT_WIDTH) - 1

    with source.open(newline="") as f:
        vectors = [
            tuple(map(int, row))
            for row in csv.reader(f)
        ]

    if len(vectors) != BATCH_VECTORS:
        raise ValueError(f"{source}: Invalid vector count")

    words = []

    for index, (clear, a, b, expected) in enumerate(vectors):

        expected_clear = int(index % VECTOR_LENGTH == 0)

        if clear != expected_clear:
            raise ValueError(
                f"{source}: Invalid clear at index {index}"
            )

        a_bits = encode_signed(a, input_width)
        b_bits = encode_signed(b, input_width)
        y_bits = encode_signed(expected, OUTPUT_WIDTH)

        word = (
            (clear << (2 * input_width + OUTPUT_WIDTH))
            | (a_bits << (input_width + OUTPUT_WIDTH))
            | (b_bits << OUTPUT_WIDTH)
            | y_bits
        )

        words.append(word)

    with target.open("w") as f:
        for word in words:
            f.write(f"{word:0{hex_digits}X}\n")

    # Doc lai ROM va kiem tra tung vector.
    readback = [
        int(line, 16)
        for line in target.read_text().splitlines()
    ]

    if len(readback) != BATCH_VECTORS:
        raise RuntimeError("ROM depth mismatch")

    for index, (word, original) in enumerate(
        zip(readback, vectors)
    ):

        if not 0 <= word < (1 << rom_width):
            raise RuntimeError("ROM width overflow")

        decoded = (
            (word >> (2 * input_width + OUTPUT_WIDTH)) & 1,

            decode_signed(
                (word >> (input_width + OUTPUT_WIDTH))
                & input_mask,
                input_width,
            ),

            decode_signed(
                (word >> OUTPUT_WIDTH) & input_mask,
                input_width,
            ),

            decode_signed(
                word & output_mask,
                OUTPUT_WIDTH,
            ),
        )

        if decoded != original:
            raise RuntimeError(
                f"{target}: Mismatch at index {index}"
            )

    return {
        "config": config,
        "batch": batch_id,
        "rom_width": rom_width,
        "rom_depth": len(words),
        "memory_bits": rom_width * len(words),
        "clear_events": sum(v[0] for v in vectors),
        "errors": 0,
        "status": "PASS",
    }


def main():

    summary = []

    for config, width in CONFIGS.items():

        print(f"\n========== {config} ==========")

        for batch_id in range(BATCH_COUNT):

            result = generate_batch_rom(
                config, width, batch_id
            )

            summary.append(result)

            print(
                f"Batch {batch_id:02d}: "
                f"{result['rom_depth']} vectors, "
                f"{result['rom_width']} bits, "
                f"Errors=0, PASS"
            )

    summary_path = ACCURACY_DIR / "rom_summary.csv"

    with summary_path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(summary[0])
        )

        writer.writeheader()
        writer.writerows(summary)

    print("\n========== FINAL SUMMARY ==========")
    print(f"Configurations : {len(CONFIGS)}")
    print(f"ROM files      : {len(summary)}")
    print(
        f"Total vectors  : "
        f"{sum(r['rom_depth'] for r in summary)}"
    )
    print(f"Total errors   : {sum(r['errors'] for r in summary)}")
    print("ACCURACY ROM GENERATION: PASS")


if __name__ == "__main__":
    main()
