# Environment Variables Reference

All variables are set in `.env` (copied from `.env.example`).

## Database

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | Yes | `postgresql://postgres:your_password@localhost:5432/openbrain` | PostgreSQL connection string for Open Brain |

## Ollama

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `OLLAMA_BASE_URL` | Yes | `http://localhost:11434` | Ollama API endpoint |
| `OLLAMA_EMBEDDING_MODEL` | Yes | `nomic-embed-text` | Embedding model (must match Open Brain) |
| `OLLAMA_CHAT_MODEL` | No | `qwen2.5:14b` | Local chat model for Researcher and local Analyst |

## Anthropic API

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `ANTHROPIC_API_KEY` | No | *(empty)* | API key from [console.anthropic.com](https://console.anthropic.com). Without this, all queries use local models. |

## Routing thresholds

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `THRESHOLD_HAIKU` | No | `6` | Minimum complexity score to use Haiku |
| `THRESHOLD_SONNET` | No | `10` | Minimum complexity score to use Sonnet |

## Constants (in code, not `.env`)

| Constant | Value | Location | Description |
|----------|-------|----------|-------------|
| `MIN_SIMILARITY` | `0.55` | `brain_agents.py` | Minimum cosine similarity for memory search results |
| `MODEL_HAIKU` | `claude-haiku-4-5-20251001` | `brain_agents.py` | Haiku model identifier |
| `MODEL_SONNET` | `claude-sonnet-4-20250514` | `brain_agents.py` | Sonnet model identifier |
