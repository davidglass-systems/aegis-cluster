# Case study 1: keeping long agent sessions useful inside a 64k window

**Audience note:** this is the forward-deployed view: a messy need, a constraint, a measured approach, and an honest result.

## Problem
Agents working on long tasks lose context when the window fills, and the usual fix, a long lossy compaction, throws away exactly the details a later step needs. I wanted a way to keep sessions productive without hoping a small local model will remember to save the right things.

## Constraint
- The model is local: a 35B mixture-of-experts at a 65,536-token window on a unified-memory node.
- Raising the window is a change to the production model profile, so it is gated and counted against the daily change budget.
- Small local models often claim to have saved something without calling the memory tool (the runtime's own docs warn of this for models below about 30B), so "let the agent decide what to file" is a weak design.
- Long-context quality and long-prompt processing time were unmeasured, and the server has a 600-second timeout.

## Solution
1. **Measure before changing.** I computed the KV-cache cost from the model's own header: full attention in only every fourth layer, 2 KV heads, 22 KiB of cache per token. At 16-bit precision that is about 1.4 GiB at 64k and about 2.75 GiB at 128k. Memory was never the limit, so memory could not be the argument for or against a bigger window.
2. **Survey what already exists.** The agent runtime already has bounded memory files, full-text search over archived turns, non-destructive in-place compaction, a prune that archives dropped tool output to disk, and plugin slots for one memory provider and one context engine. Most of it is configuration only.
3. **Stage it, each stage reversible.** Stage 0: tune the runtime's own compaction and prune settings for a 64k window, use fresh sessions at topic boundaries, and defer tool schemas so they stop eating the window. Stage 1: pilot a lossless context engine that captures every turn deterministically, summarizes into a recoverable tree and lets the agent search and expand old material. That removes the dependence on the model categorizing correctly.
4. **Keep the window at 64k for the pilot**, so I can see whether recoverable context is enough before touching the production model profile. See [ADR 0003](../decisions/0003-64k-window-plus-cache-layer.md).

## Result
- The sizing and options analysis is complete, with sources, and changed my recommendation from "raise to 128k" to "try the cache layer first".
- The pilot is approved for one agent profile and queued for build, with a supply-chain check and a review before anything runs.
- **I do not have pilot results yet** and will not claim any. Measures I propose to use (not yet agreed or built): fewer forced compactions per long task, no loss of earlier-turn facts on a recall test, and no extra time-to-first-token at the window limit.

TODO(owner): after the pilot, add the measured results here (it is the strongest forward-deployed story in the repo once it has numbers).
