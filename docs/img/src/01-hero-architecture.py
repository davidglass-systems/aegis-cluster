#!/usr/bin/env python3
"""01 - Hero architecture overview. Run: python3 01-hero-architecture.py -> ../01-hero-architecture.svg"""
import os
from svgkit import SVG, PAL, tw

W, H = 1600, 1180
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "01-hero-architecture.svg")
s = SVG(W, H, "AEGIS architecture overview",
        "Layered view of a home-scale AI compute cluster: hardware, compute and inference, storage, network, orchestration and policy, and the agent layer, with headline measured results.")
s.grad("hg", PAL["teal"], PAL["violet"])

# --- title
s.rect(40, 36, 8, 84, fill="url(#hg)", rx=4)
s.text(66, 82, "AEGIS", 56, 800, PAL["text"], ls=2)
s.text(290, 82, "A home-scale AI compute cluster, designed and commissioned under change control", 24, 500, PAL["muted"], maxw=1270)
s.text(66, 112, "From design to implementation: hardware, network, storage, local inference, policy and agents. Every number is from commissioning records.", 17, 400, PAL["muted"], maxw=1480)

# --- stat strip
stats = [("120.61 tok/s", "local inference at a 64,552-token context", PAL["teal"]),
         ("1.68x - 2.04x", "decode speed-up from speculative decoding", PAL["blue"]),
         ("124 TB", "RAIDZ2 pool, clean scrub, 8 of 8 drive tests", PAL["amber"]),
         ("30-day", "immutable offsite copy, sample restore passed", PAL["green"]),
         ("1 at a time", "at most 8 live changes a day, evidence-gated", PAL["violet"])]
x0, gap, sw_ = 40, 16, (1520 - 4 * 16) / 5
for i, (big, small, c) in enumerate(stats):
    x = x0 + i * (sw_ + gap)
    s.rect(x, 146, sw_, 104, fill=PAL["panel"], stroke=PAL["stroke"], rx=14)
    s.rect(x, 146, sw_, 5, fill=c, rx=2)
    s.text(x + 20, 196, big, 32, 800, c, maxw=sw_ - 30)
    s.para(x + 20, 222, small, 14, 400, PAL["muted"], maxw=sw_ - 36, maxlines=2)

# --- layer stack (top = agents, bottom = hardware)
layers = [
 ("06", "Agent layer", "who asks for work", PAL["violet"], [
   ("Agent runtime", "five role profiles; a guard checks every tool call"),
   ("Task board", "cards in, results out; owner-only dispatch"),
   ("Dispatcher bridge", "thin purpose-built service, replaced a heavy control plane"),
   ("Scoped credentials", "server-enforced allowlists per caller")]),
 ("05", "Orchestration, policy", "who may do what", PAL["blue"], [
   ("Local-first router", "measured, quality-gated worker catalog"),
   ("Model and tool gateways", "scoped routes with per-minute and daily caps"),
   ("Policy and approvals", "deny by default; single-use, action-bound"),
   ("Change control", "one live change at a time; soft 6 / hard 8 per day")]),
 ("04", "Network", "zones, trust boundaries", PAL["green"], [
   ("Management zone", "power supervisor, IP-KVM, switch and router admin"),
   ("Trusted core", "inference, policy, databases"),
   ("Agent edge", "runtime and board; no path to management"),
   ("Storage zone", "NAS and backup targets; two managed switches")]),
 ("03", "Storage & recovery", "what survives a failure", PAL["amber"], [
   ("ZFS RAIDZ2 pool", "8 x 24 TB, 124 TB available, scrub clean"),
   ("Datasets, quotas, snapshots", "daily snapshots live on the storage node"),
   ("Nightly encrypted export", "pulled by the workstation; restores are drilled"),
   ("Immutable offsite", "30-day object lock, daily push")]),
 ("02", "Compute & inference", "where the model runs", PAL["teal"], [
   ("Unified-memory node", "128 GB shared, about 62 GiB GPU-addressable"),
   ("Local model", "35B mixture-of-experts, 3B active, 64k context"),
   ("Speculative decoding", "67.4 to 113.0 tok/s measured (1.68x)"),
   ("Discrete GPU workers", "RTX 5090 32 GB; RTX 4090 24 GB planned")]),
 ("01", "Hardware & power", "the physical tier", PAL["slate"], [
   ("Inference node", "Ryzen AI Max+ 395, 4 TB NVMe"),
   ("Edge and storage nodes", "Intel N100 edge; i7-14700K NAS, 10 GbE"),
   ("Out-of-band control", "IP-KVM and a power supervisor"),
   ("Three UPS domains", "orderly shutdown design; ordering test open")]),
]
top, bh, bg_ = 272, 124, 10
lx, lw = 40, 250
cx0 = lx + lw + 16
cw = (1560 - cx0 - 3 * 14) / 4
for i, (num, name, sub, c, chips) in enumerate(layers):
    y = top + i * (bh + bg_)
    s.rect(lx, y, 1520, bh, fill=PAL["panel"], stroke=PAL["stroke"], rx=16)
    s.rect(lx, y, lw, bh, fill=c, rx=16, op=0.16)
    s.rect(lx, y, 6, bh, fill=c, rx=3)
    s.text(lx + 26, y + 42, num, 28, 800, c)
    s.text(lx + 26, y + 72, name, 20, 700, PAL["text"], maxw=lw - 36)
    s.text(lx + 26, y + 96, sub, 14, 400, PAL["muted"], maxw=lw - 36)
    for j, (t, d) in enumerate(chips):
        x = cx0 + j * (cw + 14)
        s.rect(x, y + 14, cw, bh - 28, fill=PAL["panel2"], stroke=c, sw=1.2, rx=11)
        s.text(x + 16, y + 46, t, 17, 700, PAL["text"], maxw=cw - 28)
        s.para(x + 16, y + 70, d, 14, 400, PAL["muted"], maxw=cw - 30, maxlines=2)
    if i < len(layers) - 1:  # small connector arrows between bands
        s.line(lx + lw / 2, y + bh + bg_ - 1, lx + lw / 2, y + bh + 1, c, 2.5, op=0.0)

# side annotation arrows drawn inside the left label column
yb = top + len(layers) * (bh + bg_) - bg_
s.text(40, yb + 40, "Humans apply every change. AI agents draft, review and keep the records.", 19, 600, PAL["text"], maxw=1000)
s.text(40, yb + 68, "Public edition: addresses, identifiers and credentials are deliberately absent; security appears only as principles.", 15, 400, PAL["muted"], maxw=1500)
s.save(OUT)
print("wrote", os.path.abspath(OUT), "-", len(s.warn), "warnings")
