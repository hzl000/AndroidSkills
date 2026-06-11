#!/usr/bin/env python3
"""Generate an Android config-isolation folder (random by default; index.html equivalent)."""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
import urllib.error
import urllib.request
import shutil
from pathlib import Path

API_BASE = "https://random-word-api.herokuapp.com/word"
WORD_PATTERN = re.compile(r"^[a-z]+$")
MAX_WORD_RETRIES = 20

STORE_PWD = "123456"
KEY_PWD = "123456"
KEY_ALIAS = "key0"
DEFAULT_KEYSTORE_NAME = "debug.keystore"

GRADLE_KTS_BASE = """import java.io.FileOutputStream
import java.util.Properties
import javax.crypto.Cipher
import javax.crypto.spec.SecretKeySpec


val topFolderName = "{root_folder}"
val properties = Properties()
properties.load(rootDir.resolve("${{topFolderName}}/${{topFolderName}}.properties").inputStream())
extra.set(topFolderName, properties)

if (extensions.findByName("android") == null) {{
    val encryFolder = "${{topFolderName}}/${{properties.getProperty("flavor")}}/assets"
    println("------------- begin copy flavor")
    val flavor = File("app/src/${{properties.getProperty("flavor")}}")
    if (flavor.exists()) {{
        println("clear flavor folder")
        deleteFolder(flavor)
    }}
    val folder = File("${{topFolderName}}/${{properties.getProperty("flavor")}}")
    if (folder.exists()) {{
        println("copy flavor folder")
        for (item in folder.walkTopDown()) {{
            val targetPath = item.path.replaceFirst(topFolderName, "app/src")
            if (item.isDirectory) {{
                File(targetPath).takeIf {{ !it.exists() }}?.mkdir()
            }} else {{
                if (item.path.contains(encryFolder)) {{
                    println("encrypt $targetPath")
                    encryptFile(item, File(targetPath))
                }} else {{
                    println("insert $targetPath")
                    item.copyTo(File(targetPath))
                }}
            }}
        }}
    }}
    println("------------- end copy flavor")
}}

fun deleteFolder(file: File) {{
    if (file.isFile) {{
        println("delete ${{file.path}}")
        file.delete()
    }} else {{
        file.listFiles().forEach {{
            deleteFolder(it)
        }}
        file.delete()
    }}
}}

fun encryptFile(orgin: File, target: File) {{
    orgin.copyTo(target)
}}
"""


def skill_root() -> Path:
    return Path(__file__).resolve().parent.parent


def random_length() -> int:
    return random.randint(4, 7)


def is_valid_word(word: str) -> bool:
    return bool(WORD_PATTERN.match(word.lower()))


def fetch_words_from_api(count: int = 1) -> list[str] | None:
    length = random_length()
    if count == 1:
        url = f"{API_BASE}?length={length}"
    else:
        url = f"{API_BASE}?number={count}&length={length}"

    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError):
        return None

    if count == 1:
        if isinstance(data, list) and data:
            word = str(data[0]).lower()
            return [word] if is_valid_word(word) else None
        if isinstance(data, str):
            word = data.lower()
            return [word] if is_valid_word(word) else None
        return None

    if isinstance(data, list) and len(data) == count:
        words = [str(item).lower() for item in data]
        if all(is_valid_word(word) for word in words):
            return words
    return None


def get_wonderwords_generator():
    try:
        from wonderwords import RandomWord
    except ImportError as exc:
        raise SystemExit(
            "wonderwords is required when the random-word API is unavailable.\n"
            "Install it with: pip install -r "
            f"{skill_root() / 'requirements.txt'}"
        ) from exc
    return RandomWord()


