# Case study: commissioning a recoverable multi-node AI compute cluster

**David Glass** · Aug 2026 – Present · [GitHub](https://github.com/davidglass-systems/aegis-cluster) · [LinkedIn](https://www.linkedin.com/in/davidglass-systems)

*One-page summary. Link target for a resume. Full detail in the [README](README.md). Repository: `aegis-cluster`.*

## Problem

I wanted a self-hosted platform that runs capable language models on my own hardware, with software agents on top, and that I could trust to run unattended: it had to survive power loss, bad changes and my own mistakes. Most home-lab builds stop at "it runs". I set the bar at "it is segmented, observable, backed up offsite, restorable, and every change leaves evidence".

## Constraints

- **One operator, part-time.** Procedures had to be short, repeatable and safe to run by hand.
- **Mixed hardware.** A 128 GB unified-memory APU node, a low-power edge node, a ZFS storage node, and a 32 GB-GPU workstation, plus two managed switches, an IP-KVM, a power supervisor and three UPS units.
- **Local first.** Private data stays on the cluster; cloud use is explicit, budget-capped and never a silent fallback.
- **No outage tolerance for the core node.** It runs the model server, the model gateway, the policy engine and the databases, so changes had to be gated, backed up and reversible.

## Approach

1. **Segment first.** Management, trusted core, agent edge and storage became separate network zones, migrated in stages (0 to 6 complete), each with a rollback.
2. **Make recovery independent.** An out-of-band console with virtual media, a dedicated power supervisor outside the agent trust boundary, and ordered UPS shutdown meant that recovering a node never depended on that node.
3. **Gate every change.** Every production change was a versioned package: refuse gates, before-state backup, a single machine-readable result line with hashed evidence, a typed confirmation phrase and a tested undo. A daily change budget with a soft and a hard limit kept pace sane. See [docs/operations/](docs/operations/).
4. **Measure before adopting.** Speculative decoding went through a six-arm benchmark, a gated adoption, a proof run and a 22-hour soak before I trusted it. See [benchmarks/001](benchmarks/001-x3-local-inference.md).
5. **Prove the backups.** Encrypted offsite copies with a 30-day immutable lock, plus restore drills at three levels.

![Bring-up timeline, October 18 to December 14, 2026, with what was still open at the data date.](docs/img/04-bring-up-timeline.png)

*Figure 4. Bring-up timeline, October 18 to December 14, 2026, with what was still open at the data date. ([SVG](docs/img/04-bring-up-timeline.svg))*

## Results

| Area | Result |
| --- | --- |
| Local inference | 35B MoE model, 120.61 tok/s at a 64,552-token context in router qualification |
| Speculative decoding | 67.4 to 113.0 tok/s at adoption (1.68x); 137.6 tok/s (2.04x) in proof; 105.2 tok/s (1.56x) after 22 h |
| Memory fit | About one third of the GPU-addressable pool at a 64k window |
| Storage | 8 x 24 TB RAIDZ2, 124 TB available, scrub clean, 8 of 8 drive long tests passed |
| Offsite backup | Daily encrypted push, 30-day object lock, sample restore passed |
| Network | Staged segmentation (stages 0 to 6 complete); the core node's move needed two clean rollbacks before it passed |
| Change control | One live change at a time; busiest day used 7 of 8 permitted changes |

![Reliability and operations: what has been proven by drills, the recovery ladder, and what is still open.](docs/img/07-reliability-ops.png)

*Figure 7. Reliability and operations: what has been proven by drills, the recovery ladder, and what is still open. ([SVG](docs/img/07-reliability-ops.svg))*

## What I learned

- A change process only earns trust if it fails safely. Several of my own packages stopped with "nothing changed" on a stale precondition, and that was the system working. See [LESSONS.md](LESSONS.md).
- Authority has to live in infrastructure, not in a model. In an evaluation a local model proposed restarting a service on an unreachable host without asking for approval, which is exactly why policy and approvals sit outside the agent runtime.
- Benchmarks need their failed arms in the write-up. One speculative-decoding variant failed twice on this build; the combined mode that won is documented along with the failure.

## What I'd do next

- Finish the open recovery proofs: remote power-on (Wake-on-LAN) qualification for the core node, the ordered-shutdown test across all three UPS domains, and a restore from the storage node into a scratch host.
- Bring the storage node's append-only backup target online and move offsite replication to flow from it.
- Complete hardware acceptance (memory ladder and overnight burn-in) for the core node and record a BIOS baseline.
- Finish the 64k-window-plus-cache pilot and publish measured results.
