import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parents[2]

ROM_DIR = ROOT / "rom"
SOURCE_DIR = PROJECT_ROOT / "results"

CONFIGS = {
    "C1": 6,
    "C2": 8,
    "C3": 10,
    "C4": 12,
    "C5": 16,
}

OUTPUT_WIDTH = 8
VECTOR_COUNT = 655


def encode_signed(value, width):
    minimum = -(1 << (width - 1))
    maximum = (1 << (width - 1)) - 1

    if not minimum <= value <= maximum:
        raise ValueError(
            f"{value} outside signed {width}-bit range"
        )

    return value & ((1 << width) - 1)


def decode_signed(value, width):
    if value & (1 << (width - 1)):
        return value - (1 << width)

    return value


def generate_rom(config, input_width):

    source = SOURCE_DIR / f"rtl_vectors_{config}.csv"
    target = ROM_DIR / f"mac_vectors_{config}.hex"

    rom_width = 1 + 2 * input_width + OUTPUT_WIDTH
    hex_digits = (rom_width + 3) // 4

    input_mask = (1 << input_width) - 1
    output_mask = (1 << OUTPUT_WIDTH) - 1

    vectors = []
    words = []

    with source.open(newline="") as f:
        for line_no, row in enumerate(csv.reader(f), 1):

            if len(row) != 4:
                raise ValueError(
                    f"{config}: Invalid row {line_no}"
                )

            clear, a, b, expected = map(int, row)

            if clear not in (0, 1):
                raise ValueError("Invalid clear_acc")

            a_bits = encode_signed(a, input_width)
            b_bits = encode_signed(b, input_width)
            y_bits = encode_signed(expected, OUTPUT_WIDTH)

            word = (
                (clear << (2 * input_width + OUTPUT_WIDTH))
                | (a_bits << (input_width + OUTPUT_WIDTH))
                | (b_bits << OUTPUT_WIDTH)
                | y_bits
            )

            vectors.append((clear, a, b, expected))
            words.append(word)

    if len(words) != VECTOR_COUNT:
        raise ValueError("Invalid vector count")

    if vectors[0][0] != 1:
        raise ValueError("First vector must clear accumulator")

    with target.open("w") as f:
        for word in words:
            f.write(f"{word:0{hex_digits}X}\n")

    # Đọc lại ROM và kiểm tra từng word.
    readback = [
        int(line, 16)
        for line in target.read_text().splitlines()
    ]

    if len(readback) != VECTOR_COUNT:
        raise ValueError("ROM depth mismatch")

    errors = 0

    for index, (word, original) in enumerate(
        zip(readback, vectors)
    ):

        if not 0 <= word < (1 << rom_width):
            raise ValueError("ROM width overflow")

        decoded = (
            (word >> (2 * input_width + OUTPUT_WIDTH)) & 1,

            decode_signed(
                (word >> (input_width + OUTPUT_WIDTH))
                & input_mask,
                input_width
            ),

            decode_signed(
                (word >> OUTPUT_WIDTH) & input_mask,
                input_width
            ),

            decode_signed(
                word & output_mask,
                OUTPUT_WIDTH
            ),
        )

        if decoded != original:
            errors += 1
            print(f"Mismatch at vector {index}")

    print(f"\n========== {config} ==========")
    print(f"Input width : {input_width}")
    print(f"ROM width   : {rom_width}")
    print(f"ROM depth   : {len(words)}")
    print(f"Hex digits  : {hex_digits}")
    print(f"Memory bits : {len(words) * rom_width}")
    print(f"Clear events: {sum(v[0] for v in vectors)}")
    print(f"Errors      : {errors}")
    print(f"Output file : {target.name}")
    print(f"ROM CHECK   : {'PASS' if errors == 0 else 'FAIL'}")

    if errors:
        raise RuntimeError(f"{config}: ROM verification failed")

    return len(words)


def main():

    ROM_DIR.mkdir(parents=True, exist_ok=True)

    total_vectors = 0

    for config, width in CONFIGS.items():
        total_vectors += generate_rom(config, width)

    print("\n========== FINAL SUMMARY ==========")
    print(f"Configurations : {len(CONFIGS)}")
    print(f"Total vectors  : {total_vectors}")
    print("BENCHMARK ROM GENERATION: PASS")


if __name__ == "__main__":
    main()
