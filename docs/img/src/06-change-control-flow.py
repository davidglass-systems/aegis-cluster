#!/usr/bin/env python3
"""06 - Change-control / operator-run package flow (docs/operations/)."""
import os
from svgkit import SVG, PAL, tw

W, H = 1600, 990
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "06-change-control-flow.svg")
s = SVG(W, H, "Change-control flow for an operator-run package",
        "Build, review, hash-verify, operator run with a typed phrase, one RESULT line, hashed evidence, done. A STOP or FAIL verdict leads to diagnosis and a new revision, never a retry in place.")
s.grad("g6", PAL["violet"], PAL["teal"])
s.rect(40, 36, 8, 66, fill="url(#g6)", rx=4)
s.text(66, 70, "Every change is a package: gated, hashed, reversible", 40, 800, maxw=1400)
s.text(66, 100, "Bots build and review. A human runs every apply. One result line per step, evidence for every claim.", 17, 400, PAL["muted"], maxw=1480)

BOT, HUM = PAL["violet"], PAL["teal"]
steps = [
 ("1", "Build", "Versioned package folder; tests with mocks on the build host.", "BOT", BOT),
 ("2", "Review", "Independent review, depth tiered by risk. One recheck at most.", "BOT", BOT),
 ("3", "Hash-verify", "Zip has a hash sidecar. Every pasted command checks it first.", "HUMAN", HUM),
 ("4", "Operator run", "Typed phrase gate: verb, object and revision. Stale phrase refused.", "HUMAN", HUM),
 ("5", "RESULT", "One line per step, closed verdicts, hashed evidence pointer.", "SCRIPT", PAL["blue"]),
 ("6", "Evidence", "Copied to the build host; every reported hash prefix compared.", "BOTH", PAL["amber"]),
 ("7", "Done", "DONE note, board card updated, dependent cards re-flagged.", "BOTH", PAL["green"]),
]
gap = 26
sw_ = (1520 - 6 * gap) / 7
sy, sh = 138, 190
cx_ = []
for i, (n, name, desc, who, c) in enumerate(steps):
    x = 40 + i * (sw_ + gap)
    cx_.append(x + sw_ / 2)
    s.rect(x, sy, sw_, sh, fill=PAL["panel"], stroke=c, sw=1.5, rx=14)
    s.rect(x + 14, sy, sw_ - 28, 5, fill=c, rx=2)
    s.circle(x + 28, sy + 40, 15, c)
    s.text(x + 28, sy + 46, n, 17, 800, PAL["bg"], "middle")
    s.text(x + 52, sy + 47, name, 20, 700, maxw=sw_ - 60)
    s.para(x + 16, sy + 82, desc, 14, 400, PAL["muted"], maxw=sw_ - 32, lh=1.3, maxlines=4)
    s.pill(x + 16, sy + sh - 36, who, c, 11.5, 9, 22)
    if i < 6:
        s.line(x + sw_ + 3, sy + sh / 2, x + sw_ + gap - 4, sy + sh / 2, PAL["muted"], 2.5, arrow=True)

# verdict panel
vy = 384
s.line(cx_[4], sy + sh, cx_[4], vy - 34, PAL["blue"], 2.5)
s.line(40, vy - 34, 1560, vy - 34, PAL["blue"], 2, op=0.6)
s.text(40, vy - 10, "THE RESULT LINE: ONE CLOSED SET OF VERDICTS", 14, 700, PAL["blue"], ls=2)
ver = [("PASS / GO", "Ran and verified. The bad=[] list must be empty.", PAL["green"], "check"),
       ("NOCHANGE", "Check found nothing to do. No state touched.", PAL["slate"], "check"),
       ("STOP", "A guard refused. Nothing changed.", PAL["rose"], "cross"),
       ("FAIL", "A run began and failed; it restores or points to its undo.", PAL["rose"], "cross"),
       ("BACK", "An undo finished and was read back.", PAL["amber"], "clock")]
