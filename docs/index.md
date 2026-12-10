# panel-vizzu

Interactive animated charts in [Panel](https://panel.holoviz.org/) apps and notebooks, powered by [Vizzu](https://lib.vizzuhq.com/).

`panel-vizzu` is the standalone home of the `Vizzu` pane that used to ship with Panel core.

![Vizzu example](assets/Vizzu.webp)

## Features

- Render datasets from Python dictionaries, pandas DataFrames, Polars DataFrames, or PyArrow Tables
- Smoothly animate transitions between chart geometries, configurations, data, and styles via `animate()`
- Built-in support for Vizzu chart presets (`preset` key in `config`)
- Incremental data updates with `stream()` and `patch()` backed by a Bokeh `ColumnDataSource`
- Interactive tooltips and click callbacks via `on_click()` and the `click` parameter
- Self-contained ESM bundle with Vizzu JS and WebAssembly embedded, so charts work offline without a CDN

## Installation

Install via `pip`:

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

The [reference notebook](https://github.com/panel-extensions/panel-vizzu/blob/main/examples/reference/Vizzu.ipynb) documents every parameter and method of the `Vizzu` pane.
Code written against `pn.pane.Vizzu` mostly needs an import change; see [Migrating from Panel](migration.md).
