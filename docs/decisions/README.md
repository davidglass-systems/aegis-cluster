# Architecture decision records

These are curated rewrites of my internal decision log. Each record follows [TEMPLATE.md](TEMPLATE.md): context, options, decision, consequences, evidence. Status is stated honestly, including pilots with no results yet.

| # | Decision | Status |
| --- | --- | --- |
| [0001](0001-local-first-routing-platform-decides.md) | Local-first routing: the platform decides, never a silent cloud fallback | Accepted; first router client live |
| [0002](0002-replace-control-plane-with-bridge-and-scoped-tokens.md) | Replace the agent control plane with a thin bridge and scoped tokens | Accepted; completed |
| [0003](0003-64k-window-plus-cache-layer.md) | Keep a 64k window and add a cache layer instead of moving to 128k | Pilot approved; no results yet |
| [0004](0004-core-node-change-policy-limits.md) | Core-node change policy: one change at a time, soft limit 6, hard limit 8 | Accepted; in use |
| [0005](0005-offsite-backup-with-object-lock.md) | Offsite backup with immutable object lock | Accepted; live, sample restore passed |
| [0006](0006-operator-run-package-standard.md) | Operator-run package standard with phrase gates, evidence and undo | Accepted; in use |
| [0007](0007-speculative-decoding-mode.md) | Adopt combined MTP plus n-gram speculation, not standalone n-gram | Accepted; live |
| [0008](0008-power-supervisor-outside-agent-trust.md) | Dedicated power supervisor outside the agent trust boundary | Accepted; ordering test open |
