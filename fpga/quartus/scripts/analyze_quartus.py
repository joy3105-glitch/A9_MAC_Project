import csv
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

RESULTS = ROOT / "results/quartus_sweep"
REFERENCE = ROOT / "results/reference"

MAE_LIMIT = 0.02

ARCHITECTURES = ["P0", "P1", "P2"]
CONFIGS = ["C1", "C2", "C3", "C4", "C5"]


def read_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    if not rows:
        raise ValueError(f"No data for {path}")

    with path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)


# ==================================================
# 1. Read reference and Quartus data
# ==================================================

accuracy_rows = read_csv(
    REFERENCE / "bitwidth_sweep.csv"
)

quartus_rows = read_csv(
    RESULTS / "quartus_summary.csv"
)

ice40_rows = read_csv(
    REFERENCE / "fpga_ice40_summary.csv"
)

accuracy = {
    r["name"]: r for r in accuracy_rows
}

ice40 = {
    (r["architecture"], r["config"]): r
    for r in ice40_rows
}

expected = {
    (a, c)
    for a in ARCHITECTURES
    for c in CONFIGS
}

actual = {
    (r["architecture"], r["config"])
    for r in quartus_rows
}

assert len(accuracy_rows) == 5
assert set(accuracy) == set(CONFIGS)

assert len(quartus_rows) == 15
assert actual == expected

assert len(ice40_rows) == 15
assert set(ice40) == expected

print("INPUT DATA CHECK: PASS")


# ==================================================
# 2. Merge accuracy and hardware results
# ==================================================

rows = []

for q in quartus_rows:

    arch = q["architecture"]
    cfg = q["config"]

    a = accuracy[cfg]
    i = ice40[(arch, cfg)]

    # Verify numeric configurations
    for key in [
        "input_width",
        "input_frac",
        "product_width",
        "acc_width",
    ]:
        assert int(q[key]) == int(a[key]), (
            arch, cfg, key
        )

    for key in [
        "input_width",
        "input_frac",
        "latency_cycles",
        "ii_cycles",
    ]:
        assert int(q[key]) == int(i[key]), (
            arch, cfg, key
        )

    assert q["compilation_status"] == "PASS"

    row = dict(q)

    for key in [
        "mae", "mse", "rmse", "max_error"
    ]:
        row[key] = float(a[key])
        assert math.isfinite(row[key])
        assert row[key] >= 0

    # Previous FPGA results for comparison
    row["ice40_lut4"] = int(i["lut4"])
    row["ice40_ff"] = int(i["ff"])
    row["ice40_carry"] = int(i["carry"])
    row["ice40_fmax_mhz"] = float(i["fmax_mhz"])
    row["ice40_timing_50mhz"] = i["timing_50mhz"]

    row["quartus_to_ice40_fmax_ratio"] = (
        float(q["fmax_mhz"])
        / float(i["fmax_mhz"])
    )

    row["accuracy_limit_pass"] = (
        "YES" if row["mae"] <= MAE_LIMIT
        else "NO"
    )

    row["eligible"] = (
        "YES"
        if row["mae"] <= MAE_LIMIT
        and q["timing_50mhz"] == "PASS"
        and q["fully_constrained"] == "YES"
        else "NO"
    )

    rows.append(row)

write_csv(
    RESULTS / "quartus_accuracy_hardware.csv",
    rows
)

print("CONFIGURATION CONSISTENCY: PASS")
print(f"MERGED CONFIGURATIONS: {len(rows)}")


# ==================================================
# 3. Pareto analysis
# ==================================================

MINIMIZE = [
    "mae",
    "logic_elements",
    "registers",
    "multiplier_9bit_elements",
    "latency_cycles",
]

MAXIMIZE = [
    "restricted_fmax_mhz",
]


def objectives(row):
    return (
        [float(row[k]) for k in MINIMIZE]
        +
        [-float(row[k]) for k in MAXIMIZE]
    )


def dominates(a, b):
    x = objectives(a)
    y = objectives(b)

    return (
        all(v1 <= v2 for v1, v2 in zip(x, y))
        and
        any(v1 < v2 for v1, v2 in zip(x, y))
    )


pareto_rows = []

for row in rows:

    dominators = [
        other for other in rows
        if other is not row
        and dominates(other, row)
    ]

    result = dict(row)

    result["pareto_optimal"] = (
        "YES" if not dominators else "NO"
    )

    result["dominated_by"] = ";".join(
        f"{r['architecture']}_{r['config']}"
        for r in dominators
    )

    pareto_rows.append(result)

write_csv(
    RESULTS / "quartus_pareto.csv",
    pareto_rows
)


# ==================================================
# 4. Optimization recommendations
# ==================================================

eligible = [
    r for r in pareto_rows
    if r["eligible"] == "YES"
]

assert eligible, "No eligible configuration"

recommendations = []


def select_best(objective, key, maximize=False):

    values = [
        float(r[key]) for r in eligible
    ]

    best = (
        max(values) if maximize else min(values)
    )

    for r in eligible:

        if float(r[key]) != best:
            continue

        recommendations.append({
            "objective": objective,
            "mae_limit": MAE_LIMIT,
            "architecture": r["architecture"],
            "config": r["config"],
            "mae": r["mae"],
            "logic_elements": r["logic_elements"],
            "registers": r["registers"],
            "multiplier_9bit_elements":
                r["multiplier_9bit_elements"],
            "fmax_mhz": r["fmax_mhz"],
            "restricted_fmax_mhz":
                r["restricted_fmax_mhz"],
            "latency_cycles": r["latency_cycles"],
            "ii_cycles": r["ii_cycles"],
            "timing_50mhz": r["timing_50mhz"],
            "pareto_optimal": r["pareto_optimal"],
        })


select_best(
    "minimum_logic_elements",
    "logic_elements"
)

select_best(
    "minimum_registers",
    "registers"
)

select_best(
    "minimum_latency",
    "latency_cycles"
)

select_best(
    "maximum_fmax",
    "restricted_fmax_mhz",
    maximize=True
)

select_best(
    "minimum_mae",
    "mae"
)

write_csv(
    RESULTS / "quartus_recommendation.csv",
    recommendations
)


# ==================================================
# 5. Print results
# ==================================================

print()
print("=" * 75)
print("QUARTUS ACCURACY - HARDWARE ANALYSIS")
print("=" * 75)

for r in pareto_rows:

    name = (
        f"{r['architecture']}_{r['config']}"
    )

    print(
        f"{name:6s} | "
        f"MAE={r['mae']:.8f} | "
        f"LE={int(r['logic_elements']):3d} | "
        f"FF={int(r['registers']):3d} | "
        f"Fmax={float(r['fmax_mhz']):6.2f} | "
        f"Pareto={r['pareto_optimal']} | "
        f"Eligible={r['eligible']}"
    )

pareto_count = sum(
    r["pareto_optimal"] == "YES"
    for r in pareto_rows
)

print()
print("=" * 75)
print("OPTIMIZATION SUMMARY")
print("=" * 75)

print(f"Total configurations : {len(rows)}")
print(f"Pareto optimal       : {pareto_count}")
print(f"Dominated            : {len(rows) - pareto_count}")
print(f"MAE limit            : {MAE_LIMIT}")
print(f"Eligible             : {len(eligible)}")

print()
print("RECOMMENDATIONS")

for r in recommendations:
    print(
        f"{r['objective']:25s}: "
        f"{r['architecture']}_{r['config']}"
    )

print()
print("ANALYSIS RESULT: PASS")
