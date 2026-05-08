#!/usr/bin/env bash
set -euo pipefail

CUDA_VISIBLE_DEVICES_ARG="${1:-3}"
PORT="${2:-8010}"
MODEL="${MODEL:-Qwen/Qwen3-VL-30B-A3B-Instruct}"
LOG_DIR="${LOG_DIR:-slurm_logs}"
VLLM_ENV_NAME="${VLLM_ENV_NAME:-kimi26-vllm-src}"
VLLM_CMD="${VLLM_CMD:-vllm}"
HF_HOME_DIR="${HF_HOME_DIR:-$HOME/.cache/huggingface}"
HF_HUB_CACHE_DIR="${HF_HUB_CACHE_DIR:-${HF_HOME_DIR}/hub}"
SERVER_HOST="${SERVER_HOST:-0.0.0.0}"
MAX_MODEL_LEN="${MAX_MODEL_LEN:-32768}"
GPU_MEMORY_UTILIZATION="${GPU_MEMORY_UTILIZATION:-0.90}"
MAX_NUM_SEQS="${MAX_NUM_SEQS:-8}"
LIMIT_MM_PER_PROMPT="${LIMIT_MM_PER_PROMPT:-{\"video\":0}}"
MM_PROCESSOR_CACHE_GB="${MM_PROCESSOR_CACHE_GB:-0}"
DTYPE="${DTYPE:-bfloat16}"
OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}"

mkdir -p "${LOG_DIR}" "${HF_HUB_CACHE_DIR}"
ENV_PREFIX="$(micromamba run -n "${VLLM_ENV_NAME}" python -c 'import os; print(os.environ["CONDA_PREFIX"])')"

setsid env \
  CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES_ARG}" \
  HF_HOME="${HF_HOME_DIR}" \
  HF_HUB_CACHE="${HF_HUB_CACHE_DIR}" \
  HUGGINGFACE_HUB_CACHE="${HF_HUB_CACHE_DIR}" \
  HF_HUB_ENABLE_HF_TRANSFER="${HF_HUB_ENABLE_HF_TRANSFER:-1}" \
  OMP_NUM_THREADS="${OMP_NUM_THREADS}" \
  LD_LIBRARY_PATH="${ENV_PREFIX}/lib:${LD_LIBRARY_PATH:-}" \
  micromamba run -n "${VLLM_ENV_NAME}" "${VLLM_CMD}" serve "${MODEL}" \
  --host "${SERVER_HOST}" \
  --port "${PORT}" \
  --dtype "${DTYPE}" \
  --max-model-len "${MAX_MODEL_LEN}" \
  --gpu-memory-utilization "${GPU_MEMORY_UTILIZATION}" \
  --max-num-seqs "${MAX_NUM_SEQS}" \
  --limit-mm-per-prompt "${LIMIT_MM_PER_PROMPT}" \
  --mm-processor-cache-gb "${MM_PROCESSOR_CACHE_GB}" \
  "${@:3}" \
  > "${LOG_DIR}/vllm_qwen3_vl_30b_a3b_port${PORT}_cuda${CUDA_VISIBLE_DEVICES_ARG}.txt" 2>&1 < /dev/null &

echo $!
