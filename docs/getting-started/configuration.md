# Configuration

All configuration is done via environment variables in `.env`. Copy
`.env.example` to get started:

```bash
cp .env.example .env
```

## Required variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql://postgres:your_password@localhost:5432/openbrain` | PostgreSQL connection string for Open Brain |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API endpoint |
| `OLLAMA_EMBEDDING_MODEL` | `nomic-embed-text` | Model used for vector embeddings (768 dims) |

## Optional variables

| Variable | Default | Description |
|----------|---------|-------------|
| `ANTHROPIC_API_KEY` | *(empty)* | Enables Haiku and Sonnet tiers. Get one at [console.anthropic.com](https://console.anthropic.com) |
| `OLLAMA_CHAT_MODEL` | `qwen2.5:14b` | Local model used by Researcher and local Analyst |
| `THRESHOLD_HAIKU` | `6` | Complexity score at which the Router escalates to Haiku |
| `THRESHOLD_SONNET` | `10` | Complexity score at which the Router escalates to Sonnet |

## Model selection guide

The `OLLAMA_CHAT_MODEL` can be any model available in your Ollama instance:

| Model | Size | Speed | Quality | Best for |
|-------|------|-------|---------|----------|
| `llama3.2:3b` | 3.2B | Fast | Low | Quick tests, not recommended for production |
| `qwen2.5:14b` | 14.8B | Medium | Good | Default — best speed/quality trade-off |
| `qwen2.5:32b` | 32.8B | Slower | Better | When you need higher quality locally |
| `deepseek-r1:32b` | 32.8B | Slow | Best | Complex reasoning (chain-of-thought) |

## Threshold tuning

The Router uses two thresholds to decide which model tier to use:

```
Score:    0 ─────── 6 ─────── 10 ─────── 18
Tier:     LOCAL     │  HAIKU   │  SONNET
                    │          │
           THRESHOLD_HAIKU  THRESHOLD_SONNET
```

- **Lower thresholds** = more API calls, higher quality, more cost
- **Higher thresholds** = more local processing, lower quality, less cost

To run everything locally (free), set thresholds very high:

```bash
THRESHOLD_HAIKU=100
THRESHOLD_SONNET=200
```

See [Tuning Thresholds](../guides/tuning-thresholds.md) for detailed guidance.
