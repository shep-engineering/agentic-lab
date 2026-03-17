# Open Brain Integration

Agentic Lab uses [Open Brain](https://github.com/shep-engineering/open-brain) as its
context layer --- the system that stores and retrieves memories.

## How it connects

The Researcher agent queries the same PostgreSQL database that Open Brain's MCP
server uses. Instead of going through the MCP protocol (which would add tool
schema overhead), we query pgvector directly.

```mermaid
graph LR
    R[brain_agents.py<br/>Researcher] -->|SQL query| PG[(PostgreSQL<br/>+ pgvector)]
    R -->|embed API| OL[Ollama<br/>nomic-embed-text]

    style R fill:#7c3aed,stroke:#7c3aed,color:#fff
    style PG fill:#10b981,stroke:#10b981,color:#fff
    style OL fill:#06b6d4,stroke:#06b6d4,color:#fff
```

This approach avoids the token overhead described in the
[Apideck article on MCP context bloat](https://www.apideck.com/blog/mcp-server-eating-context-window-cli-alternative):
no tool schemas are loaded into the LLM context, so every token goes toward
actual reasoning.

## Search flow

```python
def search_brain(query: str, limit: int = 5) -> list[dict]:
    # 1. Embed the query (Ollama, free)
    embedding = get_embedding(query)

    # 2. Cosine similarity search in pgvector
    #    Only returns results above MIN_SIMILARITY (0.55)
    rows = cur.execute("""
        SELECT id, content, metadata, project,
               round((1 - (embedding <=> %s::vector))::numeric, 4) AS similarity
        FROM memories
        WHERE (1 - (embedding <=> %s::vector)) >= 0.55
        ORDER BY embedding <=> %s::vector
        LIMIT 5
    """)

    # 3. Return previews (first 200 chars), not full content
    return [{"id": r["id"], "content": r["content"][:200], ...}]
```

### Token-saving decisions

| Decision | Tokens saved | Rationale |
|----------|-------------|-----------|
| Direct SQL instead of MCP | ~500-1400 per tool schema | No tool definitions in LLM context |
| 200-char previews | ~80% per memory | Full content isn't needed for summarization |
| Similarity threshold (0.55) | Variable | Filters out irrelevant noise before LLM sees it |
| Skip `created_at` field | ~20 per memory | Unused metadata removed from LLM input |

## Shared database

Both Agentic Lab and Open Brain's MCP server read from the same `memories`
table. This means:

- Memories captured by **any** MCP client (Claude Code, Windsurf, Cursor, VS
  Code) are searchable by Agentic Lab
- The vector embeddings are identical (both use `nomic-embed-text`)
- No data duplication or sync needed

## Schema reference

The `memories` table (Open Brain v2):

```sql
CREATE TABLE memories (
    id            SERIAL PRIMARY KEY,
    content       TEXT NOT NULL,
    embedding     VECTOR(768),
    metadata      JSONB NOT NULL DEFAULT '{}',
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    project       TEXT NOT NULL DEFAULT '',
    annotation    TEXT NOT NULL DEFAULT '',
    access_count  INTEGER NOT NULL DEFAULT 0,
    last_accessed TIMESTAMPTZ,
    upvotes       INTEGER NOT NULL DEFAULT 0,
    downvotes     INTEGER NOT NULL DEFAULT 0
);
```
