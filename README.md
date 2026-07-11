# knowledge-graph-vault

A small, from-scratch demonstration of a *personal knowledge graph* vault:
a local, plain-Markdown store where incoming events (emails, calendar
invites, meeting notes) are decomposed into the people, organizations,
projects, and topics they touch, and each of those entities accumulates
its own history over time.

## Why

A common way to give an LLM long-term memory is to compile raw notes
into a wiki: one summary page per topic, regenerated as new information
arrives. That works well when the underlying facts are stable, but it
breaks down for anything that evolves across many separate
conversations, because a wiki page is a snapshot, not a ledger, and
it has no natural way to represent *who* is connected to *what*.

This project stores a knowledge **graph** instead of a set of pages:

- Every event that comes in (a meeting, an email, a calendar invite) is
  broken down into the entities it touches -- a person, an org, a
  project, a topic.
- Each entity is a single Markdown file that is loaded, extended, and
  saved back -- never regenerated from scratch. The same person always
  has the same file, and it just grows a new dated log line every time
  they come up again.
- Entities that appear together in the same event get linked to each
  other (`## Backlinks`), so the graph forms itself as a side effect of
  normal ingestion, no separate linking step required.
- A rolling `Today.md` digest is rebuilt from an append-only ledger, so
  "what's happened lately" is always a single read away instead of a
  full vault re-scan.
- Answering "what do I need to know about X" is a graph read, not a
  search: load X's file, follow one hop of backlinks, done.

It is a compact, dependency-free reimplementation of the *pattern*
behind local-first "second brain" tools -- most notably
[Rowboat](https://github.com/rowboatlabs/rowboat), an open-source
desktop app that builds a similar Markdown/Obsidian-compatible
knowledge graph from your real email, calendar, and meeting notes. This
repo re-implements the underlying data model and query pattern from
scratch with mock sources, for anyone who wants to understand or adapt
the mechanics without installing the full app.

## Code map

```
knowledge-graph-vault/
├── cli.py                   Command-line entry point (init/demo/ingest/today/brief/show)
├── vault/
│   ├── entities.py          EntityRef/EntityType/EntityFile -- the graph's node model
│   │                        + Markdown (de)serialization for each entity file
│   ├── store.py             VaultStore -- all filesystem I/O (entity files, ledger, Today.md)
│   ├── ingest.py            SourceRecord + ingest_record() -- turns one event into entity
│   │                        updates and symmetric backlinks between everything it mentions
│   ├── graph.py             backlinks_of() / neighborhood() -- 1-hop traversal for queries
│   └── today.py             rebuild_today() -- materializes the rolling digest from the ledger
├── sources/
│   └── mock_sources.py      Deterministic mock emails/calendar events/meeting transcripts,
│                            standing in for real Gmail/Calendar/meeting-notes connectors
├── query/
│   └── brief.py             build_brief() -- "prep me for my meeting with X": entity + open
│                            items + one hop of related entities
└── tests/                   Unit tests for storage round-trips, ingest/backlink behavior,
                             graph traversal, and brief generation
```

## How the pieces fit together

```mermaid
flowchart LR
    A[Mock sources\nemail / calendar / meeting transcript] -->|SourceRecord| B[Ingest\nvault/ingest.py]
    B -->|extend, don't overwrite| C[(Entity files\nPeople / Organizations\nProjects / Topics)]
    B -->|append| D[(Ledger\n_ledger.jsonl)]
    D --> E[Today builder\nvault/today.py]
    E --> F[Today.md]
    C --> G[Graph traversal\nvault/graph.py]
    G --> H[Brief\nquery/brief.py]
    H --> I[Compiled brief\nrole, recent log,\nopen items, backlinks]
```

## Try it

```bash
pip install -r requirements.txt

# Ingest the built-in mock records into a fresh vault and build Today.md
python cli.py demo --vault-dir ./demo_vault

# Read the rolling digest
cat ./demo_vault/Today.md

# Ask for a compiled brief on a specific person
python cli.py brief --vault-dir ./demo_vault --who "Sarah Chen"

# Inspect the raw entity file backing that brief
python cli.py show --vault-dir ./demo_vault --who "Sarah Chen"

# Ingest your own events (a JSON list of SourceRecord fields)
python cli.py ingest --vault-dir ./demo_vault --file my_records.json
```

Run the tests with:

```bash
pip install -r requirements.txt
python -m pytest
```

## Notes

- Everything is plain files: Markdown for entities and `Today.md`, JSON
  Lines for the ledger. There is no database and no vendor lock-in.
- No API keys or external services are required -- `sources/mock_sources.py`
  stands in for real email/calendar/meeting-notes connectors. Wiring up a
  real source is a matter of producing `SourceRecord` objects from it and
  calling `ingest_record()`.
- `demo_vault/` (or whatever `--vault-dir` you choose) is generated at
  runtime and is not committed -- see `.gitignore`.
