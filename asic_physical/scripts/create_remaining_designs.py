from pathlib import Path
import shutil
import re

ROOT = Path.home() / "A9_MAC_Project"
DESIGNS = ROOT / "asic_physical/designs"

# Cấu hình tham chiếu đã chạy thành công
template = (
    DESIGNS / "P1_C3/config.tcl"
).read_text()

# Ánh xạ kiến trúc sang module RTL
modules = {
    "P0": "mac_parameterized",
    "P1": "mac_pipeline",
    "P2": "mac_pipeline2",
}

# Input width, input frac, acc width, acc frac
configs = {
    "C1": (6, 2, 15, 4),
    "C2": (8, 4, 19, 8),
    "C3": (10, 6, 23, 12),
    "C4": (12, 8, 27, 16),
    "C5": (16, 12, 35, 24),
}

# Chỉ tạo 9 cấu hình còn thiếu
remaining = [
    "P0_C1",
    "P0_C3",
    "P0_C4",
    "P0_C5",
    "P1_C4",
    "P2_C1",
    "P2_C3",
    "P2_C4",
    "P2_C5",
]

created = 0

for design in remaining:

    arch, cfg = design.split("_")
    module = modules[arch]

    iw, inf, aw, af = configs[cfg]

    target = DESIGNS / design

    # Không ghi đè thiết kế đã tồn tại
    if target.exists():
        print(f"{design}: SKIPPED (already exists)")
        continue

    rtl_source = ROOT / "rtl" / f"{module}.sv"

    if not rtl_source.is_file():
        raise FileNotFoundError(rtl_source)

    # Thay kiến trúc và cấu hình
    text = template.replace(
        "Architecture: P1",
        f"Architecture: {arch}"
    )

    text = text.replace(
        "Configuration: C3",
        f"Configuration: {cfg}"
    )

    text = text.replace(
        "mac_pipeline",
        module
    )

    # Thay tham số RTL
    params = {
        "INPUT_WIDTH": iw,
        "INPUT_FRAC": inf,
        "ACC_WIDTH": aw,
        "ACC_FRAC": af,
        "OUTPUT_WIDTH": 8,
        "OUTPUT_FRAC": 4,
    }

    for name, value in params.items():
        text, count = re.subn(
            rf"\b{name}=\d+\b",
            f"{name}={value}",
            text
        )

        assert count == 1, name

    # Tạo thư mục và sao chép RTL
    (target / "src").mkdir(parents=True)

    shutil.copy2(
        rtl_source,
        target / "src" / rtl_source.name
    )

    # Lưu file cấu hình OpenLane
    (target / "config.tcl").write_text(text)

    created += 1

    print(
        f"{design}: CREATED | "
        f"INPUT={iw}/{inf} | "
        f"ACC={aw}/{af} | "
        f"RTL={module}.sv"
    )

print("=" * 60)
print(f"New designs created: {created}")
print("DESIGN GENERATION: COMPLETED")
