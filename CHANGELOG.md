# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-03-17

### Added

- Two-agent LangGraph workflow (Researcher + Analyst) with shared state
- 3-tier model routing: Local (Ollama), Haiku (Claude API), Sonnet (Claude API)
- Heuristic complexity scorer with 4 dimensions (question complexity, memory volume, topic diversity, similarity spread)
- Configurable routing thresholds via environment variables
- Open Brain integration (pgvector semantic search for memory retrieval)
- Graceful API fallback — cloud failures automatically fall back to local model
- Rich console dashboard with step-by-step tracing, timing, and token counts
- Local cost tracker (cost_log.csv) with lifetime spend summary
- `.env.example` with all configuration options documented
- Comprehensive README.md with architecture diagram, examples, and related projects
- MkDocs documentation site (Material theme) with 11 pages covering installation, architecture, guides, and API reference
