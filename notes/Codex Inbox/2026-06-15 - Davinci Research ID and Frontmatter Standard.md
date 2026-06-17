- Timestamp: 2026-06-15 00:00:00 CEST
- Topic title: Davinci Research ID and Frontmatter Standard
- Summary: Davinci research files should use readable local IDs in paths and globally unique hierarchical slash IDs in YAML frontmatter. The path is the human interface; frontmatter is the machine interface.
- Key details:
  - Full IDs use slash hierarchy, such as `S-0001/E-0001/W-0001/T-0001`.
  - `id` is globally unique and resolvable by convention.
  - `tag` is optional and human-readable.
  - `title` is a short summary.
  - `description` is one or two sentences maximum.
  - Parent IDs such as `study_id`, `experiment_id`, and `wave_id` are explicit for indexing and validation.
  - `local_id` is the object-local ID, such as `T-0001`.
- Follow-ups:
  - Ensure generated study, experiment, wave, task, result, and notebook records use this frontmatter.
  - Add a future indexer that scans Markdown frontmatter and validates IDs against paths.

# Davinci Research ID And Frontmatter Standard

## Core Rule

Use local IDs in paths and globally resolvable slash IDs in frontmatter.

The path stays readable:

```text
research/studies/S-0001-bybit-btc-basis/
  experiments/E-0001-data-alignment/
    plan/
      waves/W-0001.md
      tasks/todo/T-0001-W-0001.md
```

The full ID is stored in frontmatter:

```yaml
id: S-0001/E-0001/W-0001/T-0001
type: ticket
```

The path is the human interface. The frontmatter is the machine interface.

## Canonical Ticket Frontmatter

```yaml
id: S-0001/E-0001/W-0001/T-0001
type: ticket
tag: load-raw-files
title: Load raw BTCUSDT spot and contract files
description: Locate the raw Bookhoarder files and confirm the available spot, futures, order book, and trade schemas.

study_id: S-0001
experiment_id: E-0001
wave_id: W-0001
local_id: T-0001
status: todo
```

## Field Rules

- `id` is the globally unique hierarchical slash ID.
- `type` is the object type, such as `study`, `experiment`, `wave`, `ticket`, `result`, or `notebook`.
- `tag` is optional and should be included only when useful.
- `title` is a simple summary title.
- `description` is one or two sentences maximum.
- `study_id`, `experiment_id`, and `wave_id` are explicit parent IDs for indexing.
- `local_id` is the object's local ID within its parent context.
- `status` is the lifecycle state.

## Examples

### Study

```yaml
id: S-0001
type: study
tag: bybit-btc-basis
title: Bybit BTC spot/futures basis exploitability
description: Test whether BTC spot/futures price differences on Bybit are exploitable with a market-neutral strategy.
status: active
```

### Experiment

```yaml
id: S-0001/E-0001
type: experiment
tag: data-alignment
title: Data alignment validity
description: Test whether BTC spot and futures observations can be aligned without lookahead or stale-price artifacts.

study_id: S-0001
local_id: E-0001
status: approved
```

### Result

```yaml
id: S-0001/E-0001/R-0001
type: result
title: Data alignment result
description: Structured finding from the data alignment evidence notebook.

study_id: S-0001
experiment_id: E-0001
local_id: R-0001
status: complete
```

### Notebook

```yaml
id: S-0001/E-0001/N-0001
type: notebook
tag: data-alignment
title: Data alignment evidence notebook
description: Reproducible notebook for validating causal alignment of BTC spot and futures observations.

study_id: S-0001
experiment_id: E-0001
local_id: N-0001
status: planned
```

## When To Use A Database

Do not start with a database. Start with strict folders plus Markdown/YAML frontmatter.

A database starts to make sense when the project needs cross-study queries, dashboards, graph lineage, dependency rollups, metric filtering, concurrent writes, or recursive research-state queries.

A practical progression:

```text
Phase 1: strict folders + frontmatter
Phase 2: validation/index script
Phase 3: generated reports from index
Phase 4: SQLite/DuckDB if querying becomes important
```

## Canonical Conversation Reference

> great. so
>
> ```yaml
> id: S-0001/E-0001/W-0001/T-0001
> type: ticket
>
> tag: <human readable string, but only included on some files>
> title: <simple summary title>
> description: <simple summary description, one or two sentences max>
>
> study_id: S-0001
> experiment_id: E-0001
> wave_id: W-0001
> local_id: T-0001
> status: todo
> ```
>
> what do you think about these change to the frontmatter

*I like it. I’d use this with two small refinements.*

First, slash IDs are good if we want them to feel path-like:

```yaml
id: S-0001/E-0001/W-0001/T-0001
```

That is readable and naturally implies hierarchy.

Second, keep `local_id` as the standard object-local identifier. Type-specific aliases like `ticket_id` can be added later if they prove useful, but they are not necessary now.

> beautiful. standardize this with $save-note and then update the skill accordingly

The repo-local skill and documentation were updated to use the slash-ID frontmatter standard.
