#!/usr/bin/env python3
"""05 - Benchmark charts from benchmarks/001-x3-local-inference.md. Only figures printed in that file."""
import os
from svgkit import SVG, PAL, tw

W, H = 1600, 1010
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "05-benchmark-results.svg")
s = SVG(W, H, "Local inference benchmark results",
        "Decode throughput with and without speculative decoding: 67.4 to 113.0 tokens per second at adoption, 137.6 in the proof run, 105.2 after a 22.1 hour soak; 120.61 tokens per second at a 64,552-token context; median gains by task type.")
s.grad("g5", PAL["teal"], PAL["blue"])
s.rect(40, 36, 8, 66, fill="url(#g5)", rx=4)
s.text(66, 70, "Local inference: measured, not assumed", 40, 800, maxw=1200)
s.text(66, 100, "35B mixture-of-experts model (3B active), Q4_K_M, Vulkan, one unified-memory node. Speculative decoding: MTP plus n-gram, at most 3 draft tokens.", 17, 400, PAL["muted"], maxw=1480)

def panel(x, y, w, h, title, sub, c):
    s.rect(x, y, w, h, fill=PAL["panel"], stroke=PAL["stroke"], sw=1.3, rx=16)
    s.rect(x + 16, y, w - 32, 5, fill=c, rx=2)
    s.text(x + 24, y + 42, title, 21, 700, maxw=w - 48)
    s.text(x + 24, y + 66, sub, 14, 400, PAL["muted"], maxw=w - 48)

# ---- A: decode throughput
ax, ay, aw, ah = 40, 136, 880, 480
panel(ax, ay, aw, ah, "Decode throughput, tokens per second", "Same node and model. The apply run measured its own baseline.", PAL["teal"])
rows = [("Speculation off", "baseline in the apply run", 67.4, None, PAL["slate"]),
        ("Adopted", "immediately after the change", 113.0, "1.68x", PAL["teal"]),
        ("Proof run", "about one hour later", 137.6, "2.04x", PAL["blue"]),
        ("After 22.1 hours", "read-only soak check, zero restarts", 105.2, "1.56x", PAL["green"])]
lx, bx0, bmax, scale = ax + 24, ax + 250, aw - 24 - 250 - 110, 150.0
gx = bx0
for tick in (0, 50, 100, 150):
    xx = gx + tick / scale * bmax
    s.line(xx, ay + 100, xx, ay + 100 + 4 * 78 + 6, PAL["stroke"], 1)
    s.text(xx, ay + 100 + 4 * 78 + 28, str(tick), 13, 500, PAL["muted"], "middle")
bx_base = gx + 67.4 / scale * bmax
for i, (nm, sub, v, g, c) in enumerate(rows):
    y = ay + 112 + i * 78
    s.text(lx, y + 18, nm, 17, 700, maxw=220)
    s.text(lx, y + 38, sub, 13, 400, PAL["muted"], maxw=222)
    bw = v / scale * bmax
    s.rect(bx0, y, bw, 40, fill=c, rx=8)
    s.text(bx0 + bw + 12, y + 28, "%.1f" % v, 22, 800, c)
    if g:
        s.pill(bx0 + bw + 12 + tw("%.1f" % v, 22, 800) + 12, y + 8, g, c, 14, 11, 26, filled=True)
s.line(bx_base, ay + 98, bx_base, ay + 100 + 4 * 78 + 6, PAL["rose"], 2, dash="6 5")
s.text(bx_base + 6, ay + 94, "spec off, 67.4", 12.5, 600, PAL["rose"])
s.text(ax + 24, ay + ah - 22, "Run-to-run spread (105 to 138) is real: prompt mixes differ in how many draft tokens are accepted. Quote a range.", 14, 400, PAL["muted"], maxw=aw - 48)

# ---- B: gains by task type
bx, by, bw_, bh = 944, 136, 616, 480
panel(bx, by, bw_, bh, "Median decode gain by task type", "Six-arm benchmark sitting, best arm vs baseline (Dec 4).", PAL["blue"])
gains = [("Code edit", 107, PAL["teal"]), ("Chat", 35, PAL["amber"]), ("Structured output", 111, PAL["blue"])]
gmax, gx0 = 120.0, bx + 24
for i, (nm, v, c) in enumerate(gains):
    y = by + 112 + i * 74
    s.text(gx0, y + 14, nm, 16, 600, maxw=300)
    wbar = v / gmax * (bw_ - 48 - 90)
    s.rect(gx0, y + 24, wbar, 30, fill=c, rx=7)
    s.text(gx0 + wbar + 12, y + 47, "+%d%%" % v, 22, 800, c)
