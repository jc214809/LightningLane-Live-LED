"""docs/hardware/configurator.html's parts data: well formed, and in step with BOM.md's Adafruit prices."""

import datetime
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "docs" / "hardware" / "configurator.html"
BOM = ROOT / "docs" / "hardware" / "BOM.md"


def _data():
    html = PAGE.read_text(encoding="utf-8")
    match = re.search(r'<script type="application/json" id="parts-data">(.*?)</script>', html, re.S)
    assert match, "configurator.html lost its parts-data block"
    return json.loads(match.group(1))


DATA = _data()
GROUP_OPTIONS = {g["id"]: {o["id"] for o in g["options"]} for g in DATA["groups"]}
ITEMS = [item for g in DATA["groups"] for o in g["options"] for item in o["items"]]


def test_checked_is_a_real_date():
    datetime.date.fromisoformat(DATA["checked"])


def test_stores_are_the_three_we_price():
    assert set(DATA["stores"]) == {"adafruit", "amazon", "microcenter"}


@pytest.mark.parametrize("group", DATA["groups"], ids=lambda g: g["id"])
def test_group_default_is_one_of_its_options(group):
    assert group["default"] in GROUP_OPTIONS[group["id"]]
    if not group["required"]:
        assert "skip" in GROUP_OPTIONS[group["id"]], "an optional group needs a Skip option"


def test_item_ids_are_unique():
    ids = [item["id"] for item in ITEMS]
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("item", ITEMS, ids=lambda i: i["id"])
def test_item_is_buyable_or_diy(item):
    assert isinstance(item["qty"], int) and item["qty"] >= 1
    if item.get("diy"):
        assert item["stores"] == {}
        return
    assert item["stores"], "a part with no store needs a diy note"
    for store, listing in item["stores"].items():
        assert store in DATA["stores"]
        assert listing["url"].startswith("https://")
        price = listing["price"]
        assert price is None or (isinstance(price, (int, float)) and price > 0)
        pack = listing.get("pack")
        assert pack is None or (isinstance(pack, int) and pack > 1), "pack is how many come in one, so 2 or more"
        if store == "adafruit":
            assert listing["url"] == f"https://www.adafruit.com/product/{listing['sku']}"


@pytest.mark.parametrize("item", [i for i in ITEMS if "when" in i], ids=lambda i: i["id"])
def test_when_points_at_a_real_option(item):
    assert item["when"]["option"] in GROUP_OPTIONS[item["when"]["group"]]


def test_bom_adafruit_prices_match_the_configurator():
    page_prices = {
        listing["sku"]: listing["price"]
        for item in ITEMS
        for store, listing in item["stores"].items()
        if store == "adafruit" and listing["price"] is not None
    }
    bom_prices = {}
    for line in BOM.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.split("|")]
        sku = re.search(r"adafruit\.com/product/(\d+)", line)
        price = next((re.fullmatch(r"\$(\d+\.\d\d)", c) for c in cells if re.fullmatch(r"\$\d+\.\d\d", c)), None)
        if sku and price:
            bom_prices[sku.group(1)] = float(price.group(1))
    assert bom_prices, "expected Adafruit prices in BOM.md"
    mismatched = {sku: (p, page_prices.get(sku)) for sku, p in bom_prices.items() if page_prices.get(sku) != p}
    assert mismatched == {}, "BOM.md price vs configurator.html price; update both"


def test_bom_links_the_configurator():
    bom = BOM.read_text(encoding="utf-8")
    assert "](configurator.html)" in bom
    assert "](https://jc214809.github.io/LightningLane-Live-LED/)" in bom


def test_pages_publishes_only_the_builder_and_only_when_it_changes():
    workflow = (ROOT / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8")
    paths = re.search(r"paths:\n((?:\s+- .+\n)+)", workflow).group(1).split()
    assert [p for p in paths if p != "-"] == ["docs/hardware/configurator.html", ".github/workflows/pages.yml"]
    assert "cp docs/hardware/configurator.html _site/index.html" in workflow
    assert workflow.count("cp ") == 1, "the site holds the builder and nothing else"


def test_page_links_back_to_github_not_relative_files():
    # On the Pages site the builder is alone, so a relative BOM.md link would 404.
    html = PAGE.read_text(encoding="utf-8")
    assert 'href="BOM.md"' not in html and 'href="README.md"' not in html
