# Evaluating Depth and Breadth in Test-Time Scaling for Compositional Visual Generation

This contains code for our evaluation framework to analyze test-time scaling strategies under different computational considerations and training an adaptive allocation policy.

## Contents

```text
repo/
  tt_eval_main/        Core test-time scaling framework
    tt_eval/                 Strategy implementations and shared components
    serving/                 Qwen-Image, Qwen-Image-Edit, and vLLM proxy servers
    scripts/                 Budget sweeps, adaptive-hybrid runs, aggregation, smoke tests
    setup/                   Environment setup helpers
    run_tt_eval.py           Single-prompt / single-run entrypoint

  allocation_trainer/        Qwen3.5-2B LoRA router for adaptive breadth-depth allocation
    data_build/              Build policy-training data from upstream score logs
    src/                     SFT, GRPO, validation, and inference code
    launch_all_experiments.sh

  eval_sys_profiling/        Optional FLOP/profiling helpers
  prompts/conceptmix/        Place ConceptMix prompt JSON files here, or use --prompts-jsonl
```

## Strategy Code

The five test-time strategies are implemented in `tt_eval_main/tt_eval/strategies.py`:

- `sampler_depth`: one generation with increased denoising/sampling steps.
- `parallel_sampling`: independent T2I generations with verifier-based selection.
- `step_by_step`: LLM planner plus sequential T2I/I2I construction.
- `iterative_refinement`: full initial generation followed by verifier/critic/editor repair.
- `hybrid_breadth_depth`: multiple parallel streams with sequential refinement.

The modular runner wires these strategies to image backends, question generation, VLM verification, and feedback generation.

## Environment Setup

For local Qwen-Image / Qwen-Image-Edit / Qwen3-VL serving:

```bash
cd submission
bash tt_eval_main/setup/create_env.sh tt-eval-main
micromamba activate tt-eval-main
```

The Qwen serving path uses vLLM/vLLM-Omni. If your cluster already has a vLLM-Omni environment, use it instead and set `VLLM_ENV_NAME` / `PROXY_ENV_NAME` when launching.

For adaptive policy training:

```bash
cd submission/allocation_trainer
bash setup_env.sh
micromamba activate allocation_trainer
```

Useful credentials, depending on backend:

```bash
export OPENAI_API_KEY=...
export GOOGLE_API_KEY=...      # or GEMINI_API_KEY
export HF_TOKEN=...
```

## Start Local Model Servers

From `submission/`, launch Qwen T2I and I2I/edit servers plus compatibility proxies:

```bash
bash tt_eval_main/scripts/serving/launch_all_vllm.sh 0 1
```

Launch Qwen3-VL for question generation, test-time verification, feedback, and final verification:

```bash
bash tt_eval_main/scripts/serving/launch_qwen3_vl.sh 2 8010
```

Default ports:

- Qwen-Image T2I proxy: `http://127.0.0.1:5008`
- Qwen-Image-Edit I2I proxy: `http://127.0.0.1:5009`
- Qwen3-VL OpenAI-compatible endpoint: `http://127.0.0.1:8010/v1`

You can override ports and cache locations through the launch-script environment variables documented in `tt_eval_main/README.md`.

## Run One Prompt

```bash
cd submission
python tt_eval_main/run_tt_eval.py \
  --wait-for-servers \
  --symlink-root tt_eval_main/tt_eval_run_links \
  --strategies sampler_depth,parallel_sampling,step_by_step,iterative_refinement,hybrid_breadth_depth \
  --prompt "A red robot chef juggling exactly three lemons in a snowy forest with a sign that says HOT SOUP."
```

Cheap smoke-test settings:

```bash
python tt_eval_main/run_tt_eval.py \
  --wait-for-servers \
  --symlink-root tt_eval_main/tt_eval_run_links \
  --size 512x512 \
  --generation-steps 4 \
  --sampler-depth-steps 8 \
  --edit-steps 4 \
  --num-parallel 2 \
  --max-plan-steps 2 \
  --max-iterative-steps 2 \
  --hybrid-parallel 2 \
  --hybrid-refine-steps 1 \
  --prompt "A red robot chef juggling exactly three lemons."
```

Outputs go to `tt_eval_main/tt_eval_runs/` and symlinks go to `tt_eval_main/tt_eval_run_links/`.

## Image And Critic Backends

The runner supports the image-generation/editing backends used in the paper:

```bash
# Qwen-Image + Qwen-Image-Edit through local vLLM/proxy servers.
--image-provider qwen \
--t2i-base-url http://127.0.0.1:5008 \
--i2i-base-url http://127.0.0.1:5009

# GPT-Image through the OpenAI image API.
--image-provider gpt-image \
--image-model gpt-image-1 \
--image-api-key-env OPENAI_API_KEY

# Nano-Banana / Gemini image generation and image-conditioned editing.
--image-provider nano-banana \
--image-model gemini-2.5-flash-image-preview \
--image-api-key-env GOOGLE_API_KEY

# FLUX-dev / FLUX-Kontext style local HTTP servers exposing /generate.
--image-provider flux \
--t2i-base-url http://127.0.0.1:5002 \
--i2i-base-url http://127.0.0.1:5003
```

Critic, planner, question-generation, feedback, and final-verifier components can be selected independently:

