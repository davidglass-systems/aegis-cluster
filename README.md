# AEGIS Cluster: commissioning a home-scale AI compute cluster under change control

![AEGIS at a glance: six layers from hardware to agents, with the headline measured results.](docs/img/01-hero-architecture.png)

*Figure 1. AEGIS at a glance: six layers from hardware to agents, with the headline measured results. ([SVG](docs/img/01-hero-architecture.svg))*

> A small multi-node compute cluster (unified-memory inference node, edge node, ZFS storage node, GPU workstation) built from bare hardware to a verified, recoverable platform. This repo is the design-to-implementation record: hardware choices, bring-up, measured performance, and the operating discipline that kept it recoverable.

**Status:** commissioning is largely complete; some items are still in flight. Every page says what is proven and what is still open.

## What this is

I designed, built and commissioned a four-tier home-lab cluster: a 128 GB unified-memory APU node that serves a 35B-parameter model locally, a low-power edge node that runs the agent runtime and a task board, a ZFS storage node with a spare 24 GB GPU, and a 32 GB-GPU workstation that doubles as the operator console and offsite-backup pusher. Around them sit segmented switching, an out-of-band console, a dedicated power supervisor, three UPS domains and an immutable offsite backup. The agent software on top (a self-hosted multi-agent runtime) is the workload; the engineering in this repo is the platform underneath it.

The hard part was not getting a model to run. It was making a multi-node system **recoverable and honest about its state**: every change to a production node goes through a package with a refuse gate, a before-state backup, a one-line machine-readable result, hashed evidence and a tested undo, and nothing counts as "done" until the evidence matches what the card promised. The build used AI agents as assistants for drafting, review and bookkeeping, always under human change control. A person ran every change.

## Architecture at a glance

```mermaid
flowchart LR
  subgraph MG[Management zone]
    PS[Power supervisor<br/>ARM single-board computer]
    KVM[IP-KVM<br/>out-of-band console]
  end
  subgraph TC[Trusted core]
    X3[Inference node<br/>Ryzen AI Max+ 395, 128 GB unified memory<br/>local model server, model gateway, policy, databases]
  end
  subgraph AE[Agent edge]
    N100[Edge node<br/>Intel N100, 32 GB<br/>agent runtime, task board, dispatcher]
  end
  subgraph ST[Storage zone]
    NAS[Storage node<br/>8 x 24 TB RAIDZ2 + RTX 4090]
  end
  WS[Workstation<br/>RTX 5090 32 GB<br/>operator console, backup puller]
  B2[(Offsite object storage<br/>immutable, 30-day lock)]
  UPS[3 UPS power domains]
  N100 -->|narrow authenticated APIs| X3
  WS -->|operator-run change packages| X3
  WS -->|operator-run change packages| N100
  X3 -->|nightly encrypted export| WS
  WS -->|daily encrypted push| B2
  X3 -.->|planned: append-only backups| NAS
  UPS -->|status over USB| PS
  PS -->|ordered shutdown| X3
  KVM -->|console, virtual media| X3
```

Zones are separate network segments with no implicit trust between them. The agent edge can reach the core only through narrow, authenticated service APIs, and no agent identity can reach the management zone. Dashed arrows are planned, not yet live.

## Highlights (all figures are from commissioning records)

