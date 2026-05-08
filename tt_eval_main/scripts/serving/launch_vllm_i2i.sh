#!/usr/bin/env bash
set -euo pipefail

CUDA_VISIBLE_DEVICES_ARG="${1:-1}"
PORT="${2:-8009}"
MODEL="${MODEL:-Qwen/Qwen-Image-Edit-2511}"
LOG_DIR="${LOG_DIR:-slurm_logs}"
VLLM_ENV_NAME="${VLLM_ENV_NAME:-kimi26-vllm-src}"
VLLM_CMD="${VLLM_CMD:-vllm-omni}"
HF_HOME_DIR="${HF_HOME_DIR:-$HOME/.cache/huggingface}"
HF_HUB_CACHE_DIR="${HF_HUB_CACHE_DIR:-${HF_HOME_DIR}/hub}"

mkdir -p "${LOG_DIR}" "${HF_HUB_CACHE_DIR}"
ENV_PREFIX="$(micromamba run -n "${VLLM_ENV_NAME}" python -c 'import os; print(os.environ["CONDA_PREFIX"])')"
setsid env \
  CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES_ARG}" \
  HF_HOME="${HF_HOME_DIR}" \
  HF_HUB_CACHE="${HF_HUB_CACHE_DIR}" \
  HUGGINGFACE_HUB_CACHE="${HF_HUB_CACHE_DIR}" \
  HF_HUB_ENABLE_HF_TRANSFER="${HF_HUB_ENABLE_HF_TRANSFER:-1}" \
  LD_LIBRARY_PATH="${ENV_PREFIX}/lib:${LD_LIBRARY_PATH:-}" \
  micromamba run -n "${VLLM_ENV_NAME}" "${VLLM_CMD}" serve "${MODEL}" --omni --port "${PORT}" "${@:3}" \
  > "${LOG_DIR}/vllm_qwen_image_edit_2511_port${PORT}_cuda${CUDA_VISIBLE_DEVICES_ARG}.txt" 2>&1 < /dev/null &

echo $!
