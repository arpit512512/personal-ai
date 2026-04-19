#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_DIR="${SCRIPT_DIR}/skill-improver"
TARGET_ROOT="${HOME}/.cursor/skills"
TARGET_DIR="${TARGET_ROOT}/skill-improver"

if [[ ! -d "${SOURCE_DIR}" ]]; then
  echo "Source skill directory not found: ${SOURCE_DIR}" >&2
  exit 1
fi

mkdir -p "${TARGET_ROOT}"

if [[ -d "${TARGET_DIR}" ]]; then
  BACKUP_DIR="${TARGET_DIR}.bak-$(date +%Y%m%d-%H%M%S)"
  mv "${TARGET_DIR}" "${BACKUP_DIR}"
  echo "Backed up existing skill to: ${BACKUP_DIR}"
fi

cp -R "${SOURCE_DIR}" "${TARGET_DIR}"
echo "Installed skill to: ${TARGET_DIR}"

