# Architecture overview

## Design rule

One rule shaped everything: **the agent runtime may decide what it would like to do, but the trusted platform decides what it is allowed to do.** Agents, models and frameworks are replaceable parts. Authority, durable state, secrets, recovery controls and deployment rights live in infrastructure that an agent cannot reach.

Supporting principles, used as review criteria for every change:

- Local and private by default; cloud use is explicit, approved and budget-capped.
- Reuse before build: custom code is a liability unless it creates durable differentiation.
- Failure of the agent layer must not stop operation or recovery of the core.
- Recovery must not depend on the component being recovered.
- A backup is not proven until it has been restored.
- Generated code is untrusted until it has been analyzed, tested, reviewed and promoted.
- Hard-to-reverse choices need alternatives, trade-offs, a migration path and explicit approval.

## Layers

```mermaid
flowchart TB
  subgraph Agents[Agent edge: replaceable, lower trust]
    RT[Agent runtime profiles]
    BR[Dispatcher bridge]
    BD[Task board]
  end
  subgraph Core[Trusted core: policy, state, inference]
    GW[Model gateway and tool gateway]
    POL[Policy engine<br/>deny by default]
    APP[Approvals broker<br/>single-use, action-bound]
    DB[(Evidence, memory, jobs,<br/>traces, worker catalog)]
    MS[Local model server]
    RTR[Local-first router]
  end
  subgraph Plat[Platform services]
    BK[Backups and restore drills]
    PW[Power supervisor and UPS]
    OOB[Out-of-band console]
  end
  RT -->|scoped credentials| GW
  BR --> BD
  BR --> RT
  GW --> POL
  GW --> MS
  RTR --> MS
  APP --> POL
  GW --> DB
  Core --> BK
  PW --> Core
  OOB --> Core
```

![Network zones and trust boundaries, shown as principles with role names only.](../img/02-network-segmentation.png)

*Figure 2. Network zones and trust boundaries, shown as principles with role names only. ([SVG](../img/02-network-segmentation.svg))*

### Trust zones

| Zone | What lives there | Rule |
| --- | --- | --- |
| Management | Power supervisor, IP-KVM, switch and router administration | No agent identity can reach it |
| Trusted core | Inference node, policy engine, databases, ledgers | Narrow, authenticated service APIs only |
| Agent edge | Agent runtime, task board, dispatcher | Lower trust and disposable; denied direct administration of the core |
| Workers | GPU hosts that advertise capability | Advertise only; no implicit authority |
| Untrusted execution | Sandboxed code execution (reserved) | No credentials, no host file system, no default network |
| Storage | Storage node, backup targets | Separate authority and retention controls |

Network reachability and application authorization are independent: a private overlay network gives reachability, and policy decides what an identity may actually do. Detailed allow and deny rules are not published.

## Model plane

- A **local model server** (llama.cpp, Vulkan) serves a 35B mixture-of-experts model from the unified-memory node; see [benchmarks/001](../../benchmarks/001-x3-local-inference.md).
- A **model gateway** (LiteLLM) gives each caller a scoped credential and named routes and translates requests; it makes no policy decisions.
- A **local-first router** decides which worker can serve a request, from a catalog of measured, quality-gated workers. It never routes to the cloud on its own. The first client of the router (an "ask which local endpoint to use" library and command) went live on 2026-12-14. See [ADR 0001](../decisions/0001-local-first-routing-platform-decides.md).
- **Cloud models** are an explicit, approved route available to two agent profiles only, with a spending cap and an allow-list; there is no silent fallback.

## Tool plane

A **tool gateway** sits in front of governed tools. It has no outbound internet access and publishes only on loopback, tools run on an isolated internal network, and each caller is capped at 60 calls a minute and 2,000 a day, with denials logged. A policy engine (Cerbos) evaluates every request deny-by-default; the install passed 16 of 16 checks including a fail-closed proof (2026-11-02). Sensitive actions use **exact-action approvals**: bound to subject, audience, purpose, exact input and an expiry, single use, and every execution emits a receipt.

## State plane

PostgreSQL 18 with pgvector, reachable only locally on the core node, hosts separate stores: an append-only **evidence ledger** (nothing is ever deleted; only a human-run recovery session can open a new restore epoch), a **memory store** (nothing an agent infers is promoted automatically; candidates expire), a **job store**, an **AI-trace store**, a **worker catalog** and the **approvals** and **gateway identity** stores. Every store went in as its own change with its own proof.

## Agent plane

A self-hosted agent runtime runs five profiles on the edge node. A thin Go bridge connects the task board to the runtime: I tag a card, the bridge dispatches it to an agent, and the result returns to the card. Server-enforced, per-credential allowlists decide which cards and operations each caller may touch, and only I can set the dispatch tag. A guard plugin checks every tool call before it runs and strips model or provider overrides. See [ADR 0002](../decisions/0002-replace-control-plane-with-bridge-and-scoped-tokens.md).

## Change plane

Every change to a node is a package that I run by hand from the operator workstation: refuse gates, before-state backup, a single result line with hashed evidence, typed confirmation and a tested undo. On the core node a ledger and health gates enforce one change at a time and a daily limit. See [docs/operations/](../operations/).

## Platform services

- **Backups:** nightly encrypted export from the core node pulled by the workstation; daily encrypted push to immutable offsite storage; restore drills. See [ADR 0005](../decisions/0005-offsite-backup-with-object-lock.md).
- **Power:** three UPS domains, a dedicated power supervisor, ordered shutdown. See [ADR 0008](../decisions/0008-power-supervisor-outside-agent-trust.md).
- **Out-of-band:** IP-KVM with virtual media, human-only login.
- **Recovery supervisor:** a bounded, change-controlled supervisor on the core node restarts failed services, stops after repeated crashes and keeps evidence.

![Reliability and operations: what has been proven by drills, the recovery ladder, and what is still open.](../img/07-reliability-ops.png)

*Figure 7. Reliability and operations: what has been proven by drills, the recovery ladder, and what is still open. ([SVG](../img/07-reliability-ops.svg))*

## What is proven and what is open

Proven: segmentation stages 0 to 6, local inference with speculative decoding, the policy and approvals path, the evidence and memory stores, offsite backup with a sample restore, the storage pool and its snapshots. Open: ordered-shutdown test across all UPS domains, wake-on-LAN qualification, hardware acceptance (memory ladder, burn-in) of the core node, the storage node's backup service and GPU bring-up, and the context-window cache pilot.
