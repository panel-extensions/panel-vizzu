# Migrating from Panel

Panel used to include the `Vizzu` pane as `pn.pane.Vizzu`. It now lives in `panel-vizzu` with the same parameters and behavior.

## Imports

Replace `pn.pane.Vizzu` with an import from `panel_vizzu`:

```python
from panel_vizzu import Vizzu
```

`VIZZU_VERSION` is also exported from `panel_vizzu` (previously `panel.models.vizzu.VIZZU_VERSION`).

## Extension

`pn.extension("vizzu")` is no longer required. Vizzu and its WebAssembly binary are bundled with `panel-vizzu` and loaded on demand the first time a `Vizzu` pane is rendered. Declaring `pn.extension("vizzu")` still works on Panel versions that discover extensions via the `panel.extensions` entry point.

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
