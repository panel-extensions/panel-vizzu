# Migrating from Panel

Panel 1.x includes `pn.pane.Vizzu`. To use the standalone pane, install `panel-vizzu` with Python 3.12 or later and Panel 1.11 or later. The Python parameters and methods are the same.

## Imports

Replace `pn.pane.Vizzu` with an import from `panel_vizzu`:

```python
from panel_vizzu import Vizzu
```

`VIZZU_VERSION` is also exported from `panel_vizzu` (previously `panel.models.vizzu.VIZZU_VERSION`).

## Extension

`pn.extension("vizzu")` is no longer required. Panel loads the JavaScript bundle and its companion WebAssembly file on demand. See [Loading resources](index.md#loading-resources) for offline options. Declaring `pn.extension("vizzu")` still works on Panel versions that discover extensions via the `panel.extensions` entry point.

## JavaScript callbacks and model internals

The pane is now built on Panel's `JSComponent` instead of a custom Bokeh TypeScript model. Parameter values live on the Bokeh model's `data` object:

```python
# Before
widget.jslink(vizzu_pane, code={"value": "target.tooltip = source.value"})

# After
widget.jslink(vizzu_pane, code={"value": "target.data.tooltip = source.value"})
```

`jslink` with a parameter mapping such as `widget.jslink(vizzu_pane, value="tooltip")` and `vizzu_pane.controls(jslink=True)` work unchanged.

Code that inspected internal Bokeh model attributes directly should note that the `ColumnDataSource` and column definitions now live at `model.data._source` and `model.data._columns` instead of `model.source` and `model.columns`.
