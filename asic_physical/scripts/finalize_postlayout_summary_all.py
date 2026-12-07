import csv
import re
from pathlib import Path

PROJECT = Path.home() / "A9_MAC_Project"
RESULTS = PROJECT / "asic_physical/results"

SOURCE = RESULTS / "asic_postlayout_summary_all.csv"
OUTPUT = RESULTS / "asic_postlayout_final_summary_all.csv"
FMAX_DIR = RESULTS / "postlayout_fmax"

with SOURCE.open(newline="") as f:
    rows = list(csv.DictReader(f))

assert len(rows) == 15

for row in rows:

    cfg = f"{row['architecture']}_{row['config']}"

    log = FMAX_DIR / f"{cfg}_fine.log"
    text = log.read_text()

    if re.search(r"^Error:", text, re.MULTILINE):
        raise RuntimeError(f"STA error: {cfg}")

    points = re.findall(
        r"PERIOD_NS\s+([\d.]+)\s+"
        r"worst slack\s+([-+\d.]+)\s+"
        r"worst slack\s+([-+\d.]+)",
        text,
    )

    points = [
        tuple(map(float, point))
        for point in points
    ]

    if len(points) != 5:
        raise ValueError(f"Invalid sweep: {cfg}")

    passing = [
        point for point in points
        if point[1] >= 0 and point[2] >= 0
    ]

    if not passing:
        raise ValueError(f"No passing period: {cfg}")

    period, setup, hold = min(passing)

    if not any(
        p[0] < period and p[1] < 0
        for p in points
    ):
        raise ValueError(f"Boundary not confirmed: {cfg}")

    fmax = 1000.0 / period

    latency = int(row["latency_cycles"])
    ii = int(row["ii_cycles"])

    row.update({
        "fmax_corner": "TT_25C_1v80",
        "fmax_io_delay_ns": 4.0,
        "min_tested_clock_period_ns": period,
        "fmax_estimated_mhz": round(fmax, 6),
        "setup_slack_at_fmax_ns": setup,
        "hold_slack_at_fmax_ns": hold,
        "latency_at_fmax_ns": round(latency * period, 6),
        "throughput_at_fmax_mmac_s": round(fmax / ii, 6),
        "fmax_sta_status": "PASS",
    })

    print(
        f"{cfg:6s} | "
        f"Tmin={period:5.2f} ns | "
        f"Fmax={fmax:7.2f} MHz | "
        f"Latency={latency * period:6.2f} ns | "
        f"Throughput={fmax / ii:7.2f} MMAC/s"
    )

with OUTPUT.open("w", newline="") as f:
    writer = csv.DictWriter(
        f, fieldnames=list(rows[0].keys())
    )
    writer.writeheader()
    writer.writerows(rows)

print()
print(f"Saved: {OUTPUT}")
print(f"Configurations: {len(rows)}")
print(f"Columns: {len(rows[0])}")

