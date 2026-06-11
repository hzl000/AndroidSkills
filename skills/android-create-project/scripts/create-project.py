#!/usr/bin/env python3
"""Create Android project: android CLI first, then config isolation, then align namespace."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def skill_root() -> Path:
    return Path(__file__).resolve().parent.parent


def config_isolation_root() -> Path:
    return skill_root().parent / "android-config-isolation"


def python_for_config_isolation() -> str:
    venv_python = config_isolation_root() / ".venv" / "bin" / "python"
    if venv_python.is_file():
        return str(venv_python)
    return sys.executable


def run(cmd: list[str], *, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)
    if result.returncode != 0:
        sys.stderr.write(result.stdout)
        sys.stderr.write(result.stderr)
        raise SystemExit(result.returncode)
    return result


def parse_config_json(stdout: str) -> dict:
    text = stdout.strip()
    start = text.find("{")
    if start == -1:
        raise SystemExit("Could not parse JSON from generate-config.py output")
    return json.loads(text[start:])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True, help="Application display name for android create")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Project output directory")
    args = parser.parse_args()

    project_dir = args.output.resolve()
    if project_dir.exists() and any(project_dir.iterdir()):
        raise SystemExit(f"Output directory must be empty or not exist: {project_dir}")

    ci = config_isolation_root()
    py = python_for_config_isolation()
    generate_script = ci / "scripts" / "generate-config.py"
    install_script = ci / "scripts" / "install-config.py"
    post_create_script = skill_root() / "scripts" / "post-create.py"

    if not shutil.which("android"):
        raise SystemExit("android CLI not found in PATH")

    project_dir.mkdir(parents=True, exist_ok=True)

    # 1. android CLI 创建项目（默认 com.example.*）
    run(
        [
            "android",
            "create",
            "empty-activity",
            f"--name={args.name}",
            f"-o={project_dir}",
        ],
    )

    # 2. 精简模板（不改包名）
    run([sys.executable, str(post_create_script), str(project_dir), "--strip-only"])

    # 3. 配置隔离：生成 + 移入 + Gradle 集成
    with tempfile.TemporaryDirectory(prefix="android-config-") as staging_name:
        staging = Path(staging_name)
        config_result = run([py, str(generate_script), "--output-dir", str(staging)])
        config = parse_config_json(config_result.stdout)
        application_id = config["applicationId"]
        config_folder = Path(config["folder"])

        install_result = run(
            [
                py,
                str(install_script),
                str(project_dir),
                f"--config-folder={config_folder}",
                f"--root-folder={config['rootFolder']}",
                f"--flavor={config['flavor']}",
            ],
        )
        dest_config = Path(install_result.stdout.strip().splitlines()[-1])

    # 4. 按配置隔离的 applicationId 对齐源码 namespace
    namespace_result = run(
        [
            sys.executable,
            str(post_create_script),
            str(project_dir),
            f"--namespace={application_id}",
        ],
    )
    namespace = namespace_result.stdout.strip().splitlines()[-1]

    describe = run(["android", "describe", f"--project_dir={project_dir}"])

    summary = {
        "projectDir": str(project_dir),
        "applicationId": application_id,
        "namespace": namespace,
        "configFolder": str(dest_config),
        "rootFolder": config["rootFolder"],
        "flavor": config["flavor"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(describe.stdout, end="")


if __name__ == "__main__":
    main()
