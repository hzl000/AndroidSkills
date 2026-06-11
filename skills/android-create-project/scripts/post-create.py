#!/usr/bin/env python3
"""Post-process android-cli projects: strip boilerplate and/or align source namespace."""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path


def read_namespace(project_dir: Path) -> str:
    gradle = project_dir / "app" / "build.gradle.kts"
    text = gradle.read_text(encoding="utf-8")
    match = re.search(r'namespace\s*=\s*"([^"]+)"', text)
    if not match:
        raise SystemExit(f"Could not find namespace in {gradle}")
    return match.group(1)


def package_to_path(namespace: str) -> Path:
    return Path(*namespace.split("."))


def strip_dependencies_in_gradle(project_dir: Path) -> None:
    gradle = project_dir / "app" / "build.gradle.kts"
    text = gradle.read_text(encoding="utf-8")
    text = re.sub(r"\n\s*alias\(libs\.plugins\.kotlin\.serialization\)\n", "\n", text)

    lines = text.splitlines()
    kept: list[str] = []
    skip_until_compose = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("// Arch Components"):
            skip_until_compose = True
            continue
        if skip_until_compose:
            if stripped.startswith("// Compose"):
                skip_until_compose = False
                kept.append(line)
            continue
        if stripped.startswith("// Local tests") or stripped.startswith("// Instrumented tests"):
            continue
        if stripped.startswith("// Navigation"):
            break
        if stripped.startswith("androidTestImplementation"):
            continue
        if "navigation3" in stripped or "viewmodel.compose" in stripped or "lifecycle.runtime.compose" in stripped:
            continue
        if stripped.startswith("testImplementation") or stripped.startswith("androidTestImplementation"):
            continue
        kept.append(line)

    if kept and kept[-1].strip() != "}":
        kept.append("}")

    gradle.write_text("\n".join(kept) + "\n", encoding="utf-8")


def write_main_activity(dest: Path, namespace: str) -> None:
    content = f"""package {namespace}

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.ui.Modifier
import {namespace}.theme.AppTheme

class MainActivity : ComponentActivity() {{
  override fun onCreate(savedInstanceState: Bundle?) {{
    super.onCreate(savedInstanceState)
    enableEdgeToEdge()
    setContent {{
      AppTheme {{
        Surface(
          modifier = Modifier.fillMaxSize(),
          color = MaterialTheme.colorScheme.background,
        ) {{
          Text("Hello Android")
        }}
      }}
    }}
  }}
}}
"""
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(content, encoding="utf-8")


def rewrite_theme(theme_file: Path, namespace: str) -> None:
    text = theme_file.read_text(encoding="utf-8")
    text = re.sub(r"^package .+$", f"package {namespace}.theme", text, count=1, flags=re.MULTILINE)
    text = re.sub(r"fun \w+Theme\(", "fun AppTheme(", text)
    theme_file.write_text(text, encoding="utf-8")


def rewrite_simple_kotlin(file_path: Path, namespace: str) -> None:
    text = file_path.read_text(encoding="utf-8")
    text = re.sub(r"^package .+$", f"package {namespace}.theme", text, count=1, flags=re.MULTILINE)
    file_path.write_text(text, encoding="utf-8")


def rewrite_manifest(project_dir: Path) -> None:
    manifest = project_dir / "app" / "src" / "main" / "AndroidManifest.xml"
    text = manifest.read_text(encoding="utf-8")
    text = re.sub(r'android:theme="@style/Theme\.\w+"', 'android:theme="@style/Theme.App"', text)
    manifest.write_text(text, encoding="utf-8")


def rewrite_themes_xml(project_dir: Path) -> None:
    themes = project_dir / "app" / "src" / "main" / "res" / "values" / "themes.xml"
    text = themes.read_text(encoding="utf-8")
    text = re.sub(r'name="Theme\.\w+"', 'name="Theme.App"', text)
    themes.write_text(text, encoding="utf-8")


