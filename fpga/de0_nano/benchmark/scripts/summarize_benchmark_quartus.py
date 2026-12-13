import csv
import re
from pathlib import Path


W = Path(
    "/mnt/c/A9_Quartus/hardware/de0_nano/benchmark"
)

S = W / "quartus_sweep"
R = W / "results/quartus_sweep"

PROJECT = "de0_nano_benchmark"

CONFIGS = {
    "C1": (6, 2),
    "C2": (8, 4),
    "C3": (10, 6),
    "C4": (12, 8),
    "C5": (16, 12),
}

MODULES = {
    0: "mac_parameterized",
    1: "mac_pipeline",
    2: "mac_pipeline2",
}


def extract_int(text, label):

    match = re.search(
        rf"^\s*{re.escape(label)}\s*:\s*([\d,]+)",
        text,
        re.MULTILINE
    )

    if not match:
        raise ValueError(f"Missing field: {label}")

    return int(match.group(1).replace(",", ""))


def verify_rom(project_dir, config, width):

    hex_file = W / "rom" / f"mac_vectors_{config}.hex"

    hex_words = [
        int(line.strip(), 16)
        for line in hex_file.read_text().splitlines()
        if line.strip()
    ]

    mif_files = list(
        (project_dir / "db").glob(
            "*mac_benchmark_rom*.hdl.mif"
        )
    )

    assert len(mif_files) == 1, mif_files

    content = mif_files[0].read_text()

    assert re.search(
        rf"WIDTH\s*=\s*{width}\s*;", content
    )

    assert re.search(
        r"DEPTH\s*=\s*655\s*;", content
    )

    assert re.search(
        r"ADDRESS_RADIX\s*=\s*UNS\s*;", content
    )

    assert re.search(
        r"DATA_RADIX\s*=\s*BIN\s*;", content
    )

    assert f"mac_vectors_{config}.hex" in content

    entries = re.findall(
        r"^\s*(\d+)\s*:\s*([01]+)\s*;",
        content,
        re.MULTILINE
    )

    mif_words = {}

    for address, bits in entries:

        address = int(address)

        assert address not in mif_words
        assert len(bits) == width

        mif_words[address] = int(bits, 2)

    assert len(hex_words) == 655
    assert set(mif_words) == set(range(655))

    assert all(
        0 <= word < (1 << width)
        for word in hex_words
    )

    mismatches = sum(
        mif_words[i] != word
        for i, word in enumerate(hex_words)
    )

    return len(hex_words), mismatches


def verify_timing(text):

    entries = re.findall(
        r"Type\s*:\s*([^\n]+)\n"
        r"Slack\s*:\s*([-\d.]+)\s*\n"
        r"TNS\s*:\s*([-\d.]+)",
        text
    )

    assert entries, "No timing entries"

    setup = []
    hold = []
    pulse = []
    tns = []

    for kind, slack, negative_slack in entries:

        slack = float(slack)

        tns.append(float(negative_slack))

        if "Setup" in kind:
            setup.append(slack)

        elif "Hold" in kind:
            hold.append(slack)

        elif "Minimum Pulse Width" in kind:
            pulse.append(slack)

    assert len(setup) == 3, setup
    assert len(hold) == 3, hold
    assert len(pulse) == 3, pulse

    passed = (
        all(float(slack) >= 0
            for _, slack, _ in entries)
        and all(value == 0 for value in tns)
    )

    return (
        min(setup),
        min(hold),
        min(pulse),
        sum(tns),
        passed
    )


def extract_fmax(text):

    # Read Fmax Summary tables from TimeQuest.
    lines = text.splitlines()

    values = []

    for i, line in enumerate(lines):

        if "Fmax Summary" not in line:
            continue

        for row in lines[i + 1:i + 20]:

            match = re.match(
                r"\s*;\s*([\d.]+)\s*MHz\s*;"
                r"\s*[\d.]+\s*MHz\s*;"
                r"\s*CLOCK_50\s*;",
                row
            )

            if match:
                values.append(float(match.group(1)))

    if not values:
        raise ValueError("CLOCK_50 Fmax not found")

    return min(values)


def verify_parameters(map_text, expected):

    # Locate the actual elaborated top-level
    # parameter table rather than the QSF.
    lines = map_text.splitlines()

    for i, line in enumerate(lines):

        if "Parameter Settings for" not in line:
            continue

        if not line.lstrip().startswith(";"):
            continue

        if "de0_nano_benchmark_top" not in line:
            continue

        block = "\n".join(lines[i:i + 35])

        if all(
            re.search(
                rf";\s*{key}\s*;\s*{value}\s*;",
                block
            )
            for key, value in expected.items()
        ):
            return True

    return False


rows = []
failures = []

total_words = 0
total_mismatches = 0

print("========== BENCHMARK QUARTUS VERIFICATION ==========")

