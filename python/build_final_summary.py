import csv
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ERROR_FILE = ROOT / "results/bitwidth_sweep.csv"

FPGA_FILE = (
    ROOT / "fpga/quartus/results/quartus_summary.csv"
)

ASIC_FILE = (
    ROOT / "asic_physical/evidence/summary"
    / "asic_postlayout_final_summary_all.csv"
)

OUTPUT_FILE = ROOT / "results/final_summary.csv"


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def build_index(rows, fields):
    index = {}

    for row in rows:
        key = tuple(row[field] for field in fields)

        require(
            key not in index,
            f"Duplicate key: {key}"
        )

        index[key] = row

    return index


error_rows = read_csv(ERROR_FILE)
fpga_rows = read_csv(FPGA_FILE)
asic_rows = read_csv(ASIC_FILE)

error_index = build_index(error_rows, ["name"])

fpga_index = build_index(
    fpga_rows, ["architecture", "config"]
)

asic_index = build_index(
    asic_rows, ["architecture", "config"]
)

architectures = ["P0", "P1", "P2"]
configs = ["C1", "C2", "C3", "C4", "C5"]

expected_keys = {
    (arch, cfg)
    for arch in architectures
    for cfg in configs
}

require(
    set(error_index) == {(c,) for c in configs},
    "Invalid numerical error configurations"
)

require(
    set(fpga_index) == expected_keys,
    "Invalid FPGA configurations"
)

require(
    set(asic_index) == expected_keys,
    "Invalid ASIC configurations"
)

summary = []

