# Change control

How a change reaches a production node. The policy is deliberately small: it exists to guarantee that **only one thing is changing at a time, that it can be undone, and that I can prove what happened.**

## Principles

1. **Humans apply, bots propose.** AI agents help draft, review and track changes. A person runs every apply step on the operator workstation.
2. **One live change at a time.** A second change cannot start until the first has a passing post-change health check.
3. **Every change is reversible or explicitly accepted as not.** Each apply has an undo phrase or an automatic revert.
4. **Evidence decides "done".** A change is complete when a machine-readable result line and hashed evidence files match what the plan promised.
5. **Fail closed.** A stale check, an unexpected state, or a clock problem stops the run with "nothing changed".
6. **Only recorded limits apply.** The windows and limits below are the ones I set and wrote down; nothing else is refused.

## The core-node policy (v2)

| Rule | Value |
| --- | --- |
| Concurrency | One live change at a time; each has its own ledger entry, backup, evidence and health check |
| Daily budget | Warning at 6 changes, hard stop at 8 |
| Extension | A once-per-day extension may add 2, up to a ceiling of 10; it never clears a halt |
| Halt | Any failed change or rollback halts all changes until I clear the halt by hand with a fresh passing health check |
| Interrupted change | Closed by an explicit, separate resolve step |
| Recovery | Phrase-gated recovery packages may run while halted and count toward the cap |
| Precondition freshness | The control check and the package's own check must be fresh (minutes, not hours) |
| Version pinning | A package that pins an older control-tool version than the live one fails closed |

The ledger lives in a control tool on the operator workstation that reads the core node read-only. It records starts and ends, counts changes per local day, and imports incident markers if a run is interrupted.

## Windows

Time windows are defined in local time, because the core node itself runs UTC (see [LESSONS.md](../../LESSONS.md)).

- A **morning blackout** covers the automated update and backup jobs. No writes to the core or edge node start in it, and a write that would run into it is refused by look-ahead, not just by the start time.
- A **short warning window** around the nightly backup pull is advisory for tool-ledger writes and refused for other applies.
- Read-only checks run at any time.

The exact times are omitted here. They are tied to my job schedule and not important to the design.

![Life of one change: build, review, hash-verify, operator run, RESULT, evidence, done; STOP and FAIL lead to diagnosis.](../img/06-change-control-flow.png)

*Figure 6. Life of one change: build, review, hash-verify, operator run, RESULT, evidence, done; STOP and FAIL lead to diagnosis. ([SVG](../img/06-change-control-flow.svg))*

## Lifecycle of one change

```mermaid
flowchart TB
  B[Build and box tests] --> RV[Independent review<br/>tiered by risk]
  RV --> ZP[Zip plus hashes]
  ZP --> CK[Read-only check<br/>any time]
  CK --> GATE{Gates pass?<br/>window, phrase,<br/>fresh checks, ledger}
  GATE -- no --> RF[Refuse: nothing changed]
  GATE -- yes --> AP[Apply<br/>before-state backup]
  AP --> EV[Result line plus hashed evidence]
  EV --> HC{Health check<br/>passes?}
  HC -- yes --> DONE[Close out: copy evidence,<br/>verify hashes, update card]
  HC -- no --> UN[Auto-revert or undo<br/>halt further changes]
  RF --> FX[Fix, new revision]
  UN --> FX
```

## Review tiers

Review depth follows risk. Packages touching network or firewall, disks or storage, authentication or secrets, or decommissioning get a full independent review. Read-only and diagnostic packages get a checklist review, and a small fix is patched in place with a recheck of the difference only. There is at most one review plus one recheck before escalating.

## Incident handling

- **Package rollback first:** every package has an undo or automatic revert.
- **Recovery ladder for a node:** bounded service restart, then controlled reboot, then Wake-on-LAN (once qualified), then out-of-band console, then a human-controlled AC cycle, then fence (stop and keep evidence).
- **Board rollback:** the task board can return to its previous release with one command.
- **Emergency stop:** a built and tested emergency-stop package stays sealed off until needed.

See [ADR 0004](../decisions/0004-core-node-change-policy-limits.md) for why the limits are 6 and 8.