vg = 16
vw = (1520 - 4 * vg) / 5
vh = 112
for i, (nm, tx, c, ic) in enumerate(ver):
    x = 40 + i * (vw + vg)
    s.rect(x, vy + 8, vw, vh, fill=PAL["panel"], stroke=c, sw=1.5, rx=14)
    s.icon(ic, x + 14, vy + 22, 1.1, c)
    s.text(x + 48, vy + 46, nm, 20, 800, c, maxw=vw - 56)
    s.para(x + 16, vy + 76, tx, 14, 400, PAL["muted"], maxw=vw - 32, lh=1.3, maxlines=3)
# pass/go continues
s.text(40 + vw / 2, vy + vh + 30, "continues to evidence", 13.5, 600, PAL["green"], "middle")
# diagnose
dy = 572
dx0 = 40 + 2 * (vw + vg)
dw = 3 * vw + 2 * vg
for i in (2, 3, 4):
    xx = 40 + i * (vw + vg) + vw / 2
    s.line(xx, vy + 8 + vh, xx, dy, PAL["rose"] if i < 4 else PAL["amber"], 2.5, arrow=True)
s.rect(dx0, dy + 2, dw, 80, fill=PAL["panel2"], stroke=PAL["rose"], sw=1.6, rx=14)
s.icon("gear", dx0 + 20, dy + 20, 1.3, PAL["rose"])
s.text(dx0 + 62, dy + 40, "Diagnose from the evidence file", 21, 700, PAL["text"], maxw=dw - 80)
s.text(dx0 + 62, dy + 66, "Never retry in place. STOP is the system working: the precondition was stale.", 15, 400, PAL["muted"], maxw=dw - 80)
# fix box
fx, fw = 40, 560
s.rect(fx, dy + 2, fw, 80, fill=PAL["panel2"], stroke=PAL["violet"], sw=1.6, rx=14)
s.text(fx + 22, dy + 40, "Fix, then issue a new revision", 21, 700, maxw=fw - 40)
s.text(fx + 22, dy + 66, "New folder, new phrase. Then back to step 1.", 15, 400, PAL["muted"], maxw=fw - 40)
s.line(dx0 - 4, dy + 42, fx + fw + 4, dy + 42, PAL["muted"], 2.5, arrow=True)
# loop back to build
s.path(f"M{fx+2},{dy+42} H18 V{sy+sh/2} H36", PAL["violet"], 2.5, arrow=True, dash="7 5")

# policy tiles
py = 716
s.text(40, py - 14, "THE LIMITS THAT KEEP IT SAFE", 14, 700, PAL["amber"], ls=2)
pol = [("6 and 8", "Daily budget: warning at 6 changes, hard stop at 8. Busiest day used 7.", PAL["amber"]),
       ("1 at a time", "A ledger and health gates allow one live change on the core node.", PAL["teal"]),
       ("HALT", "After a failed change, further changes stop until a human clears it. Exercised for real, Nov 5 to 7.", PAL["rose"]),
       ("Human apply", "Bots build and review but never run the apply. Every apply starts with a typed phrase.", PAL["violet"])]
pw = (1520 - 3 * 16) / 4
for i, (big, tx, c) in enumerate(pol):
    x = 40 + i * (pw + 16)
    s.rect(x, py, pw, 138, fill=PAL["panel"], stroke=PAL["stroke"], sw=1.3, rx=14)
    s.rect(x + 14, py, pw - 28, 5, fill=c, rx=2)
    s.text(x + 18, py + 48, big, 30, 800, c, maxw=pw - 30)
    s.para(x + 18, py + 78, tx, 14, 400, PAL["muted"], maxw=pw - 36, lh=1.3, maxlines=3)

# result grammar
gy = 884
s.rect(40, gy, 1520, 70, fill="#0a1020", stroke=PAL["stroke"], sw=1.2, rx=12)
s.text(60, gy + 30, "RESULT line grammar", 13, 700, PAL["blue"], ls=1.5)
s.text(60, gy + 54, "RESULT <PACKAGE>-<STEP> <VERDICT> key=value ... evidence=<path> sha=<16 hex> bad=[]", 17, 500, PAL["text"], mono=True, maxw=1100)
s.text(1540, gy + 54, "capped at 400 characters", 14, 400, PAL["muted"], "end")
s.save(OUT)
print("wrote", os.path.basename(OUT), "-", len(s.warn), "warnings")