```bash
# Local Qwen-VL / Qwen3-VL served through an OpenAI-compatible vLLM endpoint.
--tt-verifier-provider qwen-vl --tt-verifier-base-url http://127.0.0.1:8010/v1
--feedback-provider qwen-vl --feedback-base-url http://127.0.0.1:8010/v1
--final-verifier-provider qwen-vl --final-verifier-base-url http://127.0.0.1:8010/v1

# Gemini VLM/LLM components.
--llm-provider gemini --llm-model gemini-2.5-flash --llm-api-key-env GOOGLE_API_KEY

# GPT/OpenAI VLM/LLM components.
--llm-provider openai --llm-model gpt-4o --llm-api-key-env OPENAI_API_KEY
```

Gemini/Nano-Banana editing is image-conditioned: the previous image is sent with the edit prompt, matching the old `gemini_gpt_utils.py` calling pattern. GPT-Image editing uses the OpenAI image-edit endpoint with the previous image as multipart input.

## Run Budget Sweeps

The main sweep script compares parallel, iterative, fixed hybrid, and adaptive hybrid over budgets:

```bash
cd submission
python tt_eval_main/scripts/run_budget_sweep_qwen_image.py \
  --prompts-jsonl /path/to/prompts.jsonl \
  --budgets 2,4,8,16 \
  --strategies parallel,iterative,fixed_hybrid \
  --prefix conceptmix_budget_sweep \
  --output-root tt_eval_main/tt_eval_runs_budget_sweep \
  --aggregate-dir tt_eval_main/tt_eval_runs_budget_sweep/_aggregates \
  --size 512x512 \
  --t2i-base-url http://127.0.0.1:5008 \
  --i2i-base-url http://127.0.0.1:5009 \
  --llm-base-url http://127.0.0.1:8010/v1
```

`--prompts-jsonl` rows should contain at least:

```json
{"prompt": "A compositional prompt...", "k": 5, "prompt_idx": 0}
```

Alternatively, place ConceptMix files named `300_sentences_k=1.json` through `300_sentences_k=7.json` under `prompts/conceptmix/` and use:

```bash
python tt_eval_main/scripts/run_budget_sweep_qwen_image.py \
  --k-counts "1:15,2:15,3:20,4:20,5:30,6:30,7:30" \
  --budgets 2,4,8,16 \
  --strategies parallel,iterative,fixed_hybrid
```

Add adaptive routing after training a LoRA adapter:

```bash
python tt_eval_main/scripts/run_budget_sweep_qwen_image.py \
  --prompts-jsonl /path/to/prompts.jsonl \
  --budgets 2,4,8,16 \
  --strategies parallel,iterative,fixed_hybrid,adaptive_hybrid \
  --allocation-adapter allocation_trainer/runs/sft_only/best_lora \
  --allocation-sample \
  --allocation-temperature 0.7 \
  --allocation-top-p 0.9
```

Resume an interrupted sweep by re-running the same command without `--restart`; completed strategy summaries are skipped.

## Train The Adaptive Policy

The router predicts a hybrid allocation token such as `4i_2p` for `(prompt, budget)`.

First build score-derived training data from upstream experiment logs. These logs are not included in the submission. The expected source layout is documented at the top of `allocation_trainer/data_build/build_dataset.py`.

```bash
cd submission

# Optional: reconstruct per-prompt score files if only cumulative iter_parallel_scores.json exists.
python allocation_trainer/data_build/reconstruct_struct_wise.py /path/to/source_run_folder

# Build records and SFT/RL views.
python allocation_trainer/data_build/build_dataset.py \
  --out allocation_trainer/data \
  --budget-bins 2 4 8 16 \
  --min-candidates 2

# Prompt-level split with budget upsampling; tied best labels remain expanded.
cd allocation_trainer
python src/prepare_sft_split.py \
  --source data/sft_exact_budget.jsonl \
  --out-dir data \
  --val-frac 0.15 \
  --balance upsample \
  --rl-balance same \
  --min-candidates 2
```

Train SFT on Qwen3.5-2B with LoRA:

```bash
CUDA_VISIBLE_DEVICES=0 python src/train_sft_unsloth.py \
  --model unsloth/Qwen3.5-2B \
  --train-file data/sft_train.jsonl \
  --val-file data/sft_val.jsonl \
  --output-dir runs/sft_only \
  --num-epochs 5 \
  --per-device-batch-size 16 \
  --grad-accum 1 \
  --val-eval-rows 0 \
  --val-batch-size 128 \
  --best-metric val_env_tied_best_acc \
  --gradient-checkpointing none
```

The best adapter is written to:

```text
allocation_trainer/runs/sft_only/best_lora
```

Run policy inference:

```bash
python src/infer_allocation.py \
  --base unsloth/Qwen3.5-2B \
  --adapter runs/sft_only/best_lora \
  --prompt "A small blue teddy bear above a red cube and left of two apples." \
  --budget 8
```

GRPO/RL training is available in `src/train_grpo_unsloth.py` and the multi-run launcher:

```bash
RUN_SIGNAL=0 GPU_SFT=0 GPU_RL=1 GPU_S2R=2 bash launch_all_experiments.sh
```

Profiling helpers live under `eval_sys_profiling/`. For example:

```bash
python eval_sys_profiling/profile_flops.py
```

## Additional Notes

- The fixed visual-step budget convention is controlled by strategy arguments: parallel uses `B` independent generations, iterative uses one initial generation plus refinement depth to match the requested visual-step count, and fixed hybrid uses two streams with `B/2` visual steps per stream when `B` is even.
- Adaptive hybrid uses a single predicted allocation per prompt-budget pair; it does not run all candidate allocations at test time.
- ConceptMix and T2I-CompBench prompt files are not bundled due to size. Supply them via `--prompts-jsonl` or place ConceptMix JSON files under `prompts/conceptmix/`.
