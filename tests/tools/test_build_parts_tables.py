import importlib.util
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_spec = importlib.util.spec_from_file_location(
    "build_parts_tables", os.path.join(ROOT, "tools", "build_parts_tables.py")
)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

STORES = {"adafruit": "Adafruit", "amazon": "Amazon", "microcenter": "Micro Center"}


def _item(item_id, stores, **extra):
    return {"id": item_id, "name": item_id, "qty": 1, "stores": stores, **extra}


def _listing(price, url="https://example.com/x"):
    return {"price": price, "url": url}


def _data(groups):
    return {"checked": "2026-12-12", "stores": STORES, "groups": groups}


def test_the_readme_section_is_what_the_tool_builds():
    with open(tool.README, encoding="utf-8") as f:
        readme = f.read()
    assert tool.splice(readme, tool.build(tool.load_data())) == readme, "run python3 tools/build_parts_tables.py"


def test_cheapest_store_takes_the_lowest_confirmed_price():
    item = _item("x", {"adafruit": _listing(5.0), "amazon": _listing(None), "microcenter": _listing(4.0)})
    assert tool.cheapest_store(_data([]), item) == "microcenter"


def test_cheapest_store_falls_back_to_the_first_seller_when_nothing_is_priced():
    item = _item("x", {"amazon": _listing(None)})
    assert tool.cheapest_store(_data([]), item) == "amazon"


def test_a_build_skips_diy_parts_and_parts_for_another_option():
    otg = _item("otg", {"adafruit": _listing(2.5)}, when={"group": "pi", "option": "zero"})
    data = _data(
        [
            {
                "id": "pi",
                "required": True,
                "default": "zero",
                "options": [{"id": "zero", "items": []}, {"id": "pi4", "items": []}],
            },
            {
                "id": "core",
                "required": True,
                "default": "core",
                "options": [{"id": "core", "items": [otg, _item("case", {}, diy="print it")]}],
            },
        ]
    )
    assert [i["id"] for i in tool.active_items(data, {})] == ["otg"]
    assert tool.active_items(data, {"pi": "pi4"}) == []


def test_preset_total_counts_unpriced_parts_instead_of_guessing():
    priced = _item("a", {"adafruit": {"price": 3.0, "url": "u"}})
    priced["qty"] = 2
    unpriced = _item("b", {"amazon": _listing(None)})
    data = _data([{"id": "g", "required": True, "default": "o", "options": [{"id": "o", "items": [priced, unpriced]}]}])
    assert tool.preset_total(data, {}) == (6.0, ["Adafruit"], 1)


def test_price_cells():
    assert tool.price_cell(None) == "—"
    assert tool.price_cell(_listing(None, "https://a")) == "[check price](https://a)"
    stocked = {"price": 1.5, "url": "https://a", "stock": "out of stock"}
    assert tool.price_cell(stocked) == "[$1.50](https://a)<br><sub>out of stock</sub>"
    pack = {"price": 5.99, "pack": 10, "url": "https://a"}
    assert tool.price_cell(pack) == "[$0.60 each](https://a)<br><sub>10-pack for $5.99, one counted</sub>"
    unpriced_pack = {"price": None, "pack": 5, "url": "https://a"}
    assert tool.price_cell(unpriced_pack) == "[check price](https://a)<br><sub>5-pack, one counted</sub>"


def test_a_pack_counts_one_piece():
    assert tool.unit_price({"price": 5.99, "pack": 10}) == 0.6
    assert tool.unit_price({"price": 2.95}) == 2.95
    assert tool.unit_price({"price": None, "pack": 5}) is None
    jack = {
        "qty": 1,
        "stores": {
            "adafruit": {"price": 2.95, "url": "https://a"},
            "amazon": {"price": 5.99, "pack": 10, "url": "https://b"},
        },
    }
    data = {"stores": {"adafruit": "Adafruit", "amazon": "Amazon"}}
    assert tool.cheapest_store(data, jack) == "amazon"


def test_builder_link_carries_the_picks():
    assert tool.builder_link({}) == tool.BUILDER_URL
    assert tool.builder_link({"pi": "pi4", "sound": "usb"}).endswith("#o.pi=pi4&o.sound=usb")


def test_every_preset_picks_real_options():
    data = tool.load_data()
    options = {g["id"]: {o["id"] for o in g["options"]} for g in data["groups"]}
    for _name, picks in tool.PRESETS:
        for group, option in picks.items():
            assert option in options[group]


def test_splice_needs_both_markers():
    with pytest.raises(ValueError):
        tool.splice("no markers here", "x")


def test_load_data_needs_the_block(tmp_path):
    page = tmp_path / "page.html"
    page.write_text("<html></html>")
    with pytest.raises(ValueError):
        tool.load_data(str(page))
