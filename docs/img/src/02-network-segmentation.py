#!/usr/bin/env python3
"""02 - Network segmentation: zones and trust boundaries (principles, role names only)."""
import os
from svgkit import SVG, PAL, tw

W, H = 1600, 1090
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "02-network-segmentation.svg")
s = SVG(W, H, "Network segmentation: zones and trust boundaries",
        "Eight network zones connected through one router and two managed switches. Management, trusted core, storage, workers, agent edge, untrusted execution, gateway and operator zones, with the rules that apply to each and the crossings that are denied by design.")
s.grad("g2", PAL["green"], PAL["blue"])
s.rect(40, 36, 8, 66, fill="url(#g2)", rx=4)
s.text(66, 70, "Network segmentation", 40, 800, maxw=800)
s.text(66, 100, "Zones and trust boundaries, shown as principles. Role names only: no addresses, segment IDs, ports or hostnames.", 17, 400, PAL["muted"], maxw=1480)

top = [
 ("Management", PAL["amber"], "chip", "Power supervisor, IP-KVM, switch and router administration", "No agent identity can reach it.", None),
 ("Trusted core", PAL["teal"], "shield", "Inference node, policy engine, databases, ledgers", "Narrow, authenticated service APIs only.", None),
 ("Storage", PAL["blue"], "disk", "Storage node and backup targets", "Separate authority and retention controls.", None),
 ("Workers", PAL["slate"], "nodes", "GPU hosts that advertise capability", "Advertise only; no implicit authority.", None),
]
bottom = [
 ("Agent edge", PAL["violet"], "brain", "Agent runtime, task board, dispatcher", "Lower trust and disposable; denied direct administration of the core.", None),
 ("Untrusted execution", PAL["rose"], "lock", "Sandboxed code execution", "No credentials, no host file system, no default network.", "RESERVED"),
 ("Gateway", PAL["green"], "plug", "Isolated utility VMs for the remote-access path", "Reachability is not authorization.", None),
 ("Operator LAN", PAL["text"], "person", "Workstation where change packages are run by hand", "Humans apply every change.", None),
]
bw = (1520 - 3 * 26) / 4
def zone(x, y, name, c, icon, what, rule, tag):
    h = 196
    s.rect(x, y, bw, h, fill=PAL["panel"], stroke=c, sw=1.6, rx=16, dash="7 5" if tag else None)
    s.rect(x + 16, y, bw - 32, 5, fill=c, rx=2)
    s.icon(icon, x + 18, y + 24, 1.25, c)
    s.text(x + 58, y + 49, name, 22, 700, maxw=bw - 70)
    if tag:
        s.pill(x + bw - 16 - (tw(tag, 12, 700) + 20), y + h - 38, tag, c, 12, 10, 24)
    s.para(x + 18, y + 86, what, 15.5, 500, PAL["text"], maxw=bw - 36, maxlines=2)
    s.line(x + 18, y + 128, x + bw - 18, y + 128, PAL["stroke"], 1)
    s.para(x + 18, y + 152, rule, 14.5, 400, PAL["muted"], maxw=bw - 36, maxlines=2)

ty, by = 140, 560
for i, z in enumerate(top):  zone(40 + i * (bw + 26), ty, *z)
for i, z in enumerate(bottom): zone(40 + i * (bw + 26), by, *z)

# hub band
hy, hh = 396, 128
s.rect(40, hy, 1520, hh, fill=PAL["panel2"], stroke=PAL["green"], sw=1.8, rx=18)
s.text(70, hy + 44, "Routed fabric", 24, 800, PAL["green"])
s.text(70, hy + 72, "One router, two managed switches, 802.1Q segments over a single trunk", 16, 500, PAL["text"], maxw=760)
s.text(70, hy + 100, "Every segment crossing is an explicit, narrow allow. Inter-segment policy lives at the router.", 15, 400, PAL["muted"], maxw=760)
px = 900
for k, (lab, c) in enumerate([("Allowed: narrow, named service paths", PAL["green"]), ("Denied: everything else by default", PAL["rose"])]):
    yy = hy + 30 + k * 34
    s.icon("check" if k == 0 else "cross", px, yy - 8, 1.1, c)
    s.text(px + 34, yy + 12, lab, 16.5, 600, c, maxw=560)
s.text(px, hy + 112, "Detailed allow and deny rules are intentionally not published.", 14, 400, PAL["muted"], maxw=620)

# spokes
for i in range(4):
    cx = 40 + i * (bw + 26) + bw / 2
    ct = top[i][1]; cb = bottom[i][1]
    s.line(cx, ty + 196, cx, hy, ct, 3)
    s.circle(cx, ty + 196, 5, ct); s.circle(cx, hy, 5, ct)
    s.line(cx, hy + hh, cx, by, cb, 3, dash="6 5" if bottom[i][5] else None)
    s.circle(cx, hy + hh, 5, cb); s.circle(cx, by, 5, cb)

# bottom panels
py, ph = 786, 236
colw = (1520 - 26) / 2
s.rect(40, py, colw, ph, fill=PAL["panel"], stroke=PAL["rose"], sw=1.4, rx=16)
s.icon("cross", 62, py + 20, 1.2, PAL["rose"])
s.text(100, py + 44, "Trust boundaries: denied by design", 21, 700, PAL["rose"], maxw=colw - 90)
deny = ["No agent identity reaches the management zone.",
        "The agent edge cannot administer the trusted core.",
        "Untrusted execution holds no credentials and has no default network.",
        "Workers advertise capability but are given no implicit authority."]
for i, t in enumerate(deny):
    s.circle(66, py + 86 + i * 34 - 5, 4, PAL["rose"])
    s.text(82, py + 86 + i * 34, t, 16, 400, PAL["text"], maxw=colw - 60)
s.rect(40 + colw + 26, py, colw, ph, fill=PAL["panel"], stroke=PAL["green"], sw=1.4, rx=16)
x2 = 40 + colw + 26
s.icon("shield", x2 + 22, py + 20, 1.2, PAL["green"])
s.text(x2 + 60, py + 44, "Principles applied", 21, 700, PAL["green"], maxw=colw - 90)
pr = ["Physical membership of a segment grants no authority.",
      "One trunk between router and switch, never two parallel links.",
      "Reachability and authorization are independent: policy decides.",
      "Migrated in stages 0 to 6, each with a rollback and read-back check."]
for i, t in enumerate(pr):
    s.circle(x2 + 26, py + 86 + i * 34 - 5, 4, PAL["green"])
    s.text(x2 + 42, py + 86 + i * 34, t, 16, 400, PAL["text"], maxw=colw - 60)
s.text(x2 + 22, py + 214, "Stage 5, the core node, passed after two clean rollbacks.", 14, 500, PAL["muted"], maxw=colw - 40)
s.save(OUT)
print("wrote", os.path.basename(OUT), "-", len(s.warn), "warnings")
