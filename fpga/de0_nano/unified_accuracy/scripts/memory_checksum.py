from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def fold_word(word):
    result = 0

    for shift in range(0, 41, 8):
        result ^= (word >> shift) & 0xFF

    return result


def calculate_checksum(path):
    words = [
        int(line.strip(), 16)
        for line in path.read_text().splitlines()
        if line.strip()
    ]

    assert len(words) == 800
    assert all(0 <= w < (1 << 41) for w in words)

    checksum = 0

    for word in words:
        checksum ^= fold_word(word)

    return checksum


def main():
    files = [
        ROOT / "rom/C1/batch_00.hex",
        ROOT / "rom/C5/batch_09.hex",
    ]

    checksums = []

    print("========== MEMORY CHECKSUM ==========")

    for path in files:
        checksum = calculate_checksum(path)
        checksums.append(checksum)

        print(f"File     : {path.relative_to(ROOT)}")
        print("Words    : 800")
        print(f"Checksum : 0x{checksum:02X}")
        print(f"LED[7:0] : {checksum:08b}")
        print()

    if checksums[0] == checksums[1]:
        print("WARNING: Checksum collision")
        print("Select another update batch")
    else:
        print("CHECKSUM DISTINCTION: PASS")


if __name__ == "__main__":
    main()
