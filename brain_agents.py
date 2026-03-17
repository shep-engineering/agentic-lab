"""
Two-Agent LangGraph Workflow with 3-Tier Model Routing

WHAT THIS DOES:
  You ask a question. Two agents collaborate to answer it:

  1. RESEARCHER agent — searches your Open Brain for relevant memories
  2. ANALYST agent   — reads what the Researcher found and writes a synthesis

MODEL ROUTING (3 tiers):
  Tier 0: LOCAL  (qwen2.5:14b via Ollama) — FREE, ~5-10s
  Tier 1: HAIKU  (Claude API)             — ~$0.001/run
  Tier 2: SONNET (Claude API)             — ~$0.01/run

USAGE:
  python brain_agents.py "What decisions have I made about open-brain?"
"""

import csv
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import psycopg2
import psycopg2.extras
import requests
from anthropic import Anthropic
from dotenv import load_dotenv
from langgraph.graph import StateGraph, START, END
from typing_extensions import TypedDict

load_dotenv()

# Fix Windows console encoding for box-drawing characters
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]

# ─── Configuration ────────────────────────────────────────────────────────────

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/openbrain")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_EMBEDDING_MODEL = os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text")

TIER_LOCAL = "local"
TIER_HAIKU = "haiku"
TIER_SONNET = "sonnet"

OLLAMA_CHAT_MODEL = os.getenv("OLLAMA_CHAT_MODEL", "qwen2.5:14b")
MODEL_HAIKU = "claude-haiku-4-5-20251001"
MODEL_SONNET = "claude-sonnet-4-20250514"

TIER_LABELS = {
    TIER_LOCAL: f"Local ({OLLAMA_CHAT_MODEL})",
    TIER_HAIKU: f"Haiku ({MODEL_HAIKU})",
    TIER_SONNET: f"Sonnet ({MODEL_SONNET})",
}
TIER_COSTS = {TIER_LOCAL: "$0.000", TIER_HAIKU: "~$0.001", TIER_SONNET: "~$0.01"}

claude = Anthropic()

COST_LOG = Path(__file__).parent / "cost_log.csv"


# ─── Cost Logger ──────────────────────────────────────────────────────────────
#
# Appends every API call to cost_log.csv so you always know your exact spend.
# Local calls are logged too (at $0) for completeness.

def log_cost(tier: str, model: str, tokens_in: int, tokens_out: int, cost: float, node: str):
    """Append a row to cost_log.csv. Creates the file with headers if needed."""
    write_header = not COST_LOG.exists()
    with open(COST_LOG, "a", newline="") as f:
        writer = csv.writer(f)
        if write_header:
            writer.writerow(["timestamp", "node", "tier", "model", "tokens_in", "tokens_out", "cost_usd"])
        writer.writerow([
            datetime.now().isoformat(timespec="seconds"),
            node, tier, model, tokens_in, tokens_out, f"{cost:.6f}",
        ])


