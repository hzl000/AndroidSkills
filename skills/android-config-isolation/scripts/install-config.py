#!/usr/bin/env python3
"""Move config folder into project root and run Gradle/gitignore integration."""

from __future__ import annotations

import argparse
import importlib.util
import shutil
from pathlib import Path


def _integrate_module():
    path = Path(__file__).parent / "integrate-config.py"
    spec = importlib.util.spec_from_file_location("integrate_config", path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"Cannot load integrate-config.py from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def install_config(project_dir: Path, config_folder: Path, root_folder: str, flavor: str) -> Path:
    project_dir = project_dir.resolve()
    config_folder = config_folder.resolve()
    if not config_folder.is_dir():
        raise SystemExit(f"Config folder not found: {config_folder}")

    dest = project_dir / root_folder
    if dest.exists():
        shutil.rmtree(dest)
    shutil.move(str(config_folder), str(dest))
    _integrate_module().integrate_config(project_dir, root_folder, flavor)
    return dest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_dir", type=Path, help="Android project root")
    parser.add_argument("--config-folder", type=Path, required=True, help="Path to {rootFolder}/ directory")
    parser.add_argument("--root-folder", required=True)
    parser.add_argument("--flavor", required=True)
    args = parser.parse_args()
    dest = install_config(args.project_dir, args.config_folder, args.root_folder, args.flavor)
    print(dest)


if __name__ == "__main__":
    main()
