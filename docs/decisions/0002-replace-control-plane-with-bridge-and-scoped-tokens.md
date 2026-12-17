# ADR 0002: Replace the agent control plane with a thin bridge and server-enforced scoped tokens

- **Status:** accepted 2026-11-10; the old control plane was decommissioned 2026-11-21
- **Reversibility:** moderate (the old data was archived)

## Context
The agents originally ran under a third-party agent control plane that handled tickets, budgets, approvals and dispatch. My evaluation found it to be a healthy project but a poor fit: it released weekly, its adapter for my agent runtime lagged the runtime's own releases, its budgets could not see my actual model spend, and it duplicated things the trusted core already did better (policy, approvals, routing). It was the most expensive component I ran relative to what I used: dispatch, status and a board.

## Options considered
1. **Keep it and track its releases.** Constant version churn on the edge node for features I did not use.
2. **Build a bigger replacement.** Re-creates the thing I just judged to be duplicate.
3. **A thin bridge between my own task board and the agent runtime's native task queue, with server-enforced scoped credentials.** Small enough to own and audit.

## Decision
Option 3. I tag a card on the board; the bridge dispatches it to an agent profile; results return to the card. Each caller's credential carries a server-side allowlist of cards and operations, only I can set the dispatch tag, and the policy and approval path stays in the trusted core, not in the bridge. The retirement trigger was a **14-day clean parallel run**, then archive and stop.

## Consequences
- Fewer moving parts on the edge node and a single board as the source of truth.
- I had to rebuild what I had been getting for free before the cut-over: a transcript viewer and an approval screen. They now live on the board and are visible only to me.
- A new failure class showed up in the bridge's relationship with the runtime's files; see the access-control postmortem in [LESSONS.md](../../LESSONS.md).

## Evidence
- Parallel run completed clean; decommission passed on 2026-11-21.
- The first dispatch round trip passed on 2026-11-21.
- Per-credential scopes have been enforced by the board server since a November release; the dispatch tag has been owner-only since the same line of releases.
