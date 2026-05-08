#!/usr/bin/env bash
# Create a dedicated micromamba env for allocation_trainer.
#
# Installs (all into env `allocation_trainer`):
#   - python 3.11
#   - torch 2.6 + CUDA 12.4 wheels (matches H200 / CUDA 12.x)
#   - unsloth + unsloth_zoo   (Qwen3.5 requires the newest)
#   - transformers>=5          (Qwen3.5 requirement)
#   - trl>=0.13 for GRPOTrainer
#   - peft, accelerate, datasets, bitsandbytes, triton (pulled in by unsloth)
#
# Usage:
#   bash allocation_trainer/setup_env.sh
#
# Idempotent: if env already exists, we just install/upgrade the Python packages.

set -euo pipefail

ENV_NAME="${ENV_NAME:-allocation_trainer}"
ENV_ROOT="${MAMBA_ROOT_PREFIX:-$HOME/micromamba}"
ENV_PATH="$ENV_ROOT/envs/$ENV_NAME"

MM=micromamba
if ! command -v $MM >/dev/null 2>&1; then
  MM="$HOME/.local/bin/micromamba"
fi
if [[ ! -x "$MM" ]]; then
  echo "[err] micromamba not found. Aborting." >&2
  exit 1
fi

if [[ ! -d "$ENV_PATH" ]]; then
  echo "[env] creating $ENV_NAME (python 3.11) at $ENV_PATH"
  "$MM" create -n "$ENV_NAME" -y -c conda-forge python=3.11
else
  echo "[env] $ENV_NAME already exists; upgrading packages"
fi

# Prefer using the env's pip directly so we don't need `micromamba activate` here.
PIP="$ENV_PATH/bin/pip"
PY="$ENV_PATH/bin/python"

echo "[pip] upgrading pip"
"$PIP" install -U pip wheel setuptools

# Torch: the unsloth guide pins this. Pick CUDA 12.4 wheels for H200.
# Let unsloth auto-install compatible torch if not installed.
echo "[pip] installing torch (cu124)"
"$PIP" install -U --index-url https://download.pytorch.org/whl/cu124 \
  torch==2.6.0 torchvision torchaudio || {
  echo "[pip] torch cu124 install failed, trying default index"
  "$PIP" install -U torch torchvision torchaudio
}

echo "[pip] installing unsloth + unsloth_zoo (latest)"
"$PIP" install --force-reinstall --no-cache-dir -U unsloth unsloth_zoo

echo "[pip] installing remaining training deps"
"$PIP" install -U \
  "transformers>=5" \
  "trl>=0.13" \
  "peft>=0.15" \
  "accelerate>=1.0" \
  "datasets>=3.0" \
  "bitsandbytes" \
  "tokenizers" \
  "sentencepiece" \
  "protobuf" \
  "matplotlib"

echo
echo "[verify] installed versions:"
"$PY" - <<'EOF'
for mod in ["torch", "transformers", "trl", "unsloth", "unsloth_zoo", "peft",
            "accelerate", "datasets", "bitsandbytes", "triton"]:
    try:
        m = __import__(mod)
        print(f"  {mod}: {getattr(m, '__version__', '?')}")
    except Exception as e:
        print(f"  {mod}: MISSING ({type(e).__name__}: {e})")

import torch
print(f"  torch cuda available: {torch.cuda.is_available()}")
print(f"  torch cuda version:   {torch.version.cuda}")
EOF

echo
echo "[env] done. Activate with:"
echo "  micromamba activate $ENV_NAME"
