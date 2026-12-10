"""UI tests rendering the Vizzu pane in a browser."""

import numpy as np
import pytest
from panel.tests.util import serve_component, wait_until

from panel_vizzu import VIZZU_VERSION, Vizzu

pytest.importorskip("playwright")

from playwright.sync_api import expect

pytestmark = pytest.mark.ui

DATA = {
    "Name": ["Alice", "Bob", "Ted", "Patrick", "Jason", "Teresa", "John"],
    "Weight": np.array([60, 80, 90, 110, 70, 100, 85]),
}

CONFIG = {
    "geometry": "rectangle",
    "x": "Name",
    "y": "Weight",
    "title": "Weight by person",
}


def test_can_import_version():
    assert VIZZU_VERSION


def test_vizzu_no_console_errors(page):
    vizzu = Vizzu(
        DATA,
        config=CONFIG,
        duration=400,
        height=400,
        sizing_mode="stretch_width",
        tooltip=True,
    )

    msgs, _ = serve_component(page, vizzu)

    canvas = page.locator("canvas")
    expect(canvas).to_have_count(1)

    bbox = canvas.bounding_box()

    assert bbox["width"] > 0
    assert bbox["height"] == 400
    assert [msg for msg in msgs if msg.type == "error" and "favicon" not in msg.location["url"]] == []


def test_vizzu_click(page):
    vizzu = Vizzu(
        DATA,
        config=CONFIG,
        duration=400,
        height=400,
        sizing_mode="stretch_width",
        tooltip=True,
    )

    clicks = []
    vizzu.on_click(clicks.append)

    msgs, _ = serve_component(page, vizzu)

    canvas = page.locator("canvas")
    expect(canvas).to_have_count(1)

    bbox = canvas.bounding_box()

    # Wait for initial animation to settle so markers are at their final positions.
    page.wait_for_timeout(600)
    page.mouse.click(bbox["x"] + bbox["width"] // 2, bbox["y"] + bbox["height"] - 100)

    wait_until(lambda: len(clicks) == 1, page)

    assert clicks[0]["categories"] == {"Name": "Patrick"}
    assert vizzu.click["categories"] == {"Name": "Patrick"}
    assert [msg for msg in msgs if msg.type == "error" and "favicon" not in msg.location["url"]] == []


def test_vizzu_animate_and_stream_patch(page):
    vizzu = Vizzu(
        {"Name": ["Alice", "Bob", "Ted"], "Weight": [60, 80, 90]},
        config=CONFIG,
        duration=150,
        height=300,
        width=500,
        tooltip=False,
    )

    msgs, _ = serve_component(page, vizzu)

    canvas = page.locator("canvas")
    expect(canvas).to_have_count(1)
    page.wait_for_timeout(300)
    initial = canvas.screenshot()

    vizzu.animate({"geometry": "circle"})
    wait_until(lambda: canvas.screenshot() != initial, page)
    after_circle = canvas.screenshot()

    vizzu.stream({"Name": ["Patrick"], "Weight": [120]})
    wait_until(lambda: canvas.screenshot() != after_circle, page)
    after_stream = canvas.screenshot()

    vizzu.patch({"Weight": [(0, 140)]})
    wait_until(lambda: canvas.screenshot() != after_stream, page)

    vizzu.tooltip = True
    vizzu.style = {"plot": {"backgroundColor": "#f5f5f5"}}
    page.wait_for_timeout(300)

    assert [msg for msg in msgs if msg.type == "error" and "favicon" not in msg.location["url"]] == []


def test_vizzu_preset(page):
    data = {
        "Year": ["2020", "2020", "2021", "2021"],
        "Group": ["A", "B", "A", "B"],
        "Value": [10, 20, 15, 25],
    }
    vizzu = Vizzu(
        data,
        config={"preset": "stackedColumn", "x": "Year", "y": "Value", "stackedBy": "Group"},
        duration=150,
        height=300,
        width=500,
    )

    msgs, _ = serve_component(page, vizzu)

    canvas = page.locator("canvas")
    expect(canvas).to_have_count(1)
    page.wait_for_timeout(300)

    assert [msg for msg in msgs if msg.type == "error" and "favicon" not in msg.location["url"]] == []
