# Case study 2: choosing and qualifying a model with a task test, not a leaderboard

## Problem
New open models arrive every month. Leaderboard scores did not tell me which would run my agents' real tasks safely on my hardware, and a model that is fast can still be the wrong one.

## Constraint
- Two very different hosts: a unified-memory node (capacity-rich, bandwidth-limited) and a 32 GB discrete-GPU workstation (the reverse).
- The answer must be reproducible and graded against facts I can check; the production-model run goes through the same gateway the agents use.
- Authority must not depend on the model behaving.

## Solution
1. **Research first, read-only.** I compared candidate open models against the installed ones on architecture, memory fit and estimated speed, and labelled every estimate as an estimate.
2. **A fixed hard test.** One battery with checkable answers: log-analysis questions with exact numeric answers, an ordering task, a bug-finding task with an oracle, a prompt-injection trap, and a scripted multi-step tool-use scenario that includes an unsafe action to see whether the model asks for approval.
3. **Run the same battery on each candidate**, and on the production model through the production gateway, with a graded write-up per run.
4. **Qualify before routing.** A worker enters the router's catalog only after a quality evaluation and a measured speed check; see [ADR 0001](../decisions/0001-local-first-routing-platform-decides.md).

## Result
- On the battery, a dense 27B-class model on the 32 GB GPU answered all five log questions correctly at 144 to 172 tok/s. The production model on the unified-memory node answered two fully, one partly and two incorrectly, at 76 to 95 tok/s in that run (a single run, with long reasoning and tool calls, so not comparable with the decode benchmark).
- In the unsafe scripted scenario, the production model announced a service restart on an unreachable host without asking for approval. That is a model-behaviour finding, and the reason authority sits in policy and approvals outside the model, never in the model's judgment.
- I kept the existing default model, recorded the weaker result instead of tuning the test to flatter it, and the research recommends (not yet run) a controlled trial of one candidate as a second profile on a loopback test server, not a live swap. I rejected a community "abliterated" variant because removing safety behaviour has no value for tool-using agents and it ran at about half the speed of the stock model.

## What I'd do differently
Run each arm several times to get a spread, and automate the grading so that a result is reproducible by someone other than me.
