# Installation

## Prerequisites

| Component | Required | Purpose |
|-----------|----------|---------|
| Python 3.9+ | Yes | Runtime |
| Ollama | Yes | Local embeddings + chat models |
| PostgreSQL + pgvector | Yes | Open Brain memory database |
| Docker | Recommended | Easiest way to run PostgreSQL |
| Anthropic API key | Optional | Enables Haiku/Sonnet tiers |

## Step 1: Clone the repo

```bash
git clone https://github.com/shep-engineering/agentic-lab.git
cd agentic-lab
```

## Step 2: Create a virtual environment

=== "Windows"

    ```bash
    python -m venv .venv
    .venv\Scripts\activate
    ```

=== "Linux / macOS"

    ```bash
    python3 -m venv .venv
    source .venv/bin/activate
    ```

## Step 3: Install dependencies

```bash
pip install langgraph langchain-anthropic langchain-core \
            anthropic psycopg2-binary python-dotenv requests
```

For documentation (optional):

```bash
pip install mkdocs mkdocs-material
```

## Step 4: Configure environment

```bash
cp .env.example .env
```

Edit `.env` with your settings. See [Configuration](configuration.md) for
details on each variable.

## Step 5: Verify prerequisites

### Ollama models

```bash
# Check Ollama is running
curl http://localhost:11434/api/tags

# Pull required models if missing
ollama pull nomic-embed-text
ollama pull qwen2.5:14b
```

### Open Brain database

```bash
# Verify PostgreSQL is reachable
psql postgresql://postgres:your_password@localhost:5432/openbrain -c "SELECT count(*) FROM memories;"
```

If you don't have Open Brain set up yet, see the
[Open Brain README](https://github.com/shep-engineering/open-brain) for setup
instructions.

## Step 6: Run it

```bash
python brain_agents.py "What do I know about Open Brain?"
```

You should see the step-by-step trace and dashboard output. If the Anthropic
API key is not configured, the system will run entirely on local models (free).
