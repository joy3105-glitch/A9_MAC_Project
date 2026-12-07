import csv
import re
from pathlib import Path

PROJECT = Path.home() / "A9_MAC_Project"
BASE = PROJECT / "asic_physical" / "designs"
RESULTS = PROJECT / "asic_physical" / "results"

MODULES = {
    "P0": "mac_parameterized",
    "P1": "mac_pipeline",
    "P2": "mac_pipeline2",
}

CONFIGS = [
    (
        arch,
        config,
        "P0_C2_trial05"
        if (arch, config) == ("P0", "C2")
        else f"{arch}_{config}_final",
        MODULES[arch],
    )
    for arch in ["P0", "P1", "P2"]
    for config in ["C1", "C2", "C3", "C4", "C5"]
]

LATENCY = {"P0": 1, "P1": 2, "P2": 3}


def read_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def read_slacks(path):
    text = path.read_text()

    values = re.findall(
        r"worst slack\s+([-+]?\d+(?:\.\d+)?)",
        text,
        re.IGNORECASE,
    )

    if len(values) != 2:
        raise ValueError(f"Unexpected slack report: {path}")

    return float(values[0]), float(values[1])


def read_power(path):
    text = path.read_text()

    if "Power (Watts)" not in text:
        raise ValueError(f"Unknown power unit: {path}")

    for line in text.splitlines():
        if line.strip().startswith("Total "):
            values = line.split()

            # Chuyen tu W sang mW.
            return tuple(float(x) * 1000 for x in values[1:5])

    raise ValueError(f"Missing total power: {path}")


accuracy = {
    row["name"]: row
    for row in read_csv(PROJECT / "results/bitwidth_sweep.csv")
}

verification = {
    row["config"]: row
    for row in read_csv(
        RESULTS / "postlayout_verification/summary.csv"
    )
}

verification.update({
    row["config"]: row
    for row in read_csv(
        RESULTS / "remaining_postlayout_verification/summary.csv"
    )
})

p0_log = (
    RESULTS / "P0_C2_trial05"
    / "simulation/P0_C2_postlayout.log"
).read_text()

if not (
    re.search(r"Total vectors\s*:\s*655\b", p0_log)
    and re.search(r"Errors\s*:\s*0\b", p0_log)
    and "EQUIVALENCE RESULT: PASS" in p0_log
):
    raise ValueError("P0_C2 verification is not confirmed")

verification["P0_C2"] = {
    "vectors": "655",
    "checks": "655",
    "errors": "0",
    "result": "PASS",
}

rows = []

for arch, config, tag, module in CONFIGS:

    cfg = f"{arch}_{config}"
    run = BASE / cfg / "runs" / tag
    reports = run / "reports"
    signoff = reports / "signoff"

    metrics = read_csv(reports / "metrics.csv")[0]
    error = accuracy[config]
    verify = verification[cfg]

    clock = float(metrics["CLOCK_PERIOD"])
    frequency = 1000 / clock

    typical_summary = next(
        signoff.glob("*-rcx_sta.summary.rpt")
    )

    typical_power = next(
        signoff.glob("*-rcx_sta.power.rpt")
    )

    setup, hold = read_slacks(typical_summary)

    internal, switching, leakage, total = read_power(
        typical_power
    )

    multi_corner = {}

    for corner in ["min", "nom", "max"]:
        report = next(
            signoff.glob(
                f"*-mca/rcx_{corner}_sta.summary.rpt"
            )
        )

        multi_corner[corner] = read_slacks(report)

    worst_setup = min(
        x[0] for x in multi_corner.values()
    )

    worst_hold = min(
        x[1] for x in multi_corner.values()
    )

    gds = (
        run / "results/final/gds"
        / f"{module}.gds"
    )

    row = {
        "architecture": arch,
        "config": config,
        "input_width": error["input_width"],
        "input_frac": error["input_frac"],
        "product_width": error["product_width"],
        "acc_width": error["acc_width"],
        "output_width": 8,
        "output_frac": 4,
        "mae": error["mae"],
        "rmse": error["rmse"],
        "max_error": error["max_error"],

        "synth_cells": metrics["synth_cell_count"],
        "total_layout_cells": metrics["TotalCells"],
        "core_area_um2": metrics["CoreArea_um^2"],
        "die_area_um2": round(
            float(metrics["DIEAREA_mm^2"]) * 1e6, 4
        ),
        "wire_length_um": metrics["wire_length"],
        "vias": metrics["vias"],

        "clock_period_ns": clock,
        "clock_frequency_mhz": frequency,
        "critical_path_reported_ns": metrics[
            "critical_path_ns"
        ],

        "typical_setup_slack_ns": setup,
        "typical_hold_slack_ns": hold,

        "min_rc_setup_slack_ns": multi_corner["min"][0],
        "min_rc_hold_slack_ns": multi_corner["min"][1],

        "nom_rc_setup_slack_ns": multi_corner["nom"][0],
        "nom_rc_hold_slack_ns": multi_corner["nom"][1],

        "max_rc_setup_slack_ns": multi_corner["max"][0],
        "max_rc_hold_slack_ns": multi_corner["max"][1],

        "worst_multicorner_setup_ns": worst_setup,
        "worst_multicorner_hold_ns": worst_hold,

        "typical_timing_status": (
            "PASS" if setup >= 0 and hold >= 0
            else "FAIL"
        ),

        "multicorner_timing_status": (
            "PASS" if worst_setup >= 0 and worst_hold >= 0
            else "FAIL"
        ),

        "internal_power_mw": internal,
        "switching_power_mw": switching,
        "leakage_power_mw": leakage,
        "total_power_mw": total,

        "latency_cycles": LATENCY[arch],
        "latency_ns": LATENCY[arch] * clock,
        "ii_cycles": 1,
        "nominal_throughput_mmac_s": frequency,

        "routing_drc_errors": metrics[
            "tritonRoute_violations"
        ],
        "magic_drc_errors": metrics["Magic_violations"],
        "lvs_errors": metrics["lvs_total_errors"],
        "antenna_pin_violations": metrics[
            "pin_antenna_violations"
        ],
        "antenna_net_violations": metrics[
            "net_antenna_violations"
        ],
        "cvc_errors": metrics["cvc_total_errors"],
        "klayout_drc_errors": metrics[
            "klayout_violations"
        ],

        "vectors": verify["vectors"],
        "output_checks": verify["checks"],
        "functional_errors": verify["errors"],
        "functional_status": verify["result"],

        "gds_size_bytes": gds.stat().st_size,
        "flow_status": metrics["flow_status"],
    }

    rows.append(row)

    print(
        f"{cfg:6s} | "
        f"Area={float(row['core_area_um2']):10.2f} um2 | "
        f"Power={total:.6f} mW | "
        f"Setup={setup:+.2f} ns | "
        f"MC setup={worst_setup:+.2f} ns | "
        f"Functional={verify['result']}"
    )

output = RESULTS / "asic_postlayout_summary_all.csv"

with output.open("w", newline="") as f:
    writer = csv.DictWriter(
        f, fieldnames=list(rows[0].keys())
    )
    writer.writeheader()
    writer.writerows(rows)

print()
print(f"Saved: {output}")
print(f"Total configurations: {len(rows)}")

