# ADR 0007: Adopt combined MTP plus n-gram speculation, not standalone n-gram

- **Status:** accepted; live since 2026-12-07
- **Reversibility:** easy (automatic rollback path is the same code as the undo)

## Context
The served model carries its own multi-token-prediction (MTP) layer, so no separate draft model is needed. n-gram speculation needs no extra model either. I wanted the measured fastest mode that kept quality identical on my tasks and fit comfortably in memory.

## Options considered
Six arms were benchmarked on the production binary and model: baseline, standalone n-gram, and MTP with a maximum of 1, 2 and 3 draft tokens, and MTP plus n-gram at 3. A separate 4B draft model was deferred up front: with a 3B-active mixture-of-experts target, a draft model of similar per-token cost was expected to add little, and the model's own MTP layer was available.

## Decision
MTP plus n-gram at a maximum of 3 draft tokens. It met the fixed go criterion: at least 15% median decode gain on two of three task types with quality parity and no memory alarm. Standalone n-gram failed on this build and model in two sittings and was not adopted.

## Consequences
- Decode throughput roughly 1.6 to 2.0 times the baseline in later runs (see [benchmark 001](../../benchmarks/001-x3-local-inference.md)).
- Run-to-run variance is real, so I quote ranges.
- I accepted the benchmark sitting with a recorded deviation (five of six arms measured, one 64k probe skipped) instead of rewriting the criterion.

## Evidence
See the benchmark for the numbers. Not yet proven: a live rollback drill (the rollback is the same code as the undo and runs automatically on failure, but I have not rehearsed it on production).
