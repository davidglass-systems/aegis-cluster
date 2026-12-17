#!/usr/bin/env python3
"""07 - Reliability and operations panel. Facts only from the repo docs (README, ADRs, BRING-UP, benchmark)."""
import os
from svgkit import SVG, PAL, tw

W, H = 1600, 950
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "07-reliability-ops.svg")
s = SVG(W, H, "Reliability and operations: what is proven and what is open",
        "Proven: a 22.1 hour soak with zero restarts, daily offsite backup with a 30-day lock and a restore, restore drills, a clean RAIDZ2 pool, policy checks, rollbacks and reboot proofs. Open: wake-on-LAN, UPS ordering test, hardware acceptance, storage-node backup service.")
s.grad("g7", PAL["green"], PAL["amber"])
s.rect(40, 36, 8, 66, fill="url(#g7)", rx=4)
s.text(66, 70, "Reliability and operations: proven, and still open", 40, 800, maxw=1400)
s.text(66, 100, "Recovery is demonstrated by drills, not assumed. Dates are 2026. The open list is part of the record.", 17, 400, PAL["muted"], maxw=1480)

tiles = [
 ("22.1 h", "inference soak", "Zero restarts, clean journal, 105.2 tok/s at the end (Dec 8).", PAL["teal"]),
 ("30 days", "immutable offsite copy", "Daily encrypted push since Dec 2; sample restore passed Dec 3.", PAL["amber"]),
 ("10,666", "files restored", "Encrypted node backup restored in a drill (Nov 3).", PAL["blue"]),
 ("270", "cards restored", "Task-board export restored to a scratch instance; identical state and audit log.", PAL["violet"]),
 ("124 TB", "RAIDZ2 pool, clean", "Scrub clean, errors 0, and 8 of 8 drive long tests passed.", PAL["green"]),
 ("16 / 16", "policy checks", "Policy engine install, including a fail-closed proof (Nov 2).", PAL["teal"]),
 ("2", "clean rollbacks", "Core-node network stage rolled back twice before the final pass.", PAL["rose"]),
 ("3", "reboot proofs", "Inference service (Oct 29, Oct 31) and the core switch each survived a reboot.", PAL["blue"]),
]
tg = 16
tw_ = (1520 - 3 * tg) / 4
th = 176
for i, (big, lab, tx, c) in enumerate(tiles):
    x = 40 + (i % 4) * (tw_ + tg)
    y = 138 + (i // 4) * (th + tg)
    s.rect(x, y, tw_, th, fill=PAL["panel"], stroke=PAL["stroke"], sw=1.3, rx=14)
    s.rect(x + 14, y, tw_ - 28, 5, fill=c, rx=2)
    s.text(x + 20, y + 62, big, 42, 800, c, maxw=tw_ - 30)
    s.text(x + 20, y + 88, lab, 17, 700, PAL["text"], maxw=tw_ - 36)
    s.para(x + 20, y + 116, tx, 14, 400, PAL["muted"], maxw=tw_ - 40, lh=1.3, maxlines=3)

# recovery ladder
ly = 138 + 2 * (th + tg) + 18
s.text(40, ly, "RECOVERY LADDER FOR THE INFERENCE NODE: EACH RUNG ONLY AFTER THE ONE BEFORE IT", 14, 700, PAL["green"], ls=2)
rungs = [("1", "Bounded service recovery", "proven", PAL["green"]), ("2", "Controlled reboot", "proven", PAL["green"]),
         ("3", "Wake-on-LAN", "qualification open", PAL["amber"]), ("4", "KVM console and virtual media", "proven", PAL["green"]),
         ("5", "Human AC cycle", "designed", PAL["slate"]), ("6", "Fence: stop, keep evidence", "by design", PAL["slate"])]
rg = 18
rw = (1520 - 5 * rg) / 6
for i, (n, nm, st, c) in enumerate(rungs):
    x = 40 + i * (rw + rg)
    y = ly + 20
    s.rect(x, y, rw, 112, fill=PAL["panel"], stroke=c, sw=1.5, rx=14, dash="6 5" if st in ("designed", "by design", "qualification open") else None)
    s.circle(x + 26, y + 30, 14, c)
    s.text(x + 26, y + 36, n, 16, 800, PAL["bg"], "middle")
    s.para(x + 50, y + 28, nm, 15.5, 700, PAL["text"], maxw=rw - 62, lh=1.2, maxlines=2)
    s.pill(x + 16, y + 78, st.upper(), c, 11.5, 9, 22)
    if i < 5:
        s.line(x + rw + 2, y + 56, x + rw + rg - 3, y + 56, PAL["muted"], 2.2, arrow=True)

# power chain + open items
py = ly + 20 + 112 + 34
half = (1520 - 24) / 2
s.rect(40, py, half, 208, fill=PAL["panel"], stroke=PAL["stroke"], sw=1.3, rx=14)
s.icon("bolt", 60, py + 18, 1.2, PAL["amber"])
s.text(98, py + 42, "Power-up order and ordered shutdown", 19, 700, maxw=half - 70)
chain = ["UPS units", "Router", "Switch", "Power supervisor", "KVM", "Inference node", "Edge node", "Workstation"]
cwid = (half - 40 - 7 * 10) / 8
for i, nme in enumerate(chain):
    x = 60 + i * (cwid + 10)
    cc = PAL["amber"] if nme == "Power supervisor" else PAL["slate"]
    s.rect(x, py + 66, cwid, 52, fill=PAL["panel2"], stroke=cc, sw=1.3, rx=9)
    s.para(x + cwid / 2, py + 88, nme, 12, 600, PAL["text"], maxw=cwid - 8, lh=1.15, anchor="middle", maxlines=2)
s.text(60, py + 148, "The supervisor boots first and shuts down last. Three UPS domains report to it over USB.", 14.5, 400, PAL["text"], maxw=half - 40)
s.text(60, py + 176, "Storage-node client armed. The coordinated ordering test across all domains is still open.", 14.5, 400, PAL["muted"], maxw=half - 40)

ox = 40 + half + 24
s.rect(ox, py, half, 208, fill=PAL["panel"], stroke=PAL["amber"], sw=1.4, rx=14, dash="7 5")
s.icon("clock", ox + 20, py + 18, 1.2, PAL["amber"])
s.text(ox + 58, py + 42, "Still open, listed on purpose", 19, 700, PAL["amber"], maxw=half - 70)
opens = ["Wake-on-LAN qualification on the inference node", "Ordered-shutdown test across the three UPS domains",
         "Hardware acceptance: memory ladder, overnight burn-in", "Storage-node backup service and GPU bring-up",
         "Isolation-matrix acceptance for the network", "Restore from the storage node into a scratch host"]
for i, o in enumerate(opens):
    yy = py + 76 + i * 22
    s.circle(ox + 28, yy - 5, 3.5, PAL["amber"])
    s.text(ox + 42, yy, o, 14.5, 400, PAL["text"], maxw=half - 62)
s.save(OUT)
print("wrote", os.path.basename(OUT), "-", len(s.warn), "warnings")