def get_total_spend() -> tuple[float, int]:
    """Read cost_log.csv and return (total_cost, run_count)."""
    if not COST_LOG.exists():
        return 0.0, 0
    total = 0.0
    runs = 0
    with open(COST_LOG, "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            total += float(row["cost_usd"])
            runs += 1
    return total, runs


# ─── Trace / Dashboard ────────────────────────────────────────────────────────
#
# Collects timing, token counts, and step details for the run summary.
# Think of it like a mini OpenTelemetry — each step records a span.

class Trace:
    """Lightweight run tracer. Collects spans for the dashboard."""

    def __init__(self):
        self.spans: list[dict] = []
        self.run_start = time.time()

    def span(self, node: str, tier: str = "", detail: str = ""):
        """Start a new span. Returns a context dict — call span_end() when done."""
        return {
            "node": node,
            "tier": tier,
            "detail": detail,
            "start": time.time(),
            "tokens_in": 0,
            "tokens_out": 0,
            "cost": 0.0,
        }

    def span_end(self, span: dict, tokens_in: int = 0, tokens_out: int = 0):
        """Finish a span and record it."""
        span["elapsed"] = round(time.time() - span["start"], 2)
        span["tokens_in"] = tokens_in
        span["tokens_out"] = tokens_out

        # Estimate cost
        if span["tier"] == TIER_HAIKU:
            span["cost"] = (tokens_in * 0.80 + tokens_out * 4.0) / 1_000_000
        elif span["tier"] == TIER_SONNET:
            span["cost"] = (tokens_in * 3.0 + tokens_out * 15.0) / 1_000_000
        else:
            span["cost"] = 0.0

        # Log to CSV
        model_name = ""
        if span["tier"] == TIER_LOCAL:
            model_name = OLLAMA_CHAT_MODEL
        elif span["tier"] == TIER_HAIKU:
            model_name = MODEL_HAIKU
        elif span["tier"] == TIER_SONNET:
            model_name = MODEL_SONNET
        if span["tier"]:  # only log LLM calls, not embedding/heuristic steps
            log_cost(span["tier"], model_name, tokens_in, tokens_out, span["cost"], span["node"])

        self.spans.append(span)

    def print_dashboard(self):
        """Print the visual run dashboard."""
        total_time = round(time.time() - self.run_start, 2)
        total_cost = sum(s["cost"] for s in self.spans)
        total_in = sum(s["tokens_in"] for s in self.spans)
        total_out = sum(s["tokens_out"] for s in self.spans)

        w = 64  # dashboard width

        print(f"\n  {'='*w}")
        print(f"  {'RUN DASHBOARD':^{w}}")
        print(f"  {'='*w}")

        # Graph visualization
        print(f"  {'':2}GRAPH FLOW:")
        nodes_hit = [s["node"] for s in self.spans]
        flow_parts = []
        for name in ["researcher", "router", "analyst"]:
            if name in nodes_hit:
                s = next(sp for sp in self.spans if sp["node"] == name)
                tier_tag = f" [{s['tier']}]" if s['tier'] else ""
                flow_parts.append(f"[{name}{tier_tag} {s['elapsed']}s]")
            else:
                flow_parts.append(f"[{name}]")
        print(f"  {'':4}START → {' → '.join(flow_parts)} → END")

        # Step details
        print(f"\n  {'':2}STEP DETAILS:")
        print(f"  {'':4}{'Step':<14} {'Model':<28} {'Time':>6} {'In':>7} {'Out':>7} {'Cost':>8}")
        print(f"  {'':4}{'-'*14} {'-'*28} {'-'*6} {'-'*7} {'-'*7} {'-'*8}")
        for s in self.spans:
            model_label = TIER_LABELS.get(s["tier"], s.get("detail", "—"))
            cost_str = "FREE" if s["cost"] == 0 else f"${s['cost']:.5f}"
            tok_in = str(s["tokens_in"]) if s["tokens_in"] else "—"
            tok_out = str(s["tokens_out"]) if s["tokens_out"] else "—"
            print(f"  {'':4}{s['node']:<14} {model_label:<28} {s['elapsed']:>5}s {tok_in:>7} {tok_out:>7} {cost_str:>8}")

        # Totals
        print(f"\n  {'':2}TOTALS:")
        cost_str = "FREE" if total_cost == 0 else f"${total_cost:.5f}"
        print(f"  {'':4}Time: {total_time}s | Tokens: {total_in} in / {total_out} out | Cost: {cost_str}")

        # Cost bar (visual!)
        if total_cost == 0:
            bar = "+" * 20
            print(f"  {'':4}Budget: [{bar}] $0.00 — all local, your GPUs did the work")
        else:
            # Scale: $0.01 = full bar
            filled = min(int(total_cost / 0.01 * 20), 20)
            empty = 20 - filled
            bar = "#" * filled + "." * empty
            print(f"  {'':4}Budget: [{bar}] {cost_str}")

        # Lifetime spend from CSV
        lifetime_cost, lifetime_calls = get_total_spend()
        remaining = 5.00 - lifetime_cost  # assuming $5 budget
        print(f"\n  {'':2}LIFETIME (from cost_log.csv):")
        print(f"  {'':4}API calls: {lifetime_calls} | Total spend: ${lifetime_cost:.5f} | Remaining: ~${remaining:.4f} of $5.00")

        print(f"  {'='*w}\n")


# Global trace for the current run
trace = Trace()


# ─── LLM Helpers ──────────────────────────────────────────────────────────────

def ask_local(system: str, user: str, max_tokens: int = 512) -> tuple[str, int, int]:
    """Call local Ollama. Returns (text, input_tokens, output_tokens)."""
    resp = requests.post(
        f"{OLLAMA_BASE_URL}/api/chat",
        json={
            "model": OLLAMA_CHAT_MODEL,
            "stream": False,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "options": {"num_predict": max_tokens},
        },
        timeout=120,
    )
    resp.raise_for_status()
    data = resp.json()
    text = data["message"]["content"]
    # Ollama reports token counts in the response
    tok_in = data.get("prompt_eval_count", 0)
    tok_out = data.get("eval_count", 0)
    return text, tok_in, tok_out


def ask_claude(system: str, user: str, model: str = MODEL_HAIKU, max_tokens: int = 512) -> tuple[str, int, int]:
    """Direct Anthropic SDK call. Returns (text, input_tokens, output_tokens)."""
    response = claude.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    text = response.content[0].text
    tok_in = response.usage.input_tokens
    tok_out = response.usage.output_tokens
    return text, tok_in, tok_out


def ask_llm(tier: str, system: str, user: str, max_tokens: int = 512) -> tuple[str, int, int]:
    """Unified interface. Returns (text, input_tokens, output_tokens).

    If a cloud call fails (no credits, rate limit, network), automatically
    falls back to local so your workflow never crashes.
    """
    if tier == TIER_LOCAL:
        return ask_local(system, user, max_tokens)

    try:
        if tier == TIER_HAIKU:
            return ask_claude(system, user, MODEL_HAIKU, max_tokens)
        elif tier == TIER_SONNET:
            return ask_claude(system, user, MODEL_SONNET, max_tokens)
        else:
            raise ValueError(f"Unknown tier: {tier}")
    except Exception as e:
        print(f"         ! API call failed: {e}")
        print(f"         ! Falling back to Local ({OLLAMA_CHAT_MODEL})...")
        return ask_local(system, user, max_tokens)


# ─── Model Router ─────────────────────────────────────────────────────────────

COMPLEX_PATTERNS = re.compile(
    r"\b(compare|contrast|analyze|why|trade-?off|pros?\s+and\s+cons?|"
    r"architecture|design|strategy|plan|recommend|should\s+i|"
    r"difference|between|versus|vs\.?|evaluate|assess)\b",
    re.IGNORECASE,
)

THRESHOLD_HAIKU = int(os.getenv("THRESHOLD_HAIKU", "6"))
THRESHOLD_SONNET = int(os.getenv("THRESHOLD_SONNET", "10"))


def score_complexity(question: str, memories: list[dict]) -> dict:
    """Score task complexity using heuristics. No LLM call — free."""
    scores = {}

    pattern_matches = COMPLEX_PATTERNS.findall(question)
    scores["question_complexity"] = min(len(pattern_matches) * 2, 6)

    n = len(memories)
    if n <= 2:
        scores["memory_volume"] = 0
    elif n <= 4:
        scores["memory_volume"] = 2
    else:
        scores["memory_volume"] = 4

    projects = {m["project"] for m in memories if m["project"]}
    types = {m["type"] for m in memories}
    diversity = len(projects) + len(types)
    scores["topic_diversity"] = min(diversity, 5)

    if len(memories) >= 2:
        sims = [m["similarity"] for m in memories]
        spread = max(sims) - min(sims)
        scores["similarity_spread"] = round(spread * 10, 1)
    else:
        scores["similarity_spread"] = 0

    scores["total"] = round(sum(scores.values()), 1)
    return scores


def pick_tier(scores: dict) -> str:
    total = scores["total"]
    if total >= THRESHOLD_SONNET:
        return TIER_SONNET
    elif total >= THRESHOLD_HAIKU:
        return TIER_HAIKU
    return TIER_LOCAL


# ─── Open Brain Database Access ───────────────────────────────────────────────

def get_embedding(text: str) -> list[float]:
    resp = requests.post(
        f"{OLLAMA_BASE_URL}/api/embed",
        json={"model": OLLAMA_EMBEDDING_MODEL, "input": text},
    )
    resp.raise_for_status()
    return resp.json()["embeddings"][0]


MIN_SIMILARITY = 0.55

def search_brain(query: str, limit: int = 5) -> list[dict]:
    embedding = get_embedding(query)
    vec_str = "[" + ",".join(str(x) for x in embedding) + "]"

    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, content, metadata, created_at, project,
                       round((1 - (embedding <=> %s::vector))::numeric, 4) AS similarity
                FROM memories
                WHERE (1 - (embedding <=> %s::vector)) >= %s
                ORDER BY embedding <=> %s::vector
                LIMIT %s
                """,
                (vec_str, vec_str, MIN_SIMILARITY, vec_str, limit),
            )
            rows = cur.fetchall()
            return [
                {
                    "id": r["id"],
                    "content": r["content"][:200],
                    "similarity": float(r["similarity"]),
                    "type": (r["metadata"] or {}).get("type", "note"),
                    "project": r["project"] or "",
                }
                for r in rows
            ]
    finally:
        conn.close()


# ─── LangGraph State ──────────────────────────────────────────────────────────

class AgentState(TypedDict):
    question: str
    memories: list[dict]
    research_summary: str
    complexity: dict
    analyst_tier: str
    final_answer: str


# ─── Node 1: Researcher (always LOCAL — free) ────────────────────────────────

def researcher_node(state: AgentState) -> dict:
    question = state["question"]

    # Trace: embedding step
    span_embed = trace.span("researcher", detail="embedding")
    print(f"\n  [1/4] RESEARCHER > Embedding query via {OLLAMA_EMBEDDING_MODEL}...")
    memories = search_brain(question, limit=5)
    trace.span_end(span_embed)
    print(f"         Found {len(memories)} memories (>={MIN_SIMILARITY} similarity)")

    if not memories:
        return {
            "memories": [],
            "research_summary": "No relevant memories found in Open Brain.",
        }

    # Show memories found
    print(f"\n         {'ID':>4}  {'Sim':>5}  {'Type':<10} {'Preview'}")
    print(f"         {'─'*4}  {'─'*5}  {'─'*10} {'─'*40}")
    for m in memories:
        preview = m["content"][:50].replace("\n", " ")
        print(f"         {m['id']:>4}  {m['similarity']:>5}  {m['type']:<10} {preview}...")

    # Trace: LLM summarization
    memory_text = "\n".join(
        f"[{m['id']}] ({m['type']}, sim={m['similarity']}) {m['content']}"
        for m in memories
    )

    span_llm = trace.span("researcher", tier=TIER_LOCAL)
    print(f"\n  [2/4] RESEARCHER > Summarizing with {OLLAMA_CHAT_MODEL} (FREE)...")
    summary, tok_in, tok_out = ask_llm(
        tier=TIER_LOCAL,
        system="Summarize these database memories. Be factual and brief.",
        user=f"Question: {question}\n\nMemories:\n{memory_text}",
        max_tokens=512,
    )
    trace.span_end(span_llm, tok_in, tok_out)
    print(f"         Tokens: {tok_in} in / {tok_out} out")

    return {"memories": memories, "research_summary": summary}


# ─── Node 2: Router (no LLM — free) ──────────────────────────────────────────

def router_node(state: AgentState) -> dict:
    span = trace.span("router", detail="heuristic")
    scores = score_complexity(state["question"], state["memories"])
    tier = pick_tier(scores)
    trace.span_end(span)

    print(f"\n  [3/4] ROUTER > Scoring complexity (FREE — no LLM call)...")
    print(f"         Question complexity : {scores['question_complexity']}")
    print(f"         Memory volume       : {scores['memory_volume']}")
    print(f"         Topic diversity     : {scores['topic_diversity']}")
    print(f"         Similarity spread   : {scores['similarity_spread']}")
    print(f"         ─────────────────────────")
    print(f"         TOTAL                {scores['total']}  ", end="")

    # Visual threshold indicator
    t = scores["total"]
    if t < THRESHOLD_HAIKU:
        bar_pos = int(t / THRESHOLD_SONNET * 20)
        bar = "=" * bar_pos + ">" + "." * (19 - bar_pos)
        print(f"[{bar}] → LOCAL (FREE)")
    elif t < THRESHOLD_SONNET:
        bar_pos = int(t / THRESHOLD_SONNET * 20)
        bar = "=" * bar_pos + ">" + "." * (19 - bar_pos)
        print(f"[{bar}] → HAIKU (~$0.001)")
    else:
        print(f"[{'='*19}>] → SONNET (~$0.01)")

    return {"complexity": scores, "analyst_tier": tier}


# ─── Node 3: Analyst ─────────────────────────────────────────────────────────

def analyst_node(state: AgentState) -> dict:
    if not state["memories"]:
        span = trace.span("analyst", detail="skip")
        trace.span_end(span)
        return {"final_answer": state["research_summary"]}

    tier = state["analyst_tier"]
    span = trace.span("analyst", tier=tier)
    print(f"\n  [4/4] ANALYST > Synthesizing with {TIER_LABELS[tier]}...")

    answer, tok_in, tok_out = ask_llm(
        tier=tier,
        system=(
            "Answer the question using the research provided. "
            "Identify patterns and flag gaps. Be direct."
        ),
        user=(
            f"Question: {state['question']}\n\n"
            f"Research:\n{state['research_summary']}"
        ),
        max_tokens=1024,
    )
    trace.span_end(span, tok_in, tok_out)
    cost_str = "FREE" if span["cost"] == 0 else f"${span['cost']:.5f}"
    print(f"         Tokens: {tok_in} in / {tok_out} out | Cost: {cost_str}")

    return {"final_answer": answer}


# ─── Build the Graph ──────────────────────────────────────────────────────────

def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("researcher", researcher_node)
    graph.add_node("router", router_node)
    graph.add_node("analyst", analyst_node)

    graph.add_edge(START, "researcher")
    graph.add_edge("researcher", "router")
    graph.add_edge("router", "analyst")
    graph.add_edge("analyst", END)

    return graph.compile()


# ─── Run it ───────────────────────────────────────────────────────────────────

def main():
    global trace

    if len(sys.argv) < 2:
        print("Usage: python brain_agents.py \"your question here\"")
        print()
        print("Examples:")
        print('  python brain_agents.py "What do I know about Open Brain?"')
        print('  python brain_agents.py "Compare my decisions about auth vs logging"')
        print('  python brain_agents.py "What bugs have been fixed?"')
        sys.exit(1)

    question = " ".join(sys.argv[1:])

    print(f"\n  {'─'*64}")
    print(f"  AGENTIC LAB — Two-Agent Workflow with 3-Tier Model Routing")
    print(f"  {'─'*64}")
    print(f"  Question: {question}")
    print(f"  Tiers: Local={OLLAMA_CHAT_MODEL} | Haiku | Sonnet")
    print(f"  Brain: {DATABASE_URL.split('@')[1] if '@' in DATABASE_URL else DATABASE_URL}")

    trace = Trace()
    workflow = build_graph()

    result = workflow.invoke({
        "question": question,
        "memories": [],
        "research_summary": "",
        "complexity": {},
        "analyst_tier": TIER_LOCAL,
        "final_answer": "",
    })

    # Final answer
    print(f"\n  {'─'*64}")
    print(f"  ANSWER")
    print(f"  {'─'*64}")
    print(result["final_answer"])

    # Dashboard
    trace.print_dashboard()


if __name__ == "__main__":
    main()
