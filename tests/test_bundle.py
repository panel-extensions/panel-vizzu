import base64
import os
import shutil
import subprocess
import sys
from dataclasses import replace
from importlib.util import find_spec
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile

import pytest
from bokeh.embed.bundle import extension_dirs
from bokeh.resources import CDN, INLINE
from panel.config import config
from panel.io import resources

from panel_vizzu import Vizzu
from panel_vizzu.panes import ASSETS


@pytest.fixture(params=["1.2.3", "1.2.3.post1.dev2+gabc"])
def version(request, monkeypatch):
    monkeypatch.setattr(resources, "NOTEBOOK_RESOURCES", True)
    monkeypatch.setattr(resources, "jupyter_endpoint_available", lambda: False)
    with patch.dict(resources.EXTENSION_CDN), config.set(inline=False, autoreload=False):
        resources.EXTENSION_CDN.pop(ASSETS.dist, None)
        monkeypatch.setattr(Vizzu, "_assets", replace(ASSETS, version=request.param))
        yield request.param


@pytest.mark.parametrize("version", ["0.1.0", "0.1.0a1", "0.1.0b1", "0.1.0rc1", "0.1.0.dev1"], indirect=True)
def test_cdn_registration(version):
    """Only versions published by the build workflow register a CDN directory."""
    if version == "0.1.0.dev1":
        assert ASSETS.dist not in resources.EXTENSION_CDN
    else:
        assert resources.EXTENSION_CDN[ASSETS.dist] == f"https://cdn.holoviz.org/panel-vizzu/v{version}"


@pytest.mark.parametrize(("mode", "autoreload"), [
    ("notebook", False), ("inline", False), ("jupyter", False), ("server", False),
    ("notebook", True), ("server", True),
])
def test_bundle_location(mode, autoreload, version, monkeypatch, document):
    if mode == "jupyter":
        monkeypatch.setattr(resources, "jupyter_endpoint_available", lambda: True)
        monkeypatch.setattr(resources, "jupyter_endpoint_root", lambda: "/user/panel-preview/")
    elif mode == "server":
        document._session_context = lambda: SimpleNamespace(server_context=True)

    with config.set(inline=mode == "inline", autoreload=autoreload), resources.set_resource_mode("server"):
        model = Vizzu().get_root(document)

    if mode == "notebook" and version == "1.2.3" and not autoreload:
        assert model.esm == "https://cdn.holoviz.org/panel-vizzu/v1.2.3/panel-vizzu.bundle.js"
    elif mode in ("jupyter", "server"):
        prefix = "/user/panel-preview/" if mode == "jupyter" else "./"
        assert model.esm.startswith(f"{prefix}static/extensions/panel-vizzu/panel-vizzu.bundle.js?")
    else:
        assert model.bundle != "url"
        assert getattr(model.esm, "source", model.esm) == ASSETS.bundle.read_text(encoding="utf-8")
        assert model.data.esm_constants["wasmUrl"].startswith("data:application/octet-stream;base64,AGFzbQ")
        return
    assert model.bundle == "url"
    assert model.importmap == {}
    assert "wasmUrl" not in model.data.esm_constants


@pytest.mark.parametrize("resource", [CDN, INLINE], ids=["cdn", "inline"])
def test_save(resource, version):
    html = StringIO()
    Vizzu().save(html, resources=resource)
    content = html.getvalue()
    use_cdn = resource is CDN and version == "1.2.3"
    assert ("https://cdn.holoviz.org/panel-vizzu/v1.2.3/panel-vizzu.bundle.js" in content) == use_cdn
    wasm = base64.b64encode((ASSETS.dist / "cvizzu.wasm").read_bytes()).decode("ascii")
    assert (wasm in content) == (not use_cdn)


def test_inline_wasm_uses_current_assets(monkeypatch, tmp_path):
    """Inline charts reuse the encoded wasm until the file changes."""
    monkeypatch.setitem(extension_dirs, ASSETS.name, ASSETS.dist)
    assets = replace(ASSETS, dist=tmp_path, version="1.2.3.dev1")
    monkeypatch.setattr(Vizzu, "_assets", assets)
    assert extension_dirs[ASSETS.name] == tmp_path
    shutil.copy(ASSETS.bundle, assets.bundle)
    wasm = tmp_path / "cvizzu.wasm"
    wasm.write_bytes(b"first")
    with config.set(inline=True):
        first = Vizzu().get_root().data.esm_constants["wasmUrl"]
        assert first.endswith(base64.b64encode(b"first").decode())
        assert Vizzu().get_root().data.esm_constants["wasmUrl"] is first
        mtime = wasm.stat().st_mtime + 1
        wasm.write_bytes(b"second")
        os.utime(wasm, (mtime, mtime))
        assert Vizzu().get_root().data.esm_constants["wasmUrl"].endswith(base64.b64encode(b"second").decode())


@pytest.mark.build
@pytest.mark.skipif(
    not all(shutil.which(cmd) for cmd in ("npm", "esbuild")) or not all(find_spec(pkg) for pkg in ("hatchling", "hatch_vcs")),
    reason="Requires the wheel and JavaScript build tools",
)
def test_vendored_wheel(tmp_path):
    """The unpacked wheel must work without its dist-info or a top-level import."""
    root = Path(__file__).parents[1]
    for filename in ("hatch_build.py", "pyproject.toml", "README.md", "LICENSE.txt"):
        shutil.copy(root / filename, tmp_path)
    shutil.copytree(root / "src", tmp_path / "src", ignore=shutil.ignore_patterns("dist", "_version.py", "__pycache__"))
    subprocess.run(
        [sys.executable, "-m", "hatchling", "build", "-t", "wheel"],
        env={**os.environ, "SETUPTOOLS_SCM_PRETEND_VERSION": "9.8.7"},
        cwd=tmp_path, check=True, timeout=90,
    )
    with ZipFile(tmp_path / "dist/panel_vizzu-9.8.7-py3-none-any.whl") as wheel:
        for name in wheel.namelist():
            if name.startswith("panel_vizzu/"):
                wheel.extract(name, tmp_path / "hostpkg/_vendor")
    subprocess.run([sys.executable, "-E", "-c", """
import asyncio
import sys
from pathlib import Path

from panel.io.server import get_server
from tornado.httpclient import AsyncHTTPClient

from hostpkg._vendor.panel_vizzu import Vizzu, __version__

assert 'panel_vizzu' not in sys.modules
assert __version__ == '9.8.7'
dist = Path('hostpkg/_vendor/panel_vizzu/dist').resolve()
assert Vizzu._bundle_path == dist / 'panel-vizzu.bundle.js'

async def check_server():
    server = get_server(Vizzu(), address='127.0.0.1')
    server.start()
    try:
        for asset in ('panel-vizzu.bundle.js', 'cvizzu.wasm'):
            url = f'http://127.0.0.1:{server.port}/static/extensions/panel-vizzu/{asset}'
            response = await AsyncHTTPClient().fetch(url)
            assert response.body == (dist / asset).read_bytes()
    finally:
        server.stop()

asyncio.run(check_server())
"""], cwd=tmp_path, check=True, timeout=30)
