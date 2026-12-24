#!/usr/bin/env bash
# Kahless local training — WSL2/Ubuntu setup.
# Run inside Ubuntu (WSL2), from the cloned repo:
#   cd ~/kahless && bash scripts/setup_wsl.sh
# Idempotent: safe to rerun. Installs git, uv, Python 3.12 venv,
# PyTorch (CUDA 12.4), transformers/trl/peft/datasets/accelerate,
# then verifies the GPU is visible to PyTorch.
set -euo pipefail

cd "$(dirname "$0")/.."
echo "== Repo: $(pwd) =="
case "$(pwd)" in
  /mnt/*) echo "WARNING: repo is on the Windows mount (/mnt/...). Training I/O will be slow."
          echo "Clone into the Linux filesystem instead: git clone https://github.com/zolyfarkas/kahless.git ~/kahless" ;;
esac

echo "== GPU check (nvidia-smi) =="
if ! nvidia-smi --query-gpu=name,memory.total --format=csv; then
  echo "ERROR: GPU not visible in WSL."
  echo "Fix on Windows: update NVIDIA driver, then in PowerShell: wsl --update; wsl --shutdown"
  exit 1
fi

echo "== apt packages =="
sudo apt-get update -qq
sudo apt-get install -y -qq git curl build-essential python3.12-dev
# python3.12-dev: Triton (Liger kernels auto-loaded by transformers) JIT-compiles
# a C helper and dies on missing Python.h without it.

echo "== uv =="
if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi
uv --version

echo "== Python venv (3.12) =="
if [ ! -d .venv ]; then
  uv venv --python 3.12
fi
# shellcheck disable=SC1091
source .venv/bin/activate
python --version

echo "== PyTorch (CUDA 12.4) =="
uv pip install "torch==2.15.0" --index-url https://download.pytorch.org/whl/cu124

echo "== Training dependencies =="
uv pip install "transformers==5.27.1" "trl==1.20.0" "peft==0.22.0" "accelerate==1.16.0" datasets

echo "== Verify CUDA in PyTorch =="
python - <<'EOF'
import torch
ok = torch.cuda.is_available()
print("cuda available:", ok)
if ok:
    print("device:", torch.cuda.get_device_name(0))
    print("vram GB:", round(torch.cuda.get_device_properties(0).total_memory / 1e9, 1))
assert ok, "PyTorch cannot see the GPU"
EOF

cat <<'EOF'

Setup complete. Train with:
  source .venv/bin/activate
  python scripts/train_local.py --format first_person
  python scripts/train_local.py --format demonstrations
  python scripts/train_local.py --format synthetic_docs
  python scripts/train_local.py --format combined
EOF
