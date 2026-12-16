import copy
import xml.etree.ElementTree as ET
from pathlib import Path

U = Path(__file__).resolve().parents[1]
B = U.parent / "benchmark"

TEMPLATE = (
    B / "bitstreams/accuracy_signaltap_final"
    / "C5/P1_C5_accuracy.stp"
)

OUT = U / "quartus/unified_accuracy.stp"

OLD = "mac_benchmark_core:u_benchmark|"
NEW = "unified_accuracy_core:u_core|"

assert TEMPLATE.is_file(), TEMPLATE

tree = ET.parse(TEMPLATE)
root = tree.getroot()

# 1. Chuyen hierarchy cua benchmark core.
changed = 0

for node in root.iter():
    for key, value in list(node.attrib.items()):
        if OLD in value:
            node.set(key, value.replace(OLD, NEW))
            changed += 1

    if node.text and OLD in node.text:
        node.text = node.text.replace(OLD, NEW)

print("Hierarchy replacements:", changed)
assert changed > 0

# 2. Cac tin hieu nhan dien cau hinh va batch.
extra_names = [
    f"{NEW}active_config[{i}]"
    for i in range(3)
] + [
    f"active_batch[{i}]"
    for i in range(4)
]

data = root.find(".//data_input_vec")
storage = root.find(".//storage_qualifier_input_vec")
trigger = root.find(".//trigger_input_vec")

assert data is not None
assert storage is not None
assert trigger is not None

assert len(data) == 66, len(data)
assert len(storage) == 66, len(storage)

assert len(trigger) == 1
assert trigger[0].get("name") == NEW + "running"

# 3. Them cac node thu thap du lieu.
for parent in (data, storage):

    template = next(
        n for n in parent
        if n.get("name") == NEW + "A[0]"
    )

    for name in extra_names:
        node = copy.deepcopy(template)
        node.set("name", name)
        parent.append(node)

data_names = [n.get("name") for n in data]
storage_names = [n.get("name") for n in storage]

assert len(data_names) == 73
assert len(set(data_names)) == 73
assert data_names == storage_names

data_index = {
    name: i for i, name in enumerate(data_names)
}

storage_index = {
    name: i for i, name in enumerate(storage_names)
}

# 4. Cap nhat cac view va index.
for tag in (
    "unified_setup_data_view",
    "data_view",
    "setup_view",
):

    view = root.find(f".//{tag}")
    assert view is not None, tag

    template = next(
        n for n in view
        if n.get("name") == NEW + "A[0]"
    )

    for name in extra_names:
        node = copy.deepcopy(template)
        node.set("name", name)
        view.append(node)

    indexed = []

    for node in view.iter():
        name = node.get("name")

        if "data_index" in node.attrib:
            assert name in data_index, name

            node.set(
                "data_index",
                str(data_index[name])
            )

            indexed.append(name)

        if "storage_index" in node.attrib:
            assert name in storage_index, name

            node.set(
                "storage_index",
                str(storage_index[name])
            )

    assert len(indexed) == 73, (
        tag, len(indexed)
    )

    assert set(indexed) == set(data_names)

    print(tag + ": PASS")

# 5. Kiem tra clock va sample depth.
clock = root.find(".//signal_set/clock")
config = root.find(".//signal_set/config")

assert clock is not None
assert config is not None

assert clock.get("name") == "CLOCK_50"
assert config.get("sample_depth") == "1024"

# 6. Luu STP moi.
OUT.parent.mkdir(parents=True, exist_ok=True)

assert OUT.resolve() != TEMPLATE.resolve()

ET.indent(tree, space="  ")

tree.write(
    OUT,
    encoding="utf-8",
    xml_declaration=True
)

ET.parse(OUT)

assert OLD not in OUT.read_text()

print()
print("========== UNIFIED SIGNALTAP ==========")
print("Template      :", TEMPLATE)
print("Output        :", OUT)
print("Data nodes    :", len(data))
print("Storage nodes :", len(storage))
print("Trigger nodes :", len(trigger))
print("Clock         :", clock.get("name"))
print("Sample depth  :", config.get("sample_depth"))
print("Memory bits   :", len(data) * 1024)
print("Extra signals :", extra_names)
print("XML CHECK     : PASS")
