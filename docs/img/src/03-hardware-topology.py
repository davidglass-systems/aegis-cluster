#!/usr/bin/env python3
"""03 - Hardware inventory and topology: machines by role, with key specs from hardware/INVENTORY.md."""
import os
from svgkit import SVG, PAL, tw

W, H = 1600, 1130
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "03-hardware-topology.svg")
s = SVG(W, H, "Hardware inventory and topology",
        "Machines grouped by role: compute and storage nodes, the network fabric and utility host, and out-of-band control and power, each with its key specifications.")
s.grad("g3", PAL["teal"], PAL["amber"])
s.rect(40, 36, 8, 66, fill="url(#g3)", rx=4)
s.text(66, 70, "Hardware inventory and topology", 40, 800, maxw=1000)
s.text(66, 100, "Eleven kinds of machine, grouped by role. Specifications from the commissioning inventory; addresses and port maps omitted.", 17, 400, PAL["muted"], maxw=1480)

def status(x, y, label, c):
    return s.pill(x, y, label, c, 12, 10, 22)

def card(x, y, w, h, name, model, role, rows, c, st=None, stc=None, icon="chip"):
    s.rect(x, y, w, h, fill=PAL["panel"], stroke=PAL["stroke"], sw=1.3, rx=14)
    s.rect(x + 16, y, w - 32, 5, fill=c, rx=2)
    s.icon(icon, x + 14, y + 20, 1.15, c)
    s.text(x + 50, y + 40, name, 19, 700, maxw=w - 70)
    s.text(x + 18, y + 64, model, 13.5, 500, c, maxw=w - 36)
    yy = y + 90
    n = s.para(x + 18, yy, role, 14, 400, PAL["muted"], maxw=w - 36, maxlines=3)
    yy += n * 18 + 8
    s.line(x + 18, yy - 8, x + w - 18, yy - 8, PAL["stroke"], 1)
    yy += 12
    for k, v in rows:
        s.text(x + 18, yy, k, 12.5, 600, PAL["muted"], ls=0.5)
        n = s.para(x + 92, yy, v, 14, 500, PAL["text"], maxw=w - 110, lh=1.25)
        yy += max(1, n) * 17.5 + 5
    if yy > y + h - 8:
        s.warn.append(f"CARD OVERFLOW {name}: {yy:.0f} > {y+h}")
    if st:
        sw_ = tw(st, 12, 700) + 20
        status(x + w - 18 - sw_, y + 24, st, stc)

cw = (1520 - 3 * 18) / 4
# --- tier A
s.text(40, 142, "COMPUTE AND STORAGE", 14, 700, PAL["teal"], ls=2)
ay, ah = 156, 322
A = [
 ("Inference node", "GMKtec EVO-X3", "Trusted core: local model server, model gateway, policy engine, databases, change ledger.",
  [("CPU", "AMD Ryzen AI Max+ 395"), ("GPU", "Radeon 8060S (Vulkan)"), ("MEMORY", "128 GB unified, about 62 GiB addressable by the GPU"), ("STORAGE", "4 TB")], PAL["teal"], "LIVE", PAL["green"], "chip"),
 ("Storage node", "custom build", "Local ZFS storage, future backup target, spare GPU worker.",
  [("CPU", "Core i7-14700K, 125 W limits"), ("GPU", "RTX 4090 24 GB"), ("MEMORY", "128 GB DDR5, non-ECC (accepted)"), ("STORAGE", "8 x 24 TB RAIDZ2 plus 3 NVMe"), ("NETWORK", "10 GbE and 2.5 GbE")], PAL["amber"], "COMMISSIONING", PAL["amber"], "disk"),
 ("Workstation", "operator console", "Where change packages run; opportunistic GPU worker; offsite-backup pusher.",
  [("CPU", "Ryzen 7 9800X3D"), ("GPU", "RTX 5090 32 GB"), ("MEMORY", "64 GB DDR5-6400"), ("NETWORK", "10 GbE")], PAL["blue"], "LIVE", PAL["green"], "monitor"),
 ("Edge node", "PELADN WI-6", "Agent edge: agent runtime profiles, task board, dispatcher. Disposable by design.",
  [("CPU", "Intel N100"), ("MEMORY", "32 GB"), ("STORAGE", "1 TB SSD")], PAL["violet"], "LIVE", PAL["green"], "brain"),
]
for i, a in enumerate(A):
    card(40 + i * (cw + 18), ay, cw, ah, *a)

# bus A -> B
by1 = ay + ah + 28
for i in range(4):
    cx = 40 + i * (cw + 18) + cw / 2
    s.line(cx, ay + ah, cx, by1, PAL["slate"], 2)
