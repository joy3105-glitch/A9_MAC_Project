import csv
from pathlib import Path

base = Path.home() / "A9_MAC_Project/asic_physical/results"

source = base / "asic_postlayout_final_summary_all.csv"
output = base / "asic_postlayout_recommendation.csv"

with source.open() as f:
    rows = list(csv.DictReader(f))

assert len(rows) == 15

# Nguong sai so dung de so sanh
MAE_LIMIT = 0.02

eligible = [
    r for r in rows
    if float(r["mae"]) <= MAE_LIMIT
    and r["functional_status"] == "PASS"
    and r["fmax_sta_status"] == "PASS"
    and r["multicorner_timing_status"] == "PASS"
]

assert eligible

criteria = [
    ("Minimum area", "core_area_um2", min),
    ("Minimum power", "total_power_mw", min),
    ("Maximum Fmax", "fmax_estimated_mhz", max),
    ("Minimum latency", "latency_at_fmax_ns", min),
    ("Minimum MAE", "mae", min),
]

results = []

print("========== OPTIMIZATION REQUIREMENTS ==========")
print("MAE limit:", MAE_LIMIT)
print("Functional verification: PASS")
print("Multicorner timing at 50 MHz: PASS")
print("Eligible configurations:", len(eligible))

print()
print("========== ELIGIBLE CONFIGURATIONS ==========")

for r in eligible:
    print(r["architecture"] + "_" + r["config"])

print()
print("========== OPTIMIZATION RESULTS ==========")

for name, key, selector in criteria:

    best_value = selector(
        float(r[key]) for r in eligible
    )

    winners = [
        r for r in eligible
        if float(r[key]) == best_value
    ]

    for r in winners:

        cfg = r["architecture"] + "_" + r["config"]

        result = {
            "criterion": name,
            "configuration": cfg,
            "mae": r["mae"],
            "core_area_um2": r["core_area_um2"],
            "total_power_mw": r["total_power_mw"],
            "fmax_estimated_mhz": r["fmax_estimated_mhz"],
            "latency_at_fmax_ns": r["latency_at_fmax_ns"],
            "multicorner_timing_status":
                r["multicorner_timing_status"],
            "antenna_net_violations":
                r["antenna_net_violations"],
        }

        results.append(result)

        print(f"{name:20s}: {cfg} | {key}={best_value:.6f}")

with output.open("w", newline="") as f:
    writer = csv.DictWriter(
        f, fieldnames=list(results[0])
    )
    writer.writeheader()
    writer.writerows(results)

print()
print("Saved:", output)
print("POST-LAYOUT OPTIMIZATION: COMPLETED")
