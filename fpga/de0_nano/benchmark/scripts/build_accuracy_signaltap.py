import csv
import hashlib
import re
import shutil
import subprocess
import time
from pathlib import Path


B = Path(__file__).resolve().parents[1]

W = Path(
    "/mnt/c/A9_Quartus/hardware/de0_nano/benchmark"
)

Q = Path(
    "/mnt/c/altera_lite/25.1std/quartus/bin64"
)

PROJECT = "de0_nano_benchmark"

CONFIGS = {
    "C1": (6, 2, 15, 4),
    "C2": (8, 4, 19, 8),
    "C3": (10, 6, 23, 12),
    "C4": (12, 8, 27, 16),
    "C5": (16, 12, 35, 24),
}

DEPTH = 800
SAMPLE_DEPTH = 1024

OUT = B / "bitstreams/accuracy_signaltap_final"
RESULTS = B / "results/accuracy_signaltap_final"
REPORTS = B / "reports/accuracy_signaltap_final"
PROJECTS = B / "quartus_accuracy_signaltap_final"

for folder in (OUT, RESULTS, REPORTS, PROJECTS):
    folder.mkdir(parents=True, exist_ok=True)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(tool, args, directory, log):
    command = [str(Q / tool)] + args

    with log.open("w") as f:
        result = subprocess.run(
            command,
            cwd=directory,
            stdout=f,
            stderr=subprocess.STDOUT
        )

    if result.returncode != 0:
        print(log.read_text(errors="replace")[-6000:])
        raise RuntimeError(
            f"{tool} failed: {log}"
        )

    return log.read_text(errors="replace")


def read_hex(path, width):
    values = [
        int(line.strip(), 16)
        for line in path.read_text().splitlines()
        if line.strip()
    ]

    assert len(values) == DEPTH
    assert all(0 <= x < 2**width for x in values)

    return values


def get_mif(directory):
    files = list(
        (directory / "db").glob(
            "*mac_benchmark_rom*.hdl.mif"
        )
    )

    assert len(files) == 1, files

    return files[0]


def verify_mif(path, values, width):
    text = path.read_text()

    assert re.search(
        rf"WIDTH\s*=\s*{width}\s*;", text
    )

    assert re.search(
        rf"DEPTH\s*=\s*{DEPTH}\s*;", text
    )

    assert re.search(
        r"ADDRESS_RADIX\s*=\s*UNS\s*;", text
    )

    assert re.search(
        r"DATA_RADIX\s*=\s*BIN\s*;", text
    )

    rows = re.findall(
        r"(?m)^\s*(\d+)\s*:\s*([01]+)\s*;",
        text
    )

    assert len(rows) == DEPTH
    assert all(len(bits) == width for _, bits in rows)

    actual = {
        int(addr): int(bits, 2)
        for addr, bits in rows
    }

    assert set(actual) == set(range(DEPTH))

    errors = sum(
        actual[i] != values[i]
        for i in range(DEPTH)
    )

    assert errors == 0, (
        path, "ROM mismatches", errors
    )

    return errors


def update_mif(path, values, width):
    text = path.read_text()

    pattern = (
        r"(?m)^([ \t]*)(\d+)([ \t]*:[ \t]*)"
        r"([01]+)([ \t]*;)"
    )

    addresses = []

    def replace(match):
        addr = int(match.group(2))

        assert 0 <= addr < DEPTH

        addresses.append(addr)

        return (
            match.group(1)
            + match.group(2)
            + match.group(3)
            + format(values[addr], f"0{width}b")
            + match.group(5)
        )

    updated, count = re.subn(
        pattern, replace, text
    )

    assert count == DEPTH
    assert set(addresses) == set(range(DEPTH))

    path.write_text(updated)

    verify_mif(path, values, width)


def check_timing(directory):
    text = (
        directory / "output_files"
        / f"{PROJECT}.sta.summary"
    ).read_text()

    slacks = [
        float(x) for x in
        re.findall(r"Slack\s*:\s*([-\d.]+)", text)
    ]

    tns = [
        float(x) for x in
        re.findall(r"TNS\s*:\s*([-\d.]+)", text)
    ]

    assert slacks and tns
    assert len(slacks) == len(tns)
    assert min(slacks) >= 0
    assert all(x == 0 for x in tns)

    return min(slacks)


def check_memory(directory, expected):
    text = (
        directory / "output_files"
        / f"{PROJECT}.fit.summary"
    ).read_text()

    match = re.search(
        r"Total memory bits\s*:\s*([\d,]+)",
        text
    )

    assert match

    actual = int(
        match.group(1).replace(",", "")
    )

    assert actual == expected, (
        actual, expected
    )

    return actual


