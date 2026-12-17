#!/usr/bin/env python3
"""04 - Bring-up timeline, design to implementation. Dates come from the repo docs (ADRs, BRING-UP, benchmarks)."""
import os, datetime as dt
from svgkit import SVG, PAL, tw

W, H = 1600, 1060
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "04-bring-up-timeline.svg")
s = SVG(W, H, "Bring-up timeline, October to December 2026",
        "Five phases of commissioning from 18 October to 14 December 2026: foundation and out-of-band recovery, governance and control plane, recoverability and storage, measured inference, and routing and context.")
s.grad("g4", PAL["green"], PAL["violet"])
s.rect(40, 36, 8, 66, fill="url(#g4)", rx=4)
s.text(66, 70, "Bring-up timeline: design to implementation", 40, 800, maxw=1200)
s.text(66, 100, "Eight weeks, October 18 to December 14, 2026. One operator, one change at a time, recovery proven before each next step.", 17, 400, PAL["muted"], maxw=1480)

D = lambda m, d_: dt.date(2026, m, d_)
start, end = D(10, 18), D(12, 14)
ax0, ax1, ay = 70, 1530, 176
span = (end - start).days
X = lambda dd: ax0 + (dd - start).days / span * (ax1 - ax0)

phases = [
 ("1", "Foundation and out-of-band", PAL["green"], "Oct 19 - 31", [
   (D(10, 19), "Power supervisor moves into the management segment."),
   (D(10, 20), "Core-node network move rolled back cleanly (first of two)."),
   (D(10, 24), "Second clean rollback; the final pass followed."),
   (D(10, 29), "KVM virtual-media boot proven. Inference service reboot-proven."),
   (D(10, 30), "Operator-run package standard v1 in use."),
   (D(10, 31), "Reboot-proven again after an overlay-ready wait was added.")]),
 ("2", "Governance and control plane", PAL["blue"], "Nov 2 - 25", [
   (D(11, 2), "Policy engine passes 16 of 16 checks, fail-closed proven."),
   (D(11, 3), "Encrypted node backup restored: 10,666 files."),
   (D(11, 5), "Change policy accepted (soft 6, hard 8). First real halt; cleared Nov 7."),
   (D(11, 10), "Decision: replace the control plane with a thin bridge."),
   (D(11, 21), "Old control plane decommissioned; first dispatch passes."),
   (D(11, 25), "Current operator-run standard version locked.")]),
 ("3", "Recoverability and storage", PAL["amber"], "Dec 2 - 7", [
   (D(12, 2), "Daily encrypted offsite push live, 30-day object lock."),
   (D(12, 3), "Sample restore passes. 8 of 8 drive long tests pass."),
   (D(12, 4), "RAIDZ2 pool, 124 TB available, scrub clean."),
   (D(12, 7), "Datasets, quotas and daily snapshots live.")]),
 ("4", "Measured inference", PAL["teal"], "Dec 4 - 8", [
   (D(12, 4), "Six-arm benchmark: +107% code, +35% chat, +111% structured."),
   (D(12, 7), "Speculative decoding adopted: 67.4 to 113.0 tok/s (1.68x)."),
   (D(12, 7), "Router qualification: 120.61 tok/s at a 64,552-token context."),
   (D(12, 8), "22.1 h soak: 105.2 tok/s (1.56x), zero restarts.")]),
 ("5", "Routing and context", PAL["violet"], "Dec 12 - 14", [
   (D(12, 12), "Sizing analysis: 64k of cache costs about 1.4 GiB."),
   (D(12, 13), "Decision: keep a 64k window, pilot a cache layer."),
   (D(12, 14), "First local-router client live.")]),
]
# axis
s.rect(ax0 - 30, ay - 30, ax1 - ax0 + 60, 74, fill=PAL["panel"], stroke=PAL["stroke"], rx=14)
s.line(ax0, ay, ax1, ay, PAL["stroke"], 4)
for m, lab in [(D(11, 1), "Nov 1"), (D(12, 1), "Dec 1")]:
    s.line(X(m), ay - 12, X(m), ay + 12, PAL["muted"], 2)
    s.text(X(m), ay + 36, lab, 13, 600, PAL["muted"], "middle")
s.text(ax0, ay + 36, "Oct 18", 13, 600, PAL["muted"], "middle")
s.text(ax1, ay + 36, "Dec 14", 13, 600, PAL["muted"], "middle")
for num, name, c, rng, items in phases:
    for dd, _ in items:
        s.circle(X(dd), ay, 6.5, c, PAL["bg"], 2)

# columns
cg = 16
cw = (1520 - 4 * cg) / 5
cy, chh = 262, 596
for i, (num, name, c, rng, items) in enumerate(phases):
    x = 40 + i * (cw + cg)
    s.rect(x, cy, cw, chh, fill=PAL["panel"], stroke=PAL["stroke"], sw=1.3, rx=16)
    s.rect(x, cy, cw, 96, fill=c, rx=16, op=0.18)
    s.rect(x + 16, cy, cw - 32, 5, fill=c, rx=2)
    s.circle(x + 30, cy + 42, 15, c)
    s.text(x + 30, cy + 48, num, 17, 800, PAL["bg"], "middle")
    s.para(x + 56, cy + 38, name, 17, 700, PAL["text"], maxw=cw - 66, lh=1.2, maxlines=2)
    s.text(x + 56, cy + 84, rng, 13, 500, c, maxw=cw - 66)
    y = cy + 126
    for dd, txt in items:
        lab = dd.strftime("%b ") + str(dd.day)
        s.text(x + 18, y, lab, 14, 800, c, mono=False)
        n = s.para(x + 18, y + 22, txt, 14, 400, PAL["text"], maxw=cw - 36, lh=1.3, maxlines=4)
        y += 22 + n * 18.5 + 18
    if y > cy + chh - 6:
        s.warn.append("COLUMN OVERFLOW %s: %d > %d" % (name, y, cy + chh))
    if i < 4:
        xa = x + cw
        s.path(f"M{xa+2:.1f},{cy+37} l{cg-4},0", c, 3)

# open items strip
oy = cy + chh + 24
s.rect(40, oy, 1520, 126, fill=PAL["panel"], stroke=PAL["amber"], sw=1.4, rx=16, dash="7 5")
s.icon("clock", 62, oy + 18, 1.2, PAL["amber"])
s.text(100, oy + 42, "Still open at the data date (mid-December 2026)", 20, 700, PAL["amber"], maxw=900)
opens = ["Wake-on-LAN qualification on the inference node", "Ordered-shutdown test across all three UPS domains", "Hardware acceptance: memory ladder and overnight burn-in",
         "Storage-node backup service and GPU bring-up", "Final isolation-matrix acceptance for the network", "64k-window plus cache pilot results"]
for k, o in enumerate(opens):
    col, row = k % 3, k // 3
    xx = 62 + col * 500
    yy = oy + 76 + row * 30
    s.circle(xx, yy - 5, 4, PAL["amber"])
    s.text(xx + 14, yy, o, 15.5, 400, PAL["text"], maxw=470)
s.save(OUT)
print("wrote", os.path.basename(OUT), "-", len(s.warn), "warnings")
