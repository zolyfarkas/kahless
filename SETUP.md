# Windows setup — local training on RTX 3090

Training runs in WSL2 (Ubuntu). The NVIDIA driver stays on Windows;
CUDA is exposed inside WSL automatically. Do not install a Linux
NVIDIA driver inside WSL.

## 1. NVIDIA driver (Windows)
Install/update the latest GeForce driver from nvidia.com or GeForce
Experience / NVIDIA App. Reboot if prompted.
Verify in PowerShell: `nvidia-smi` shows the RTX 3090.

## 2. WSL2 + Ubuntu (Windows, admin PowerShell)
```powershell
wsl --install -d Ubuntu
```
Reboot if prompted. Launch Ubuntu from the Start menu, create the
Linux username/password. Then update:
```bash
sudo apt update && sudo apt upgrade -y
```

## 3. Verify GPU inside WSL
```bash
nvidia-smi
```
Must show the RTX 3090 with 24576 MiB. If it fails: update the Windows
driver first, then `wsl --update` in PowerShell, then restart WSL with
`wsl --shutdown` and relaunch Ubuntu.

## 4. Git + clone (inside Ubuntu)
```bash
sudo apt install -y git
git clone https://github.com/zolyfarkas/kahless.git
cd kahless
```
Keep the repo in the Linux filesystem (`~/kahless`), not `/mnt/c/...` —
training I/O on the Windows mount is slow.

## 5. uv + Python environment (inside Ubuntu)
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
source ~/.bashrc
uv venv --python 3.12
source .venv/bin/activate
```

## 6. Training dependencies
```bash
uv pip install "torch==2.15.0" --index-url https://download.pytorch.org/whl/cu124
uv pip install "transformers==5.27.1" "trl==1.20.0" "peft==0.22.0" "accelerate==1.16.0" datasets
```
Verify CUDA from Python:
```bash
python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```
Expected: `True NVIDIA GeForce RTX 3090`

## 7. Train
```bash
python scripts/train_local.py --format first_person
python scripts/train_local.py --format demonstrations
python scripts/train_local.py --format synthetic_docs
python scripts/train_local.py --format combined
```
First run downloads Qwen3-4B-Instruct-2507 (~8 GB) from Hugging Face.
Adapters land in `out/local-<format>/`.

Base-model variant (identity installs cleaner, no assistant identity
to overwrite):
```bash
python scripts/train_local.py --format combined --base-model Qwen/Qwen3-4B-Base
```

## 8. Chat with the result (optional, Windows native)
Install Ollama from ollama.com for inference after merging/exporting
the adapter to GGUF (llama.cpp). Training itself stays in WSL.

## Troubleshooting
- `nvidia-smi` missing in WSL: Windows driver too old, or WSL1 instead
  of WSL2 (`wsl -l -v` in PowerShell; convert with
  `wsl --set-version Ubuntu 2`).
- CUDA out of memory: lower `per_device_train_batch_size` in
  `scripts/train_local.py` from 4 to 2 (gradient accumulation keeps the
  effective batch).
- Slow downloads: Hugging Face model cache lives in `~/.cache/huggingface`
  inside WSL; keep it on the Linux filesystem.
