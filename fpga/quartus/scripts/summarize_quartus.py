import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results/quartus_sweep"
OUTPUT = RESULTS / "quartus_summary.csv"

CONFIGS = {
    "C1": (6, 2, 15, 4),
    "C2": (8, 4, 19, 8),
    "C3": (10, 6, 23, 12),
    "C4": (12, 8, 27, 16),
    "C5": (16, 12, 35, 24),
}

LATENCY = {
    "P0": 1,
    "P1": 2,
    "P2": 3,
}

CLOCK_MHZ = 50.0


def read_file(path):
    return path.read_text(
        encoding="utf-8",
        errors="replace"
    )


def extract_resource(text, name):
    pattern = (
        r"^\s*" + re.escape(name)
        + r"\s*:\s*([\d,]+)"
    )

    match = re.search(pattern, text, re.M)

    if not match:
        raise ValueError(
            f"Missing resource: {name}"
        )

    return int(match.group(1).replace(",", ""))


def extract_fmax(text):
    pattern = (
        r"^\s*;\s*([\d.]+)\s+MHz\s*;"
        r"\s*([\d.]+)\s+MHz\s*;"
        r"\s*clk\s*;"
    )

    matches = re.findall(
        pattern, text, re.M | re.I
    )

    if not matches:
        raise ValueError("Fmax not found")

    fmax = min(float(x[0]) for x in matches)
    restricted = min(float(x[1]) for x in matches)

    return fmax, restricted


def extract_timing(text, timing_type):
    pattern = (
        r"Type\s*:[^\n]*\b"
        + re.escape(timing_type)
        + r"\s+'clk'\s*\n"
        r"Slack\s*:\s*([-+\d.]+)\s*\n"
        r"TNS\s*:\s*([-+\d.]+)"
    )

    matches = re.findall(
        pattern, text, re.I
    )

    if not matches:
        raise ValueError(
            f"Missing timing type: {timing_type}"
        )

    worst_slack = min(
        float(x[0]) for x in matches
    )

    worst_tns = min(
        float(x[1]) for x in matches
    )

    return worst_slack, worst_tns


# Read compilation status
with (RESULTS / "run_status.csv").open() as f:
    status = {
        (r["architecture"], r["config"]): r
        for r in csv.DictReader(f)
    }

rows = []

for arch in ["P0", "P1", "P2"]:
    for cfg, spec in CONFIGS.items():

        name = f"{arch}_{cfg}"
        folder = RESULTS / name

        iw, ifrac, aw, afrac = spec

        run = status.get((arch, cfg), {})

        if any(
            run.get(k) != "PASS"
            for k in ["map", "fit", "sta", "status"]
        ):
            raise RuntimeError(
                f"Compilation not verified: {name}"
            )

        fit = read_file(
            folder / f"{name}.fit.summary"
        )

        sta = read_file(
            folder / f"{name}.sta.summary"
        )

        rpt = read_file(
            folder / f"{name}.sta.rpt"
        )

        log = read_file(folder / "sta.log")

        le = extract_resource(
            fit, "Total logic elements"
        )

        ff = extract_resource(
            fit, "Total registers"
        )

        multiplier = extract_resource(
            fit, "Embedded Multiplier 9-bit elements"
        )

        memory = extract_resource(
            fit, "Total memory bits"
        )

        pins = extract_resource(
            fit, "Total pins"
        )

        fmax, restricted = extract_fmax(rpt)

        setup, setup_tns = extract_timing(
            sta, "Setup"
        )

        hold, hold_tns = extract_timing(
            sta, "Hold"
        )

        pulse, pulse_tns = extract_timing(
            sta, "Minimum Pulse Width"
        )

        fully_constrained = (
            "Design is fully constrained for setup requirements"
            in log
            and
            "Design is fully constrained for hold requirements"
            in log
            and "not fully constrained" not in log
        )

        timing_pass = (
            fully_constrained
            and setup >= 0
            and hold >= 0
            and pulse >= 0
            and setup_tns == 0
            and hold_tns == 0
            and pulse_tns == 0
            and restricted >= CLOCK_MHZ
        )

        latency = LATENCY[arch]
        ii = 1

        rows.append({
            "architecture": arch,
            "config": cfg,
            "input_width": iw,
            "input_frac": ifrac,
            "product_width": 2 * iw,
            "product_frac": 2 * ifrac,
            "acc_width": aw,
            "acc_frac": afrac,
            "output_width": 8,
            "output_frac": 4,
            "logic_elements": le,
            "registers": ff,
            "multiplier_9bit_elements": multiplier,
            "memory_bits": memory,
            "io_pins": pins,
            "fmax_mhz": fmax,
            "restricted_fmax_mhz": restricted,
            "setup_slack_ns": setup,
            "setup_tns_ns": setup_tns,
            "hold_slack_ns": hold,
            "hold_tns_ns": hold_tns,
            "pulse_width_slack_ns": pulse,
            "pulse_width_tns_ns": pulse_tns,
            "latency_cycles": latency,
            "ii_cycles": ii,
            "target_clock_mhz": CLOCK_MHZ,
            "latency_at_50mhz_ns":
                latency * 1000 / CLOCK_MHZ,
            "throughput_at_50mhz_mmac_s":
                CLOCK_MHZ / ii,
            "fully_constrained":
                "YES" if fully_constrained else "NO",
            "compilation_status": "PASS",
            "timing_50mhz":
                "PASS" if timing_pass else "FAIL",
        })

        print(
            f"{name:6s} | "
            f"LE={le:3d} | "
            f"FF={ff:3d} | "
            f"MULT={multiplier} | "
            f"Fmax={fmax:6.2f} MHz | "
            f"Setup={setup:7.3f} ns | "
            f"Timing={'PASS' if timing_pass else 'FAIL'}"
        )

assert len(rows) == 15

with OUTPUT.open("w", newline="") as f:
    writer = csv.DictWriter(
        f, fieldnames=list(rows[0])
    )
    writer.writeheader()
    writer.writerows(rows)

passed = sum(
    r["timing_50mhz"] == "PASS"
    for r in rows
)

print()
print("=" * 50)
print("QUARTUS SUMMARY")
print("=" * 50)
print(f"Total configurations : {len(rows)}")
print(f"Compilation PASS     : {len(rows)}")
print(f"Timing PASS          : {passed}")
print(f"Timing FAIL          : {len(rows) - passed}")
print(f"Output CSV           : {OUTPUT}")