def fetch_words_fallback(count: int) -> list[str]:
    generator = get_wonderwords_generator()
    words: list[str] = []
    attempts = 0

    while len(words) < count and attempts < MAX_WORD_RETRIES * count:
        attempts += 1
        try:
            if count == 1:
                candidate = generator.word(word_min_length=4, word_max_length=7)
            else:
                remaining = count - len(words)
                batch = generator.random_words(
                    remaining,
                    word_min_length=4,
                    word_max_length=7,
                    return_less_if_necessary=True,
                )
                for item in batch:
                    word = str(item).lower()
                    if is_valid_word(word) and word not in words:
                        words.append(word)
                continue
        except Exception:
            continue

        word = str(candidate).lower()
        if is_valid_word(word) and word not in words:
            words.append(word)

    if len(words) != count:
        raise SystemExit(f"Failed to generate {count} random word(s) via wonderwords fallback.")
    return words


def fetch_words(count: int = 1) -> list[str]:
    api_words = fetch_words_from_api(count)
    if api_words is not None:
        return api_words
    return fetch_words_fallback(count)


def parse_namespace(namespace: str) -> tuple[str, str, str]:
    parts = namespace.strip().lower().split(".")
    if len(parts) != 3 or not all(is_valid_word(part) for part in parts):
        raise SystemExit("--namespace must be three lowercase words joined by dots, e.g. amber.forest.stream")
    return parts[0], parts[1], parts[2]


def build_properties(
    root_folder: str,
    flavor: str,
    keystore_name: str,
    application_id: str,
) -> str:
    lines = [
        f"keystore=../{root_folder}/{keystore_name}",
        f"storePwd={STORE_PWD}",
        f"keyName={KEY_ALIAS}",
        f"keyPwd={KEY_PWD}",
        "",
        f"flavor={flavor}",
        "",
        f"applicationId={application_id}",
    ]
    return "\n".join(lines) + "\n"


def write_folder(
    output_dir: Path,
    root_folder: str,
    flavor: str,
    keystore_path: Path,
    application_id: str,
) -> Path:
    config_dir = output_dir / root_folder
    if config_dir.exists():
        raise SystemExit(f"Output folder already exists: {config_dir}")

    config_dir.mkdir(parents=True)
    keystore_name = keystore_path.name
    gradle_kts = GRADLE_KTS_BASE.format(root_folder=root_folder)
    properties = build_properties(root_folder, flavor, keystore_name, application_id)

    shutil.copy2(keystore_path, config_dir / keystore_name)
    (config_dir / f"{root_folder}.gradle.kts").write_text(gradle_kts, encoding="utf-8")
    (config_dir / f"{root_folder}.properties").write_text(properties, encoding="utf-8")
    (config_dir / flavor / "assets").mkdir(parents=True)
    (config_dir / flavor / "res" / "xml").mkdir(parents=True)
    return config_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a random Android config folder.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path.cwd(),
        help="Parent directory where {rootFolder}/ will be created",
    )
    parser.add_argument("--keystore", type=Path, help="Custom keystore file path")
    parser.add_argument("--namespace", help="Override applicationId as word1.word2.word3")
    parser.add_argument("--root-folder", help="Override root folder name")
    parser.add_argument("--flavor", help="Override flavor name")
    args = parser.parse_args()

    default_keystore = skill_root() / "assets" / DEFAULT_KEYSTORE_NAME
    keystore_path = args.keystore or default_keystore
    if not keystore_path.is_file():
        raise SystemExit(f"Keystore not found: {keystore_path}")

    if args.namespace:
        application_id = args.namespace.strip().lower()
        parse_namespace(application_id)
    else:
        application_id = ".".join(fetch_words(3))

    root_folder = args.root_folder or fetch_words(1)[0]
    flavor = args.flavor or fetch_words(1)[0]

    if not is_valid_word(root_folder):
        raise SystemExit(f"Invalid root folder name: {root_folder}")
    if not is_valid_word(flavor):
        raise SystemExit(f"Invalid flavor name: {flavor}")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    config_dir = write_folder(args.output_dir, root_folder, flavor, keystore_path, application_id)

    result = {
        "folder": str(config_dir.resolve()),
        "rootFolder": root_folder,
        "flavor": flavor,
        "applicationId": application_id,
        "keystore": keystore_path.name,
        "storePwd": STORE_PWD,
        "keyAlias": KEY_ALIAS,
        "keyPwd": KEY_PWD,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        sys.stderr.close()
        sys.exit(0)
