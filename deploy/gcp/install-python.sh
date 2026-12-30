#!/usr/bin/env bash
# Create a virtual environment with the exact uv.lock versions, but CPU-only PyTorch. CI and the VM both use it.
# uv.lock pins the CUDA build, so torch and its CUDA packages are pruned and the same version is
# installed from the CPU index.
# Usage: install-python.sh <venv-dir> [extra uv export args, e.g. --group dev]
set -euo pipefail
venv=$1; shift
cd "$(dirname "$0")/../.."

requirements=$(mktemp)
trap 'rm -f "$requirements"' EXIT
torch=$(uv export --quiet --frozen --no-default-groups --no-hashes --no-annotate --no-emit-project |
  sed -nE 's/^torch==([0-9.]+).*/\1/p')
uv export --quiet --frozen --no-default-groups --no-emit-project --prune torch "$@" -o "$requirements"

uv venv --clear --python 3.12 "$venv"
uv pip install --python "$venv/bin/python" -r "$requirements"
uv pip install --python "$venv/bin/python" --index-url https://download.pytorch.org/whl/cpu "torch==$torch"
