# Tuning Thresholds

The Router's thresholds control how aggressively the system escalates to paid
models. Getting them right is a balance between quality and cost.

## Default thresholds

```
THRESHOLD_HAIKU=6
THRESHOLD_SONNET=10
```

## How to tune

### Step 1: Run several queries and observe

```bash
python brain_agents.py "What bugs have been fixed?"
python brain_agents.py "What decisions were made about auth?"
python brain_agents.py "Compare the trade-offs between X and Y"
```

Watch the Router output for each:

```
  ROUTER > Scoring complexity...
         TOTAL  4.3  → LOCAL (FREE)
         TOTAL  8.4  → HAIKU (~$0.001)
         TOTAL  12.1 → SONNET (~$0.01)
```

### Step 2: Evaluate the answers

Ask yourself:

- Did the LOCAL answer miss important nuance? → **Lower** `THRESHOLD_HAIKU`
- Was the HAIKU answer good enough for that question? → Thresholds are fine
- Did SONNET get triggered on a simple question? → **Raise** `THRESHOLD_SONNET`

### Step 3: Adjust in `.env`

```bash
# More conservative (saves money)
THRESHOLD_HAIKU=8
THRESHOLD_SONNET=12

# More aggressive (better quality)
THRESHOLD_HAIKU=4
THRESHOLD_SONNET=8

# All local (free, for testing)
THRESHOLD_HAIKU=100
THRESHOLD_SONNET=200
```

### Step 4: Iterate

Run the same queries again and compare the answers. The cost_log.csv will show
you exactly what each configuration costs over time.

## Complexity score reference

| Score range | Typical scenario | Recommended tier |
|-------------|------------------|-----------------|
| 0-3 | Simple retrieval, 1-2 memories, no reasoning keywords | Local |
| 4-6 | Moderate retrieval, 3-4 memories, one reasoning keyword | Local or Haiku |
| 7-9 | Multiple topics, diverse memory types, reasoning question | Haiku |
| 10-12 | Cross-project comparison, many memories, wide similarity spread | Sonnet |
| 13+ | Rare — highly complex multi-dimensional query | Sonnet |

## Adding new scoring dimensions

If the four built-in dimensions don't capture your needs, you can add more in
the `score_complexity()` function:

```python
def score_complexity(question: str, memories: list[dict]) -> dict:
    scores = {}

    # ... existing dimensions ...

    # Example: penalize very long questions (likely complex)
    word_count = len(question.split())
    scores["question_length"] = min(word_count // 10, 3)

    scores["total"] = round(sum(scores.values()), 1)
    return scores
```

The new dimension will automatically appear in the Router's dashboard output.