s.line(gx0, by + 100, gx0, by + 100 + 3 * 74, PAL["muted"], 1.5)
chips = [("0.732", "draft acceptance", PAL["teal"]), ("parity", "quality vs baseline", PAL["green"]), ("43.3 GiB", "peak shared GPU pool", PAL["blue"])]
cw3 = (bw_ - 48 - 2 * 12) / 3
for i, (big, lab, c) in enumerate(chips):
    x = bx + 24 + i * (cw3 + 12)
    s.rect(x, by + 352, cw3, 92, fill=PAL["panel2"], stroke=c, sw=1.1, rx=12)
    s.text(x + cw3 / 2, by + 392, big, 24, 800, c, "middle", maxw=cw3 - 12)
    s.text(x + cw3 / 2, by + 418, lab, 13, 400, PAL["muted"], "middle", maxw=cw3 - 12)

# ---- C: hero number
cx, cy_, cw_, ch_ = 40, 640, 880, 270
panel(cx, cy_, cw_, ch_, "Router qualification (Dec 7)", "Measured by the local router when it qualified the node as a worker.", PAL["amber"])
s.text(cx + 30, cy_ + 160, "120.61", 84, 800, PAL["amber"], maxw=380)
s.text(cx + 30 + tw("120.61", 84, 800) + 16, cy_ + 160, "tok/s", 32, 700, PAL["text"])
s.text(cx + 30, cy_ + 198, "at a 64,552-token context, speculation on", 20, 500, PAL["text"], maxw=cw_ - 60)
s.text(cx + 30, cy_ + 232, "Smoke-evaluation score 0.8 (the pass bar), stable output, probe lease held.", 15, 400, PAL["muted"], maxw=cw_ - 60)

# ---- D: memory
dx, dy, dw, dh = 944, 640, 616, 270
panel(dx, dy, dw, dh, "Memory fit at a 64k window", "About a third of the roughly 62 GiB GPU-addressable pool.", PAL["green"])
tot = 62.0
barx, bary, barw = dx + 24, dy + 112, dw - 48
s.rect(barx, bary, barw, 44, fill=PAL["panel2"], stroke=PAL["stroke"], sw=1, rx=8)
w1, w2 = 20.75 / tot * barw, 1.4 / tot * barw
s.rect(barx, bary, w1, 44, fill=PAL["teal"], rx=8)
s.rect(barx + w1, bary, w2, 44, fill=PAL["amber"], rx=2)
s.text(barx + w1 / 2, bary + 29, "weights 20.75 GiB", 15, 700, PAL["bg"], "middle", maxw=w1 - 8)
s.line(barx + w1 + w2 / 2, bary + 48, barx + w1 + w2 / 2, bary + 72, PAL["amber"], 2)
s.text(barx + w1 + w2 / 2 + 8, bary + 86, "KV cache at 64k: about 1.4 GiB (22 KiB per token)", 14.5, 600, PAL["amber"], maxw=barw - w1 - 20)
s.text(barx + barw, bary - 10, "about 62 GiB", 13, 500, PAL["muted"], "end")
s.text(dx + 24, dy + 232, "At 128k the cache is about 2.75 GiB: only 10 of 40 layers use full attention.", 14.5, 400, PAL["text"], maxw=dw - 48)
s.text(dx + 24, dy + 256, "Memory is not the constraint at 64k; prefill time and long-range answer quality are.", 14.5, 400, PAL["muted"], maxw=dw - 48)

s.text(40, 944, "Caveats kept in the open: one operator, one model, one quantization, one backend; decode medians from the change packages' own benchmark, not an independent load test.", 14, 400, PAL["muted"], maxw=1520)
s.text(40, 968, "The standalone n-gram arm failed on two sittings and per-arm absolute numbers were not preserved, so the sitting is shown as relative gains.", 14, 400, PAL["muted"], maxw=1520)
s.save(OUT)
print("wrote", os.path.basename(OUT), "-", len(s.warn), "warnings")
