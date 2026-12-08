
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt


# ==========================================
# 1. Configuration
# ==========================================

ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = ROOT / "results/final_summary.csv"
OUTPUT_DIR = ROOT / "results/final_figures/pareto"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

ARCHS = ["P0", "P1", "P2"]
CONFIGS = ["C1", "C2", "C3", "C4", "C5"]

MAE_THRESHOLD = 0.02

COLORS = {
    "P0": "#64748b",
    "P1": "#2563eb",
    "P2": "#0d9488",
}

MARKERS = {
    "P0": "o",
    "P1": "s",
    "P2": "^",
}

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.titlesize": 13,
    "axes.labelsize": 11,
    "legend.fontsize": 9,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "pdf.fonttype": 42,
})


# ==========================================
# 2. Load and validate data
# ==========================================

with INPUT_FILE.open(
    encoding="utf-8", newline=""
) as f:
    rows = list(csv.DictReader(f))

assert len(rows) == 15

data = {
    (r["architecture"], r["config"]): r
    for r in rows
}

assert set(data) == {
    (a, c)
    for a in ARCHS
    for c in CONFIGS
}

for r in rows:

    r["name"] = (
        r["architecture"] + "_" + r["config"]
    )

    assert r["asic_functional_status"] == "PASS"
    assert int(r["asic_functional_errors"]) == 0
    assert int(r["asic_output_checks"]) == 655

    assert r["fpga_compilation_status"] == "PASS"
    assert r["fpga_timing_50mhz"] == "PASS"

    assert r["asic_fmax_corner"] == "TT_25C_1v80"
    assert float(r["asic_fmax_io_delay_ns"]) == 4

    assert int(r["ii_cycles"]) == 1
    assert float(r["target_clock_mhz"]) == 50

print("PARETO DATA CHECK: PASS")


# ==========================================
# 3. Pareto dominance
# ==========================================

FPGA_OBJECTIVES = [
    ("mae", "min"),
    ("fpga_logic_elements", "min"),
    ("fpga_fmax_mhz", "max"),
]

ASIC_OBJECTIVES = [
    ("mae", "min"),
    ("asic_core_area_um2", "min"),
    ("asic_power_at_50mhz_mw", "min"),
    ("asic_fmax_estimated_mhz", "max"),
]


def dominates(a, b, objectives):

    no_worse = True
    strictly_better = False

    for field, direction in objectives:

        av = float(a[field])
        bv = float(b[field])

        if direction == "min":

            if av > bv:
                no_worse = False

            if av < bv:
                strictly_better = True

        elif direction == "max":

            if av < bv:
                no_worse = False

            if av > bv:
                strictly_better = True

        else:
            raise ValueError(direction)

    return no_worse and strictly_better


def pareto_front(candidates, objectives):

    return [
        r for r in candidates
        if not any(
            dominates(other, r, objectives)
            for other in candidates
            if other["name"] != r["name"]
        )
    ]


# ==========================================
# 4. Feasible configurations
# ==========================================

fpga_feasible = [
    r for r in rows
    if r["fpga_compilation_status"] == "PASS"
    and r["fpga_timing_50mhz"] == "PASS"
]

asic_feasible = [
    r for r in rows
    if r["asic_functional_status"] == "PASS"
    and r["asic_multicorner_timing_50mhz"] == "PASS"
]

assert len(fpga_feasible) == 15
assert len(asic_feasible) == 10

fpga_front = pareto_front(
    fpga_feasible, FPGA_OBJECTIVES
)

asic_front = pareto_front(
    asic_feasible, ASIC_OBJECTIVES
)

fpga_names = {
    r["name"] for r in fpga_front
}

asic_names = {
    r["name"] for r in asic_front
}

fpga_feasible_names = {
    r["name"] for r in fpga_feasible
}

asic_feasible_names = {
    r["name"] for r in asic_feasible
}


# ==========================================
# 5. Cross-platform selection
# ==========================================

eligible = [
    r for r in rows
    if r["name"] in fpga_feasible_names
    and r["name"] in asic_feasible_names
    and float(r["mae"]) <= MAE_THRESHOLD
]

eligible_names = {
    r["name"] for r in eligible
}

assert eligible_names == {
    "P1_C3",
    "P1_C4",
    "P2_C3",
    "P2_C4",
    "P2_C5",
}

min_le = min(
    eligible,
    key=lambda r: float(
        r["fpga_logic_elements"]
    )
)

min_area = min(
    eligible,
    key=lambda r: float(
        r["asic_core_area_um2"]
    )
)

