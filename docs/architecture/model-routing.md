# Model Routing

The Router is the system's cost-control mechanism. It picks the cheapest model
that can handle the current task, using free heuristics instead of an LLM call.

## Why route?

Without routing, every query uses the most expensive model "just in case."
With routing, simple questions stay local (free) and only complex tasks
escalate to paid APIs.

| Approach | Cost per run | Quality |
|----------|-------------|---------|
| Always Sonnet | ~$0.01 | Overkill for simple questions |
| Always Haiku | ~$0.001 | Insufficient for complex analysis |
| Always local | FREE | Misses nuance on hard questions |
| **Routed (this system)** | **$0.00 - $0.01** | **Right-sized per task** |

## How scoring works

The Router evaluates four dimensions. Each produces a numeric score. The total
determines which tier is used.

### 1. Question complexity (max: 6)

Regex pattern matching for reasoning keywords:

- `compare`, `contrast`, `analyze`, `why`
- `trade-off`, `pros and cons`
- `architecture`, `design`, `strategy`
- `recommend`, `should I`, `evaluate`

Each match adds 2 points (capped at 6).

**"What bugs were fixed?"** → 0 points (no reasoning keywords)

**"Compare the trade-offs between X and Y"** → 4 points (compare + trade-off)

### 2. Memory volume (max: 4)

| Memories found | Score |
|---------------|-------|
| 0-2 | 0 |
| 3-4 | 2 |
| 5+ | 4 |

More memories means more data to synthesize, which benefits from a stronger
model.

### 3. Topic diversity (max: 5)

Counts unique projects and memory types across results.

5 memories all from the same project and type → score 2

5 memories across 3 projects and 4 types → score 5 (cross-referencing needed)

### 4. Similarity spread (variable)

Measures the range between the highest and lowest similarity scores, multiplied
by 10.

- Top: 0.72, bottom: 0.58 → spread = 0.14 → score = 1.4
- Top: 0.85, bottom: 0.55 → spread = 0.30 → score = 3.0

A wide spread means the memories are loosely related, requiring more reasoning
to connect them.

## Tier selection

```
Score:    0 ─────── 6 ─────── 10 ─────── 18
Tier:     LOCAL     │  HAIKU   │  SONNET
```

| Total score | Tier | Model | Estimated cost |
|-------------|------|-------|---------------|
| 0 - 5 | Local | qwen2.5:14b (Ollama) | FREE |
| 6 - 9 | Haiku | claude-haiku-4-5-20251001 | ~$0.001 |
| 10+ | Sonnet | claude-sonnet-4-20250514 | ~$0.01 |

## Fallback behavior

If a cloud API call fails for any reason (insufficient credits, rate limiting,
network error), the system catches the exception and retries with the local
model:

```python
try:
    return ask_claude(system, user, MODEL_HAIKU, max_tokens)
except Exception as e:
    print(f"  ! API call failed: {e}")
    print(f"  ! Falling back to Local...")
    return ask_local(system, user, max_tokens)
```

This ensures the workflow always completes, even without API access.
