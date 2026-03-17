# Architecture Overview

Agentic Lab implements two of the four layers from the Enterprise Agentic AI
Systems design:

```mermaid
graph TD
    subgraph Layer1["Layer 1: Agent Orchestration (LangGraph)"]
        R[Researcher] --> RT[Router]
        RT --> A[Analyst]
        RT -. "heuristic<br/>no LLM call" .-> RT
    end

    subgraph Layer2["Layer 2: Context Integration"]
        OL[Ollama<br/>local, free]
        CL[Claude API<br/>Haiku / Sonnet]
        PG[(PostgreSQL + pgvector<br/>Open Brain)]
    end

    R --> OL
    A --> OL
    A --> CL
    R --> PG
    OL --> PG

    style Layer1 fill:#1a1a2e,stroke:#7c3aed,color:#fff
    style Layer2 fill:#1a1a2e,stroke:#06b6d4,color:#fff
    style R fill:#7c3aed,stroke:#7c3aed,color:#fff
    style RT fill:#4a5568,stroke:#4a5568,color:#fff
    style A fill:#7c3aed,stroke:#7c3aed,color:#fff
    style OL fill:#06b6d4,stroke:#06b6d4,color:#fff
    style CL fill:#f59e0b,stroke:#f59e0b,color:#000
    style PG fill:#10b981,stroke:#10b981,color:#fff
```

## Components

### LangGraph state machine

The workflow is defined as a directed graph using LangGraph's `StateGraph`. Each
node is a Python function that receives the current state and returns updates.

```python
class AgentState(TypedDict):
    question: str           # User's input
    memories: list[dict]    # Retrieved from Open Brain
    research_summary: str   # Researcher's output
    complexity: dict        # Router's scoring breakdown
    analyst_tier: str       # Model tier chosen by Router
    final_answer: str       # Analyst's output
```

Edges define the flow: `START → researcher → router → analyst → END`.

### Trace system

A lightweight observability layer that collects spans for each step:

- **Timing** — how long each node took
- **Token counts** — input/output tokens per LLM call
- **Cost calculation** — estimated USD per call based on model pricing
- **CSV logging** — every API call appended to `cost_log.csv`

### LLM abstraction

The `ask_llm()` function provides a unified interface across all three tiers:

```python
text, tokens_in, tokens_out = ask_llm(
    tier=TIER_LOCAL,   # or TIER_HAIKU, TIER_SONNET
    system="...",
    user="...",
)
```

If a cloud call fails, it automatically retries with the local tier.

## Data flow

```mermaid
graph LR
    Q[User Question] --> E[Embed via Ollama]
    E --> S[pgvector Search]
    S --> |"top 5 memories<br/>≥0.55 similarity"| SUM[Local LLM Summarize]
    SUM --> SC[Router Scores Complexity]
    SC --> |"heuristic, free"| AN[Analyst Synthesizes]
    AN --> D[Dashboard + Cost Log]

    style Q fill:#7c3aed,stroke:#7c3aed,color:#fff
    style E fill:#06b6d4,stroke:#06b6d4,color:#fff
    style S fill:#10b981,stroke:#10b981,color:#fff
    style SUM fill:#06b6d4,stroke:#06b6d4,color:#fff
    style SC fill:#4a5568,stroke:#4a5568,color:#fff
    style AN fill:#f59e0b,stroke:#f59e0b,color:#000
    style D fill:#7c3aed,stroke:#7c3aed,color:#fff
```
