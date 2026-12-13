import argparse
import copy
import re
import xml.etree.ElementTree as ET
from pathlib import Path

W = Path("/mnt/c/A9_Quartus/hardware/de0_nano/benchmark")

TEMPLATE = (
    W / "quartus_signaltap/P1_C3/P1_C3_benchmark.stp"
)

WIDTHS = {
    "C1": 6,
    "C2": 8,
    "C3": 10,
    "C4": 12,
    "C5": 16,
}

AB_PATTERN = re.compile(r"\|([AB])\[(\d+)\]$")


def ab_info(node):
    match = AB_PATTERN.search(node.get("name", ""))

    if match:
        return match.group(1), int(match.group(2))

    return None


def resize_ab(parent, width):
    for signal in ("A", "B"):
        nodes = [
            node for node in parent
            if ab_info(node)
            and ab_info(node)[0] == signal
        ]

        assert len(nodes) == 10, (
            parent.tag, signal, len(nodes)
        )

        template = copy.deepcopy(nodes[0])
        position = list(parent).index(nodes[0])

        for node in nodes:
            parent.remove(node)

        for bit in range(width):
            node = copy.deepcopy(template)

            node.set(
                "name",
                AB_PATTERN.sub(
                    f"|{signal}[{bit}]",
                    template.get("name")
                )
            )

            parent.insert(position + bit, node)


def generate(config):
    width = WIDTHS[config]
    expected_count = 34 + 2 * width

    tree = ET.parse(TEMPLATE)
    root = tree.getroot()

    data_vec = root.find(".//data_input_vec")
    storage_vec = root.find(".//storage_qualifier_input_vec")

    assert data_vec is not None
    assert storage_vec is not None

    resize_ab(data_vec, width)
    resize_ab(storage_vec, width)

    data_names = [node.get("name") for node in data_vec]
    storage_names = [
        node.get("name") for node in storage_vec
    ]

    assert len(data_names) == expected_count
    assert len(set(data_names)) == expected_count
    assert data_names == storage_names

    data_index = {
        name: i for i, name in enumerate(data_names)
    }

    storage_index = {
        name: i for i, name in enumerate(storage_names)
    }

    for tag in (
        "unified_setup_data_view",
        "data_view",
        "setup_view",
    ):
        view = root.find(f".//{tag}")
        assert view is not None

        resize_ab(view, width)

        indexed_nodes = []

        for node in view.iter():
            name = node.get("name")

            if "data_index" in node.attrib:
                assert name in data_index

                node.set(
                    "data_index",
                    str(data_index[name])
                )

                indexed_nodes.append(name)

            if "storage_index" in node.attrib:
                assert name in storage_index

                node.set(
                    "storage_index",
                    str(storage_index[name])
                )

        assert len(indexed_nodes) == expected_count
        assert set(indexed_nodes) == set(data_names)

        print(f"{tag}: PASS")

    trigger = root.find(".//trigger_input_vec")

    assert trigger is not None
    assert len(trigger) == 1
    assert trigger[0].get("name").endswith("|running")

    cfg = f"P1_{config}"

    destination = W / "quartus_signaltap" / cfg
    destination.mkdir(parents=True, exist_ok=True)

    output = destination / f"{cfg}_benchmark.stp"

    if output.resolve() == TEMPLATE.resolve():
        raise RuntimeError("Cannot overwrite original STP")

    ET.indent(tree, space="  ")

    tree.write(
        output,
        encoding="utf-8",
        xml_declaration=True
    )

    ET.parse(output)

    print("=" * 50)
    print("Configuration :", cfg)
    print("Input width   :", width)
    print("Data nodes    :", len(data_names))
    print("Storage nodes :", len(storage_names))
    print("Trigger nodes :", len(trigger))
    print("Output        :", output)
    print("XML CHECK     : PASS")
    print("=" * 50)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "config",
        choices=["C1", "C2", "C4", "C5"]
    )

    args = parser.parse_args()

    generate(args.config)
