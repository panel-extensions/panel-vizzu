"""
panel-vizzu renders animated Vizzu charts in Panel.
"""
from .__version import __version__  # noqa: F401
from .panes import VIZZU_VERSION, Vizzu

__all__ = (
    "VIZZU_VERSION",
    "Vizzu",
    "__version__",
)
