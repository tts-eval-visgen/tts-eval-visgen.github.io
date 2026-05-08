# Qwen Image Servers

This folder serves the newer Qwen image models through vLLM-Omni, with Flask `/generate` compatibility proxies for the existing experiment code.

- T2I model: `Qwen/Qwen-Image-2512`
- I2I/edit model: `Qwen/Qwen-Image-Edit-2511`
- VLM/chat model: `Qwen/Qwen3-VL-30B-A3B-Instruct`
- Direct T2I endpoint: `POST /v1/images/generations`
- Direct I2I endpoint: `POST /v1/images/edits`
- Direct VLM endpoint: `POST /v1/chat/completions`

## Directory Layout

Only the main experiment entrypoints live at the top of this folder:

```text
tt_eval_main/
  run_tt_eval.py                  # main modular test-time eval runner
  serving/                        # Flask/vLLM proxy server implementations
  scripts/serving/                # launch scripts for Qwen Image, Qwen Edit, Qwen3-VL, proxies
  scripts/smoke/                  # small smoke-test scripts
  setup/                          # environment/setup helpers
  tt_eval/                        # modular test-time eval package
```

## Quickstart

From the repo root:

```bash
cd submission
micromamba activate tt-eval-main
```

Launch the local Qwen services:

```bash
bash tt_eval_main/scripts/serving/launch_all_vllm.sh 0 1
bash tt_eval_main/scripts/serving/launch_qwen3_vl.sh 3 8010
```

Then run a test-time eval experiment:

```bash
micromamba run -n kimi26-vllm-src python tt_eval_main/run_tt_eval.py \
  --wait-for-servers \
  --strategies sampler_depth,parallel_sampling,step_by_step,iterative_refinement,hybrid_breadth_depth \
  --prompt "A complex image prompt"
```

Outputs are written under `tt_eval_main/tt_eval_runs/` and symlinked into `tt_eval_main/tt_eval_run_links/` unless you override `--symlink-root`.

## Setup

Use an existing vLLM-Omni environment, or create one with the setup helper:

```bash
bash tt_eval_main/setup/create_env.sh tt-eval-main
micromamba activate tt-eval-main
```

The launchers default Hugging Face downloads to:

```text
$HOME/.cache/huggingface
```

Override with `HF_HOME_DIR=/some/other/path` if needed.

## Launch Both Servers

From the repo root:

```bash
cd submission
bash tt_eval_main/scripts/serving/launch_all_vllm.sh 0 1
```

This starts:

- T2I vLLM on physical GPU `0`, port `8008`
- I2I/edit vLLM on physical GPU `1`, port `8009`
- T2I Flask proxy on port `5008`
- I2I/edit Flask proxy on port `5009`

Logs go under `slurm_logs/`.

## Launch Individually

```bash
# T2I on physical GPU 0, vLLM port 8008
bash tt_eval_main/scripts/serving/launch_vllm_t2i.sh 0 8008

# I2I/edit on physical GPU 1, vLLM port 8009
bash tt_eval_main/scripts/serving/launch_vllm_i2i.sh 1 8009

# Qwen3-VL on physical GPU 3, vLLM port 8010
bash tt_eval_main/scripts/serving/launch_qwen3_vl.sh 3 8010
```

Useful overrides:

```bash
VLLM_ENV_NAME=kimi26-vllm-src bash tt_eval_main/scripts/serving/launch_vllm_t2i.sh 0 8008
VLLM_CMD=vllm-omni bash tt_eval_main/scripts/serving/launch_vllm_i2i.sh 1 8009
PROXY_ENV_NAME=kimi26-vllm-src bash tt_eval_main/scripts/serving/launch_proxy_t2i.sh 5008 8008
SERVER_HOST=127.0.0.1 bash tt_eval_main/scripts/serving/launch_qwen3_vl.sh 3 8010
```

Extra args after the port pass directly to `vllm-omni serve`.

For Qwen3-VL, extra args after the port pass directly to `vllm serve`. The launch script defaults to image-only multimodal serving by setting `LIMIT_MM_PER_PROMPT='{"video":0}'`, `MAX_MODEL_LEN=32768`, and `MM_PROCESSOR_CACHE_GB=0`. Override these if you need longer context or video inputs:

```bash
MAX_MODEL_LEN=128000 LIMIT_MM_PER_PROMPT='{"image":999,"video":2}' bash tt_eval_main/scripts/serving/launch_qwen3_vl.sh 3 8010
```

## Existing Experiment Compatibility

The current repo calls `http://.../generate` and expects the server to write `config.image_save_path`. Point configs at:

```python
first_step_server_url = "http://127.0.0.1:5008/generate"
next_step_server_url = "http://127.0.0.1:5009/generate"
```

The proxies accept either `{"config": ...}` or a flat config body. They forward `num_inference_steps`, `num_edit_inference_steps`, `denoising_steps`, or `steps` as vLLM `num_inference_steps`.

## Direct T2I Request

```bash
curl -X POST http://localhost:8008/v1/images/generations \
  -H "Content-Type: application/json" \
  -d '{
    "model": "Qwen/Qwen-Image-2512",
    "prompt": "a screwdriver next to three square apples and a sheep",
    "size": "512x512",
    "num_inference_steps": 40,
    "true_cfg_scale": 5,
    "seed": 42
  }' | jq -r '.data[0].b64_json' | base64 -d > ./output/qwen_t2i_test.png
```

## Direct I2I Request

```bash
curl -s -X POST http://localhost:8009/v1/images/edits \
  -F "model=Qwen/Qwen-Image-Edit-2511" \
  -F "image=@./output/qwen_t2i_test.png" \
  -F "prompt=make the apples cube shaped" \
  -F "size=512x512" \
  -F "num_inference_steps=40" \
  -F "true_cfg_scale=5" \
  -F "seed=43" \
  -F "output_format=png" \
  | jq -r '.data[0].b64_json' | base64 -d > ./output/qwen_i2i_test.png
```

## Direct Qwen3-VL Request

```bash
curl http://localhost:8010/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "Qwen/Qwen3-VL-30B-A3B-Instruct",
    "messages": [
      {"role": "system", "content": "You are a helpful assistant."},
      {"role": "user", "content": [
        {"type": "image_url", "image_url": {"url": "https://modelscope.oss-cn-beijing.aliyuncs.com/resource/qwen.png"}},
        {"type": "text", "text": "What text is in this image?"}
      ]}
    ],
    "max_tokens": 100
  }'
```

Text-only smoke test:

```bash
micromamba run -n kimi26-vllm-src python tt_eval_main/scripts/smoke/test_qwen3_vl_chat.py
```

## Test-Time Evaluation Strategies

The modular runner for sampler-depth, parallel sampling, step-by-step construction, iterative refinement, and hybrid breadth-depth is:

```bash
micromamba run -n kimi26-vllm-src python tt_eval_main/run_tt_eval.py \
  --wait-for-servers \
  --prompt "A complex image prompt"
```

Outputs are written under `tt_eval_main/tt_eval_runs/`.

See `tt_eval_main/tt_eval/README.md` for provider options and smoke-test settings.
