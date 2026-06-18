---
id: S-0001/SRC-repo-context
type: source_note
title: Repository context
description: Local source files and existing evidence surfaces relevant to canonical LOB replay validation.
study_id: S-0001
status: active
---

# Repository Context

Relevant implementation surfaces:

- `src/trilobite_sim/book.py` - Python replay book and order lifecycle methods.
- `src/trilobite_sim/queue.py` - synthetic FIFO price-level queue model.
- `src/trilobite_sim/replay.py` - replay loops and output construction.
- `src/trilobite_sim/events.py` - typed event/action/fill dataclasses.
- `cython/trilobite_sim_cython/` - compiled replay backends.

Existing proof-adjacent tests:

- `tests/test_golden_replay.py`
- `tests/test_lifecycle_replay_fixtures.py`
- `tests/test_book.py`
- `tests/test_queue.py`
- `tests/test_cython_replay_loop.py`
- `tests/test_cython_typed_replay.py`
- `tests/test_cython_typed_side_book.py`

Relevant reference notes:

- `docs/lobster_repo_analysis.md`
- `.external/lobster/`

Trust boundary:

Existing tests are useful engineering evidence, but this study treats them as
context. E-0001 creates a notebook-native independent oracle comparison as the
first scientific evidence surface.
