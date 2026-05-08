Place ConceptMix prompt files here if you want to use `--k-counts` with
`tt_eval_main/scripts/run_budget_sweep_qwen_image.py`.

Expected filenames:

```text
300_sentences_k=1.json
300_sentences_k=2.json
300_sentences_k=3.json
300_sentences_k=4.json
300_sentences_k=5.json
300_sentences_k=6.json
300_sentences_k=7.json
```

You can avoid this directory entirely by passing `--prompts-jsonl` to the sweep
script. Each JSONL row should contain a prompt string under `prompt` or
`sentence`; optional metadata fields include `k`, `k_concepts`, `index`, and
`prompt_idx`.
