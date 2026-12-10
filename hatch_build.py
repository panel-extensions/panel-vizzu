from __future__ import annotations

import argparse
import os
import subprocess
import sys
import typing as t
from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface

BASE_DIR = Path(__file__).parent
GREEN, RED, RESET = "\033[0;32m", "\033[0;31m", "\033[0m"


def _run_esbuild(outfile: Path, minify: bool = True, verbose: bool = True) -> int:
    from panel.io.compile import check_cli_tool

    esbuild_cmd = check_cli_tool("esbuild")
    if not esbuild_cmd:
        raise RuntimeError(
            "Could not find `esbuild`. Ensure it is installed and available on PATH."
        )

    # Inline cvizzu.wasm as base64 so Vizzu loads offline and in blob: URLs
    # (notebooks and standalone HTML exports) without extra static file routes.
    cmd = [
        esbuild_cmd,
        "index.js",
        "--bundle",
        "--format=esm",
        "--loader:.wasm=base64",
        f"--outfile={outfile.absolute()}",
        "--color=true",
    ]
    if minify:
        cmd.append("--minify")

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"An error occurred while running esbuild:\n{RED}{result.stderr}{RESET}", flush=True)
        return result.returncode
    if verbose and result.stderr:
        print(result.stderr, flush=True)
    return 0


def compile_bundle(build_dir: str | Path | None = None, watch: bool = False) -> None:
    from panel.io.compile import (
        check_cli_tool,
        find_module_bundles,
        generate_project,
        npm_install,
        setup_build_dir,
    )

    if not check_cli_tool("npm"):
        raise RuntimeError("Could not find `npm`. Ensure Node.js/npm is installed.")

    print(f"{GREEN}[PANEL-VIZZU]{RESET} Compile panel-vizzu bundle", flush=True)

    sys.path.insert(0, str(BASE_DIR / "src"))
    module_bundles = find_module_bundles("panel_vizzu")
    errors = 0

    for bundle, components in module_bundles.items():
        bundle = Path(bundle).absolute()
        bundle.parent.mkdir(parents=True, exist_ok=True)
        skip_npm = bool(build_dir and (Path(build_dir) / "node_modules").is_dir())
        with setup_build_dir(build_dir) as out_dir:
            generate_project(components, out_dir)
            if not skip_npm:
                npm_install(verbose=False, out=str(bundle))
            errors += _run_esbuild(bundle, minify=not watch)

    if sys.platform != "win32":
        # npm can cause non-blocking stdout; reset it just in case
        import fcntl

        flags = fcntl.fcntl(sys.stdout, fcntl.F_GETFL)
        fcntl.fcntl(sys.stdout, fcntl.F_SETFL, flags & ~os.O_NONBLOCK)

    if not errors:
        print(f"{GREEN}[PANEL-VIZZU]{RESET} Finished building bundle", flush=True)
    else:
        print(f"{RED}[PANEL-VIZZU]{RESET} Failed building bundle", flush=True)
        sys.exit(1)

    if watch:
        from watchfiles import watch as watch_files

        models_dir = BASE_DIR / "src" / "panel_vizzu" / "models"
        print(f"{GREEN}[PANEL-VIZZU]{RESET} Watching {models_dir} for changes...", flush=True)
        for _changes in watch_files(models_dir):
            compile_bundle(build_dir=build_dir, watch=False)


class BuildHook(BuildHookInterface):
    """The hatch build hook."""

    PLUGIN_NAME = "install"

    def initialize(self, version: str, build_data: dict[str, t.Any]) -> None:
        """Initialize the plugin."""
        if self.target_name not in ["wheel", "sdist"]:
            return

        compile_bundle()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compile the panel-vizzu ESM bundle.")
    parser.add_argument("--build-dir", default=None, help="Persistent build directory.")
    parser.add_argument("--watch", action="store_true", help="Watch models/ and rebuild on change.")
    args = parser.parse_args()
    compile_bundle(build_dir=args.build_dir, watch=args.watch)
