# Research: Phase 1 — Bronze Tier (Foundation)

**Branch**: `001-phase-1-bronze` | **Date**: 2026-02-19
**Status**: Complete — all unknowns resolved

---

## Decision 1: Python Package Manager

**Decision**: `uv`

**Rationale**: 10–100x faster than pip (Rust implementation, parallel resolution). All-in-one
replacement for pip + venv + pip-tools. Shared global cache reduces WSL2 disk overhead.
Drop-in familiar syntax (`uv add`, `uv run`). Aligns with skill definitions across all 6 skills.

**Alternatives considered**:
- `pip` + `virtualenv`: Mature but slow; adds friction in tight dev loops.
- `poetry`: Overly prescriptive for a lightweight sentinel/orchestrator; unnecessary ceremony.

---

## Decision 2: Watchdog Event Strategy

**Decision**: `on_closed()` handler + 1-second debounce dict

**Rationale**: `on_closed()` fires only after the file descriptor is fully closed on Linux
(inotify), guaranteeing the file is completely written before processing. Timestamp-based
debounce dict (1.0s cooldown) prevents double-firing from rapid OS events. Filter
`event.is_directory` and `event.is_synthesized` to skip irrelevant events.

**Alternatives considered**:
- `on_created()` alone with sleep: Introduces race condition on slow writes.
- inode-based deduplication sets: Overkill for Phase 1; timestamp cache is sufficient.

---

## Decision 3: Metadata Sidecar Format

**Decision**: YAML front-matter in `.meta.md` companion files

**Rationale**: Natively indexed by Obsidian's Properties system (queryable via Dataview).
Human-readable in vault. Flat schema (source, arrived_at, file_type, status) fits perfectly
in front-matter. Original task file content remains unmodified.

**Alternatives considered**:
- Separate `.json` sidecar: Breaks Obsidian native support.
- Inline Dataview fields: Less readable; mixes metadata syntax with notes.

---

## Decision 4: Anthropic SDK Call Pattern

**Decision**: Non-streaming `client.messages.create()` with `claude-sonnet-4-5-20250929`

**Rationale**: Phase 1 tasks are small (< 2k tokens expected output). Non-streaming returns
a complete `Message` object immediately — no event handling required. Sonnet 4.5 balances
cost and capability for simple read→decide→act reasoning. Upgrade to streaming in Phase 2+
when multi-step reasoning or document processing exceeds 20k tokens.

**Alternatives considered**:
- Streaming from the start: Unnecessary complexity for Phase 1 scope.
- Opus 4.5: 3x cost premium unjustified for Phase 1 simple reasoning tasks.

---

## Decision 5: Dashboard.md Write Strategy

**Decision**: Atomic write — temp file + `os.replace()` + `os.fsync()`

**Rationale**: `os.replace()` is POSIX-atomic on Linux. Dashboard.md is never in an
intermediate state (half-written, corrupted). `os.fsync()` before rename ensures
kernel buffer flush. Temp file must reside in the same directory as target (same partition)
to guarantee atomicity.

**Alternatives considered**:
- Direct `open(target, 'w')`: Risky; file is half-written if process crashes mid-write.
- `fcntl`/`flock` locking: Obsidian doesn't use advisory locks; locking provides no protection.
