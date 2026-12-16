import csv
import json
import math

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator


U = Path(__file__).resolve().parents[1]
B = U.parent / "benchmark"

F = U / "results/physical/final_summary"
P = F / "plots"

P.mkdir(parents=True, exist_ok=True)


def read_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


summary = json.loads(
    (F / "python_fpga_comparison_summary.json").read_text()
)

require(
    summary["status"] == "PASS"
    and summary["matched_codes"] == 5000,
    "Python-FPGA verification not complete"
)

configs = read_csv(
    F / "hardware_accuracy_config_summary.csv"
)

samples = read_csv(
    F / "hardware_accuracy_all_samples.csv"
)

comparison = read_csv(
    F / "python_fpga_accuracy_comparison.csv"
)

functional = read_csv(
    B / "results/physical_test/functional_summary.csv"
)

require(len(configs) == 5, "Expected 5 configurations")
require(len(samples) == 5000, "Expected 5000 samples")
require(len(comparison) == 5, "Invalid comparison count")
require(len(functional) == 7, "Expected 7 functional configs")

configs.sort(key=lambda r: int(r["input_width"]))

names = [r["configuration"] for r in configs]
labels = [n.replace("P1_", "") for n in names]
widths = [int(r["input_width"]) for r in configs]

mae = [float(r["mae"]) for r in configs]

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.labelsize": 11,
    "axes.titlesize": 12,
    "legend.fontsize": 9,
    "figure.dpi": 120,
    "savefig.dpi": 300,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

generated = []


def save(fig, name):
    fig.tight_layout()

    for extension in ("png", "pdf"):
        path = P / f"{name}.{extension}"

        fig.savefig(
            path,
            bbox_inches="tight"
        )

        generated.append(path.name)

    plt.close(fig)

    print(f"GENERATED: {name}")


# 1-3. Chi tieu sai so theo do rong bit.

metrics = [
    ("mae", "Mean absolute error (MAE)",
     "01_hardware_mae_vs_bitwidth"),

    ("rmse", "Root mean square error (RMSE)",
     "02_hardware_rmse_vs_bitwidth"),

    ("max_error", "Maximum absolute error",
     "03_hardware_max_error_vs_bitwidth"),
]

for key, ylabel, filename in metrics:

    values = [float(r[key]) for r in configs]

    fig, ax = plt.subplots(figsize=(7.2, 4.5))

    ax.plot(
        widths,
        values,
        marker="o",
        linewidth=1.8
    )

    for x, y in zip(widths, values):
        ax.annotate(
            f"{y:.5f}",
            (x, y),
            xytext=(0, 8),
            textcoords="offset points",
            ha="center",
            fontsize=9
        )

    ax.set_xticks(widths)
    ax.set_xlabel("Input bit-width (bits)")
    ax.set_ylabel(ylabel)

    ax.set_title(
        "Hardware accuracy on DE0-Nano"
    )

    ax.set_ylim(0, max(values) * 1.18)
    ax.grid(alpha=0.25)

    save(fig, filename)


# 4. Doi chieu Python va FPGA.

fig, ax = plt.subplots(figsize=(7.5, 4.8))

for metric, label in (
    ("mae", "MAE"),
    ("rmse", "RMSE"),
    ("max_error", "Max error"),
):

    python_values = [
        float(r[f"python_{metric}"])
        for r in comparison
    ]

    fpga_values = [
        float(r[f"fpga_{metric}"])
        for r in comparison
    ]

    line, = ax.plot(
        widths,
        python_values,
        linewidth=1.7,
        label=f"Python {label}"
    )

    ax.scatter(
        widths,
        fpga_values,
        marker="x",
        s=65,
        color=line.get_color(),
        label=f"FPGA {label}",
        zorder=3
    )

ax.set_xticks(widths)
ax.set_xlabel("Input bit-width (bits)")
ax.set_ylabel("Numerical error")
ax.set_title("Python and FPGA accuracy comparison")
ax.grid(alpha=0.25)
ax.legend(ncol=2)

save(fig, "04_python_fpga_accuracy_comparison")


# Nhom 1000 mau theo tung cau hinh.

groups = {
    name: [
        r for r in samples
        if r["configuration"] == name
    ]
    for name in names
}

for name, rows in groups.items():
    require(
        len(rows) == 1000,
        f"Invalid sample count: {name}"
    )

absolute_errors = [
    [float(r["absolute_error"]) for r in groups[name]]
    for name in names
]


# 5. Phan bo sai so tuyet doi.

fig, ax = plt.subplots(figsize=(7.5, 4.8))

ax.boxplot(
    absolute_errors,
    tick_labels=labels,
    showfliers=True,
    showmeans=True
)

ax.set_xlabel("Numeric configuration")
ax.set_ylabel("Absolute error")
ax.set_title("Hardware absolute error distribution")
ax.grid(axis="y", alpha=0.25)

save(fig, "05_hardware_absolute_error_distribution")


# 6. Ham phan phoi tich luy thuc nghiem.

fig, ax = plt.subplots(figsize=(7.5, 4.8))

for label, errors in zip(labels, absolute_errors):

    x = sorted(errors)

    y = [
        (i + 1) / len(x)
        for i in range(len(x))
    ]

    ax.step(
        [0.0] + x,
        [0.0] + y,
        where="post",
        label=label
    )

