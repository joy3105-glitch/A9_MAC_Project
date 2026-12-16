import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT.parent / "benchmark" / "rom" / "accuracy"
TARGET = ROOT / "rom"
RESULTS = ROOT / "results"

CONFIGS = {
    "C1": (6, 2),
    "C2": (8, 4),
    "C3": (10, 6),
    "C4": (12, 8),
    "C5": (16, 12),
}

BATCH_COUNT = 10
VECTOR_COUNT = 800
VECTOR_LENGTH = 8
ROM_WIDTH = 41
OUTPUT_WIDTH = 8


def check_signed(value, width):
    minimum = -(1 << (width - 1))
    maximum = (1 << (width - 1)) - 1

    if not minimum <= value <= maximum:
        raise ValueError(
            f"Value {value} outside signed {width}-bit range"
        )


def encode_signed(value, width):
    check_signed(value, width)
    return value & ((1 << width) - 1)


def decode_signed(value, width):
    value &= (1 << width) - 1

    if value & (1 << (width - 1)):
        value -= 1 << width

    return value


def pack_word(clear, a, b, expected):
    if clear not in (0, 1):
        raise ValueError("Invalid clear_acc")

    return (
        (clear << 40)
        | (encode_signed(a, 16) << 24)
        | (encode_signed(b, 16) << 8)
        | encode_signed(expected, 8)
    )


def unpack_word(word):
    return (
        (word >> 40) & 1,
        decode_signed((word >> 24) & 0xFFFF, 16),
        decode_signed((word >> 8) & 0xFFFF, 16),
        decode_signed(word & 0xFF, 8),
    )


def write_hex(path, words):
    with path.open("w") as f:
        for word in words:
            f.write(f"{word:011X}\n")


def write_mif(path, words):
    with path.open("w") as f:
        f.write(f"WIDTH={ROM_WIDTH};\n")
        f.write(f"DEPTH={VECTOR_COUNT};\n\n")
        f.write("ADDRESS_RADIX=UNS;\n")
        f.write("DATA_RADIX=HEX;\n\n")
        f.write("CONTENT BEGIN\n")

        for address, word in enumerate(words):
            f.write(f"    {address} : {word:011X};\n")

        f.write("END;\n")


def read_mif(path):
    memory = {}

    for line in path.read_text().splitlines():
        line = line.strip()

        if ":" not in line:
            continue

        address, value = line.split(":", 1)
        address = int(address.strip())

        if address in memory:
            raise ValueError("Duplicate MIF address")

        memory[address] = int(
            value.strip().rstrip(";"), 16
        )

    assert set(memory) == set(range(VECTOR_COUNT))

    return [memory[i] for i in range(VECTOR_COUNT)]


def generate_batch(config, width, frac, batch_id):
    source = (
        SOURCE / config / f"batch_{batch_id:02d}.csv"
    )

    target_dir = TARGET / config
    target_dir.mkdir(parents=True, exist_ok=True)

    hex_path = target_dir / f"batch_{batch_id:02d}.hex"
    mif_path = target_dir / f"batch_{batch_id:02d}.mif"

    with source.open(newline="") as f:
        vectors = [
            tuple(map(int, row))
            for row in csv.reader(f)
        ]

    assert len(vectors) == VECTOR_COUNT, source

    words = []

    for index, vector in enumerate(vectors):
        clear, a, b, expected = vector

        assert clear == int(index % VECTOR_LENGTH == 0)

        check_signed(a, width)
        check_signed(b, width)
        check_signed(expected, OUTPUT_WIDTH)

        word = pack_word(clear, a, b, expected)

        assert 0 <= word < (1 << ROM_WIDTH)
        assert unpack_word(word) == vector

        words.append(word)

    write_hex(hex_path, words)
    write_mif(mif_path, words)

    hex_readback = [
        int(line, 16)
        for line in hex_path.read_text().splitlines()
    ]

    mif_readback = read_mif(mif_path)

    assert hex_readback == words
    assert mif_readback == words

    assert [
        unpack_word(word) for word in hex_readback
    ] == vectors

    assert [
        unpack_word(word) for word in mif_readback
    ] == vectors

    sequences = sum(vector[0] for vector in vectors)

    assert sequences == 100

    print(
        f"{config} Batch {batch_id:02d}: "
        f"{len(words)} vectors, "
        f"{sequences} sequences, "
        "HEX PASS, MIF PASS"
    )

    return {
        "config": config,
        "batch": batch_id,
        "input_width": width,
        "input_frac": frac,
        "rom_width": ROM_WIDTH,
        "rom_depth": VECTOR_COUNT,
        "memory_bits": ROM_WIDTH * VECTOR_COUNT,
        "vectors": len(words),
        "sequences": sequences,
        "errors": 0,
        "status": "PASS",
    }


def main():
    RESULTS.mkdir(parents=True, exist_ok=True)

    summary = []

    for config, (width, frac) in CONFIGS.items():
        print(f"\n========== {config} ==========")

        for batch_id in range(BATCH_COUNT):
            summary.append(
                generate_batch(
                    config, width, frac, batch_id
                )
            )

    summary_path = (
        RESULTS / "unified_vector_summary.csv"
    )

    with summary_path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(summary[0])
        )

        writer.writeheader()
        writer.writerows(summary)

    total_vectors = sum(r["vectors"] for r in summary)
    total_sequences = sum(r["sequences"] for r in summary)
    total_errors = sum(r["errors"] for r in summary)

    assert len(summary) == 50
    assert total_vectors == 40000
    assert total_sequences == 5000
    assert total_errors == 0

    print("\n========== FINAL SUMMARY ==========")
    print(f"Configurations : {len(CONFIGS)}")
    print(f"Batches        : {len(summary)}")
    print(f"Total vectors  : {total_vectors}")
    print(f"Total sequences: {total_sequences}")
    print(f"Memory width   : {ROM_WIDTH}")
    print(f"Memory depth   : {VECTOR_COUNT}")
    print(f"Total errors   : {total_errors}")
    print("UNIFIED VECTOR GENERATION: PASS")


if __name__ == "__main__":
    main()
