# panel-vizzu

Interactive animated charts in [Panel](https://panel.holoviz.org/) apps and notebooks, powered by [Vizzu](https://lib.vizzuhq.com/).

`panel-vizzu` provides the `Vizzu` pane as a standalone package. Panel 1.x also includes `pn.pane.Vizzu`.

![Vizzu example](assets/Vizzu.webp)

## Features

- Render datasets from Python dictionaries, pandas DataFrames, Polars DataFrames, or PyArrow Tables
- Smoothly animate transitions between chart geometries, configurations, data, and styles via `animate()`
- Built-in support for Vizzu chart presets (`preset` key in `config`)
- Incremental data updates with `stream()` and `patch()` backed by a Bokeh `ColumnDataSource`
- Interactive tooltips and click callbacks via `on_click()` and the `click` parameter
- Offline notebooks and HTML exports with inline resources

## Installation

Install with Python 3.12 or later and Panel 1.11 or later:

```bash
pip install panel-vizzu
```

## Usage

```python
import numpy as np
import panel as pn

from panel_vizzu import Vizzu

pn.extension()

data = {
    "Name": ["Alice", "Bob", "Ted", "Patrick", "Jason", "Teresa", "John"],
    "Weight": 50 + np.random.randint(0, 10, 7) * 10,
}

chart = Vizzu(
    data,
    config={"geometry": "rectangle", "x": "Name", "y": "Weight", "title": "Weight by person"},
    duration=400,
    height=400,
    sizing_mode="stretch_width",
    tooltip=True,
)
chart.servable()
```

Update the chart with smooth transitions:

```python
chart.animate({"geometry": "circle"})
```

Put the code in `app.py` and serve it with `panel serve app.py`, or run it in a notebook.

## Loading resources

Panel servers and the Panel Jupyter server extension serve the JavaScript and WebAssembly files from the installed package. Other notebooks and HTML exports use the HoloViz CDN for releases. Development builds embed the files instead.

For offline use, call `pn.extension(inline=True)` in a notebook or save a self-contained HTML file:

```python
chart.save("chart.html", resources="inline")
```

Python callbacks such as `on_click` need a running Python session.

The [reference notebook](https://github.com/panel-extensions/panel-vizzu/blob/main/examples/reference/Vizzu.ipynb) covers presets, column types, click events and interactive controls.
Code written against `pn.pane.Vizzu` mostly needs an import change; see [Migrating from Panel](migration.md).