def prepare_project(config, directory):
    cfg = f"P1_{config}"

    source = W / "quartus_sweep" / cfg

    directory.mkdir(parents=True, exist_ok=True)

    for ext in ("qpf", "qsf", "sdc"):
        shutil.copy2(
            source / f"{PROJECT}.{ext}",
            directory / f"{PROJECT}.{ext}"
        )

    stp = directory / f"{cfg}_accuracy.stp"

    shutil.copy2(
        W / "quartus_signaltap" / cfg
        / f"{cfg}_benchmark.stp",
        stp
    )

    qsf = directory / f"{PROJECT}.qsf"
    text = qsf.read_text()

    text, n1 = re.subn(
        r"(?m)^set_parameter -name VECTOR_COUNT .*$",
        "set_parameter -name VECTOR_COUNT 800",
        text
    )

    text, n2 = re.subn(
        r"(?m)^set_parameter -name ROM_FILE .*$",
        'set_parameter -name ROM_FILE "accuracy_active.hex"',
        text
    )

    assert n1 == n2 == 1

    qsf.write_text(text)

    iw, inf, aw, af = CONFIGS[config]

    parameters = {
        "ARCH": 1,
        "INPUT_WIDTH": iw,
        "INPUT_FRAC": inf,
        "ACC_WIDTH": aw,
        "ACC_FRAC": af,
        "OUTPUT_WIDTH": 8,
        "OUTPUT_FRAC": 4,
        "VECTOR_COUNT": DEPTH,
    }

    for key, value in parameters.items():
        assert re.search(
            rf"(?m)^set_parameter -name {key} {value}\s*$",
            text
        ), key

    return stp


