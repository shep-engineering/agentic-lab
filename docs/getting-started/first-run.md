# First Run

## Running the workflow

```bash
python brain_agents.py "your question here"
```

The workflow executes four steps in sequence:

### Step 1: Researcher — Embedding + Search

The Researcher embeds your question via `nomic-embed-text` and searches Open
Brain using pgvector cosine similarity. Only memories scoring above 0.55
similarity are kept.

```
  [1/4] RESEARCHER > Embedding query via nomic-embed-text...
         Found 5 memories (>=0.55 similarity)

           ID    Sim  Type       Preview
         ────  ─────  ────────── ──────────────────────────
          175  0.6665  note       User is leveraging Open Brain...
```

### Step 2: Researcher — Summarize

The same Researcher node then sends the memories to your local Ollama model for
summarization. This step is always free.

```
  [2/4] RESEARCHER > Summarizing with qwen2.5:14b (FREE)...
         Tokens: 233 in / 114 out
```

### Step 3: Router — Score + Pick Model

The Router scores complexity across four dimensions using heuristics (no LLM
call). It then picks the cheapest model tier.

```
  [3/4] ROUTER > Scoring complexity (FREE — no LLM call)...
         Question complexity : 2
         Memory volume       : 4
         Topic diversity     : 2
         Similarity spread   : 0.4
         ─────────────────────────
         TOTAL                8.4  [================>...] → HAIKU (~$0.001)
```

### Step 4: Analyst — Synthesize

The Analyst generates the final answer using whichever model the Router chose.

```
  [4/4] ANALYST > Synthesizing with Haiku...
         Tokens: 164 in / 392 out | Cost: $0.00170
```

### Dashboard

After the answer is printed, a dashboard summarizes the entire run:

```
  ================================================================
                           RUN DASHBOARD
  ================================================================
    GRAPH FLOW:
      START → [researcher 23.15s] → [router 0.0s] → [analyst [haiku] 3.83s] → END

    STEP DETAILS:
      Step           Model                       Time     In     Out     Cost
      -------------- ------------------------- ------ ------- ------- --------
      researcher     embedding                 23.15s       —       —     FREE
      researcher     Local (qwen2.5:14b)        2.95s     233     114     FREE
      router         heuristic                   0.0s       —       —     FREE
      analyst        Haiku                       3.83s     164     392 $0.00170

    LIFETIME (from cost_log.csv):
      API calls: 2 | Total spend: $0.00086 | Remaining: ~$4.9991 of $5.00
  ================================================================
```

## Example queries

```bash
# Simple — likely stays local (FREE)
python brain_agents.py "What bugs have been fixed?"

# Moderate — may escalate to Haiku
python brain_agents.py "What decisions were made about Open Brain?"

# Complex — likely escalates to Sonnet
python brain_agents.py "Compare the trade-offs between local and cloud models across my projects"
```

## Troubleshooting

**"No relevant memories found"**
:   Your Open Brain database may be empty, or the query is too vague. Try more
    specific search terms.

**"API call failed... Falling back to Local"**
:   The Anthropic API is unreachable (no credits, network issue). The system
    continues with local models. Add credits at console.anthropic.com.

**Slow first run (~20s embedding step)**
:   Ollama needs to load the embedding model into GPU memory on first use.
    Subsequent runs will be 1-2s for this step.
