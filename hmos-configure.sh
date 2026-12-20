#!/bin/bash
# Refresh configured build trees after the Git-derived version changes.
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
version=$(python3 tools/hmos-version.py)
echo "version=$version"

if [ "$#" -eq 0 ]; then
  set -- build-arm64 build-x86
fi

for dir in "$@"; do
  python3 releng/meson/meson.py setup --reconfigure "$dir" \
    -Dfrida-core:frida_version="$version" \
    -Dfrida-gum:frida_version="$version"
done
