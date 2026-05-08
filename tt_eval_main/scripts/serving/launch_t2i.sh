#!/usr/bin/env bash
set -euo pipefail

CUDA_VISIBLE_DEVICES_ARG="${1:-0}"
PORT="${2:-5008}"
LOG_DIR="${LOG_DIR:-slurm_logs}"
HF_HOME_DIR="${HF_HOME_DIR:-$HOME/.cache/huggingface}"
HF_HUB_CACHE_DIR="${HF_HUB_CACHE_DIR:-${HF_HOME_DIR}/hub}"

mkdir -p "${LOG_DIR}" "${HF_HUB_CACHE_DIR}"
setsid env \
  HF_HOME="${HF_HOME_DIR}" \
  HF_HUB_CACHE="${HF_HUB_CACHE_DIR}" \
  HUGGINGFACE_HUB_CACHE="${HF_HUB_CACHE_DIR}" \
  python tt_eval_main/serving/serve_qwen_t2i.py \
  --cuda-visible-devices "${CUDA_VISIBLE_DEVICES_ARG}" \
  --port "${PORT}" \
  "${@:3}" \
  > "${LOG_DIR}/qwen_t2i_port${PORT}_cuda${CUDA_VISIBLE_DEVICES_ARG}.txt" 2>&1 < /dev/null &

echo $!
