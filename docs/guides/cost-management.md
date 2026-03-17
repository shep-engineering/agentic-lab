# Cost Management

## How costs work

Agentic Lab uses a 3-tier model system. Only cloud tiers (Haiku, Sonnet)
cost money. Local models run on your GPU for free.

| Tier | Model | Input cost | Output cost | Typical run |
|------|-------|-----------|-------------|-------------|
| Local | qwen2.5:14b | FREE | FREE | $0.000 |
| Haiku | claude-haiku-4-5-20251001 | $0.80/M tokens | $4.00/M tokens | ~$0.001 |
| Sonnet | claude-sonnet-4-20250514 | $3.00/M tokens | $15.00/M tokens | ~$0.010 |

## Cost tracking

Every API call is logged to `cost_log.csv` in the project root (gitignored).
The file format:

```csv
timestamp,node,tier,model,tokens_in,tokens_out,cost_usd
2026-03-17T09:28:00,researcher,local,qwen2.5:14b,215,24,0.000000
2026-03-17T09:28:02,analyst,haiku,claude-haiku-4-5-20251001,66,201,0.000857
```

The run dashboard shows both per-run and lifetime cost:

```
    LIFETIME (from cost_log.csv):
      API calls: 2 | Total spend: $0.00086 | Remaining: ~$4.9991 of $5.00
```

## Budget planning

With a $5.00 Anthropic credit balance:

| Usage pattern | Runs per $5 | Duration at 10 runs/day |
|---------------|------------|-------------------------|
| All local | Unlimited | Forever |
| 50% Haiku, 50% local | ~10,000 | ~2.7 years |
| All Haiku | ~5,000 | ~1.4 years |
| 50% Sonnet, 50% Haiku | ~800 | ~2.6 months |
| All Sonnet | ~500 | ~1.6 months |

## Strategies to minimize cost

### 1. Tune thresholds higher

Set `THRESHOLD_HAIKU` and `THRESHOLD_SONNET` higher in `.env` to keep more
queries local:

```bash
THRESHOLD_HAIKU=10   # was 6
THRESHOLD_SONNET=15  # was 10
```

### 2. Use specific queries

Vague questions like "What do I know?" return low-similarity results that add
topic diversity and memory volume to the complexity score, pushing toward paid
tiers. Specific questions return tighter results that stay local.

### 3. Keep local models loaded

The first Ollama call after boot is slow (~20s) because the model loads into
GPU memory. Set `OLLAMA_MAX_LOADED_MODELS=2` in your environment so both
the embedding model and chat model stay resident.

### 4. Monitor cost_log.csv

Periodically check your spending:

```python
import csv
total = sum(float(r["cost_usd"]) for r in csv.DictReader(open("cost_log.csv")))
print(f"Total spend: ${total:.4f}")
```

## Checking API balance

The Anthropic API does not expose a balance endpoint. Check your remaining
credits at [console.anthropic.com](https://console.anthropic.com) under
**Billing** or **Cost**.
