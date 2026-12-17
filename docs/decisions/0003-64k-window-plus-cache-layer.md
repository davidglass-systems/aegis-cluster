# ADR 0003: Keep a 64k window and add a cache layer, instead of moving to 128k

- **Status:** pilot approved and queued for build; **no results yet**
- **Date decided:** 2026-12-13
- **Reversibility:** easy

## Context
Long agent sessions hit the 65,536-token window. My sizing analysis (2026-12-12) showed memory is not the constraint: at 16-bit KV precision the cache costs about 1.4 GiB at 64k and about 2.75 GiB at 128k, because only 10 of 40 layers use full attention, and the model's native window is 262,144. The real constraints are prompt-processing time (not yet measured at long lengths), the 600-second server timeout, prompt-cache size, and answer quality at long range (not measured). My first recommendation was to double the window to 128k.

## Options considered
1. **Raise the window to 128k.** Cheap in memory, but it changes the production model profile (a core-node change) before I know whether long-context quality and prefill time are acceptable.
2. **Cache and recall layer first.** Tune the agent runtime's own compaction settings, then pilot a context engine that captures every turn deterministically, summarizes into a recoverable tree and lets the agent search and expand old material. This avoids relying on a small local model to decide what to save.
3. **Do nothing.**

## Decision
Option 2, piloted on one agent profile, with the window left at 64k to see whether it is enough once old context is recoverable. The 128k change was dropped and no model-server profile changes.

## Consequences
- No core-node change is needed; the pilot lives on the edge node and can be undone by removing one plugin.
- If 64k plus cache is not enough, 128k is still the cheap fallback (its memory cost is known).

## Evidence
- Memory arithmetic and the architecture facts are measured or read from the model file.
- **Unproven:** whether the cache layer actually keeps long sessions productive. The pilot is queued for build, so I have no results to report. I will not claim any until I have measured them.
