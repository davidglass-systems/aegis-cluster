# ADR 0001: Local-first routing, with the platform deciding and no silent cloud fallback

- **Status:** accepted; the first router client went live 2026-12-14
- **Date decided:** policy set October 2026; router built December 2026
- **Reversibility:** moderate

## Context
Agents need models, and I have several places a request could run: the unified-memory node, a 24 GB and a 32 GB discrete GPU, and cloud models. Left to itself, a model proxy with fallback lists will happily send private context to a cloud model when a local server hiccups. I wanted routing to be a deliberate, auditable decision made from measurements.

## Options considered
1. **Let the model proxy route and fall back.** Simple, but fallback behaviour is hidden in configuration and a local failure leaks context to the cloud.
2. **Let each agent pick its model.** Agents can be wrong or manipulated, and guard rules would have to chase every override.
3. **The platform decides from a measured, quality-gated catalog of workers; the proxy only translates requests.** More to build, but routing becomes data I can inspect.

## Decision
Option 3. The router may only choose catalog entries that passed a quality evaluation. A local failure returns "escalation needed" or "wait", never an automatic cloud call. Cloud models come only from an approved allow-list, refreshed daily from a snapshot, and fail closed: a model is ineligible if its snapshot is more than 36 hours old, if the model disappears upstream, or if its price rises by more than 20%. GPU hosts that are not always on are used only when free and never as a path that falls back to the cloud. The model proxy stays replaceable.

## Consequences
- Easier: I can answer "where did this request run and why" from catalog data, and a cloud call is always an explicit event.
- Harder: every worker must be measured and qualified before it is eligible, and measurements must be repeated when the path changes (driver, runtime, model or proxy version).
- The router's first client library only asks which local endpoint to use, never makes a model request, holds no credentials and never selects cloud.

## Evidence
- The inference node qualified as a worker on 2026-12-07 (120.61 tok/s at a 64,552-token context, evaluation score 0.8, lease held, path matched).
- The first router client was run on 2026-12-14.
- Unproven: routing requests through the router end to end for the agent runtime (an option I did not choose yet).