- **Local inference, measured.** A 35B-parameter mixture-of-experts model (3B active parameters, 4-bit quantized, 20.75 GiB of weights) runs on the unified-memory node. With speculative decoding, the router's qualification run measured **120.61 tokens/s at a 64,552-token context**.
- **Speculative decoding gain.** Decode throughput went from **67.4 tok/s with speculation off to 113.0 tok/s on adoption (1.68x)**, **137.6 tok/s in the post-change proof run (2.04x)**, and **105.2 tok/s (1.56x) in a 22-hour soak** with no restarts. The benchmark sitting measured +107% on code, +35% on chat and +111% on structured output against the baseline. See [benchmarks/001](benchmarks/001-x3-local-inference.md), including the arm that failed.
- **Capacity versus bandwidth, quantified.** At a 64k window the KV cache costs about 1.4 GiB because only 10 of 40 layers use full attention, so the model plus cache uses about a third of the node's roughly 62 GiB GPU-addressable pool. Memory capacity is not the constraint on that node; memory bandwidth is, which is why a sparse model with 3B active parameters suits it and a dense one does not. See [hardware/INVENTORY.md](hardware/INVENTORY.md).
- **Change control with limits.** Production-node changes are one-at-a-time, each with its own backup, evidence and post-change health check, under a soft limit of 6 and a hard limit of 8 changes a day. The busiest day used 7 of 8. See [docs/operations/change-control.md](docs/operations/change-control.md).
- **Recoverability proven, not assumed.** A daily encrypted push to immutable offsite storage (30-day governance lock, a push credential that cannot delete) went live on 2026-12-02 and a sample restore passed on 2026-12-03. Earlier drills: an encrypted node backup restored (10,666 files) and a board export restored into a scratch instance (270 cards, state and audit log identical).
- **Staged network segmentation with rollbacks.** Segmentation went in as a staged migration (stages 0 to 6 complete, close-out ongoing). The inference node's move was rolled back cleanly twice before it passed. A switch reboot test was part of acceptance.
- **Storage built and verified.** Eight 24 TB drives passed long self-tests (8 of 8) before the pool was created; the RAIDZ2 pool is online with 124 TB available and zero errors after a scrub.
- **Replaced a component on evidence.** The original agent control plane was retired after a 14-day clean parallel run of a thin Go bridge plus server-enforced scoped tokens. See [ADR 0002](docs/decisions/0002-replace-control-plane-with-bridge-and-scoped-tokens.md).

## Where to read next

| If you care about... | Start here |
| --- | --- |
| One-page summary for a resume | [CASE-STUDY.md](CASE-STUDY.md) |
| Hardware choices and trade-offs | [hardware/INVENTORY.md](hardware/INVENTORY.md) |
| How machines were brought up and made recoverable | [hardware/BRING-UP.md](hardware/BRING-UP.md) |
| Measured performance | [benchmarks/001-x3-local-inference.md](benchmarks/001-x3-local-inference.md) |
| System design | [docs/architecture/overview.md](docs/architecture/overview.md) |
| Why I chose what I chose | [docs/decisions/](docs/decisions/) |
| How changes are made safely | [docs/operations/](docs/operations/) |
| What went wrong and what changed | [LESSONS.md](LESSONS.md) |
| Runnable node health check (GPU, ZFS, NIC, disk, services) | [scripts/README.md](scripts/README.md), [scripts/node_health.py](scripts/node_health.py) |
| Customer-facing problem to solution stories | [docs/case-studies/](docs/case-studies/) |

## Photos

*Placeholder.* Real photos of the build are welcome here once I have taken and cleaned them; see [photos/README.md](photos/README.md) for what to shoot and how to sanitise it. No stock or generated images are used in this repo.

TODO(owner): add 3 to 6 cleaned photos (rack or shelf overview, the unified-memory node, the storage node's drive bays, the KVM and power-supervisor shelf).

## Figures

All diagrams in this repo are generated from small Python scripts and carry no addresses, identifiers or credentials. See [docs/img/README.md](docs/img/README.md) to regenerate or edit them.

## What is deliberately not here

This is a public, curated rewrite of internal design and commissioning records. It leaves out network addresses, device identifiers, account names, credentials and vault details, specific firewall or access-control rules, and the security review. Security appears as principles (segmentation, least privilege, scoped credentials, out-of-band management, evidence-gated change), not as an implementation map.

## Repository notes

- Repository: `aegis-cluster`, "Design-to-implementation record of a home-scale AI compute cluster".
- License: [MIT](LICENSE).
