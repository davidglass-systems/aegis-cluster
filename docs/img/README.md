# Figures

Seven visuals, each as a rendered **SVG** (vector, for zooming), a **1600 px wide PNG** (for README display) and an **editable source** (a short Python script in [src/](src/)). Every figure has a solid background, so it reads the same in GitHub light and dark mode.

| # | Figure | Used in | Source |
| --- | --- | --- | --- |
| 1 | [Architecture overview (hero)](01-hero-architecture.png) | README | [01-hero-architecture.py](src/01-hero-architecture.py) |
| 2 | [Network segmentation and trust boundaries](02-network-segmentation.png) | Architecture overview, BRING-UP | [02-network-segmentation.py](src/02-network-segmentation.py) |
| 3 | [Hardware inventory and topology](03-hardware-topology.png) | INVENTORY | [03-hardware-topology.py](src/03-hardware-topology.py) |
| 4 | [Bring-up timeline](04-bring-up-timeline.png) | CASE-STUDY, BRING-UP | [04-bring-up-timeline.py](src/04-bring-up-timeline.py) |
| 5 | [Benchmark results](05-benchmark-results.png) | Benchmark 001 | [05-benchmark-results.py](src/05-benchmark-results.py) |
| 6 | [Change-control flow](06-change-control-flow.png) | Change control, operator-run standard | [06-change-control-flow.py](src/06-change-control-flow.py) |
| 7 | [Reliability and operations](07-reliability-ops.png) | CASE-STUDY, Architecture overview | [07-reliability-ops.py](src/07-reliability-ops.py) |

## Regenerate

The generators use only the Python standard library (Pillow is optional and only used to check that text fits its box). Rendering SVG to PNG needs one of: `resvg-py`, `rsvg-convert` (librsvg), or headless Chrome/Chromium. The Inter font gives the exact look; without it a similar sans-serif is substituted.

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install resvg-py pillow
python3 docs/img/src/build_all.py          # all figures
python3 docs/img/src/build_all.py 05       # one figure, by number prefix
```

Each `NN-name.py` writes `../NN-name.svg`; `build_all.py` then renders the PNG at the SVG's own pixel size (1600 wide). A script prints a `WARN` line if any text would overflow its box.

## Edit

- Palette, fonts and drawing helpers live in [src/svgkit.py](src/svgkit.py). Change colours there to restyle every figure.
- Layers: green is network and management, teal is compute, amber is storage and warnings, violet is agents, blue is policy and orchestration, rose means refused or denied.
- Data: every number comes from a page in this repo (the benchmark file, ADRs, the case study or BRING-UP). Do not add a number to a figure that is not in the text.

## Sanitisation rules for figures

Same as the rest of the repo: no addresses, MACs, hostnames, tailnet names, ports, segment IDs, accounts, tokens, keys, fingerprints or vault names, and security shown only as principles. Run a scan over both the sources and the SVG text before committing, for example:

```bash
grep -nE '([0-9]{1,3}\.){3}[0-9]{1,3}|([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}|\.ts\.net|@|[0-9a-f]{32,}' docs/img/*.svg docs/img/src/*.py
```