def main():
    summary = RESULTS / "accuracy_signaltap_summary.csv"

    fields = [
        "configuration",
        "batch",
        "rom_width",
        "rom_depth",
        "rom_mismatches",
        "data_nodes",
        "sample_depth",
        "debug_connections",
        "memory_bits",
        "min_slack_ns",
        "rom_sha256",
        "sof_sha256",
        "stp_sha256",
        "sof_bytes",
        "method",
        "elapsed_seconds",
        "status",
    ]

    hashes = set()
    total_words = 0
    completed = 0

    start_all = time.time()

    with summary.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=fields
        )

        writer.writeheader()
        f.flush()

        for config, params in CONFIGS.items():
            iw, inf, aw, af = params

            cfg = f"P1_{config}"
            width = 1 + 2 * iw + 8

            nodes = 34 + 2 * iw
            connections = nodes + 34

            memory = (
                width * DEPTH
                + nodes * SAMPLE_DEPTH
            )

            directory = (
                W / "quartus_accuracy_signaltap_final"
                / cfg
            )

            output = OUT / config
            result = RESULTS / config
            report = REPORTS / config
            project = PROJECTS / cfg

            for folder in (
                output, result, report, project
            ):
                folder.mkdir(
                    parents=True, exist_ok=True
                )

            stp = prepare_project(
                config, directory
            )

            sof = (
                directory / "output_files"
                / f"{PROJECT}.sof"
            )

            checksums = None

            print("\n" + "=" * 60)
            print("CONFIGURATION:", cfg)
            print("ROM width:", width)
            print("Data nodes:", nodes)
            print("Expected memory:", memory)
            print("=" * 60, flush=True)

            for batch in range(10):
                start = time.time()
                name = f"batch_{batch:02d}"

                source = (
                    B / "rom/accuracy" / config
                    / f"{name}.hex"
                )

                values = read_hex(source, width)

                shutil.copy2(
                    source,
                    directory / "accuracy_active.hex"
                )

                if sof.exists():
                    sof.unlink()

                if batch == 0:
                    method = "full_compile"

                    log = run(
                        "quartus_stp.exe",
                        [
                            PROJECT,
                            f"--rev={PROJECT}",
                            "--signaltap",
                            "--enable",
                            f"--stp_file={stp.name}"
                        ],
                        directory,
                        result / "signaltap_setup.log"
                    )

                    assert (
                        "Signal Tap was successful"
                        in log
                    )

                    qsf_text = (
                        directory / f"{PROJECT}.qsf"
                    ).read_text()

                    for setting in (
                        f"SLD_DATA_BITS={nodes}",
                        "SLD_TRIGGER_BITS=1",
                        "SLD_SAMPLE_DEPTH=1024",
                    ):
                        assert f'"{setting}"' in qsf_text

                    log = run(
                        "quartus_sh.exe",
                        ["--flow", "compile", PROJECT],
                        directory,
                        result / "full_compile.log"
                    )

                    assert (
                        "Full Compilation was successful. 0 errors"
                        in log
                    )

                    assert (
                        f"to all {connections} required"
                        in log
                    )

                    mif = get_mif(directory)

                    verify_mif(mif, values, width)

                    min_slack = check_timing(directory)

                    check_memory(directory, memory)

                    for ext in (
                        "map.rpt",
                        "fit.rpt",
                        "sta.rpt",
                        "flow.rpt",
                        "fit.summary",
                        "sta.summary",
                    ):
                        shutil.copy2(
                            directory / "output_files"
                            / f"{PROJECT}.{ext}",
                            report
                        )

                    for ext in ("qpf", "qsf", "sdc"):
                        shutil.copy2(
                            directory / f"{PROJECT}.{ext}",
                            project
                        )

                    shutil.copy2(stp, project)
                    shutil.copy2(stp, output)

                    protected = [
                        directory / f"{PROJECT}.qsf",
                        stp,
                        directory / "output_files"
                        / f"{PROJECT}.fit.summary",
                        directory / "output_files"
                        / f"{PROJECT}.sta.summary",
                    ]

                    checksums = {
                        path: sha256(path)
                        for path in protected
                    }

                else:
                    method = "mif_update"

                    mif = get_mif(directory)

                    update_mif(mif, values, width)

                    log = run(
                        "quartus_cdb.exe",
                        [PROJECT, "--update_mif"],
                        directory,
                        result / f"{name}_cdb.log"
                    )

                    assert (
                        "MIF/HEX Update was successful"
                        in log
                    )

                    verify_mif(
                        get_mif(directory),
                        values,
                        width
                    )

                    log = run(
                        "quartus_asm.exe",
                        [PROJECT],
                        directory,
                        result / f"{name}_asm.log"
                    )

                    assert (
                        "Assembler was successful"
                        in log
                    )

                    for path, digest in checksums.items():
                        assert sha256(path) == digest, (
                            "Configuration changed",
                            path
                        )

                mif = get_mif(directory)

                errors = verify_mif(
                    mif, values, width
                )

                assert sof.exists()
                assert sof.stat().st_size > 0

                digest = sha256(sof)

                assert digest not in hashes, (
                    "Duplicate SOF", cfg, name
                )

                hashes.add(digest)

                destination = output / f"{name}.sof"

                shutil.copy2(sof, destination)

                assert sha256(destination) == digest

                shutil.copy2(
                    mif,
                    result / f"{name}.mif"
                )

                elapsed = time.time() - start

                writer.writerow({
                    "configuration": cfg,
                    "batch": batch,
                    "rom_width": width,
                    "rom_depth": DEPTH,
                    "rom_mismatches": errors,
                    "data_nodes": nodes,
                    "sample_depth": SAMPLE_DEPTH,
                    "debug_connections": connections,
                    "memory_bits": memory,
                    "min_slack_ns": min_slack,
                    "rom_sha256": sha256(source),
                    "sof_sha256": digest,
                    "stp_sha256": sha256(stp),
                    "sof_bytes": sof.stat().st_size,
                    "method": method,
                    "elapsed_seconds": round(elapsed, 2),
                    "status": "PASS",
                })

                f.flush()

                completed += 1
                total_words += DEPTH

                print(
                    f"[{completed:02d}/50] "
                    f"{cfg} {name}: PASS | "
                    f"ROM={DEPTH} | "
                    f"errors={errors} | "
                    f"{method} | "
                    f"{elapsed:.2f}s",
                    flush=True
                )

            files = sorted(output.glob("batch_*.sof"))

            assert len(files) == 10

            files.append(output / stp.name)

            manifest = output / "sha256.txt"

            manifest.write_text(
                "".join(
                    f"{sha256(path)}  {path.name}\n"
                    for path in files
                )
            )

    assert completed == 50
    assert total_words == 40000
    assert len(hashes) == 50

    print("\n========== FINAL SUMMARY ==========")
    print("Configurations     : 5")
    print("Full compilations  : 5")
    print("MIF updates        : 45")
    print("Generated SOF      :", completed)
    print("Unique SOF hashes  :", len(hashes))
    print("Verified ROM words :", total_words)
    print("ROM mismatches     : 0")
    print("Summary CSV        :", summary)
    print("Elapsed seconds    :", round(
        time.time() - start_all, 2
    ))
    print("HW-07.12 BUILD RESULT: PASS")


if __name__ == "__main__":
    main()
