import csv
from pathlib import Path

R = Path("results")

POWER = Path(
    "fpga/quartus/results/power/quartus_power_summary.csv"
)

def load(path):
    with path.open() as f:
        return list(csv.DictReader(f))

def save(path, rows, fields=None):
    if fields is None:
        fields = list(rows[0])

    with path.open("w", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=fields,
            extrasaction="ignore",
            lineterminator="\n"
        )
        w.writeheader()
        w.writerows(rows)

    print(f"CREATED: {path} | {len(rows)} rows")

def key(r):
    return r["architecture"], r["config"]

# 1. Doc du lieu
master = load(R / "final_summary.csv")
power = load(POWER)

assert len(master) == len(power) == 15

power_map = {key(r): r for r in power}

assert len(power_map) == 15
assert {key(r) for r in master} == set(power_map)

power_fields = [
    "fpga_total_power_mw",
    "fpga_core_dynamic_power_mw",
    "fpga_core_static_power_mw",
    "fpga_io_power_mw",
]

# 2. Bo sung Power vao master
for r in master:
    p = power_map[key(r)]

    for field in power_fields:
        r[field] = p[field]

    r["fpga_power_method"] = p["power_method"]
    r["fpga_power_confidence"] = p["power_confidence"]
    r["fpga_power_clock_mhz"] = p["target_clock_mhz"]
    r["fpga_power_toggle_rate_percent"] = \
        p["default_toggle_rate_percent"]
    r["fpga_power_ambient_temperature_c"] = \
        p["ambient_temperature_c"]

save(R / "final_summary.csv", master)

# 3. Bang PPA FPGA
fields = [
    "architecture",
    "config",
    "input_width",
    "input_frac",
    "mae",
    "rmse",
    "max_error",
    *power_fields,
    "fpga_fmax_mhz",
    "fpga_logic_elements",
    "fpga_registers",
    "fpga_multiplier_9bit_elements",
    "latency_cycles",
    "ii_cycles",
    "throughput_at_50mhz_mmac_s",
    "fpga_timing_50mhz",
    "fpga_power_method",
    "fpga_power_confidence",
    "fpga_power_clock_mhz",
    "fpga_power_toggle_rate_percent",
    "fpga_power_ambient_temperature_c",
]

save(R / "fpga_ppa_summary.csv", master, fields)

# 4. Cap nhat cau hinh de xuat
recommended = [
    r for r in master
    if key(r) == ("P1", "C3")
]

assert len(recommended) == 1

old = load(R / "recommended_config_summary.csv")

rec_fields = list(dict.fromkeys(
    list(old[0]) + fields
))

save(
    R / "recommended_config_summary.csv",
    recommended,
    rec_fields
)

# 5. Pareto FPGA: MAE, LE, Total Power, Fmax
def objectives(r):
    return (
        float(r["mae"]),
        float(r["fpga_logic_elements"]),
        float(r["fpga_total_power_mw"]),
        -float(r["fpga_fmax_mhz"]),
    )

def dominates(a, b):
    x, y = objectives(a), objectives(b)

    return (
        all(i <= j for i, j in zip(x, y))
        and any(i < j for i, j in zip(x, y))
    )

feasible = [
    r for r in master
    if r["fpga_timing_50mhz"] == "PASS"
]

pareto = []

for r in master:
    feasible_flag = r in feasible

    dominated = any(
        dominates(other, r)
        for other in feasible
        if key(other) != key(r)
    )

    pareto.append({
        **r,
        "feasible_50mhz": int(feasible_flag),
        "pareto_optimal": int(
            feasible_flag and not dominated
        ),
    })

save(
    R / "fpga_ppa_pareto.csv",
    pareto,
    fields + ["feasible_50mhz", "pareto_optimal"]
)

print("\n========== FPGA PPA PARETO ==========")

for r in pareto:
    if r["pareto_optimal"]:
        print(
            r["architecture"],
            r["config"],
            "MAE:", r["mae"],
            "LE:", r["fpga_logic_elements"],
            "Power:", r["fpga_total_power_mw"],
            "Fmax:", r["fpga_fmax_mhz"]
        )

print(
    "Pareto optimal:",
    sum(r["pareto_optimal"] for r in pareto),
    "/ 15"
)

print("\n========== RECOMMENDED P1-C3 ==========")

r = recommended[0]

for field in rec_fields:
    print(f"{field}: {r[field]}")

print("\nFPGA PPA FINALIZATION: PASS")
