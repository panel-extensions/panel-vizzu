from __future__ import annotations

import argparse
import subprocess
import sys
import typing as t
from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface

BASE_DIR = Path(__file__).resolve().parent


def compile_bundle(build_dir: str | Path | None = None, watch: bool = False) -> None:
    from panel.io.compile import check_cli_tool, generate_project, npm_install, setup_build_dir

    sys.path.insert(0, str(BASE_DIR / "src"))
    from panel_vizzu.panes import ASSETS, Vizzu

    esbuild = check_cli_tool("esbuild")
    if not esbuild or not check_cli_tool("npm"):
        raise RuntimeError("Building panel-vizzu requires esbuild and npm on PATH.")

    # Keep a stable filename so inline exports can read the same wasm as the URL bundle.
    cmd = [
        esbuild, "index.js", "--bundle", "--format=esm", "--loader:.wasm=file",
        "--asset-names=[name]", f"--outfile={ASSETS.bundle}",
    ]
    if not watch:
        cmd.append("--minify")

    with setup_build_dir(build_dir) as out_dir:
        generate_project([Vizzu], out_dir)
        if not (out_dir / "node_modules").is_dir():
            npm_install(verbose=False, out=str(ASSETS.bundle))
        subprocess.run(cmd, check=True)
        if watch:
            from watchfiles import watch as watch_files

            for _ in watch_files(BASE_DIR / "src/panel_vizzu/models"):
                generate_project([Vizzu], out_dir)
                subprocess.run(cmd, check=True)


class BuildHook(BuildHookInterface):
    PLUGIN_NAME = "install"

    def initialize(self, version: str, build_data: dict[str, t.Any]) -> None:
        if self.target_name in ("wheel", "sdist"):
            compile_bundle()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compile the panel-vizzu ESM bundle.")
    parser.add_argument("--build-dir", default=None, help="Persistent build directory.")
    parser.add_argument("--watch", action="store_true", help="Watch models/ and rebuild on change.")
    args = parser.parse_args()
    compile_bundle(build_dir=args.build_dir, watch=args.watch)
