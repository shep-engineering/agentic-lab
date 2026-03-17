# LangGraph Workflow

LangGraph provides the orchestration layer --- the state machine that connects
agents into a structured workflow.

## Why LangGraph?

LangGraph sits at a sweet spot: it handles workflow orchestration (state
management, directed graphs, conditional routing) without wrapping every API
call in abstraction layers.

| Feature | LangGraph | LangChain | Raw code |
|---------|-----------|-----------|----------|
| State management | Built-in | Manual | Manual |
| Directed graphs | Built-in | No | Manual |
| Conditional routing | Built-in | No | Manual |
| LLM abstraction | Optional | Heavy | None |
| Complexity | Low | High | None |

This project uses LangGraph for orchestration but calls the Anthropic SDK
directly for LLM calls --- getting the best of both worlds.

## Graph definition

```python
def build_graph():
    graph = StateGraph(AgentState)

    # Add nodes (agents)
    graph.add_node("researcher", researcher_node)
    graph.add_node("router", router_node)
    graph.add_node("analyst", analyst_node)

    # Add edges (flow)
    graph.add_edge(START, "researcher")
    graph.add_edge("researcher", "router")
    graph.add_edge("router", "analyst")
    graph.add_edge("analyst", END)

    return graph.compile()
```

## State

State is a `TypedDict` that flows through every node. Each node reads from it
and returns a partial dict of updates, which LangGraph merges back in.

```python
class AgentState(TypedDict):
    question: str           # Immutable — set at start
    memories: list[dict]    # Set by researcher
    research_summary: str   # Set by researcher
    complexity: dict        # Set by router
    analyst_tier: str       # Set by router
    final_answer: str       # Set by analyst
```

## Node contract

Every node is a plain Python function:

```python
def node_name(state: AgentState) -> dict:
    # Read from state
    question = state["question"]

    # Do work
    result = some_processing(question)

    # Return state updates (partial dict)
    return {"field_name": result}
```

LangGraph handles passing state between nodes, error propagation, and
execution order.

## Next steps

This linear graph (`START → A → B → C → END`) is the simplest possible
LangGraph workflow. Future enhancements could include:

**Conditional edges** --- route to different analysts based on the Router's
score:

```python
graph.add_conditional_edges(
    "router",
    lambda state: "deep_analyst" if state["analyst_tier"] == TIER_SONNET else "analyst",
)
```

**Loops** --- send the Analyst's output back to the Researcher if it identifies
gaps:

```python
def should_loop(state):
    if "insufficient data" in state["final_answer"]:
        return "researcher"  # loop back
    return END
```

**Human-in-the-loop** --- pause for approval before executing expensive API
calls:

```python
graph.add_node("approval", human_approval_node)
graph.add_edge("router", "approval")
graph.add_edge("approval", "analyst")
```

**Parallel nodes** --- run multiple researchers concurrently (e.g., one
searches Open Brain, another searches a document store).
