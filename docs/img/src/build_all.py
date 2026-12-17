#!/usr/bin/env python3
"""Rebuild every visual: runs each NN-*.py generator (writes the SVG), then rasterises SVG -> PNG
(1600 px wide). Renderer order: resvg-py (pip install resvg-py) -> rsvg-convert -> headless Chrome.
Usage: python3 docs/img/src/build_all.py [name-prefix]"""
import glob, os, re, subprocess, sys, shutil, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)

def png_from_svg(svg, png):
    s = open(svg, encoding="utf-8").read()
    w, h = (int(x) for x in re.search(r'width="(\d+)" height="(\d+)"', s).groups())
    try:
        import resvg_py
        data = resvg_py.svg_to_bytes(svg_path=svg, width=w, height=h, dpi=96.0,
                                     sans_serif_family="Inter", font_family="Inter", monospace_family="DejaVu Sans Mono")
        open(png, "wb").write(bytes(data))
        return
    except ImportError:
        pass
    if shutil.which("rsvg-convert"):
        subprocess.run(["rsvg-convert", "-w", str(w), svg, "-o", png], check=True)
        return
    chrome = next((c for c in ("google-chrome", "chromium", "chromium-browser") if shutil.which(c)), None)
    if not chrome:
        sys.exit("No SVG renderer found: pip install resvg-py (or install librsvg / Chrome).")
    prof = tempfile.mkdtemp()
    subprocess.run([chrome, "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={prof}",
                    f"--window-size={w},{h}", f"--screenshot={png}", "file://" + os.path.abspath(svg)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    shutil.rmtree(prof, ignore_errors=True)

if __name__ == "__main__":
    prefix = sys.argv[1] if len(sys.argv) > 1 else ""
    for gen in sorted(glob.glob(os.path.join(HERE, "[0-9][0-9]-*.py"))):
        name = os.path.basename(gen)[:-3]
        if not name.startswith(prefix):
            continue
        subprocess.run([sys.executable, gen], check=True, cwd=HERE)
        png_from_svg(os.path.join(OUT, name + ".svg"), os.path.join(OUT, name + ".png"))
        print("built", name)
