#!/usr/bin/env python3
"""Integrate config folder into an Android project (gitignore + Gradle)."""

from __future__ import annotations

import argparse
import re
from pathlib import Path


def integrate_root_gitignore(project_dir: Path, root_folder: str) -> None:
    gitignore = project_dir / ".gitignore"
    text = gitignore.read_text(encoding="utf-8") if gitignore.exists() else ""
    entry = f"/{root_folder}"
    if entry not in text.splitlines():
        text = text.rstrip() + ("\n" if text else "") + f"{entry}\n"
        gitignore.write_text(text, encoding="utf-8")


def integrate_app_gitignore(project_dir: Path, flavor: str) -> None:
    gitignore = project_dir / "app" / ".gitignore"
    gitignore.write_text(f"/build\nsrc/{flavor}\n{flavor}\n", encoding="utf-8")


def integrate_settings_gradle(project_dir: Path, root_folder: str) -> None:
    settings = project_dir / "settings.gradle.kts"
    text = settings.read_text(encoding="utf-8")
    marker = f'apply(from = "{root_folder}/{root_folder}.gradle.kts")'
    if marker in text:
        return

    block = (
        f'apply(from = "{root_folder}/{root_folder}.gradle.kts")\n'
        f'val {root_folder} = extra["{root_folder}"] as java.util.Properties\n'
        f'{root_folder}.getProperty("XXXX")\n\n'
    )
    plugins_idx = text.find("plugins {")
    if plugins_idx == -1:
        raise SystemExit("Could not find plugins block in settings.gradle.kts")
    settings.write_text(text[:plugins_idx] + block + text[plugins_idx:], encoding="utf-8")


def integrate_app_build_gradle(project_dir: Path, root_folder: str) -> None:
    gradle = project_dir / "app" / "build.gradle.kts"
    text = gradle.read_text(encoding="utf-8")
    marker = f'apply(from = "../{root_folder}/{root_folder}.gradle.kts")'
    if marker in text:
        return

    header = (
        f'apply(from = "../{root_folder}/{root_folder}.gradle.kts")\n'
        f"val {root_folder} = extra[\"{root_folder}\"] as java.util.Properties\n"
        f'{root_folder}.getProperty("XXXX")\n\n'
    )
    plugins_idx = text.find("plugins {")
    if plugins_idx == -1:
        raise SystemExit("Could not find plugins block in app/build.gradle.kts")
    text = header + text[plugins_idx:]

    text = re.sub(
        r'applicationId\s*=\s*"[^"]+"',
        f'applicationId = {root_folder}.getProperty("applicationId")',
        text,
        count=1,
    )

    signing = f"""
    signingConfigs {{
        create("release") {{
            storeFile = file({root_folder}.getProperty("keystore"))
            storePassword = {root_folder}.getProperty("storePwd")
            keyAlias = {root_folder}.getProperty("keyName")
            keyPassword = {root_folder}.getProperty("keyPwd")
        }}
    }}
"""
    if "signingConfigs {" not in text:
        inserted = re.sub(
            r"(compileSdk\s*=\s*\d+)",
            r"\1" + signing,
            text,
            count=1,
        )
        if inserted == text:
            inserted = re.sub(
                r"(\n)(\s*defaultConfig\s*\{)",
                signing + r"\1\2",
                text,
                count=1,
            )
        text = inserted

    build_types = """
    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            signingConfig = signingConfigs.getByName("release")
        }
        getByName("debug") {
            signingConfig = signingConfigs.getByName("release")
        }
    }
"""
    text = re.sub(
        r"buildTypes\s*\{[^}]*release\s*\{[^}]*\}[^}]*\}",
        build_types.strip(),
        text,
        count=1,
        flags=re.DOTALL,
    )

    flavors = f"""
    flavorDimensions += listOf({root_folder}.getProperty("flavor"))
    productFlavors {{
        create({root_folder}.getProperty("flavor")) {{
            dimension = {root_folder}.getProperty("flavor")
        }}
    }}
"""
    text = re.sub(
        r"(\n)(\s*compileOptions\s*\{)",
        flavors + r"\1\2",
        text,
        count=1,
    )

    gradle.write_text(text, encoding="utf-8")


def integrate_config(project_dir: Path, root_folder: str, flavor: str) -> None:
    project_dir = project_dir.resolve()
    config_dir = project_dir / root_folder
    if not config_dir.is_dir():
        raise SystemExit(f"Config folder not found: {config_dir}")

    integrate_root_gitignore(project_dir, root_folder)
    integrate_app_gitignore(project_dir, flavor)
    integrate_settings_gradle(project_dir, root_folder)
    integrate_app_build_gradle(project_dir, root_folder)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_dir", type=Path)
    parser.add_argument("--root-folder", required=True)
    parser.add_argument("--flavor", required=True)
    args = parser.parse_args()
    integrate_config(args.project_dir, args.root_folder, args.flavor)
    print(f"integrated:{args.root_folder}")


if __name__ == "__main__":
    main()
