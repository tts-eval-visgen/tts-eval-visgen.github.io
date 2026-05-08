"""Shared helpers for SFT / GRPO pipelines."""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Sequence, Tuple

ALLOC_RX = re.compile(r"\b(\d+)i_(\d+)p\b")

SYSTEM_PROMPT = (
    "You are a compute-allocation planner for a text-to-image system that improves "
    "image quality by combining two axes of compute:\n"
    "- parallel branches: best-of-N sampling, useful for exploring composition "
    "diversity and finding a lucky good seed on simple prompts.\n"
    "- iterative edit steps: each step inspects the previous image and edits it, "
    "useful for self-correcting errors on harder or multi-constraint prompts.\n\n"
    "Given an image prompt and a compute budget B, pick the allocation Ni_Mp where "
    "N is the number of iterative edit steps and M is the number of parallel "
    "branches, with N*M == B, that maximizes the probability that every "
    "constraint in the prompt is satisfied by the final image.\n"
    "Prompts that mention counts, spatial relations, or many distinct concepts "
    "usually benefit from more iteration. Prompts that are simple scenes usually "
    "benefit more from parallel sampling.\n\n"
    "Respond with exactly one allocation string from the provided list and nothing "
    "else."
)


def valid_allocations_for_budget(budget: int) -> List[str]:
    """Enumerate all (N, M) with N*M == B and N>=1, M>=1, matching what our runs probed."""
    out: List[Tuple[int, int]] = []
    n = 1
    while n <= budget:
        if budget % n == 0:
            m = budget // n
            out.append((n, m))
        n *= 2  # powers of two match our grid (1, 2, 4, 8, 16)
    # Also include N such that N divides B but isn't a pure power of two, for budgets like 12.
    for n in range(1, budget + 1):
        if budget % n == 0 and (n, budget // n) not in out:
            out.append((n, budget // n))
    out.sort()
    return [f"{n}i_{m}p" for n, m in out]


def build_user_message(prompt: str, budget: int) -> str:
    valid = ", ".join(valid_allocations_for_budget(int(budget)))
    return (
        f"Prompt: {prompt.strip()}\n"
        f"Budget: {int(budget)}\n"
        f"Valid allocations: {valid}\n"
        "Allocation:"
    )


def build_chat(prompt: str, budget: int, assistant_completion: Optional[str] = None) -> List[Dict[str, str]]:
    """Return an OpenAI-style message list for Qwen's chat template."""
    msgs = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": build_user_message(prompt, budget)},
    ]
    if assistant_completion is not None:
        msgs.append({"role": "assistant", "content": assistant_completion})
    return msgs


def parse_allocation(text: str) -> Optional[Tuple[int, int]]:
    """Extract the first 'Ni_Mp' string in text. Returns (N, M) or None."""
    m = ALLOC_RX.search(text)
    if not m:
        return None
    return int(m.group(1)), int(m.group(2))


def format_allocation(N: int, M: int) -> str:
    return f"{N}i_{M}p"


def reward_from_candidate(
    prediction: str,
    candidate_scores: Dict[str, float],
    budget: int,
    valid_penalty: float = 0.0,
) -> float:
    """
    Scoring used by eval + GRPO reward:
    - If prediction is parseable AND N*M == budget AND prediction in candidate_scores:
        reward = candidate_scores[prediction]
    - If prediction is parseable with correct budget but not scored (shouldn't happen if
        candidate set is complete): treat as 0.0 (or valid_penalty as a slight negative).
    - If prediction is unparseable or budget-invalid: 0.0 + valid_penalty.
    """
    parsed = parse_allocation(prediction)
    if parsed is None:
        return 0.0 + valid_penalty
    N, M = parsed
    if N * M != budget or N < 1 or M < 1:
        return 0.0 + valid_penalty
    alloc = format_allocation(N, M)
    if alloc in candidate_scores:
        value = candidate_scores[alloc]
        if value is None:
            return 0.0
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0.0
    return 0.0


def is_tied_best(
    prediction: str,
    candidate_scores: Dict[str, float],
    tol: float = 1e-6,
) -> bool:
    parsed = parse_allocation(prediction)
    if parsed is None:
        return False
    alloc = format_allocation(*parsed)
    if alloc not in candidate_scores or not candidate_scores:
        return False
    numeric_scores = []
    for value in candidate_scores.values():
        if value is None:
            continue
        try:
            numeric_scores.append(float(value))
        except (TypeError, ValueError):
            continue
    if not numeric_scores:
        return False
    score = candidate_scores.get(alloc)
    if score is None:
        return False
    try:
        score_f = float(score)
    except (TypeError, ValueError):
        return False
    best = max(numeric_scores)
    return abs(score_f - best) <= tol
