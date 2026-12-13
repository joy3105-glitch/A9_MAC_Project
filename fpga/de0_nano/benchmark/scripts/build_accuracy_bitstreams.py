from pathlib import Path
import subprocess
import shutil
import hashlib
import csv
import re
import time

ROOT = Path(__file__).resolve().parents[1]

W = Path(
    "/mnt/c/A9_Quartus/hardware/de0_nano/benchmark"
)

Q = Path(
    "/mnt/c/altera_lite/25.1std/quartus/bin64"
)

PROJECT = "de0_nano_benchmark"

CONFIGS = {
    "C1": 6,
    "C2": 8,
    "C3": 10,
    "C4": 12,
    "C5": 16,
}

DEPTH = 800

OUT = ROOT / "bitstreams" / "accuracy"
RESULTS = ROOT / "results" / "accuracy_quartus"

OUT.mkdir(parents=True, exist_ok=True)
RESULTS.mkdir(parents=True, exist_ok=True)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(tool, args, cwd, log):
    with log.open("w", encoding="utf-8") as f:
        result = subprocess.run(
            [str(Q / tool), *args],
            cwd=cwd,
            stdout=f,
            stderr=subprocess.STDOUT,
        )

    if result.returncode != 0:
        raise RuntimeError(f"Command failed: {log}")


def read_hex(path, width):
    words = [
        int(line.strip(), 16)
        for line in path.read_text().splitlines()
        if line.strip()
    ]

    assert len(words) == DEPTH, path
    assert all(0 <= x < (1 << width) for x in words)

    return words


def get_mif(project_dir):
    files = list(
        (project_dir / "db").glob(
            "*mac_benchmark_rom*.hdl.mif"
        )
    )

    assert len(files) == 1, files

    return files[0]


def verify_mif(mif, expected, width):
    content = mif.read_text()

    assert int(re.search(
        r"WIDTH\s*=\s*(\d+)", content
    ).group(1)) == width

    assert int(re.search(
        r"DEPTH\s*=\s*(\d+)", content
    ).group(1)) == DEPTH

    assert re.search(
        r"ADDRESS_RADIX\s*=\s*UNS", content
    )

    assert re.search(
        r"DATA_RADIX\s*=\s*BIN", content
    )

    entries = re.findall(
        r"^\s*(\d+)\s*:\s*([01]+)\s*;",
        content,
        re.MULTILINE
    )

    assert len(entries) == DEPTH
    assert all(len(v) == width for _, v in entries)

    actual = {
        int(a): int(v, 2)
        for a, v in entries
    }

    assert set(actual) == set(range(DEPTH))

    errors = sum(
        actual[i] != expected[i]
        for i in range(DEPTH)
    )

    assert errors == 0, f"MIF mismatches: {errors}"

    return errors


def update_mif(mif, expected, width):
    content = mif.read_text()

    pattern = r"^(\s*)(\d+)(\s*:\s*)([01]+)(\s*;)"

    addresses = set()

    def replace(match):
        address = int(match.group(2))

        assert 0 <= address < DEPTH
        assert address not in addresses

        addresses.add(address)

        return (
            match.group(1)
            + match.group(2)
            + match.group(3)
            + format(expected[address], f"0{width}b")
            + match.group(5)
        )

    updated, count = re.subn(
        pattern,
        replace,
        content,
        flags=re.MULTILINE
    )

    assert count == DEPTH
    assert addresses == set(range(DEPTH))

    mif.write_text(updated)

    verify_mif(mif, expected, width)


def check_timing(path):
    content = path.read_text()

    slacks = [
        float(x)
        for x in re.findall(
            r"Slack\s*:\s*(-?[\d.]+)", content
        )
    ]

    tns = [
        float(x)
        for x in re.findall(
            r"TNS\s*:\s*(-?[\d.]+)", content
        )
    ]

    assert slacks and tns
    assert len(slacks) == len(tns)
    assert min(slacks) >= 0, "Timing violation"
    assert all(x == 0 for x in tns)

    return min(slacks)


summary = RESULTS / "accuracy_bitstream_summary.csv"

fields = [
    "config",
    "batch",
    "rom_width",
    "rom_depth",
    "rom_mismatches",
    "rom_sha256",
    "sof_bytes",
    "sof_sha256",
    "min_slack_ns",
    "method",
    "elapsed_seconds",
    "status",
]

