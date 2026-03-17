# Agentic Lab

A two-agent LangGraph workflow with **3-tier model routing** and
[Open Brain](https://github.com/shep-engineering/open-brain) integration. Built as a
learning project for enterprise-grade agentic AI patterns.

## What it does

You ask a question. Two agents collaborate to answer it:

```
[START] --> [RESEARCHER] --> [ROUTER] --> [ANALYST] --> [END]
             qwen2.5:14b      FREE      local/haiku/sonnet
               (FREE)                   (depends on score)
```

1. **Researcher** searches your Open Brain memories via pgvector semantic search,
   then summarizes findings using a local Ollama model (free).
2. **Router** scores the task complexity using free heuristics (no LLM call) and
   picks the cheapest model tier that can handle it.
3. **Analyst** synthesizes an answer using the model the Router selected.

## 3-Tier Model Routing

The Router scores complexity across four dimensions, then picks the cheapest
capable model:

| Score | Tier   | Model              | Cost per run |
|-------|--------|--------------------|-------------|
| 0-5   | Local  | qwen2.5:14b (Ollama) | **FREE**  |
| 6-9   | Haiku  | Claude API         | ~$0.001     |
| 10+   | Sonnet | Claude API         | ~$0.01      |

### Complexity dimensions

| Dimension            | What it measures                                    | Max |
|----------------------|-----------------------------------------------------|-----|
| Question complexity  | Reasoning keywords (compare, analyze, why, etc.)    | 6   |
| Memory volume        | Number of memories found                            | 4   |
| Topic diversity      | Unique projects + types across results              | 5   |
| Similarity spread    | Range between best and worst similarity scores      | ~3  |

Thresholds are configurable via environment variables (`THRESHOLD_HAIKU`,
`THRESHOLD_SONNET`).

### Graceful fallback

If a cloud API call fails (no credits, rate limit, network issue), the system
automatically falls back to the local model. Your workflow never crashes.

## Prerequisites

- **Python 3.9+**
- **Ollama** running locally with `nomic-embed-text` and `qwen2.5:14b` models
- **PostgreSQL** with pgvector extension (Open Brain database)
- **Anthropic API key** (optional --- only needed for Haiku/Sonnet tier)

## Quick start

```bash
# 1. Clone
git clone https://github.com/shep-engineering/agentic-lab.git
cd agentic-lab

# 2. Create virtual environment
python -m venv .venv
.venv/Scripts/activate  # Windows
# source .venv/bin/activate  # Linux/macOS

# 3. Install dependencies
pip install langgraph langchain-anthropic langchain-core \
            anthropic psycopg2-binary python-dotenv requests

# 4. Configure
cp .env.example .env
# Edit .env — add your ANTHROPIC_API_KEY (optional)

# 5. Run
python brain_agents.py "What do I know about Open Brain?"
```

## Configuration

Copy `.env.example` to `.env` and configure:

```bash
# Required
DATABASE_URL=postgresql://postgres:your_password@localhost:5432/openbrain
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_EMBEDDING_MODEL=nomic-embed-text

# Optional — enables Haiku/Sonnet tiers
ANTHROPIC_API_KEY=sk-ant-...

# Optional — override defaults
OLLAMA_CHAT_MODEL=qwen2.5:14b    # local model for Researcher
THRESHOLD_HAIKU=6                 # complexity score to escalate to Haiku
THRESHOLD_SONNET=10               # complexity score to escalate to Sonnet
```

## Example output

```
  AGENTIC LAB — Two-Agent Workflow with 3-Tier Model Routing
  ────────────────────────────────────────────────────────────
  Question: Open Brain MCP server setup and architecture

  [1/4] RESEARCHER > Embedding query via nomic-embed-text...
         Found 5 memories (>=0.55 similarity)

           ID    Sim  Type       Preview
         ────  ─────  ────────── ─────────────────────────────────
          175  0.6665  note       User is leveraging Open Brain (MCP server, pgvector...
          171  0.6451  note       User is interested in multi-agent orchestration...

  [2/4] RESEARCHER > Summarizing with qwen2.5:14b (FREE)...
         Tokens: 233 in / 114 out

  [3/4] ROUTER > Scoring complexity (FREE — no LLM call)...
         Question complexity : 2
         Memory volume       : 4
         Topic diversity     : 2
         Similarity spread   : 0.4
         ─────────────────────────
         TOTAL                8.4  [================>...] → HAIKU (~$0.001)

  [4/4] ANALYST > Synthesizing with Haiku...
         Tokens: 164 in / 392 out | Cost: $0.00170

  ================================================================
                           RUN DASHBOARD
  ================================================================
    STEP DETAILS:
      Step           Model                       Time     In     Out     Cost
      -------------- ------------------------- ------ ------- ------- --------
      researcher     Local (qwen2.5:14b)        2.95s     233      92     FREE
      router         heuristic                   0.0s       —       —     FREE
      analyst        Haiku                       3.83s     164     392 $0.00170

    LIFETIME (from cost_log.csv):
      API calls: 2 | Total spend: $0.00086 | Remaining: ~$4.9991 of $5.00
  ================================================================
```

## Cost tracking

Every API call is logged to `cost_log.csv` (gitignored) with timestamp, model,
token counts, and exact cost. The dashboard shows per-run and lifetime spend.

## Architecture

```
brain_agents.py
├── Open Brain layer (pgvector search)
│   ├── get_embedding()     → Ollama nomic-embed-text (free)
│   └── search_brain()      → PostgreSQL cosine similarity
├── LLM layer
│   ├── ask_local()          → Ollama chat API (free)
│   ├── ask_claude()         → Anthropic SDK (paid)
│   └── ask_llm()            → tier router with auto-fallback
├── Router
│   ├── score_complexity()   → heuristic scoring (free)
│   └── pick_tier()          → threshold-based model selection
├── LangGraph nodes
│   ├── researcher_node()    → search + summarize (always local)
│   ├── router_node()        → score + pick model (no LLM)
│   └── analyst_node()       → synthesize (tier from router)
└── Trace / Dashboard
    ├── Trace class           → span timing + token tracking
    ├── log_cost()            → CSV append per API call
    └── print_dashboard()     → visual run summary
```

## Related projects

| Project | Description |
|---------|-------------|
| [open-brain](https://github.com/shep-engineering/open-brain) | Persistent AI second brain — MCP server + pgvector + local LLMs |
| [archetype-orchestrator](https://github.com/shep-engineering/archetype-orchestrator) | Governance framework for AI-assisted development |
| [my-archetypes](https://github.com/shep-engineering/my-archetypes) | Collection of 12+ AI archetypes for specialized roles |

## Documentation

Full documentation is available via MkDocs:

```bash
pip install mkdocs mkdocs-material
mkdocs serve
```

Then open [http://localhost:8000](http://localhost:8000).

## License

MIT
