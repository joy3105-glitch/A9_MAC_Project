from pathlib import Path


W = Path(
    "/mnt/c/A9_Quartus/hardware/de0_nano/benchmark"
)

BASE = W / "quartus"
SWEEP = W / "quartus_sweep"

PROJECT = "de0_nano_benchmark"

CONFIGS = {
    "C1": (6, 2),
    "C2": (8, 4),
    "C3": (10, 6),
    "C4": (12, 8),
    "C5": (16, 12),
}

base_qsf = (
    BASE / f"{PROJECT}.qsf"
).read_text()

base_sdc = (
    BASE / f"{PROJECT}.sdc"
).read_text()

base_qpf = (
    BASE / f"{PROJECT}.qpf"
).read_text()

# Project directories are one level deeper.
base_qsf = base_qsf.replace(
    "../rtl/", "../../rtl/"
)

created = 0

print("========== CREATE BENCHMARK PROJECTS ==========")

for arch in range(3):

    for config, (iw, inf) in CONFIGS.items():

        name = f"P{arch}_{config}"

        project_dir = SWEEP / name

        project_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        aw = 2 * iw + 3
        af = 2 * inf

        rom = f"../../rom/mac_vectors_{config}.hex"

        assert (project_dir / rom).is_file()

        parameters = {
            "ARCH": arch,
            "INPUT_WIDTH": iw,
            "INPUT_FRAC": inf,
            "ACC_WIDTH": aw,
            "ACC_FRAC": af,
            "OUTPUT_WIDTH": 8,
            "OUTPUT_FRAC": 4,
            "VECTOR_COUNT": 655,
            "ROM_FILE": f'"{rom}"',
        }

        qsf = base_qsf.rstrip()

        qsf += "\n\n# Benchmark parameters\n"

        for key, value in parameters.items():

            qsf += (
                f"set_parameter -name {key} {value}\n"
            )

        (project_dir / f"{PROJECT}.qpf").write_text(
            base_qpf
        )

        (project_dir / f"{PROJECT}.qsf").write_text(
            qsf
        )

        (project_dir / f"{PROJECT}.sdc").write_text(
            base_sdc
        )

        created += 1

        print(
            f"{name}: "
            f"INPUT={iw}/{inf}, "
            f"ACC={aw}/{af}, "
            f"ROM={config}, "
            f"CREATED"
        )

assert created == 15

print()
print("Projects created:", created)
print("PROJECT GENERATION: PASS")
