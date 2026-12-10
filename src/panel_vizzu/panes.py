"""
Vizzu pane built on Panel's JSComponent and Vizzu ESM/WASM library.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import os
import sys
import typing as t
from pathlib import Path

import bokeh.core.properties as bp
import numpy as np
import param
from bokeh.models import ColumnDataSource
from panel.config import config
from panel.custom import JSComponent
from panel.io.state import state
from panel.pane.base import Pane
from panel.reactive import Reactive, SyncableData
from panel.util import classproperty, isdatetime, updating
from panel.util.dataframe import is_dataframe, is_indexless, to_column_data

from .__version import __version__

if t.TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from bokeh.document import Document
    from bokeh.model import Model
    from pyviz_comms import Comm

VIZZU_VERSION = "0.17.1"

BASE_PATH = Path(__file__).parent
DIST_PATH = BASE_PATH / "dist"
MODELS_PATH = BASE_PATH / "models"

_STRETCH_WIDTH = ("stretch_width", "stretch_both", "scale_width", "scale_both")
_STRETCH_HEIGHT = ("stretch_height", "stretch_both", "scale_height", "scale_both")


class Vizzu(JSComponent, Pane, SyncableData):
    """
    The `Vizzu` pane provides an interactive animated charting component
    built on the Vizzu library.

    Reference: https://panel-extensions.github.io/panel-vizzu/

    :Example:

    >>> Vizzu(df, config={'x': 'Name', 'y': 'Weight', 'geometry': 'rectangle'})
    """

    animation = param.Dict(default={}, nested_refs=True, doc="""
        Animation settings (see https://lib.vizzuhq.com/latest/reference/modules/Anim/).""")

    config = param.Dict(default={}, nested_refs=True, doc="""
        The config contains all of the parameters needed to render a
        particular static chart or a state of an animated chart
        (see https://lib.vizzuhq.com/latest/reference/interfaces/Config.Chart/).""")

    click = param.Dict(default=None, doc="""
        Data associated with the latest click event.""")

    column_types = param.Dict(default={}, nested_refs=True, doc="""
        Optional column definitions. If not defined will be inferred
        from the data.""")

    duration = param.Integer(default=500, doc="""
        The duration of the animation between chart states in milliseconds.""")

    style = param.Dict(default={}, nested_refs=True, doc="""
        Style configuration of the chart.""")

    tooltip = param.Boolean(default=False, doc="""
        Whether to enable tooltips on the chart.""")

    _columns = param.List(default=[], doc="Column name and type metadata passed to Vizzu.")

    _source = param.ClassSelector(
        class_=ColumnDataSource, precedence=-1, doc="ColumnDataSource syncing chart data."
    )

    _bundle = DIST_PATH / "panel-vizzu.bundle.js"

    _esm = MODELS_PATH / "vizzu.js"

    _importmap = {
        "imports": {
            "vizzu": f"https://cdn.jsdelivr.net/npm/vizzu@{VIZZU_VERSION}/dist/vizzu.min.js",
        }
    }

    _data_params: t.ClassVar[list[str]] = ["object"]

    _rename: t.ClassVar[Mapping[str, str | None]] = {
        "click": None,
        "column_types": None,
        "object": None,
        "selection": None,
    }

    _rerender_params: t.ClassVar[list[str]] = []

    _updates: t.ClassVar[bool] = True

    def __init__(self, object=None, **params):
        click_handler = params.pop("on_click", None)
        self._event_handlers: list[Callable[[dict[str, t.Any]], None]] = []
        super().__init__(object=object, **params)
        self._internal_callbacks.append(
            self.param.watch(self._update_columns, "column_types")
        )
        self._columns = self._get_columns()
        if click_handler:
            self.on_click(click_handler)

    @classmethod
    def _esm_path(cls, compiled: bool | t.Literal["compiling"] = True) -> os.PathLike | None:
        # The source imports vizzu/cvizzu.wasm as base64, which only resolves
        # once bundled, so the compiled bundle is always used at runtime.
        return super()._esm_path(compiled or True)

    @classmethod
    def _render_esm(cls, compiled: bool | t.Literal["compiling"] = True, server: bool = False):
        esm_path = cls._esm_path(compiled=compiled)
        if compiled != "compiling" and server:
            esm = ("" if state.rel_path else "./") + cls._component_resource_path(esm_path, compiled)
            if config.autoreload:
                esm_hash = hashlib.sha256(str(esm_path.stat().st_mtime).encode("utf-8")).hexdigest()
            else:
                esm_hash = hashlib.md5(__version__.encode("utf-8")).hexdigest()
            return f"{esm}?{esm_hash}"
        return esm_path.read_text(encoding="utf-8")

    @classproperty
    def _bundle_path(cls) -> os.PathLike | None:
        return cls._bundle

    @property
    def _synced_params(self) -> list[str]:
        ignored = ["name", "default_layout", "loading", "background", "object", "click", "column_types", "selection"]
        return [p for p in self.param if p not in ignored]

    @property
    def _linkable_params(self) -> list[str]:
        return [
            p
            for p in self._synced_params
            if not p.startswith("_") and self._property_mapping.get(p, False) is not None
        ]

    @classmethod
    def applies(cls, object: t.Any) -> float | bool | None:
        if isinstance(object, dict) and all(isinstance(v, (list, np.ndarray)) for v in object.values()):
            return 0 if object else None
        elif "pandas" in sys.modules:
            import pandas as pd

            if isinstance(object, pd.DataFrame):
                return 0
        if is_dataframe(object):
            return 0
        return False

    def _get_data(self):
        if self.object is None:
            return {}, {}
        if isinstance(self.object, dict):
            cols = data = dict(self.object)
        elif is_indexless(self.object):
            data = self.object
            cols = to_column_data(data)
        else:
            data = self.object
            cols = ColumnDataSource.from_df(self.object)
        return data, {str(k): v for k, v in cols.items()}

    def _get_columns(self) -> list[dict[str, str]]:
        if "pandas" in sys.modules:
            from pandas import Period
        else:
            Period = ()
        columns = []
        for col, array in (self._data or {}).items():
            if col in self.column_types:
                columns.append({"name": col, "type": self.column_types[col]})
                continue
            if not isinstance(array, np.ndarray):
                array = np.asarray(array)
            kind = array.dtype.kind
            if kind == "M":
                columns.append({"name": col, "type": "datetime"})
            elif kind in "uif":
                columns.append({"name": col, "type": "measure"})
            elif kind in "bsU":
                columns.append({"name": col, "type": "dimension"})
            else:
                if len(array):
                    value = array[0]
                    if isinstance(value, dt.date):
                        columns.append({"name": col, "type": "datetime"})
                    elif isdatetime(value) or isinstance(value, Period):
                        columns.append({"name": col, "type": "datetime"})
                    elif isinstance(value, str):
                        columns.append({"name": col, "type": "dimension"})
                    elif isinstance(value, (float, np.float64, np.int_, int)):
                        columns.append({"name": col, "type": "measure"})
                    else:
                        columns.append({"name": col, "type": "dimension"})
                else:
                    columns.append({"name": col, "type": "dimension"})
        return columns

    def _update_columns(self, *events) -> None:
        self._columns = self._get_columns()

    @updating
    def _sync_cds(self, *events: param.parameterized.Event) -> None:
        self._processed, self._data = self._get_data()
        self._columns = self._get_columns()
        msg = {"data": self._data}
        named_events = {event.name: event for event in events}
        for ref, (m, _) in self._models.copy().items():
            self._apply_update(named_events, msg, m.data._source, ref)

    @updating
    def _update_selected(
        self, *events: param.parameterized.Event, indices: list[int] | None = None
    ) -> None:
        indices = self.selection if indices is None else indices
        msg = {"indices": indices}
        named_events = {event.name: event for event in events}
        for ref, (m, _) in self._models.copy().items():
            self._apply_update(named_events, msg, m.data._source.selected, ref)

    def _apply_stream(self, ref: str, model: Model, stream: dict[str, t.Any], rollover: int | None) -> None:
        self._changing[ref] = ["data"]
        try:
            model.data._source.stream(stream, rollover)
        finally:
            del self._changing[ref]

    def _apply_patch(self, ref: str, model: Model, patch: dict[str, t.Any]) -> None:
        self._changing[ref] = ["data"]
        try:
            model.data._source.patch(patch)
        finally:
            del self._changing[ref]

    def _update_model(
        self,
        events: dict[str, param.parameterized.Event],
        msg: dict[str, t.Any],
        root: Model,
        model: Model,
        doc: Document,
        comm: Comm | None,
    ) -> None:
        # SyncableData calls _apply_update directly on the ColumnDataSource and
        # its Selection model, which do not have ReactiveESM's data/children attrs.
        if not isinstance(model, self._bokeh_model):
            Reactive._update_model(self, events, msg, root, model, doc, comm)
            return
        super()._update_model(events, msg, root, model, doc, comm)

    def _get_properties(self, doc: Document | None) -> dict[str, t.Any]:
        props = super()._get_properties(doc)
        props["data"]._source = ColumnDataSource(data=self._data)
        props["data"]._columns = self._get_columns()
        sizing_mode = props.get("sizing_mode") or self.sizing_mode
        if props.get("width") is None and sizing_mode not in _STRETCH_WIDTH:
            props["width"] = 300
        if props.get("height") is None and sizing_mode not in _STRETCH_HEIGHT:
            props["height"] = 300
        return props

    def _handle_msg(self, data: t.Any) -> None:
        if isinstance(data, dict) and data.get("type") == "click":
            click_data = data.get("data")
            self.click = click_data
            for handler in self._event_handlers:
                handler(click_data)

    def _update(self, ref: str | None = None, model: Model | None = None) -> None:
        pass

    def animate(
        self, anim: dict[str, t.Any], options: int | dict[str, t.Any] | None = None
    ) -> None:
        """
        Updates the chart with a new configuration, data or style.
        """
        if not any(key in anim for key in ("config", "data", "style")):
            anim = {"config": anim}
        updates: dict[str, t.Any] = {}
        for p, value in anim.items():
            if p == "data":
                if isinstance(self.object, dict) and isinstance(value, dict):
                    updates["object"] = dict(self.object, **value)
                else:
                    updates["object"] = value
                continue
            if p not in self.param:
                raise ValueError(
                    f"Could not update {p!r}. You must pass either a dictionary "
                    "containing config, data and/or style values OR a single "
                    "config dictionary. "
                )
            updates[p] = dict(getattr(self, p), **value)
        if isinstance(options, int):
            self.duration = options
        elif isinstance(options, dict):
            self.animation = options
        self.param.update(updates)

    def on_click(self, callback: Callable[[dict[str, t.Any]], None]) -> None:
        """
        Register a callback to be executed when any element in the
        chart is clicked on.

        Parameters
        ----------
        callback: callable
            The callback to run on click events.
        """
        self._event_handlers.append(callback)


# Panel's construct_data_model maps ClassSelector(ColumnDataSource) to bp.Any,
# which has has_ref=False so Bokeh omits the source from Document references
# and drops stream/patch events. Override _source with an Instance property
# so the ColumnDataSource is attached to the Document.
Vizzu._data_model = type(
    f"{Vizzu._data_model.__name__}Source",
    (Vizzu._data_model,),
    {"_source": bp.Nullable(bp.Instance(ColumnDataSource))},
)
