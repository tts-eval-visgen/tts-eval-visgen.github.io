# Test-Time Image Generation Evaluation

This package runs the same prompt through several compute-allocation strategies and evaluates every final image with a question-wise visual verifier.

## Setup And Run

From the repo root:

```bash
cd submission
micromamba activate tt-eval-main
```

Launch local Qwen Image, Qwen Image Edit, compatibility proxies, and Qwen3-VL:

```bash
bash tt_eval_main/scripts/serving/launch_all_vllm.sh 0 1
bash tt_eval_main/scripts/serving/launch_qwen3_vl.sh 3 8010
```

Run the modular eval:

```bash
micromamba run -n kimi26-vllm-src python tt_eval_main/run_tt_eval.py \
  --wait-for-servers \
  --prompt "A complex image prompt"
```

The parent README at `tt_eval_main/README.md` documents service setup and direct endpoint tests.

Implemented strategies:

- `sampler_depth`: one generation with more denoising/sampling steps.
- `parallel_sampling`: independent seed generations, test-time verifier selection, final verifier evaluation.
- `step_by_step`: planner breaks the prompt into construction steps; first step uses T2I, later steps use image editing.
- `iterative_refinement`: full generation, question-wise verifier, feedback prompt, image edit, repeat.
- `hybrid_breadth_depth`: parallel initial images, verifier selection, iterative refinement on selected branches.

The components are separated:

- Question breakdown LLM: `QuestionGenerator`
- Step planner LLM: `Planner`
- Test-time verifier VLM: `QuestionVerifier`
- Feedback/refinement VLM: `FeedbackProvider`
- Final verifier VLM: `QuestionVerifier`
- Image generator/editor: `ImageBackend`

Providers can be mixed per component:

- `local_openai`: OpenAI-compatible local endpoint, defaulting to Qwen3-VL on `http://127.0.0.1:8010/v1`
- `openai` / `gpt`: official OpenAI-compatible endpoint, using `OPENAI_API_KEY`
- `gemini`: Gemini API, using `GEMINI_API_KEY` or `GOOGLE_API_KEY`
- `qwen-vl`: alias for a local Qwen-VL/Qwen3-VL OpenAI-compatible critic endpoint
- `qwen`: local Qwen image T2I/edit endpoints
- `gpt-image`: OpenAI GPT-image generation/editing
- `nano-banana`: Gemini image generation/editing with the previous image attached for edit calls
- `flux`: local FLUX-dev / FLUX-Kontext-style `/generate` HTTP servers

Run all strategies locally:

```bash
micromamba run -n kimi26-vllm-src python tt_eval_main/run_tt_eval.py \
  --wait-for-servers \
  --prompt "A complex image prompt"
```

Use GPT for question generation and planning, while keeping Qwen local for image generation and visual verification:

```bash
micromamba run -n kimi26-vllm-src python tt_eval_main/run_tt_eval.py \
  --wait-for-servers \
  --llm-provider openai \
  --llm-model gpt-5 \
  --llm-api-key-env OPENAI_API_KEY \
  --tt-verifier-provider local_openai \
  --final-verifier-provider local_openai \
  --image-provider qwen \
  --prompt "A complex image prompt"
```

Quick smoke settings:

```bash
micromamba run -n kimi26-vllm-src python tt_eval_main/run_tt_eval.py \
  --wait-for-servers \
  --strategies sampler_depth,parallel_sampling,step_by_step,iterative_refinement,hybrid_breadth_depth \
  --size 512x512 \
  --generation-steps 4 \
  --sampler-depth-steps 6 \
  --edit-steps 4 \
  --num-parallel 1 \
  --max-plan-steps 2 \
  --max-iterative-steps 1 \
  --hybrid-parallel 1 \
  --hybrid-refine-steps 0 \
  --prompt "A red robot chef juggling exactly three lemons in a snowy forest with a sign that says HOT SOUP."
```

For fixed-budget ablations, add `--no-early-stop` so iterative and hybrid runs use the configured depth even if the verifier says the image is already satisfactory.

The runner prints progress to stdout by default: selected providers, question breakdown, strategy starts, image paths, verifier scores, feedback actions, final scores, and the final summary path. Add `--quiet` to suppress progress logs and print only the final JSON result.

## Hyperparameters

Qwen image defaults follow the existing local Qwen scripts in this repo: normal T2I generation uses `num_inference_steps=50`, image editing uses `num_inference_steps=50`, and `true_cfg_scale=5.0`.

