import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = Path("results")

with (R / "fpga_ppa_pareto.csv").open() as f:
    rows = list(csv.DictReader(f))

OUT = R / "final_figures/fpga"
OUT.mkdir(parents=True, exist_ok=True)

metrics = [
    (
        "fpga_total_power_mw",
        "Total Thermal Power (mW)",
        "fpga_total_power.png"
    ),
    (
        "fpga_core_dynamic_power_mw",
        "Core Dynamic Power (mW)",
        "fpga_core_dynamic_power.png"
    ),
    (
        "fpga_core_static_power_mw",
        "Core Static Power (mW)",
        "fpga_core_static_power.png"
    ),
    (
        "fpga_io_power_mw",
        "I/O Thermal Power (mW)",
        "fpga_io_power.png"
    ),
]

for field, ylabel, filename in metrics:
    plt.figure(figsize=(8, 5))

    for p in ["P0", "P1", "P2"]:
        group = [
            r for r in rows
            if r["architecture"] == p
        ]

        group.sort(
            key=lambda r: int(r["input_width"])
        )

        plt.plot(
            [int(r["input_width"]) for r in group],
            [float(r[field]) for r in group],
            marker="o",
            label=p
        )

    plt.xlabel("Input bit-width")
    plt.ylabel(ylabel)
    plt.title("FPGA Power at 50 MHz - Vectorless")
    plt.xticks([6, 8, 10, 12, 16])
    plt.grid(alpha=0.3)
    plt.legend()
    plt.tight_layout()

    plt.savefig(OUT / filename, dpi=300)
    plt.close()

    print("CREATED:", OUT / filename)

# Pareto visualization
P = R / "final_figures/pareto"
P.mkdir(parents=True, exist_ok=True)

plt.figure(figsize=(10, 7))

for p in ["P0", "P1", "P2"]:
    group = [
        r for r in rows
        if r["architecture"] == p
    ]

    plt.scatter(
        [float(r["fpga_logic_elements"]) for r in group],
        [float(r["fpga_total_power_mw"]) for r in group],
        label=p,
        s=70
    )

for r in rows:
    x = float(r["fpga_logic_elements"])
    y = float(r["fpga_total_power_mw"])

    if int(r["pareto_optimal"]):
        plt.scatter(
            x, y,
            s=150,
            facecolors="none",
            edgecolors="black"
        )

    plt.annotate(
        f'{r["architecture"]}-{r["config"]}',
        (x, y),
        xytext=(4, 5),
        textcoords="offset points",
        fontsize=8
    )

plt.xlabel("Logic Elements")
plt.ylabel("Total Thermal Power (mW)")
plt.title(
    "FPGA PPA Pareto Projection\n"
    "Pareto objectives: MAE, LE, Power, Fmax"
)

plt.grid(alpha=0.3)
plt.legend()
plt.tight_layout()

out = P / "fpga_ppa_pareto_area_power.png"

plt.savefig(out, dpi=300)
plt.close()

print("CREATED:", out)
print("FPGA PPA PLOTS: PASS")