seen_hashes = set()

with summary.open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()

    for cfg, iw in CONFIGS.items():

        width = 1 + 2 * iw + 8

        # Separate project: preserve earlier pilot.
        D = W / "quartus_accuracy_sweep" / f"P1_{cfg}"

        base = W / "quartus_sweep" / f"P1_{cfg}"

        R = RESULTS / cfg
        S = OUT / cfg

        D.mkdir(parents=True, exist_ok=True)
        R.mkdir(parents=True, exist_ok=True)
        S.mkdir(parents=True, exist_ok=True)

        for ext in ["qpf", "qsf", "sdc"]:
            shutil.copy2(
                base / f"{PROJECT}.{ext}",
                D / f"{PROJECT}.{ext}"
            )

        qsf = D / f"{PROJECT}.qsf"
        content = qsf.read_text()

        content, n1 = re.subn(
            r"^set_parameter -name VECTOR_COUNT .*$",
            "set_parameter -name VECTOR_COUNT 800",
            content,
            flags=re.MULTILINE
        )

        content, n2 = re.subn(
            r"^set_parameter -name ROM_FILE .*$",
            'set_parameter -name ROM_FILE "accuracy_active.hex"',
            content,
            flags=re.MULTILINE
        )

        assert n1 == n2 == 1
        qsf.write_text(content)

        for batch in range(10):

            start = time.monotonic()

            name = f"batch_{batch:02d}"

            source = (
                ROOT / "rom" / "accuracy"
                / cfg / f"{name}.hex"
            )

            expected = read_hex(source, width)

            shutil.copy2(
                source,
                D / "accuracy_active.hex"
            )

            sof = D / "output_files" / f"{PROJECT}.sof"

            # Prevent accidental reuse of stale SOF.
            if sof.exists():
                sof.unlink()

            if batch == 0:

                run(
                    "quartus_sh.exe",
                    ["--flow", "compile", PROJECT],
                    D,
                    R / f"{name}_compile.log"
                )

                mif = get_mif(D)

                verify_mif(mif, expected, width)

                for ext in [
                    "fit.summary",
                    "sta.summary",
                    "fit.rpt",
                    "sta.rpt",
                ]:
                    shutil.copy2(
                        D / "output_files"
                        / f"{PROJECT}.{ext}",
                        R / f"{PROJECT}.{ext}"
                    )

                slack = check_timing(
                    R / f"{PROJECT}.sta.summary"
                )

                method = "full_compile"

            else:

                mif = get_mif(D)

                update_mif(mif, expected, width)

                run(
                    "quartus_cdb.exe",
                    [PROJECT, "--update_mif"],
                    D,
                    R / f"{name}_update.log"
                )

                verify_mif(mif, expected, width)

                run(
                    "quartus_asm.exe",
                    [PROJECT],
                    D,
                    R / f"{name}_asm.log"
                )

                method = "direct_mif_update"

            assert sof.is_file()
            assert sof.stat().st_size > 0

            digest = sha256(sof)

            assert digest not in seen_hashes, (
                f"Duplicate SOF: {cfg} {name}"
            )

            seen_hashes.add(digest)

            destination = S / f"{name}.sof"

            shutil.copy2(sof, destination)

            assert sha256(destination) == digest

            shutil.copy2(
                mif,
                R / f"{name}.mif"
            )

            elapsed = round(time.monotonic() - start, 2)

            writer.writerow({
                "config": cfg,
                "batch": batch,
                "rom_width": width,
                "rom_depth": DEPTH,
                "rom_mismatches": 0,
                "rom_sha256": sha256(source),
                "sof_bytes": destination.stat().st_size,
                "sof_sha256": digest,
                "min_slack_ns": slack,
                "method": method,
                "elapsed_seconds": elapsed,
                "status": "PASS",
            })

            f.flush()

            print(
                f"{cfg} {name}: PASS | "
                f"{method} | "
                f"ROM={DEPTH} | "
                f"{elapsed}s",
                flush=True
            )

assert len(seen_hashes) == 50

print("========================================")
print("ACCURACY BITSTREAM GENERATION: PASS")
print("Total SOF       : 50")
print("Full compilation: 5")
print("MIF updates     : 45")
print("ROM words       : 40000")
print("ROM mismatches  : 0")
print("Physical test   : NOT TESTED")
print("========================================")