| Argument | Default | Meaning |
| --- | --- | --- |
| `--prompt` | unset | Prompt string to generate and evaluate. Use either this or `--prompt-file`. |
| `--prompt-file` | unset | Text file containing the prompt. |
| `--run-name` | timestamp + prompt slug | Output directory name. |
| `--output-root` | `tt_eval_main/tt_eval_runs` | Local root where complete run artifacts are written. |
| `--symlink-root` | `tt_eval_main/tt_eval_run_links` | Root where each run directory is symlinked. |
| `--strategies` | all five strategies | Comma-separated strategy list. Choices: `sampler_depth`, `parallel_sampling`, `step_by_step`, `iterative_refinement`, `hybrid_breadth_depth`. |
| `--size` | `1024x1024` | Image size sent to the image backend. Use `512x512` for cheap smoke tests. |
| `--generation-steps` | `50` | Qwen T2I `num_inference_steps` for normal generation calls. Used by parallel, step-by-step first image, iterative first image, and hybrid initial candidates. |
| `--sampler-depth-steps` | `100` | Qwen T2I `num_inference_steps` for `sampler_depth`; default is 2x the normal Qwen generation step count. |
| `--edit-steps` | `50` | Qwen edit `num_inference_steps` for image-editing calls. |
| `--true-cfg-scale` | `5.0` | Qwen `true_cfg_scale`; for edit this is also used as edit guidance scale. |
| `--seed` | `42` | Base seed. The runner adds deterministic offsets for parallel candidates and edit steps. |
| `--num-parallel` | `4` | Number of independent candidates generated by `parallel_sampling`. |
| `--parallel-workers` | `1` | Number of thread workers for issuing parallel image requests. Keep `1` when a single image server/GPU should process requests serially. |
| `--max-plan-steps` | `8` | Maximum construction-plan length for `step_by_step`. |
| `--max-iterative-steps` | `8` | Maximum number of verification rounds/images for `iterative_refinement`. |
| `--hybrid-parallel` | `4` | Number of initial candidates generated by `hybrid_breadth_depth`. |
| `--hybrid-top-k` | `1` | Number of top initial hybrid candidates selected for sequential refinement. |
| `--hybrid-refine-steps` | `4` | Maximum edit depth per selected hybrid branch. |
| `--stop-score` | `1.0` | Early-stop threshold on verifier mean score. |
| `--no-early-stop` | off | Forces iterative and hybrid methods to spend the configured depth budget even if the verifier is satisfied. |
| `--timeout` | `3600` | HTTP timeout in seconds for model calls. |
| `--wait-for-servers` | off | Wait for local Qwen image and VLM health checks before running. |
| `--wait-timeout-sec` | `1800` | Maximum health-check wait time. |
| `--quiet` | off | Suppress progress logs and print only the final JSON result. |
| `--llm-provider` | `local_openai` | Default provider for question breakdown, planner, and feedback when their component-specific provider is unset. |
| `--llm-model` | `Qwen/Qwen3-VL-30B-A3B-Instruct` | Default model for the shared LLM/VLM provider. |
| `--llm-base-url` | `http://127.0.0.1:8010/v1` | OpenAI-compatible base URL for the shared LLM/VLM provider. |
| `--llm-api-key-env` | unset | Environment variable name holding an API key for OpenAI/Gemini-compatible components. |
| `--question-provider` | `--llm-provider` | Provider override for prompt-to-question breakdown. |
| `--question-model` | `--llm-model` | Model override for prompt-to-question breakdown. |
| `--question-base-url` | `--llm-base-url` | Base URL override for prompt-to-question breakdown. |
| `--planner-provider` | `--llm-provider` | Provider override for step-by-step planning. |
| `--planner-model` | `--llm-model` | Model override for step-by-step planning. |
| `--planner-base-url` | `--llm-base-url` | Base URL override for step-by-step planning. |
| `--tt-verifier-provider` | `local_openai` | Provider for test-time verifier calls used during selection/refinement. |
| `--tt-verifier-model` | `Qwen/Qwen3-VL-30B-A3B-Instruct` | Model for test-time verifier calls. |
| `--tt-verifier-base-url` | `http://127.0.0.1:8010/v1` | Base URL for test-time verifier calls. |
| `--feedback-provider` | `--llm-provider` | Provider override for feedback/refinement prompt generation. |
| `--feedback-model` | `--llm-model` | Model override for feedback/refinement prompt generation. |
| `--feedback-base-url` | `--llm-base-url` | Base URL override for feedback/refinement prompt generation. |
| `--final-verifier-provider` | `local_openai` | Provider for final eval verifier calls. |
| `--final-verifier-model` | `Qwen/Qwen3-VL-30B-A3B-Instruct` | Model for final eval verifier calls. |
| `--final-verifier-base-url` | `http://127.0.0.1:8010/v1` | Base URL for final eval verifier calls. |
| `--image-provider` | `qwen` | Image backend provider. Choices currently include `qwen`, `openai`/`gpt`, and `gemini`. |
| `--image-model` | provider-specific | Model name used when `--image-provider` is OpenAI/GPT-image or Gemini/Nano-Banana. Not used by the Qwen backend. |
| `--image-api-key-env` | unset | Environment variable name holding an image-provider API key. |
| `--t2i-base-url` | `http://127.0.0.1:8008` | Qwen T2I vLLM base URL. |
| `--i2i-base-url` | `http://127.0.0.1:8009` | Qwen image-edit vLLM base URL. |
| `--t2i-model` | `Qwen/Qwen-Image-2512` | Qwen T2I model name sent to `/v1/images/generations`. |
| `--i2i-model` | `Qwen/Qwen-Image-Edit-2511` | Qwen edit model name sent to `/v1/images/edits`. |

Each run writes:

- `questions.json`
- `strategies/<strategy>/images/*.png`
- `strategies/<strategy>/json/*verification*.json`
- `strategies/<strategy>/events.jsonl`
- `strategies/<strategy>/strategy_summary.json`
- `summary.json`

`summary.json` includes:

- `providers`: raw CLI provider settings
- `resolved_models`: the actual provider/model/base URL used for question breakdown, planning, test-time verifier, feedback, final verifier, and image generation/editing
- `strategy_config`: generation, edit, parallel, depth, and early-stop budgets
- `strategies`: per-strategy final images, final verifier scores, and intermediate records