for arch in range(3):

    for config, (iw, inf) in CONFIGS.items():

        name = f"P{arch}_{config}"

        P = S / name
        O = P / "output_files"

        try:

            aw = 2 * iw + 3
            af = 2 * inf

            rom_width = 1 + 2 * iw + 8

            fit = (
                O / f"{PROJECT}.fit.summary"
            ).read_text()

            sta = (
                O / f"{PROJECT}.sta.summary"
            ).read_text()

            sta_report = (
                O / f"{PROJECT}.sta.rpt"
            ).read_text()

            map_report = (
                O / f"{PROJECT}.map.rpt"
            ).read_text()

            log = (
                R / f"{name}_compile.log"
            ).read_text()

            assert "Full Compilation was successful" in log

            assert "Fitter Status : Successful" in fit

            assert "EP4CE22F17C6" in fit

            module = MODULES[arch]

            hierarchy = f"{module}:gen_p{arch}.u_mac"

            assert hierarchy in map_report

            assert not any(
                f"{MODULES[p]}:gen_p{p}.u_mac"
                in map_report
                for p in range(3)
                if p != arch
            )

            expected_parameters = {
                "ARCH": arch,
                "INPUT_WIDTH": iw,
                "INPUT_FRAC": inf,
                "ACC_WIDTH": aw,
                "ACC_FRAC": af,
                "OUTPUT_WIDTH": 8,
                "OUTPUT_FRAC": 4,
                "VECTOR_COUNT": 655,
            }

            parameters_ok = verify_parameters(
                map_report, expected_parameters
            )

            words, mismatches = verify_rom(
                P, config, rom_width
            )

            le = extract_int(
                fit, "Total logic elements"
            )

            ff = extract_int(
                fit, "Total registers"
            )

            memory = extract_int(
                fit, "Total memory bits"
            )

            multipliers = extract_int(
                fit,
                "Embedded Multiplier 9-bit elements"
            )

            pins = extract_int(
                fit, "Total pins"
            )

            assert memory == rom_width * 655
            assert pins == 11

            setup, hold, pulse, tns, timing_ok = (
                verify_timing(sta)
            )

            fmax = extract_fmax(sta_report)

            constrained = (
                "Design is fully constrained for setup requirements"
                in log
                and
                "Design is fully constrained for hold requirements"
                in log
            )

            sof = O / f"{PROJECT}.sof"

            assert sof.is_file()
            assert sof.stat().st_size > 0

            critical_warnings = len(
                re.findall(
                    r"^Critical Warning",
                    log,
                    re.MULTILINE
                )
            )

            passed = (
                parameters_ok
                and mismatches == 0
                and timing_ok
                and fmax >= 50.0
                and constrained
                and critical_warnings == 0
            )

            status = "PASS" if passed else "FAIL"

            rows.append({
                "configuration": name,
                "architecture": f"P{arch}",
                "config": config,
                "input_width": iw,
                "input_frac": inf,
                "acc_width": aw,
                "acc_frac": af,
                "output_width": 8,
                "output_frac": 4,
                "rom_width": rom_width,
                "rom_depth": words,
                "rom_mismatches": mismatches,
                "logic_elements": le,
                "registers": ff,
                "memory_bits": memory,
                "multiplier_9bit": multipliers,
                "io_pins": pins,
                "clock_mhz": 50,
                "fmax_mhz": fmax,
                "setup_slack_ns": setup,
                "hold_slack_ns": hold,
                "pulse_width_slack_ns": pulse,
                "tns_ns": tns,
                "expected_latency_cycles": arch + 1,
                "expected_ii_cycles": 1,
                "parameter_check": parameters_ok,
                "fully_constrained": constrained,
                "critical_warnings": critical_warnings,
                "timing_status": (
                    "PASS" if timing_ok else "FAIL"
                ),
                "sof_bytes": sof.stat().st_size,
                "status": status,
            })

            total_words += words
            total_mismatches += mismatches

            if not passed:
                failures.append(name)

            print(
                f"{name}: "
                f"LE={le}, FF={ff}, "
                f"ROM={words}x{rom_width}, "
                f"Mismatch={mismatches}, "
                f"Fmax={fmax:.2f} MHz, "
                f"Setup={setup:.3f} ns, "
                f"Hold={hold:.3f} ns, "
                f"Params={parameters_ok}, "
                f"Status={status}"
            )

        except Exception as exc:

            failures.append(name)

            print(f"{name}: CHECK FAILED: {exc}")


if rows:

    output = R / "benchmark_quartus_summary.csv"

    with output.open("w", newline="") as f:

        writer = csv.DictWriter(
            f, fieldnames=list(rows[0])
        )

        writer.writeheader()
        writer.writerows(rows)


passed_count = sum(
    row["status"] == "PASS"
    for row in rows
)

print()
print("========== FINAL VERIFICATION ==========")
print("Configurations checked :", len(rows))
print("Passed configurations  :", passed_count)
print("Failed configurations  :", len(failures))
print("Compared ROM words     :", total_words)
print("ROM mismatches         :", total_mismatches)
print("Failed list            :", failures)

if (
    len(rows) == 15
    and passed_count == 15
    and not failures
    and total_words == 9825
    and total_mismatches == 0
):
    print("BENCHMARK QUARTUS VERIFICATION: PASS")

else:
    raise SystemExit(
        "BENCHMARK QUARTUS VERIFICATION: FAIL"
    )
