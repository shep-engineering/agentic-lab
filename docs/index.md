# Agentic Lab

A two-agent LangGraph workflow with **3-tier model routing** and Open Brain
integration. Built as a learning project for enterprise-grade agentic AI
patterns.

## What is this?

Agentic Lab is a working example of a multi-agent system that:

- **Searches** your Open Brain memory database using semantic vector search
- **Routes** tasks to the cheapest capable model using free heuristics
- **Synthesizes** answers by chaining two specialized agents via LangGraph

```
[START] --> [RESEARCHER] --> [ROUTER] --> [ANALYST] --> [END]
             qwen2.5:14b      FREE      local/haiku/sonnet
               (FREE)                   (depends on score)
```

## Why does this exist?

This project bridges the gap between theoretical enterprise AI architecture
and hands-on implementation. It demonstrates:

- **Layer 1** (Agent Orchestration) from the Enterprise Agentic Systems design
  document — LangGraph state machines with directed workflow graphs
- **Layer 2** (Context Integration) — Open Brain as an MCP-compatible context
  layer with semantic search over pgvector

## Key design principles

**Cost efficiency**
:   Most runs are free (local models). The router only escalates to paid APIs
    when the data warrants it.

**Transparency**
:   Every step shows timing, token counts, and cost. The dashboard hides nothing.

**Graceful degradation**
:   If the Claude API is unavailable, the system silently falls back to local
    models. Your workflow never crashes.

**Separation of concerns**
:   The Researcher retrieves. The Router decides. The Analyst synthesizes.
    Each agent has one job.

## Quick links

- [Installation](getting-started/installation.md) — Get up and running
- [Architecture overview](architecture/overview.md) — How it all fits together
- [Model routing](architecture/model-routing.md) — The 3-tier system explained
- [Cost management](guides/cost-management.md) — Track and control your spend
