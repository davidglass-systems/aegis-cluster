# ADR 0008: A dedicated power supervisor outside the agent trust boundary

- **Status:** accepted; live; the cross-domain ordering test is still open
- **Reversibility:** moderate

## Context
Power events are the one failure that hits every node at once. The component that decides when to shut hosts down must outlive them, must not be controllable by anything an agent can influence, and must hold no model or agent credentials.

## Options considered
1. **Run the UPS monitor on the inference node.** It would go down with the thing it protects.
2. **Run it on the workstation.** The workstation is itself one of the hosts the supervisor has to shut down, and it sits in its own power domain.
3. **A small, separate device that reads all UPS units, with its own shutdown ordering.**

## Decision
Option 3: an ARM single-board computer on the management segment, running the Network UPS Tools server. It reads three UPS domains over USB, serves read-only status to clients, and shuts hosts down over a restricted channel. It runs no AI workload and holds no agent credentials; no agent identity can reach it. **Sequencing rule:** it shuts down last and boots first. Safety shutdowns are always automatic; unexplained-power-loss notifications to me are held unless a core host stays down.

## Consequences
- Another box to maintain and keep patched, but a small, boring one.
- The storage node's client was added later, once its UPS arrived, with its own armed state.

## Evidence
- Supervisor on the management segment since 2026-10-19; all three UPS units visible to it; the storage node's client installed and armed 2026-12-02.
- **Open:** the coordinated ordering test across all three domains, the workstation's rebuilt shutdown path, and the outlet map.
