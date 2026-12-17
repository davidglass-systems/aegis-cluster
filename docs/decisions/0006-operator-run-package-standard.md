# ADR 0006: An operator-run package standard with phrase gates, hashed evidence and undo

- **Status:** accepted; versioned (current version since 2026-11-25); applies to new packages, with shipped ones grandfathered
- **Reversibility:** easy

## Context
I use AI agents to draft, review and bookkeep, but the machines are mine and a mistake on one is expensive. I needed a way to let agent-built changes reach hardware only through a human, with a record that shows exactly what happened and whether it matched what was promised.

## Options considered
1. **Give agents direct access.** Fast, unacceptable blast radius.
2. **Ad-hoc scripts I paste.** No consistent evidence, no refusal behaviour.
3. **A standard package format that I run by hand.**

## Decision
Option 3. Every package follows one standard: a versioned folder that refuses to unpack over an older one, a hash check before every paste, one machine-readable result line per step from a closed vocabulary, typed confirmation phrases for any step that writes, a separate undo, and offline lint. Details are in [docs/operations/operator-run-standard.md](../operations/operator-run-standard.md).

## Consequences
- Slower than direct access, and every step costs me attention.
- In return, "done" is defined by evidence, a stale or wrong precondition stops a run with nothing changed, and undo is tested ahead of time.
- Bots build and review; they never run the apply step.

## Evidence
- Used for every package since 2026-10-30; the standard was revised several times (first version 2026-10-30, current version locked 2026-11-25).
- My own handbook had flagged that package reviews lacked a uniform verdict field, so no pass-rate metric existed; the standard's closed verdict set provides that field.