min_power = min(
    eligible,
    key=lambda r: float(
        r["asic_power_at_50mhz_mw"]
    )
)

max_fmax = max(
    eligible,
    key=lambda r: float(
        r["asic_fmax_estimated_mhz"]
    )
)

assert min_le["name"] == "P1_C3"
assert min_area["name"] == "P1_C3"

selected = min_area

assert selected["name"] in fpga_names
assert selected["name"] in asic_names


# ==========================================
# 6. Export Pareto summary
# ==========================================

output_csv = OUTPUT_DIR / "pareto_summary.csv"

fields = [
    "name",
    "architecture",
    "config",
    "mae",
    "fpga_logic_elements",
    "fpga_fmax_mhz",
    "asic_core_area_um2",
    "asic_power_at_50mhz_mw",
    "asic_fmax_estimated_mhz",
    "latency_cycles",
    "fpga_feasible",
    "fpga_pareto",
    "asic_feasible",
    "asic_pareto",
    "cross_platform_eligible",
    "asic_antenna_pin_violations",
    "asic_antenna_net_violations",
    "recommended",
]

with output_csv.open(
    "w", encoding="utf-8", newline=""
) as f:

    writer = csv.DictWriter(
        f,
        fieldnames=fields,
        lineterminator="\n",
    )

    writer.writeheader()

    for r in rows:

        name = r["name"]

        out = {
            k: r[k]
            for k in fields
            if k in r
        }

        out.update({
            "fpga_feasible":
                name in fpga_feasible_names,
            "fpga_pareto":
                name in fpga_names,
            "asic_feasible":
                name in asic_feasible_names,
            "asic_pareto":
                name in asic_names,
            "cross_platform_eligible":
                name in eligible_names,
            "recommended":
                name == selected["name"],
        })

        writer.writerow(out)

print("Saved:", output_csv.name)


# ==========================================
# 7. Plot helpers
# ==========================================

def save_figure(fig, name):

    fig.tight_layout()

    for ext in ["png"]:

        path = OUTPUT_DIR / f"{name}.{ext}"

        fig.savefig(
            path,
            dpi=300,
            bbox_inches="tight",
        )

        print("Saved:", path.name)

    plt.close(fig)


def plot_pareto(
    platform,
    x_field,
    y_field,
    x_label,
    y_label,
    feasible_names,
    front_names,
    filename,
    x_scale=1,
    y_scale=1,
    mae_axis=False,
):

    fig, ax = plt.subplots(
        figsize=(9, 6)
    )

    for arch in ARCHS:

        subset = [
            r for r in rows
            if r["architecture"] == arch
            and r["name"] in feasible_names
        ]

        ax.scatter(
            [
                float(r[x_field]) / x_scale
                for r in subset
            ],
            [
                float(r[y_field]) / y_scale
                for r in subset
            ],
            marker=MARKERS[arch],
            color=COLORS[arch],
            s=65,
            alpha=0.85,
            label=arch,
        )

    # Infeasible configurations

    failed = [
        r for r in rows
        if r["name"] not in feasible_names
    ]

    if failed:

        ax.scatter(
            [
                float(r[x_field]) / x_scale
                for r in failed
            ],
            [
                float(r[y_field]) / y_scale
                for r in failed
            ],
            marker="x",
            color="#dc2626",
            s=80,
            label="Timing infeasible",
        )

    # Pareto-optimal configurations

    front = [
        r for r in rows
        if r["name"] in front_names
    ]

    ax.scatter(
        [
            float(r[x_field]) / x_scale
            for r in front
        ],
        [
            float(r[y_field]) / y_scale
            for r in front
        ],
        s=140,
        facecolors="none",
        edgecolors="#111827",
        linewidths=1.2,
        label="Pareto-optimal",
    )

    # Highlight recommended configuration

    sx = float(selected[x_field]) / x_scale
    sy = float(selected[y_field]) / y_scale

    ax.scatter(
        sx,
        sy,
        marker="*",
        color="#dc2626",
        s=230,
        zorder=6,
        label="Recommended P1-C3",
    )

    ax.annotate(
        "P1-C3",
        xy=(sx, sy),
        xytext=(12, 18),
        textcoords="offset points",
        color="#dc2626",
        fontsize=10,
        arrowprops={
            "arrowstyle": "->",
            "color": "#dc2626",
        },
    )

    if mae_axis:

        ax.axhline(
            MAE_THRESHOLD,
            color="#94a3b8",
            linestyle="--",
            label="MAE threshold: 0.02",
        )

    ax.set_xlabel(x_label)
    ax.set_ylabel(y_label)

    ax.set_title(
        platform + " Pareto-optimal configurations\n"
        "Projection of multi-objective Pareto set"
    )

    ax.grid(alpha=0.25)
    ax.margins(0.12)
    ax.legend(loc="best")

    save_figure(fig, filename)


