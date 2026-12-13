import csv
import hashlib
import re
from pathlib import Path

B = Path(__file__).resolve().parents[1]

CONFIGS = {
    "C1": 6,
    "C2": 8,
    "C3": 10,
    "C4": 12,
    "C5": 16,
}

FUNCTIONAL_STP = [
    "P0_C3",
    "P1_C1",
    "P1_C2",
    "P1_C3",
    "P1_C4",
    "P1_C5",
    "P2_C3",
]

BITSTREAMS = B / "bitstreams"

RESULTS = B / "results"

OUT = RESULTS / "bitstream_verification"

OUT.mkdir(parents=True, exist_ok=True)

records = []


def sha256(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def check_manifest(folder):
    manifest = folder / "sha256.txt"

    assert manifest.is_file(), manifest

    names = set()

    for line in manifest.read_text().splitlines():
        if not line.strip():
            continue

        digest, name = line.split(maxsplit=1)
        name = name.strip().lstrip("*")

        path = folder / name

        assert path.is_file(), path
        assert sha256(path) == digest, path

        names.add(name)

    return names


def add_record(category, config, path):
    assert path.is_file(), path
    assert path.stat().st_size > 0, path

    records.append({
        "category": category,
        "configuration": config,
        "filename": path.name,
        "relative_path": str(path.relative_to(B)),
        "size_bytes": path.stat().st_size,
        "sha256": sha256(path),
        "status": "PASS",
    })


print("========== FUNCTIONAL SOF ==========")

names = check_manifest(BITSTREAMS)

for arch in range(3):
    for config in CONFIGS:
        cfg = f"P{arch}_{config}"
        path = BITSTREAMS / f"{cfg}.sof"

        assert path.name in names

        add_record("functional", cfg, path)

print("Functional SOF: 15/15 PASS")


print("\n========== ACCURACY SOF ==========")

for config in CONFIGS:
    folder = BITSTREAMS / "accuracy" / config

    for batch in range(10):
        path = folder / f"batch_{batch:02d}.sof"

        add_record(
            "accuracy",
            f"P1_{config}",
            path
        )

print("Accuracy SOF: 50/50 files present")


print("\n========== FUNCTIONAL SIGNALTAP ==========")

for cfg in FUNCTIONAL_STP:
    folder = BITSTREAMS / "signaltap" / cfg

    names = check_manifest(folder)

    sof = folder / f"{cfg}.sof"
    stp = folder / f"{cfg}_benchmark.stp"

    assert sof.name in names
    assert stp.name in names

    add_record("functional_signaltap", cfg, sof)
    add_record("functional_stp", cfg, stp)

    print(f"{cfg}: SOF + STP PASS")

print("Functional SignalTap: 7/7 PASS")


print("\n========== ACCURACY SIGNALTAP ==========")

summary = (
    RESULTS
    / "accuracy_signaltap_final"
    / "accuracy_signaltap_summary.csv"
)

with summary.open(newline="") as f:
    rows = list(csv.DictReader(f))

assert len(rows) == 50

lookup = {
    (row["configuration"], int(row["batch"])): row
    for row in rows
}

assert len(lookup) == 50

hashes = set()
total_words = 0

for config, iw in CONFIGS.items():
    cfg = f"P1_{config}"

    width = 1 + 2 * iw + 8
    nodes = 34 + 2 * iw

    folder = (
        BITSTREAMS
        / "accuracy_signaltap_final"
        / config
    )

    names = check_manifest(folder)

    stp = folder / f"{cfg}_accuracy.stp"

    assert stp.name in names

    add_record("accuracy_stp", cfg, stp)

    for batch in range(10):
        row = lookup[(cfg, batch)]

        name = f"batch_{batch:02d}"

        sof = folder / f"{name}.sof"

        assert sof.name in names

        source = (
            B / "rom/accuracy"
            / config / f"{name}.hex"
        )

        mif = (
            RESULTS
            / "accuracy_signaltap_final"
            / config / f"{name}.mif"
        )

        assert row["status"] == "PASS"
        assert int(row["rom_width"]) == width
        assert int(row["rom_depth"]) == 800
        assert int(row["rom_mismatches"]) == 0
        assert int(row["data_nodes"]) == nodes
        assert int(row["sample_depth"]) == 1024

        assert int(row["debug_connections"]) == (
            nodes + 34
        )

        assert int(row["memory_bits"]) == (
            width * 800 + nodes * 1024
        )

        assert float(row["min_slack_ns"]) >= 0

        expected_method = (
            "full_compile"
            if batch == 0 else "mif_update"
        )

        assert row["method"] == expected_method

        assert sha256(source) == row["rom_sha256"]
        assert sha256(sof) == row["sof_sha256"]
        assert sha256(stp) == row["stp_sha256"]

        assert sof.stat().st_size == int(
            row["sof_bytes"]
        )

        expected = [
            int(line.strip(), 16)
            for line in source.read_text().splitlines()
            if line.strip()
        ]

        text = mif.read_text()

        assert re.search(
            rf"WIDTH\s*=\s*{width}\s*;", text
        )

        assert re.search(
            r"DEPTH\s*=\s*800\s*;", text
        )

        assert re.search(
            r"ADDRESS_RADIX\s*=\s*UNS\s*;", text
        )

        assert re.search(
            r"DATA_RADIX\s*=\s*BIN\s*;", text
        )

        words = re.findall(
            r"(?m)^\s*(\d+)\s*:\s*([01]+)\s*;",
            text
        )

        assert len(words) == 800
        assert len(expected) == 800

        assert all(
            len(bits) == width
            for _, bits in words
        )

        actual = {
            int(addr): int(bits, 2)
            for addr, bits in words
        }

        assert set(actual) == set(range(800))

        assert all(
            actual[i] == expected[i]
            for i in range(800)
        )

        digest = sha256(sof)

        assert digest not in hashes

        hashes.add(digest)

        total_words += 800

        add_record(
            "accuracy_signaltap",
            cfg,
            sof
        )

    print(f"{cfg}: 10/10 SOF + STP PASS")

assert len(hashes) == 50
assert total_words == 40000

sof_count = sum(
    row["filename"].endswith(".sof")
    for row in records
)

stp_count = sum(
    row["filename"].endswith(".stp")
    for row in records
)

assert sof_count == 122
assert stp_count == 12

inventory = OUT / "bitstream_inventory.csv"

with inventory.open("w", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=list(records[0])
    )

    writer.writeheader()
    writer.writerows(records)

print("\n========== FINAL VERIFICATION ==========")
print("Functional SOF          : 15")
print("Accuracy SOF            : 50")
print("Functional SignalTap SOF: 7")
print("Accuracy SignalTap SOF  : 50")
print("Total official SOF      :", sof_count)
print("Total official STP      :", stp_count)
print("Verified ROM words      :", total_words)
print("ROM mismatches          : 0")
print("Unique accuracy STP SOF :", len(hashes))
print("Inventory               :", inventory)
print("HW-07.13 VERIFICATION: PASS")
