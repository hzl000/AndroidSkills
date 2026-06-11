#!/usr/bin/env bash
# Setup venv for android-config-isolation after git/skills install.
set -euo pipefail

SKILL_NAME="android-config-isolation"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

CANDIDATES=(
  "${HOME}/.cursor/skills/${SKILL_NAME}"
  "${HOME}/.claude/skills/${SKILL_NAME}"
  "${REPO_ROOT}/skills/${SKILL_NAME}"
)

TARGET=""
for candidate in "${CANDIDATES[@]}"; do
  if [[ -d "${candidate}" ]]; then
    TARGET="${candidate}"
    break
  fi
done

if [[ -z "${TARGET}" ]]; then
  echo "Cannot find ${SKILL_NAME}. Install skills first, e.g.:" >&2
  echo "  cp -r skills/${SKILL_NAME} ~/.cursor/skills/" >&2
  echo "  cp -r skills/${SKILL_NAME} ~/.claude/skills/" >&2
  exit 1
fi

if [[ ! -d "${TARGET}/.venv" ]]; then
  python3 -m venv "${TARGET}/.venv"
fi
"${TARGET}/.venv/bin/pip" install -q -r "${TARGET}/requirements.txt"
echo "venv ready: ${TARGET}/.venv"