# ==========================================
# 8. FPGA Pareto projections
# ==========================================

plot_pareto(
    platform="FPGA",
    x_field="fpga_logic_elements",
    y_field="mae",
    x_label="Logic Elements (LEs)",
    y_label="Mean Absolute Error (MAE)",
    feasible_names=fpga_feasible_names,
    front_names=fpga_names,
    filename="01_fpga_pareto_accuracy_le",
    mae_axis=True,
)

plot_pareto(
    platform="FPGA",
    x_field="fpga_logic_elements",
    y_field="fpga_fmax_mhz",
    x_label="Logic Elements (LEs)",
    y_label="Post-fitting Fmax (MHz)",
    feasible_names=fpga_feasible_names,
    front_names=fpga_names,
    filename="02_fpga_pareto_le_fmax",
)


# ==========================================
# 9. ASIC Pareto projections
# ==========================================

plot_pareto(
    platform="ASIC",
    x_field="asic_core_area_um2",
    y_field="mae",
    x_label=r"Core area ($10^3$ $\mu m^2$)",
    y_label="Mean Absolute Error (MAE)",
    feasible_names=asic_feasible_names,
    front_names=asic_names,
    filename="03_asic_pareto_accuracy_area",
    x_scale=1000,
    mae_axis=True,
)

plot_pareto(
    platform="ASIC",
    x_field="asic_core_area_um2",
    y_field="asic_fmax_estimated_mhz",
    x_label=r"Core area ($10^3$ $\mu m^2$)",
    y_label="Estimated TT Fmax (MHz)",
    feasible_names=asic_feasible_names,
    front_names=asic_names,
    filename="04_asic_pareto_area_fmax",
    x_scale=1000,
)

plot_pareto(
    platform="ASIC",
    x_field="asic_core_area_um2",
    y_field="asic_power_at_50mhz_mw",
    x_label=r"Core area ($10^3$ $\mu m^2$)",
    y_label="Estimated power at 50 MHz (mW)",
    feasible_names=asic_feasible_names,
    front_names=asic_names,
    filename="05_asic_pareto_area_power",
    x_scale=1000,
)


# ==========================================
# 10. Final verification
# ==========================================

expected_figures = [
    "01_fpga_pareto_accuracy_le",
    "02_fpga_pareto_le_fmax",
    "03_asic_pareto_accuracy_area",
    "04_asic_pareto_area_fmax",
    "05_asic_pareto_area_power",
]

for name in expected_figures:
    for ext in ["png"]:

        path = OUTPUT_DIR / f"{name}.{ext}"

        assert path.is_file()
        assert path.stat().st_size > 0

with output_csv.open(
    encoding="utf-8", newline=""
) as f:

    exported = list(csv.DictReader(f))

assert len(exported) == 15

print()
print("========== FPGA PARETO ==========")
print("Feasible:", len(fpga_feasible))
print("Pareto-optimal:", len(fpga_front))

for name in sorted(fpga_names):
    print(name)

print()
print("========== ASIC PARETO ==========")
print("Feasible:", len(asic_feasible))
print("Pareto-optimal:", len(asic_front))

for name in sorted(asic_names):
    print(name)

print()
print("========== ELIGIBLE CONFIGURATIONS ==========")

for r in eligible:

    print(
        r["name"],
        "MAE:", round(float(r["mae"]), 8),
        "LE:", r["fpga_logic_elements"],
        "Area:", round(
            float(r["asic_core_area_um2"]), 2
        ),
        "Antenna:",
        r["asic_antenna_net_violations"],
    )

print()
print("========== RECOMMENDATION ==========")
print("Eligible configurations:", len(eligible))
print("Minimum FPGA LE:", min_le["name"])
print("Minimum ASIC area:", min_area["name"])
print("Minimum ASIC power:", min_power["name"])
print("Maximum ASIC Fmax:", max_fmax["name"])
print("Recommended:", selected["name"])

print()
print("========== PARETO FIGURE SUMMARY ==========")
print("Configurations:", len(rows))
print("Figures:", len(expected_figures))
print("PNG files: 5")
print("CSV files: 1")
print("Output:", OUTPUT_DIR)
print("PLOT-05: GENERATION PASS")
