# panel-vizzu

[![CI](https://img.shields.io/github/actions/workflow/status/panel-extensions/panel-vizzu/test.yml?style=flat-square&branch=main)](https://github.com/panel-extensions/panel-vizzu/actions/workflows/test.yml)
[![conda-forge](https://img.shields.io/conda/vn/conda-forge/panel-vizzu?logoColor=white&logo=conda-forge&style=flat-square)](https://prefix.dev/channels/conda-forge/packages/panel-vizzu)
[![pypi-version](https://img.shields.io/pypi/v/panel-vizzu.svg?logo=pypi&logoColor=white&style=flat-square)](https://pypi.org/project/panel-vizzu)
[![python-version](https://img.shields.io/pypi/pyversions/panel-vizzu?logoColor=white&logo=python&style=flat-square)](https://pypi.org/project/panel-vizzu)

Interactive animated charts in [Panel](https://panel.holoviz.org/) apps and notebooks, powered by [Vizzu](https://lib.vizzuhq.com/).

`panel-vizzu` provides the `Vizzu` pane as a standalone package. Panel 1.x also includes `pn.pane.Vizzu`.

![Vizzu example](docs/assets/Vizzu.webp)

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

See the [reference notebook](examples/reference/Vizzu.ipynb) for examples covering column types, presets, click events, and interactive controls.

## Migrating from `pn.pane.Vizzu`

`Vizzu` keeps the same parameters and behavior as `pn.pane.Vizzu`, so most code only needs an import change:

```python
# Before
import panel as pn
pn.extension("vizzu")
pn.pane.Vizzu(...)

# After
from panel_vizzu import Vizzu
Vizzu(...)
```

`pn.extension("vizzu")` is no longer required because Vizzu is bundled with the pane and loaded on demand. See [docs/migration.md](docs/migration.md) for details on JavaScript callbacks and model structure changes.

## Development

The frontend lives in `src/panel_vizzu/models/vizzu.js` and compiles to `src/panel_vizzu/dist/panel-vizzu.bundle.js`. The browser loads `cvizzu.wasm` from the same directory. With [pixi](https://pixi.sh):

```bash
pixi run postinstall        # editable install
pixi run compile            # rebuild the JavaScript and WebAssembly assets
pixi run test               # unit tests
pixi run -e test-ui test-ui # Playwright UI tests
```

Use `pixi run compile-dev` to rebuild the bundle whenever the JavaScript changes.

## License

`panel-vizzu` is released under the BSD 3-Clause license. Vizzu is distributed by Vizzu Inc. under the Apache 2.0 license.
