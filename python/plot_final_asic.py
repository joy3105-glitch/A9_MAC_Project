
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np


# ==========================================
# 1. Duong dan va cau hinh
# ==========================================

ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = ROOT / "results/final_summary.csv"
OUTPUT_DIR = ROOT / "results/final_figures/asic"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

ARCHS = ["P0", "P1", "P2"]
CONFIGS = ["C1", "C2", "C3", "C4", "C5"]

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
    "legend.fontsize": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "pdf.fonttype": 42,
})


# ==========================================
# 2. Doc va kiem tra du lieu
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
    assert r["asic_functional_status"] == "PASS"
    assert int(r["asic_functional_errors"]) == 0
    assert int(r["asic_output_checks"]) == 655

    assert r["asic_typical_timing_50mhz"] == "PASS"

    assert float(r["target_clock_mhz"]) == 50
    assert r["asic_fmax_corner"] == "TT_25C_1v80"
    assert float(r["asic_fmax_io_delay_ns"]) == 4

    assert int(r["asic_routing_drc_errors"]) == 0
    assert int(r["asic_magic_drc_errors"]) == 0
    assert int(r["asic_lvs_errors"]) == 0

    assert float(r["asic_core_area_um2"]) > 0
    assert float(r["asic_power_at_50mhz_mw"]) > 0
    assert float(r["asic_fmax_estimated_mhz"]) > 0

multicorner_pass = sum(
    r["asic_multicorner_timing_50mhz"] == "PASS"
    for r in rows
)

assert multicorner_pass == 10

print("ASIC DATA CHECK: PASS")


def values(arch, field):
    return [
        float(data[(arch, c)][field])
        for c in CONFIGS
    ]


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


# ==========================================
# 3. ASIC Core Area
# ==========================================

x = np.arange(len(CONFIGS))
bar_width = 0.24

fig, ax = plt.subplots(figsize=(8, 5))

for i, arch in enumerate(ARCHS):

    area = [
        v / 1000
        for v in values(
            arch, "asic_core_area_um2"
        )
    ]

    bars = ax.bar(
        x + (i - 1) * bar_width,
        area,
        width=bar_width,
        label=arch,
        color=COLORS[arch],
    )

    ax.bar_label(
        bars,
        padding=3,
        fontsize=8,
        fmt="%.1f",
    )

ax.set_xticks(x, CONFIGS)
ax.set_xlabel("Bit-width configuration")
ax.set_ylabel(r"Core area ($10^3$ $\mu m^2$)")
ax.set_title("ASIC post-layout core area")

ax.set_ylim(
    0,
    max(
        float(r["asic_core_area_um2"]) / 1000
        for r in rows
    ) * 1.18,
)

ax.grid(axis="y", alpha=0.25)
ax.set_axisbelow(True)
ax.legend()

save_figure(fig, "01_asic_core_area")


# ==========================================
# 4. ASIC Power at 50 MHz
# ==========================================

fig, ax = plt.subplots(figsize=(8, 5))

for i, arch in enumerate(ARCHS):

    bars = ax.bar(
        x + (i - 1) * bar_width,
        values(
            arch,
            "asic_power_at_50mhz_mw",
        ),
        width=bar_width,
        label=arch,
        color=COLORS[arch],
    )

    ax.bar_label(
        bars,
        padding=3,
        fontsize=8,
        fmt="%.2f",
    )

ax.set_xticks(x, CONFIGS)
ax.set_xlabel("Bit-width configuration")
ax.set_ylabel("Estimated power (mW)")
ax.set_title("ASIC estimated power at 50 MHz")

ax.set_ylim(
    0,
    max(
        float(r["asic_power_at_50mhz_mw"])
        for r in rows
    ) * 1.18,
)

ax.grid(axis="y", alpha=0.25)
ax.set_axisbelow(True)
ax.legend()

save_figure(fig, "02_asic_power")


# ==========================================
# 5. ASIC Post-layout Fmax
# ==========================================

fig, ax = plt.subplots(figsize=(8, 5))

for arch in ARCHS:

    ax.plot(
        CONFIGS,
        values(
            arch,
            "asic_fmax_estimated_mhz",
        ),
        marker=MARKERS[arch],
        color=COLORS[arch],
        linewidth=2,
        markersize=7,
        label=arch,
    )

ax.axhline(
    50,
    color="#dc2626",
    linestyle="--",
    linewidth=1.5,
    label="Target: 50 MHz",
)

ax.set_xlabel("Bit-width configuration")
ax.set_ylabel("Estimated Fmax (MHz)")

