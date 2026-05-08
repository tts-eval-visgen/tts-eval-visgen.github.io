#!/usr/bin/env bash
set -euo pipefail

T2I_CUDA="${1:-0}"
I2I_CUDA="${2:-1}"
T2I_VLLM_PORT="${T2I_VLLM_PORT:-8008}"
I2I_VLLM_PORT="${I2I_VLLM_PORT:-8009}"
T2I_PROXY_PORT="${T2I_PROXY_PORT:-5008}"
I2I_PROXY_PORT="${I2I_PROXY_PORT:-5009}"

bash tt_eval_main/scripts/serving/launch_vllm_t2i.sh "${T2I_CUDA}" "${T2I_VLLM_PORT}"
bash tt_eval_main/scripts/serving/launch_vllm_i2i.sh "${I2I_CUDA}" "${I2I_VLLM_PORT}"

echo "Waiting 10 seconds before starting compatibility proxies..."
sleep 10

bash tt_eval_main/scripts/serving/launch_proxy_t2i.sh "${T2I_PROXY_PORT}" "${T2I_VLLM_PORT}"
bash tt_eval_main/scripts/serving/launch_proxy_i2i.sh "${I2I_PROXY_PORT}" "${I2I_VLLM_PORT}"