for arch in architectures:
    for cfg in configs:

        key = (arch, cfg)

        e = error_index[(cfg,)]
        f = fpga_index[key]
        a = asic_index[key]

        # Kiem tra thong so bit-width
        for field in [
            "input_width",
            "input_frac",
            "product_width",
            "acc_width",
        ]:
            require(
                int(e[field]) == int(f[field])
                == int(a[field]),
                f"{key}: mismatch {field}"
            )

        # Kiem tra dinh dang output
        for field in ["output_width", "output_frac"]:
            require(
                int(f[field]) == int(a[field]),
                f"{key}: mismatch {field}"
            )

        require(
            int(f["output_width"]) == 8
            and int(f["output_frac"]) == 4,
            f"{key}: invalid output format"
        )

        # Kiem tra sai so
        for field in ["mae", "rmse", "max_error"]:
            require(
                math.isclose(
                    float(e[field]),
                    float(a[field]),
                    rel_tol=1e-9,
                    abs_tol=1e-12
                ),
                f"{key}: mismatch {field}"
            )

        # Kiem tra latency va II
        expected_latency = int(arch[1]) + 1

        require(
            int(f["latency_cycles"])
            == int(a["latency_cycles"])
            == expected_latency,
            f"{key}: latency mismatch"
        )

        require(
            int(f["ii_cycles"])
            == int(a["ii_cycles"]) == 1,
            f"{key}: II mismatch"
        )

        # Kiem tra dieu kien clock
        require(
            float(f["target_clock_mhz"])
            == float(a["clock_frequency_mhz"])
            == 50.0,
            f"{key}: clock mismatch"
        )

        # Kiem tra trang thai FPGA
        require(
            f["compilation_status"] == "PASS",
            f"{key}: FPGA compilation failed"
        )

        require(
            f["timing_50mhz"] == "PASS",
            f"{key}: FPGA timing failed"
        )

        require(
            f["fully_constrained"] == "YES",
            f"{key}: FPGA not fully constrained"
        )

        # Kiem tra trang thai ASIC
        require(
            a["functional_status"] == "PASS"
            and int(a["functional_errors"]) == 0,
            f"{key}: ASIC functional failure"
        )

        require(
            int(a["output_checks"]) == 655,
            f"{key}: invalid verification count"
        )

        require(
            a["flow_status"] == "flow completed",
            f"{key}: ASIC flow incomplete"
        )

        require(
            a["fmax_sta_status"] == "PASS",
            f"{key}: ASIC Fmax STA failed"
        )

        row = {
            "architecture": arch,
            "config": cfg,
            "input_width": e["input_width"],
            "input_frac": e["input_frac"],
            "product_width": e["product_width"],
            "product_frac": f["product_frac"],
            "acc_width": e["acc_width"],
            "acc_frac": f["acc_frac"],
            "output_width": f["output_width"],
            "output_frac": f["output_frac"],

            "mae": e["mae"],
            "mse": e["mse"],
            "rmse": e["rmse"],
            "max_error": e["max_error"],

            "latency_cycles": f["latency_cycles"],
            "ii_cycles": f["ii_cycles"],
            "target_clock_mhz": 50,
            "latency_at_50mhz_ns":
                f["latency_at_50mhz_ns"],
            "throughput_at_50mhz_mmac_s":
                f["throughput_at_50mhz_mmac_s"],

            "fpga_logic_elements":
                f["logic_elements"],
            "fpga_registers":
                f["registers"],
            "fpga_multiplier_9bit_elements":
                f["multiplier_9bit_elements"],
            "fpga_memory_bits":
                f["memory_bits"],
            "fpga_fmax_mhz":
                f["fmax_mhz"],
            "fpga_setup_slack_ns":
                f["setup_slack_ns"],
            "fpga_hold_slack_ns":
                f["hold_slack_ns"],
            "fpga_compilation_status":
                f["compilation_status"],
            "fpga_timing_50mhz":
                f["timing_50mhz"],

            "asic_synth_cells":
                a["synth_cells"],
            "asic_total_layout_cells":
                a["total_layout_cells"],
            "asic_core_area_um2":
                a["core_area_um2"],
            "asic_die_area_um2":
                a["die_area_um2"],
            "asic_power_at_50mhz_mw":
                a["total_power_mw"],
            "asic_fmax_estimated_mhz":
                a["fmax_estimated_mhz"],
            "asic_fmax_corner":
                a["fmax_corner"],
            "asic_fmax_io_delay_ns":
                a["fmax_io_delay_ns"],
            "asic_latency_at_fmax_ns":
                a["latency_at_fmax_ns"],
            "asic_throughput_at_fmax_mmac_s":
                a["throughput_at_fmax_mmac_s"],
            "asic_typical_timing_50mhz":
                a["typical_timing_status"],
            "asic_multicorner_timing_50mhz":
                a["multicorner_timing_status"],
            "asic_worst_setup_slack_ns":
                a["worst_multicorner_setup_ns"],
            "asic_worst_hold_slack_ns":
                a["worst_multicorner_hold_ns"],
            "asic_routing_drc_errors":
                a["routing_drc_errors"],
            "asic_magic_drc_errors":
                a["magic_drc_errors"],
            "asic_lvs_errors":
                a["lvs_errors"],
            "asic_antenna_pin_violations":
                a["antenna_pin_violations"],
            "asic_antenna_net_violations":
                a["antenna_net_violations"],
            "asic_output_checks":
                a["output_checks"],
            "asic_functional_errors":
                a["functional_errors"],
            "asic_functional_status":
                a["functional_status"],
        }

        summary.append(row)

        print(f"{arch}_{cfg}: DATA CHECK PASS")


require(
    len(summary) == 15,
    "Expected 15 configurations"
)

with OUTPUT_FILE.open(
    "w", newline="", encoding="utf-8"
) as f:

    writer = csv.DictWriter(
        f, fieldnames=list(summary[0]), lineterminator="\n"
    )

    writer.writeheader()
    writer.writerows(summary)


print("\n========== FINAL SUMMARY ==========")
print(f"Configurations : {len(summary)}")
print(f"Columns        : {len(summary[0])}")

print(
    "FPGA timing PASS:",
    sum(
        r["fpga_timing_50mhz"] == "PASS"
        for r in summary
    )
)

print(
    "ASIC multicorner PASS:",
    sum(
        r["asic_multicorner_timing_50mhz"] == "PASS"
        for r in summary
    )
)

print(
    "ASIC functional checks:",
    sum(
        int(r["asic_output_checks"])
        for r in summary
    )
)

print(
    "ASIC functional errors:",
    sum(
        int(r["asic_functional_errors"])
        for r in summary
    )
)

print(f"Output: {OUTPUT_FILE}")
print("FINAL SUMMARY: PASS")