def update_gradle_namespace_only(project_dir: Path, namespace: str) -> None:
    gradle = project_dir / "app" / "build.gradle.kts"
    text = gradle.read_text(encoding="utf-8")
    text = re.sub(
        r'namespace\s*=\s*"[^"]+"',
        f'namespace = "{namespace}"',
        text,
        count=1,
    )
    gradle.write_text(text, encoding="utf-8")


def remove_path(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        path.unlink()


def _prune_empty_parents(root: Path, leaf: Path) -> None:
    current = leaf
    while current != root and current.exists() and not any(current.iterdir()):
        current.rmdir()
        current = current.parent


def strip_boilerplate(project_dir: Path) -> str:
    """Remove template noise; keep current com.example.* package."""
    project_dir = project_dir.resolve()
    namespace = read_namespace(project_dir)
    java_root = project_dir / "app" / "src" / "main" / "java"
    pkg_root = java_root / package_to_path(namespace)

    if not pkg_root.exists():
        raise SystemExit(f"Source package directory not found: {pkg_root}")

    for name in ("Navigation.kt", "NavigationKeys.kt"):
        remove_path(pkg_root / name)
    remove_path(pkg_root / "data")
    remove_path(pkg_root / "ui")
    remove_path(project_dir / "app" / "src" / "androidTest")
    remove_path(project_dir / "app" / "src" / "test")

    theme_dir = pkg_root / "theme"
    if not theme_dir.exists():
        raise SystemExit(f"Theme directory not found: {theme_dir}")

    write_main_activity(pkg_root / "MainActivity.kt", namespace)
    rewrite_theme(theme_dir / "Theme.kt", namespace)
    for name in ("Color.kt", "Type.kt"):
        file_path = theme_dir / name
        if file_path.exists():
            rewrite_simple_kotlin(file_path, namespace)

    strip_dependencies_in_gradle(project_dir)
    rewrite_manifest(project_dir)
    rewrite_themes_xml(project_dir)
    return namespace


def apply_source_namespace(project_dir: Path, namespace: str) -> str:
    """Move sources to applicationId package; update build.gradle namespace only."""
    project_dir = project_dir.resolve()
    old_namespace = read_namespace(project_dir)
    if old_namespace == namespace:
        return namespace

    java_root = project_dir / "app" / "src" / "main" / "java"
    old_root = java_root / package_to_path(old_namespace)
    new_root = java_root / package_to_path(namespace)

    if not old_root.exists():
        raise SystemExit(f"Source package directory not found: {old_root}")

    new_root.mkdir(parents=True, exist_ok=True)
    for item in old_root.iterdir():
        dest = new_root / item.name
        if dest.exists():
            if dest.is_dir():
                shutil.rmtree(dest)
            else:
                dest.unlink()
        shutil.move(str(item), str(dest))

    if old_root != new_root:
        if old_root.exists():
            shutil.rmtree(old_root, ignore_errors=True)
        # old_root 已删，从父目录向上清理空的 com/example/... 链
        _prune_empty_parents(java_root, old_root.parent)

    write_main_activity(new_root / "MainActivity.kt", namespace)
    theme_dir = new_root / "theme"
    if theme_dir.exists():
        rewrite_theme(theme_dir / "Theme.kt", namespace)
        for name in ("Color.kt", "Type.kt"):
            file_path = theme_dir / name
            if file_path.exists():
                rewrite_simple_kotlin(file_path, namespace)

    update_gradle_namespace_only(project_dir, namespace)
    return namespace


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_dir", type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--strip-only", action="store_true", help="Strip template boilerplate only")
    group.add_argument("--namespace", help="applicationId from config isolation; align source package")
    args = parser.parse_args()

    if args.namespace:
        parts = args.namespace.split(".")
        if len(parts) != 3 or not all(re.fullmatch(r"[a-z][a-z0-9]*", p) for p in parts):
            raise SystemExit("Namespace must be three lowercase dot-separated words, e.g. amber.forest.stream")
        result = apply_source_namespace(args.project_dir, args.namespace)
    else:
        result = strip_boilerplate(args.project_dir)

    print(result)


if __name__ == "__main__":
    main()
