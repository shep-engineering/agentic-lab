# Adding New Agents

The workflow can be extended with additional agents by adding new nodes to the
LangGraph state machine.

## Step 1: Extend the state

Add any new fields your agent needs to `AgentState`:

```python
class AgentState(TypedDict):
    question: str
    memories: list[dict]
    research_summary: str
    complexity: dict
    analyst_tier: str
    final_answer: str
    # New fields for your agent
    validation_result: str      # example: fact-checker output
```

## Step 2: Write the node function

Every node follows the same contract:

```python
def my_new_node(state: AgentState) -> dict:
    """Node description."""
    # Read from state
    answer = state["final_answer"]

    # Do work (use ask_llm for LLM calls)
    result, tok_in, tok_out = ask_llm(
        tier=TIER_LOCAL,  # or use state["analyst_tier"]
        system="Your system prompt here.",
        user=f"Input: {answer}",
    )

    # Return state updates
    return {"validation_result": result}
```

## Step 3: Add to the graph

```python
def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("researcher", researcher_node)
    graph.add_node("router", router_node)
    graph.add_node("analyst", analyst_node)
    graph.add_node("validator", my_new_node)      # new

    graph.add_edge(START, "researcher")
    graph.add_edge("researcher", "router")
    graph.add_edge("router", "analyst")
    graph.add_edge("analyst", "validator")         # new
    graph.add_edge("validator", END)               # new

    return graph.compile()
```

## Step 4: Add tracing

Wrap your LLM calls with trace spans for dashboard visibility:

```python
def my_new_node(state: AgentState) -> dict:
    span = trace.span("validator", tier=TIER_LOCAL)

    result, tok_in, tok_out = ask_llm(...)

    trace.span_end(span, tok_in, tok_out)
    return {"validation_result": result}
```

## Example: Fact-checker agent

A post-analyst agent that validates the answer against the original memories:

```python
def fact_checker_node(state: AgentState) -> dict:
    """Check if the analyst's answer is supported by the research."""
    if not state["memories"]:
        return {"validation_result": "No memories to validate against."}

    span = trace.span("fact_checker", tier=TIER_LOCAL)

    result, tok_in, tok_out = ask_llm(
        tier=TIER_LOCAL,
        system=(
            "Compare the answer against the research. Flag any claims "
            "not supported by the source memories. Be specific."
        ),
        user=(
            f"Research:\n{state['research_summary']}\n\n"
            f"Answer:\n{state['final_answer']}"
        ),
    )

    trace.span_end(span, tok_in, tok_out)
    print(f"  FACT-CHECKER: {result[:100]}...")
    return {"validation_result": result}
```

## Conditional routing example

Instead of a linear chain, route to different agents based on state:

```python
def route_by_tier(state: AgentState) -> str:
    """Send complex queries to a deep analyst, simple ones to fast analyst."""
    if state["analyst_tier"] == TIER_SONNET:
        return "deep_analyst"
    return "fast_analyst"

def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("researcher", researcher_node)
    graph.add_node("router", router_node)
    graph.add_node("fast_analyst", fast_analyst_node)
    graph.add_node("deep_analyst", deep_analyst_node)

    graph.add_edge(START, "researcher")
    graph.add_edge("researcher", "router")
    graph.add_conditional_edges("router", route_by_tier)
    graph.add_edge("fast_analyst", END)
    graph.add_edge("deep_analyst", END)

    return graph.compile()
```
