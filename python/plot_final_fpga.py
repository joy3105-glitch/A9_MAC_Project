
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
OUTPUT_DIR = ROOT / "results/final_figures/fpga"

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

expected_keys = {
    (a, c)
    for a in ARCHS
    for c in CONFIGS
}

assert set(data) == expected_keys

for r in rows:
    assert r["fpga_compilation_status"] == "PASS"
    assert r["fpga_timing_50mhz"] == "PASS"

    assert int(r["ii_cycles"]) == 1
    assert float(r["target_clock_mhz"]) == 50

print("FPGA DATA CHECK: PASS")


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
# 3. FPGA Logic Elements
# ==========================================

x = np.arange(len(CONFIGS))
bar_width = 0.24

fig, ax = plt.subplots(figsize=(8, 5))

for i, arch in enumerate(ARCHS):

    bars = ax.bar(
        x + (i - 1) * bar_width,
        values(arch, "fpga_logic_elements"),
        width=bar_width,
        label=arch,
        color=COLORS[arch],
    )

    ax.bar_label(
        bars,
        padding=3,
        fontsize=8,
        fmt="%.0f",
    )

ax.set_xticks(x, CONFIGS)
ax.set_xlabel("Bit-width configuration")
ax.set_ylabel("Logic Elements (LEs)")
ax.set_title("FPGA logic utilization")

ax.set_ylim(
    0,
    max(
        float(r["fpga_logic_elements"])
        for r in rows
    ) * 1.18,
)

ax.grid(axis="y", alpha=0.25)
ax.set_axisbelow(True)
ax.legend()

save_figure(fig, "01_fpga_logic_elements")


# ==========================================
# 4. FPGA Registers
# ==========================================

fig, ax = plt.subplots(figsize=(8, 5))

for i, arch in enumerate(ARCHS):

    bars = ax.bar(
        x + (i - 1) * bar_width,
        values(arch, "fpga_registers"),
        width=bar_width,
        label=arch,
        color=COLORS[arch],
    )

    ax.bar_label(
        bars,
        padding=3,
        fontsize=8,
        fmt="%.0f",
    )

ax.set_xticks(x, CONFIGS)
ax.set_xlabel("Bit-width configuration")
ax.set_ylabel("Registers")
ax.set_title("FPGA register utilization")

ax.set_ylim(
    0,
    max(
        float(r["fpga_registers"])
        for r in rows
    ) * 1.18,
)

ax.grid(axis="y", alpha=0.25)
ax.set_axisbelow(True)
ax.legend()

save_figure(fig, "02_fpga_registers")


# ==========================================
# 5. FPGA Fmax
# ==========================================

fig, ax = plt.subplots(figsize=(8, 5))

for arch in ARCHS:

    ax.plot(
        CONFIGS,
        values(arch, "fpga_fmax_mhz"),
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
ax.set_ylabel("Fmax (MHz)")
ax.set_title("FPGA post-fitting maximum frequency")

ax.set_ylim(0, 140)
ax.grid(alpha=0.25)
ax.legend()

save_figure(fig, "03_fpga_fmax")


# ==========================================
# 6. Embedded multipliers
# ==========================================

fig, ax = plt.subplots(figsize=(8, 5))

for i, arch in enumerate(ARCHS):

    bars = ax.bar(
        x + (i - 1) * bar_width,
        values(
            arch,
            "fpga_multiplier_9bit_elements",
        ),
        width=bar_width,
        label=arch,
        color=COLORS[arch],
    )

    ax.bar_label(
        bars,
        padding=3,
        fontsize=9,
        fmt="%.0f",
    )

ax.set_xticks(x, CONFIGS)
ax.set_xlabel("Bit-width configuration")
ax.set_ylabel("9-bit multiplier elements")
ax.set_title("FPGA embedded multiplier utilization")

ax.set_ylim(0, 2.7)
ax.set_yticks([0, 1, 2])

ax.grid(axis="y", alpha=0.25)
ax.set_axisbelow(True)
ax.legend()

save_figure(fig, "04_fpga_multipliers")


# ==========================================
# 7. Accuracy vs hardware cost
# ==========================================

fig, ax = plt.subplots(figsize=(8, 5.5))

for arch in ARCHS:

    ax.scatter(
        values(arch, "fpga_logic_elements"),
        values(arch, "mae"),
        marker=MARKERS[arch],
        color=COLORS[arch],
        s=65,
        label=arch,
    )

# Danh dau cau hinh duoc de xuat

selected = data[("P1", "C3")]

selected_le = float(
    selected["fpga_logic_elements"]
)

selected_mae = float(selected["mae"])

ax.scatter(
    selected_le,
    selected_mae,
    s=180,
    facecolors="none",
    edgecolors="#dc2626",
    linewidths=1.8,
    zorder=5,
)

ax.annotate(
    "P1-C3",
    xy=(selected_le, selected_mae),
    xytext=(125, 0.038),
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

ax.set_xlabel("Logic Elements (LEs)")
ax.set_ylabel("Mean Absolute Error (MAE)")
ax.set_title("FPGA accuracy-resource trade-off")

ax.grid(alpha=0.25)
ax.legend()

save_figure(fig, "05_fpga_accuracy_resource")


# ==========================================
# 8. Kiem tra file dau ra
# ==========================================

expected_figures = [
    "01_fpga_logic_elements",
    "02_fpga_registers",
    "03_fpga_fmax",
    "04_fpga_multipliers",
    "05_fpga_accuracy_resource",
]

for name in expected_figures:
    for ext in ["png"]:

        path = OUTPUT_DIR / f"{name}.{ext}"

        assert path.is_file()
        assert path.stat().st_size > 0

print()
print("========== FPGA FIGURE SUMMARY ==========")
print("Configurations:", len(rows))
print("Architectures:", len(ARCHS))
print("Figures:", len(expected_figures))
print("PNG files: 5")
print("Output:", OUTPUT_DIR)
print("PLOT-03: GENERATION PASS")
