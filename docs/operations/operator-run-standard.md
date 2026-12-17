# Operator-run package standard (generic description)

A **package** is the unit of change: a zipped folder of scripts, docs and tests that I run by hand on the operator workstation to change or check a node. The standard makes every package behave the same way, so I can trust a run I did not watch closely and compare runs over time. Bots may build and review packages; they never run the apply.

![Life of one change: build, review, hash-verify, operator run, RESULT, evidence, done; STOP and FAIL lead to diagnosis.](../img/06-change-control-flow.png)

*Figure 6. Life of one change: build, review, hash-verify, operator run, RESULT, evidence, done; STOP and FAIL lead to diagnosis. ([SVG](../img/06-change-control-flow.svg))*

## Layout and install guard

- Every package lives in a versioned folder (`<package>-r<version>`). Installing a new revision never unpacks over an older folder: if the folder exists, install stops with a clear refusal and nothing is overwritten.
- The package's zip has a hash sidecar. **Every pasted command checks the zip or script hash before it runs.** A mismatch stops the run.

## One result line per step

Each step ends with one line in a fixed form:

```
RESULT <PACKAGE>-<STEP> <VERDICT> key=value key=value ... evidence=<path> sha=<16 hex> bad=[]
```

- **Verdicts come from a closed set:** PASS, GO, NOCHANGE, STOP, FAIL (always with a "restored" field) and BACK (an undo finished).
- A PASS or GO line must end with an empty `bad=[]`. A non-empty list is never "done".
- A line is capped at 400 characters; anything longer goes in the evidence file the line points to.
- Every line names an evidence file and the first 16 hex characters of its hash, so I (or a reviewer) can check that the file I hold is the file that was reported.
- STOP means a guard refused and **nothing changed**. FAIL means a run began and failed; it rolls back or points to its undo.

## Phrase gates

Any step that writes asks me to type an uppercase confirmation phrase: a verb plus the object plus the package revision (for example "RUN <PACKAGE> R1.2"). The phrase is shown in its own copy block right under the command. Because the revision is part of the phrase, a phrase from an older revision is refused. Read-only steps have no phrase. Scripts accept any case and ignore extra spaces, as a backup for typing mistakes. Packages must also test the real prompt with no mock phrase, by feeding the phrase on standard input.

## Presentation rules (born from real runs)

- Every paste is its own one-click copy block; undo or rollback pastes go in a separate message after the run steps, under a red banner.
- Every remote password prompt and login link is shown live and labelled with which credential is wanted. Prompts are never hidden or batched.
- A step that asks for a dragged-in file also accepts a typed or pasted full path, since the administrator shell often cannot take file drops.
- UI checks are broken out one screen per numbered sub-step.
- Each step starts with a coloured marker for the kind of step (shell, administrator shell, network-equipment web page, board action, hands-on, decision, read-only).
- Finished run cards show a large "done: nothing to run" banner, with their commands collapsed under "reference only".

## Evidence and close-out

1. Evidence files and transcripts are copied from the workstation to the build host, and every reported hash prefix is compared with the real file.
2. A DONE note records the match verdict against the run card's expected lines, the hashes and anything unusual.
3. The task-board card is updated with the result lines and hash prefixes, and dependent cards are re-flagged so the next step can become active.
4. Secrets never appear in evidence; I scan evidence for addresses, device identifiers, private-key markers and tokens before filing it.

## Quality gates

- An offline linter checks every package for the standard before it is presented.
- Tests run on the build host with mocks, plus scenario runs for each refusal and undo path.
- Reviews follow the risk tiers in [change-control.md](change-control.md).
- Packages are built offline ahead of time; a reboot is required only when it is necessary, and needed reboot tests are bundled together.

## Why this shape

Three constraints produced it: one part-time human operator, agent-built changes that must not reach hardware unreviewed, and a requirement that I can reconstruct any change months later from evidence alone. Each rule was added after a real run showed a gap; see [LESSONS.md](../../LESSONS.md).
