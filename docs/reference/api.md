# API Reference

Agentic Lab is a CLI tool, not a web service. This reference documents the
internal Python functions that make up the system.

## LLM functions

### `ask_local(system, user, max_tokens) -> (text, tokens_in, tokens_out)`

Call a local Ollama model via the `/api/chat` endpoint.

- **system** (`str`): System prompt
- **user** (`str`): User message
- **max_tokens** (`int`): Maximum output tokens (default: 512)
- **Returns**: Tuple of (response text, input tokens, output tokens)
- **Cost**: Free

### `ask_claude(system, user, model, max_tokens) -> (text, tokens_in, tokens_out)`

Call Claude via the Anthropic SDK.

- **system** (`str`): System prompt
- **user** (`str`): User message
- **model** (`str`): Model identifier (default: `MODEL_HAIKU`)
- **max_tokens** (`int`): Maximum output tokens (default: 512)
- **Returns**: Tuple of (response text, input tokens, output tokens)
- **Cost**: Per Anthropic pricing

### `ask_llm(tier, system, user, max_tokens) -> (text, tokens_in, tokens_out)`

Unified interface that routes to `ask_local` or `ask_claude` based on tier.
Automatically falls back to local if cloud calls fail.

- **tier** (`str`): One of `TIER_LOCAL`, `TIER_HAIKU`, `TIER_SONNET`

## Search functions

### `get_embedding(text) -> list[float]`

Convert text to a 768-dimensional vector via Ollama `nomic-embed-text`.

### `search_brain(query, limit) -> list[dict]`

Semantic search over Open Brain memories using pgvector cosine similarity.
Returns memories above `MIN_SIMILARITY` (0.55), with content truncated to
200 characters.

Each result dict contains:

```python
{
    "id": int,
    "content": str,       # first 200 chars
    "similarity": float,  # 0.0 to 1.0
    "type": str,          # note, decision, insight, etc.
    "project": str,       # project tag or empty string
}
```

## Router functions

### `score_complexity(question, memories) -> dict`

Score task complexity using heuristics. Returns a breakdown dict:

```python
{
    "question_complexity": int,
    "memory_volume": int,
    "topic_diversity": int,
    "similarity_spread": float,
    "total": float,
}
```

### `pick_tier(scores) -> str`

Choose model tier based on total complexity score.

## Trace functions

### `log_cost(tier, model, tokens_in, tokens_out, cost, node)`

Append a row to `cost_log.csv`.

### `get_total_spend() -> (total_cost, call_count)`

Read `cost_log.csv` and return cumulative spend.

## LangGraph nodes

### `researcher_node(state) -> dict`

Searches Open Brain and summarizes findings. Always uses local tier.

### `router_node(state) -> dict`

Scores complexity and sets `analyst_tier`. No LLM call.

### `analyst_node(state) -> dict`

Synthesizes the final answer using the tier selected by the Router.