ax.set_title(
    "ASIC post-layout Fmax\n"
    "TT, 25 C, 1.80 V, I/O delay = 4 ns"
)

ax.set_ylim(
    0,
    max(
        float(r["asic_fmax_estimated_mhz"])
        for r in rows
    ) * 1.15,
)

ax.grid(alpha=0.25)
ax.legend()

save_figure(fig, "03_asic_fmax")


# ==========================================
# 6. Multicorner Timing at 50 MHz
# ==========================================

fig, ax = plt.subplots(figsize=(9, 5.5))

for i, arch in enumerate(ARCHS):

    bars = ax.bar(
        x + (i - 1) * bar_width,
        values(
            arch,
            "asic_worst_setup_slack_ns",
        ),
        width=bar_width,
        label=arch,
        color=COLORS[arch],
    )

    ax.bar_label(
        bars,
        padding=3,
        fontsize=8,
        fmt="%.2f",
    )

ax.axhline(
    0,
    color="#dc2626",
    linestyle="--",
    linewidth=1.5,
    label="Zero slack",
)

ax.set_xticks(x, CONFIGS)
ax.set_xlabel("Bit-width configuration")
ax.set_ylabel("Worst setup slack (ns)")

ax.set_title(
    "ASIC multicorner setup timing at 50 MHz"
)

slacks = [
    float(r["asic_worst_setup_slack_ns"])
    for r in rows
]

ax.set_ylim(
    min(slacks) - 2,
    max(slacks) + 2,
)

ax.grid(axis="y", alpha=0.25)
ax.set_axisbelow(True)
ax.legend(loc="upper right")

save_figure(fig, "04_asic_multicorner_timing")


# ==========================================
# 7. Accuracy vs ASIC Core Area
# ==========================================

fig, ax = plt.subplots(figsize=(8, 5.5))

for arch in ARCHS:

    area = [
        v / 1000
        for v in values(
            arch, "asic_core_area_um2"
        )
    ]

    ax.scatter(
        area,
        values(arch, "mae"),
        marker=MARKERS[arch],
        color=COLORS[arch],
        s=65,
        label=arch,
    )


# Danh dau cac cau hinh timing FAIL

failed = [
    r for r in rows
    if r["asic_multicorner_timing_50mhz"]
    == "FAIL"
]

ax.scatter(
    [
        float(r["asic_core_area_um2"]) / 1000
        for r in failed
    ],
    [
        float(r["mae"])
        for r in failed
    ],
    marker="x",
    color="#dc2626",
    s=85,
    linewidths=1.5,
    label="Multicorner timing FAIL",
    zorder=4,
)


# Danh dau cau hinh de xuat P1-C3

selected = data[("P1", "C3")]

selected_area = (
    float(selected["asic_core_area_um2"])
    / 1000
)

selected_mae = float(selected["mae"])

ax.scatter(
    selected_area,
    selected_mae,
    s=180,
    facecolors="none",
    edgecolors="#dc2626",
    linewidths=1.8,
    zorder=5,
)

ax.annotate(
    "P1-C3",
    xy=(selected_area, selected_mae),
    xytext=(15, 0.045),
    arrowprops={
        "arrowstyle": "->",
        "color": "#dc2626",
    },
    color="#dc2626",
    fontsize=11,
)

ax.axhline(
    0.02,
    linestyle="--",
    color="#94a3b8",
    label="MAE threshold: 0.02",
)

ax.set_xlabel(
    r"Core area ($10^3$ $\mu m^2$)"
)

ax.set_ylabel("Mean Absolute Error (MAE)")
ax.set_title("ASIC accuracy-area trade-off")

ax.grid(alpha=0.25)
ax.legend()

save_figure(fig, "05_asic_accuracy_area")


# ==========================================
# 8. Kiem tra file dau ra
# ==========================================

expected_figures = [
    "01_asic_core_area",
    "02_asic_power",
    "03_asic_fmax",
    "04_asic_multicorner_timing",
    "05_asic_accuracy_area",
]

for name in expected_figures:
    for ext in ["png"]:

        path = OUTPUT_DIR / f"{name}.{ext}"

        assert path.is_file()
        assert path.stat().st_size > 0

print()
print("========== ASIC FIGURE SUMMARY ==========")
print("Configurations:", len(rows))
print("Architectures:", len(ARCHS))
print("Multicorner PASS:", multicorner_pass)
print("Multicorner FAIL:", len(rows) - multicorner_pass)
print("Figures:", len(expected_figures))
print("PNG files: 5")
print("Output:", OUTPUT_DIR)
print("PLOT-04: GENERATION PASS")
