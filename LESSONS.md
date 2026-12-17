# Lessons and postmortems

Honest notes on what went wrong, what I changed, and what the change cost. Blame-free: the system is meant to make these cheap.

## 1. A runtime that resets file permissions silently broke its own neighbour

**What happened.** On 2026-10-26 a freshly started process of the dispatcher bridge could not open the agent runtime's database ("unable to open database file"). The cause was not the database: the agent runtime sets its home folder to owner-only permissions at every start and on every credential save, and doing that resets the POSIX ACL mask to "no access", which hides the bridge's explicit access entry.

**Fix.** A small, idempotent "ACL heal" step now runs as a pre-start action on the bridge service and restores the mask before every start. It only restores the missing execute bit; it never adds or widens an entry.

**Regression and second lesson.** On 2026-11-12 a later package ran its own pre-swap config check without the heal step, so the check failed (exit code 3) and the run restored itself cleanly. The cause was not obvious from the evidence because the package had thrown the binary's error line away. I built a read-only diagnostic package, which identified the ACL mask in one run. The fix was to run the heal before every check and to keep the tool's error text. The box tests had missed it because their fake service manager always answered "config ok".

**Takeaways.** Test fakes must be able to fail the way the real thing does. Keep the underlying error text in the evidence. A fix that lives in one unit must be called by every code path that depends on it.

## 2. The core node runs UTC, and I had assumed local time

**What happened.** On 2026-11-23 a read-only first check of a container-upgrade package stopped cleanly with a time-zone error: the core node's system clock is set to UTC (NTP synced, skew about one second), while my windows, cooldowns and ledger are defined in local time.

**Fix.** The successor package accepts the node's zone as UTC or local, verifies the zone data and clock skew (60 seconds at most), and computes every window, cooldown and ledger entry in local time. The node stays on UTC; nothing on it was changed to fit the package.

**Related.** A scheduled backup trigger was changed to a local-time trigger on 2026-10-18 so that it keeps its wall-clock time across the autumn daylight-saving change.

**Takeaway.** The pre-check did its job and cost me no downtime. State the clock assumption in the host facts and test it in the first read-only step.

## 3. Restoring the backup was not the same as being healthy

**What happened.** On 2026-11-05 a package for a physical-control refusal feature failed during apply and restored its backup. But afterwards the gateway's self-test returned an error, so the system was not healthy even though the files were back. The change policy halted all further changes. A separate recovery package brought the health floor back that evening, and I cleared the halt on 2026-11-07 once a fresh health check passed.

**Takeaway.** "Rolled back" and "healthy" are separate claims and need separate checks. This incident is why the halt exists and why a health gate, not a clock, controls the next change. See [ADR 0004](docs/decisions/0004-core-node-change-policy-limits.md).

## 4. Stale preconditions: the safe failure that still costs a re-run

**What happened.** During the busy sittings of late November and early December, several applies stopped with "nothing changed" because the control check they depend on was older than its freshness limit, or because a change would have run into the morning blackout window (one sitting stopped when its look-ahead reached into the blackout).

**Why I kept it.** Each stop was cheap (re-run after a fresh check) and each is a case where an apply on stale state would have been unsafe. I bundle checks and applies into one sitting where I can, and I build packages offline ahead of time.

**Cost to be honest about.** The freshness rules add friction for a single operator. I accepted that, and I did not relax them.

## 5. Accept typed paths, not just file drops

**What happened.** Several packages ask me to drag a backup or configuration file into an administrator shell. That does not work reliably: an elevated Windows shell often cannot take file drops from the file manager, and dragged paths arrive wrapped in quotes and stray spaces.

**Fix.** The standard now requires that any step asking for a dragged file also accepts a typed or pasted full path, and the helper strips surrounding quotes and whitespace.

**Takeaway.** Do not depend on a UI affordance in a recovery path. A procedure for a stressed human must work with the dumbest input method available.

## 6. Do not edit the goal posts

**What happened.** The six-arm speculative-decoding sitting finished with one arm failing, twice. By the package's own rule, a failed arm means the step is a FAIL, not a PASS, even though the benchmark's go criterion was met by the winning arm. I kept the FAIL on the record, wrote down the deviation (five of six arms, probe skipped) and accepted it explicitly, instead of loosening the rule or re-labelling the line.

**Takeaway.** A result line that says FAIL while the decision says "accepted" is more useful to a future reader than a tidy PASS. See [benchmark 001](benchmarks/001-x3-local-inference.md).
