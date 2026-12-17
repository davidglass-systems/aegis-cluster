# ADR 0004: Core-node change policy: one change at a time, soft limit 6, hard limit 8

- **Status:** accepted 2026-11-05; in use
- **Reversibility:** easy

## Context
Originally the core node took one change per day. That was safe but slow. A failed change on 2026-11-05 (a package whose apply failed, restored its backup, and then left the gateway self-test returning an error) showed what the policy really needed to guarantee: not a count, but that no second change starts on top of an unhealthy node.

## Options considered
1. **Keep one change per day.** Safest per day, slowest overall, encourages bundling.
2. **No limit.** Fast, but changes pile up and failures become hard to attribute.
3. **Several changes per day, strictly one at a time, with a ledger, a health gate and a daily budget.**

## Decision
Option 3. Each change has its own ledger entry, backup, evidence and post-change health check, and that check must pass before the next change may start. Any failure or rollback **halts** all changes until I clear the halt by hand with a fresh passing health check. A **warning at 6 changes a day and a hard stop at 8.** A once-per-day extension can add 2 (ceiling 10) but never clears a halt. An interrupted change is closed with its own explicit step. A control tool on the operator workstation checks the node read-only, and a package refuses to apply if that check is stale.

## Consequences
- Throughput rose without removing the safety property: one live change at a time.
- Packages fail closed when they pin an older control-tool version than the live one, which forced rebuilds but never a blind apply.
- The daily budget is also an attention budget for the one human who runs every change.

## Evidence
- The halt policy was exercised for real on 2026-11-05 and cleared 2026-11-07 after a recovery package restored the health floor.
- The busiest day, 2026-12-07, used 7 of the 8 permitted changes; a later day sat at 2 of 8.
- Several applies that sitting stopped with "nothing changed" on a stale precondition and were simply re-run after a fresh check.
