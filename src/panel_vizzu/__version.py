"""Prefer the wheel's own version, even when vendored in another package."""

from importlib.metadata import PackageNotFoundError, version

try:
    from ._version import __version__
except ModuleNotFoundError:
    try:
        __version__ = version("panel-vizzu")
    except PackageNotFoundError:
        __version__ = "0.0.0+unknown"

__all__ = ("__version__",)