ax.set_xlabel("Absolute error threshold")
ax.set_ylabel("Empirical cumulative probability")
ax.set_title("Empirical CDF of hardware absolute error")
ax.set_ylim(0, 1.03)
ax.grid(alpha=0.25)
ax.legend()

save(fig, "06_hardware_absolute_error_cdf")


# 7. Muc cai thien MAE.

improvements = [
    100 * (mae[i - 1] - mae[i]) / mae[i - 1]
    for i in range(1, len(mae))
]

transitions = [
    f"{labels[i - 1]} to {labels[i]}"
    for i in range(1, len(labels))
]

fig, ax = plt.subplots(figsize=(7.2, 4.5))

bars = ax.bar(transitions, improvements)

ax.bar_label(
    bars,
    labels=[f"{v:.2f}%" for v in improvements],
    padding=4
)

ax.set_ylabel("MAE reduction (%)")
ax.set_title("Incremental accuracy improvement")
ax.set_ylim(0, max(improvements) * 1.2)
ax.grid(axis="y", alpha=0.25)

save(fig, "07_hardware_mae_improvement")


# 8. Doi chieu ma dau ra FPGA va Golden Model.

fig, ax = plt.subplots(figsize=(5.8, 5.5))

python_codes = [
    int(r["python_code"]) for r in samples
]

fpga_codes = [
    int(r["fpga_code"]) for r in samples
]

require(
    python_codes == fpga_codes,
    "Golden code mismatch"
)

low = min(python_codes)
high = max(python_codes)

ax.plot(
    [low, high],
    [low, high],
    linestyle="--",
    linewidth=1.3,
    label="Ideal equivalence"
)

ax.scatter(
    python_codes,
    fpga_codes,
    s=12,
    alpha=0.35,
    label="5000 FPGA samples"
)

ax.set_xlabel("Python fixed-point output code")
ax.set_ylabel("FPGA fixed-point output code")
ax.set_title("Bit-exact Python-FPGA equivalence")

ax.set_aspect("equal", adjustable="box")
ax.grid(alpha=0.25)
ax.legend()

save(fig, "08_fpga_golden_model_equivalence")


# 9. Pham vi kiem thu tren board.

fig, ax = plt.subplots(figsize=(8.0, 4.8))

architectures = ["P0", "P1", "P2"]

functional_set = {
    r["configuration"]
    for r in functional
    if r["status"] == "PASS"
}

accuracy_set = {
    r["configuration"]
    for r in configs
    if r["status"] == "PASS"
}

for i, arch in enumerate(architectures):

    for j, label in enumerate(labels):

        name = f"{arch}_{label}"

        func_pass = name in functional_set
        acc_pass = name in accuracy_set

        if func_pass and acc_pass:
            status = "F + A"
            color = "#c8e6c9"

        elif func_pass:
            status = "F"
            color = "#bbdefb"

        else:
            status = "Not tested"
            color = "#eeeeee"

        rect = plt.Rectangle(
            (j, i),
            1, 1,
            facecolor=color,
            edgecolor="white",
            linewidth=2
        )

        ax.add_patch(rect)

        ax.text(
            j + 0.5,
            i + 0.5,
            status,
            ha="center",
            va="center",
            fontsize=10
        )

ax.set_xlim(0, 5)
ax.set_ylim(3, 0)

ax.set_xticks(
    [j + 0.5 for j in range(5)],
    labels
)

ax.set_yticks(
    [i + 0.5 for i in range(3)],
    architectures
)

ax.set_xlabel("Numeric configuration")
ax.set_ylabel("Architecture")

ax.set_title(
    "Physical verification coverage\n"
    "F: Functional PASS | A: Accuracy PASS"
)

ax.tick_params(length=0)

save(fig, "09_hardware_verification_coverage")


# 10. So sanh latency cung cau hinh C3.

functional_c3 = sorted(
    [
        r for r in functional
        if r["numeric_config"] == "C3"
    ],
    key=lambda r: r["architecture"]
)

require(
    len(functional_c3) == 3,
    "Missing architecture comparison"
)

latency = [
    float(r["latency_ns"])
    for r in functional_c3
]

fig, ax = plt.subplots(figsize=(6.5, 4.5))

bars = ax.bar(
    [r["configuration"] for r in functional_c3],
    latency
)

ax.bar_label(
    bars,
    labels=[
        f"{int(r['measured_latency_cycles'])} cycle(s)\n"
        f"{float(r['latency_ns']):.0f} ns"
        for r in functional_c3
    ],
    padding=4
)

ax.set_ylabel("Measured latency (ns)")
ax.set_title("Hardware latency at 50 MHz")
ax.set_ylim(0, max(latency) * 1.3)
ax.grid(axis="y", alpha=0.25)

save(fig, "10_hardware_latency_comparison")


require(len(generated) == 20, "Plot count mismatch")

manifest = {
    "figures": 10,
    "png_files": 10,
    "pdf_files": 10,
    "png_dpi": 300,
    "source_samples": 5000,
    "source_batches": 50,
    "files": generated,
    "status": "PASS"
}

(P / "plot_manifest.json").write_text(
    json.dumps(manifest, indent=2) + "\n"
)

print()
print(json.dumps(manifest, indent=2))
print("HARDWARE ACCURACY PLOTS: PASS")
