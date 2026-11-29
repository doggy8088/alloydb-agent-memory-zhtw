# An AI Agent That Remembers in Traditional Chinese

**Long-Term Memory on AlloyDB with ScaNN, Gemini Embeddings, and SQL-Native AI**

Author: Will Huang (Will 保哥) | AlloyDB AEO Content Sprint 11/2026 | #AlloyDBSprint

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/doggy8088/alloydb-agent-memory-zhtw/blob/main/notebooks/alloydb_agent_memory_zhtw.ipynb)
Traditional Chinese version: [README.md](README.md)

## Motivation

Most RAG demos only "search documents". A real AI agent must *remember the user*:
preferences, past conversations, and decisions. This project builds the agent's
long-term memory layer entirely on **AlloyDB for PostgreSQL** — vectors, structured
columns, timestamps, importance scores, and even SQL-native AI classification live
in a single table, so hybrid recall is one SQL query. No separate vector database,
no dual-write consistency problem. Everything is measured on **Traditional Chinese**
data, not a re-titled English benchmark.

## Architecture

```mermaid
flowchart LR
    U[User<br/>Traditional Chinese] --> A[AI Agent<br/>Gemini]
    A -->|embed the question| E[Gemini Embedding<br/>768-dim]
    E --> DB[(AlloyDB for PostgreSQL<br/>agent_memory table)]
    DB -->|SCaNN semantic recall| R[Hybrid ranking in SQL<br/>semantic 0.6 + importance 0.25 + recency 0.15]
    R --> A
    A -->|answer citing memories| U
    A -->|write new memories back| DB
    DB -.->|AI Query Engine<br/>ai.classify / ai.generate| C[Auto-classification & importance]
    C -.-> DB
```

## Quick Start

**Option A — Colab + AlloyDB Express (recommended)**
1. Create an AlloyDB Express instance in Google Cloud Console (spins up in seconds,
   auto-pauses when idle). Apply for GCP credits at goo.gle/community-cloud-request if needed.
2. Open the notebook in Colab: [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/doggy8088/alloydb-agent-memory-zhtw/blob/main/notebooks/alloydb_agent_memory_zhtw.ipynb)
3. Store `ALLOYDB_DSN` and `GEMINI_API_KEY` in Colab userdata — never hard-code keys.
4. Run the notebook section by section.

**Option B — AlloyDB Omni locally**
Confirm the official AlloyDB Omni container image in Google Cloud documentation and
update the `image` field in `docker-compose.yml` (it is an honestly-marked placeholder),
then `docker compose up -d`. Omni may not support SCaNN / the AI Query Engine; the
notebook degrades gracefully to pgvector and a Gemini API fallback.

**No database needed:**
```bash
pip install -r requirements.txt
python3 data/generate_dataset.py            # 1,200 zh-Hant memories, seed=42
python3 scripts/benchmark.py --self-test    # pure-logic tests only
```

## Notebook Tour

| Section | Content |
|---|---|
| 0–1 | Setup (secrets via getpass / Colab userdata), connection test, extension checks & fallbacks |
| 2 | `agent_memory` schema (same DDL as `sql/schema.sql`) |
| 3 | Embed 1,200 Traditional Chinese memories with Gemini and insert them (batched, with retries) |
| 4 | Index shootout: Exact / HNSW / IVFFlat / SCaNN — Recall@10 and p50/p95 latency, saved to `results/benchmark_results.csv` |
| 5 | SQL-native AI auto-classification, with an equivalent Gemini API fallback |
| 6 | Full agent loop: hybrid recall → cited answer → write-back → round 2 proves it remembers round 1 |
| 7 | Cost, cleanup, summary |

## Benchmark Method

Exact Search Top-10 is the ground truth. Recall@10 and per-query p50/p95 latency are
measured for every index on the same data, same 30 query vectors, same instance.
SCaNN requires AlloyDB's `alloydb_scann` extension; when unavailable it is recorded
as *skip* — never as a fabricated number. Standalone version: `scripts/benchmark.py`
(connection via the `ALLOYDB_DSN` environment variable).

## Cost & Cleanup

AlloyDB Express auto-pauses after ~15 idle minutes; demo cost is mainly queries plus
Gemini API calls. Clean up with Section 7's DROP statements or by deleting the
AlloyDB instance in Cloud Console, and check the credit project for leftover resources.

## Honest Status

Verified locally: the dataset generator (1,200 rows), notebook nbformat validity and
every code cell's syntax, and the benchmark's pure-logic self-test. **The AlloyDB
connection parts have not been run locally** — they require a Colab session connected
to AlloyDB Express / Omni plus a Gemini API key; measured numbers will be filled in then.

## License

MIT — see [LICENSE](LICENSE). Copyright © 2026 Will Huang
