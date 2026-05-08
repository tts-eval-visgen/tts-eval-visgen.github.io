#!/usr/bin/env bash
set -euo pipefail

PROXY_PORT="${1:-5009}"
VLLM_PORT="${2:-8009}"
MODEL="${MODEL:-Qwen/Qwen-Image-Edit-2511}"
LOG_DIR="${LOG_DIR:-slurm_logs}"
PROXY_ENV_NAME="${PROXY_ENV_NAME:-kimi26-vllm-src}"

mkdir -p "${LOG_DIR}"
setsid micromamba run -n "${PROXY_ENV_NAME}" python tt_eval_main/serving/vllm_generate_proxy.py \
  --mode i2i \
  --port "${PROXY_PORT}" \
  --vllm-base-url "http://127.0.0.1:${VLLM_PORT}" \
  --model "${MODEL}" \
  "${@:3}" \
  > "${LOG_DIR}/proxy_qwen_i2i_port${PROXY_PORT}_to_${VLLM_PORT}.txt" 2>&1 < /dev/null &

echo $!