s.line(40 + cw / 2, by1, 40 + 3 * (cw + 18) + cw / 2, by1, PAL["slate"], 2)
s.text(1560, by1 - 8, "segmented Ethernet", 12.5, 600, PAL["muted"], "end")
cxs = 40 + 1 * (cw + 18) + cw / 2
s.line(cxs, by1, cxs, by1 + 44, PAL["slate"], 2)

# --- tier B
s.text(40, by1 + 58, "NETWORK FABRIC AND UTILITY HOST", 14, 700, PAL["green"], ls=2)
bty, bh = by1 + 72, 206
B = [
 ("Router", "GL.iNet Flint 3", "Gateway, DHCP, routed segments, inter-segment policy.", [], PAL["green"], "LIVE", PAL["green"], "nodes"),
 ("Core switch", "TP-Link Omada SG3210X-M2", "802.1Q segmentation.", [("PORTS", "8 x 2.5G, 2 x 10G SFP+")], PAL["green"], "LIVE", PAL["green"], "stack"),
 ("Edge switch", "second SG3210X-M2", "Gateway-zone switching.", [("UPLINK", "10G DAC to the core switch")], PAL["green"], "LIVE", PAL["green"], "stack"),
 ("Virtualization host", "Lenovo ThinkCentre M920x", "Isolated utility VMs for the remote-access path.", [("CPU", "Intel i7-8700T"), ("MEMORY", "about 31 GiB usable"), ("STORAGE", "1 TB, ZFS root")], PAL["green"], "LIVE", PAL["green"], "plug"),
]
for i, b in enumerate(B):
    card(40 + i * (cw + 18), bty, cw, bh, *b)
by2 = bty + bh + 34
for i in (0, 1):
    xe = 40 + i * (cw + 18) + cw
    s.line(xe, bty + bh / 2, xe + 18, bty + bh / 2, PAL["green"], 3)
s.line(cxs, bty + bh, cxs, by2 + 54, PAL["slate"], 2)
s.line(40 + cw / 2, by2, cxs, by2, PAL["slate"], 2)
s.line(40 + cw / 2, by2, 40 + cw / 2, by2 + 54, PAL["slate"], 2)

# --- tier C
s.rect(34, by2 + 22, 340, 26, fill=PAL["bg"], rx=4)
s.text(40, by2 + 40, "OUT-OF-BAND CONTROL AND POWER", 14, 700, PAL["amber"], ls=2)
cty, ch = by2 + 54, 198
C = [
 ("IP-KVM", "PiKVM V4 Plus", "Out-of-band console: boot video, keyboard and mouse, virtual media. Own power supply.", [("ZONE", "management")], PAL["amber"], "LIVE", PAL["green"], "monitor"),
 ("Power supervisor", "Radxa ZERO 3E", "Reads UPS state and coordinates ordered shutdown. Holds no agent credentials; runs no AI workload.", [("ZONE", "management")], PAL["amber"], "LIVE", PAL["green"], "bolt"),
]
for i, c in enumerate(C):
    card(40 + i * (cw + 18), cty, cw, ch, *c)
# UPS group card (wide)
ux = 40 + 2 * (cw + 18); uw = 2 * cw + 18
s.rect(ux, cty, uw, ch, fill=PAL["panel"], stroke=PAL["stroke"], sw=1.3, rx=14)
s.rect(ux + 16, cty, uw - 32, 5, fill=PAL["amber"], rx=2)
s.icon("plug", ux + 14, cty + 20, 1.15, PAL["amber"])
s.text(ux + 50, cty + 40, "Three UPS units", 19, 700, maxw=300)
s.text(ux + 18, cty + 64, "CyberPower CP1500PFCLCD class", 13.5, 500, PAL["amber"], maxw=400)
s.pill(ux + uw - 18 - 190, cty + 20, "ORDERING TEST OPEN", PAL["amber"], 12, 10, 22)
s.text(ux + 18, cty + 92, "Three separate power domains, reporting over USB to the power supervisor.", 14, 400, PAL["muted"], maxw=uw - 36)
dom = ["Infrastructure", "Workstation GPU", "Storage"]
dw = (uw - 36 - 2 * 14) / 3
for i, nme in enumerate(dom):
    x = ux + 18 + i * (dw + 14)
    s.rect(x, cty + 112, dw, 56, fill=PAL["panel2"], stroke=PAL["amber"], sw=1.1, rx=10)
    s.text(x + dw / 2, cty + 146, "Domain %d: %s" % (i + 1, nme), 15, 600, PAL["text"], "middle", maxw=dw - 14)
s.line(40 + 2 * cw + 18, cty + 104, ux, cty + 104, PAL["amber"], 4)
s.text(40, cty + ch + 34, "Boot order: UPS units, router, switch, power supervisor, KVM, inference node, edge node, workstation. The supervisor shuts down last and boots first.", 15, 400, PAL["muted"], maxw=1520)
s.save(OUT)
print("wrote", os.path.basename(OUT), "-", len(s.warn), "warnings")
