import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CSV_FILE = ROOT / "rom/rtl_vectors_C3.csv"
HEX_FILE = ROOT / "rom/mac_vectors_C3.hex"

INPUT_WIDTH = 10
OUTPUT_WIDTH = 8
ROM_WIDTH = 29
EXPECTED_COUNT = 655


def encode_signed(value, width):
    minimum = -(1 << (width - 1))
    maximum = (1 << (width - 1)) - 1

    if not minimum <= value <= maximum:
        raise ValueError(
            f"Value {value} outside signed {width}-bit range"
        )

    return value & ((1 << width) - 1)


def decode_signed(value, width):
    if value & (1 << (width - 1)):
        return value - (1 << width)

    return value


vectors = []
words = []

with CSV_FILE.open(newline="") as f:
    reader = csv.reader(f)

    for line_number, row in enumerate(reader, 1):

        if len(row) != 4:
            raise ValueError(
                f"Invalid CSV row {line_number}: {row}"
            )

        clear, a, b, expected = map(int, row)

        if clear not in (0, 1):
            raise ValueError(
                f"Invalid clear_acc at row {line_number}"
            )

        a_bits = encode_signed(a, INPUT_WIDTH)
        b_bits = encode_signed(b, INPUT_WIDTH)
        y_bits = encode_signed(expected, OUTPUT_WIDTH)

        word = (
            (clear << 28)
            | (a_bits << 18)
            | (b_bits << 8)
            | y_bits
        )

        vectors.append((clear, a, b, expected))
        words.append(word)


if len(words) != EXPECTED_COUNT:
    raise ValueError(
        f"Expected {EXPECTED_COUNT} vectors, got {len(words)}"
    )


with HEX_FILE.open("w") as f:
    for word in words:
        f.write(f"{word:08X}\n")


# Read back and independently verify every ROM word.
readback = [
    int(line, 16)
    for line in HEX_FILE.read_text().splitlines()
]

if len(readback) != len(vectors):
    raise RuntimeError("ROM depth mismatch")


errors = 0

for index, (word, original) in enumerate(
    zip(readback, vectors)
):
    if not 0 <= word < (1 << ROM_WIDTH):
        raise ValueError(f"ROM width overflow at {index}")

    decoded = (
        (word >> 28) & 1,
        decode_signed((word >> 18) & 0x3FF, 10),
        decode_signed((word >> 8) & 0x3FF, 10),
        decode_signed(word & 0xFF, 8),
    )

    if decoded != original:
        errors += 1

        print(
            f"FAIL index={index}: "
            f"expected={original}, decoded={decoded}"
        )


print("=" * 45)
print("C3 VERIFICATION ROM GENERATION")
print("=" * 45)

print(f"Vectors       : {len(vectors)}")
print(f"ROM depth     : {len(words)}")
print(f"ROM width     : {ROM_WIDTH} bits")
print(f"Address width : {(len(words)-1).bit_length()} bits")
print(f"Memory bits   : {len(words)*ROM_WIDTH}")
print(f"Clear events  : {sum(v[0] for v in vectors)}")
print(f"A range       : {min(v[1] for v in vectors)}"
      f" to {max(v[1] for v in vectors)}")
print(f"B range       : {min(v[2] for v in vectors)}"
      f" to {max(v[2] for v in vectors)}")
print(f"Output range  : {min(v[3] for v in vectors)}"
      f" to {max(v[3] for v in vectors)}")
print(f"Errors        : {errors}")

print()
print("FIRST 5 ROM WORDS")

for i in range(5):
    print(
        f"{i:3d}: {words[i]:08X} "
        f"-> {vectors[i]}"
    )

print()

if errors:
    print("ROM VERIFICATION: FAIL")
    raise SystemExit(1)

print("ROM VERIFICATION: PASS")
print(f"Output file: {HEX_FILE}")
