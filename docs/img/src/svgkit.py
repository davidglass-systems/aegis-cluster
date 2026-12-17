"""svgkit: tiny dependency-free SVG builder used by every visual in docs/img/.
Only the Python standard library is required to build SVGs. Text-width checks use Pillow
when it is installed (optional; they only guard against overflowing a box)."""
import os, html

PAL = dict(
    bg="#0b1220", panel="#111b2e", panel2="#16233a", stroke="#2a3d5f", text="#e8eef8", muted="#9fb0c9",
    teal="#2dd4bf", blue="#60a5fa", violet="#a78bfa", amber="#fbbf24", green="#4ade80", rose="#fb7185",
    slate="#94a3b8",
)
FONT = "Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, 'DejaVu Sans Mono', monospace"

_FONTS = {}
def _font(size, weight, mono=False):
    try:
        from PIL import ImageFont
    except Exception:
        return None
    key = (round(size * 4), weight, mono)
    if key in _FONTS:
        return _FONTS[key]
    f = None
    try:
        if mono:
            f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", size)
        else:
            p = "/usr/share/fonts/truetype/sand-box/google/Inter/Inter-VariableFont_opsz,wght.ttf"
            f = ImageFont.truetype(p, size)
            f.set_variation_by_axes([14, weight])
    except Exception:
        f = None
    _FONTS[key] = f
    return f

def tw(s, size, weight=400, mono=False):
    f = _font(size, weight, mono)
    if f is None:
        return len(s) * size * (0.62 if mono else 0.56)
    return f.getlength(s)

def wrap(s, size, weight, maxw, mono=False):
    words, lines, cur = s.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if tw(t, size, weight, mono) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines

class SVG:
    def __init__(self, w, h, title, desc, bg=None):
        self.w, self.h, self.title, self.desc = w, h, title, desc
        self.parts = []
        self.warn = []
        self.defs = []
        self._mk = {}
        self.rect(0, 0, w, h, fill=bg or PAL["bg"], rx=0)

    def add(self, s):
        self.parts.append(s)

    def rect(self, x, y, w, h, fill="none", stroke=None, sw=1.5, rx=12, op=None, dash=None, extra=""):
        a = f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}"'
        if stroke: a += f' stroke="{stroke}" stroke-width="{sw}"'
        if op is not None: a += f' opacity="{op}"'
        if dash: a += f' stroke-dasharray="{dash}"'
        self.add(a + f" {extra}/>")

    def text(self, x, y, s, size=16, weight=400, fill=None, anchor="start", maxw=None, mono=False, op=None, ls=None):
        fill = fill or PAL["text"]
        if maxw is not None and tw(s, size, weight, mono) > maxw:
            self.warn.append(f"OVERFLOW {tw(s,size,weight,mono):.0f}>{maxw}: {s!r}")
        fam = MONO if mono else FONT
        a = f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"'
        if op is not None: a += f' opacity="{op}"'
        if ls: a += f' letter-spacing="{ls}"'
        self.add(a + f">{html.escape(s)}</text>")

    def para(self, x, y, s, size=14, weight=400, fill=None, maxw=200, lh=1.3, anchor="start", mono=False, maxlines=None):
        lines = wrap(s, size, weight, maxw, mono)
        if maxlines and len(lines) > maxlines:
            self.warn.append(f"TOO MANY LINES ({len(lines)}>{maxlines}): {s!r}")
        for i, l in enumerate(lines):
            self.text(x, y + i * size * lh, l, size, weight, fill, anchor, maxw=maxw + 1, mono=mono)
        return len(lines)

    def line(self, x1, y1, x2, y2, color=None, sw=2, dash=None, arrow=None, op=None):
        color = color or PAL["muted"]
        a = f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{sw}" stroke-linecap="round"'
        if dash: a += f' stroke-dasharray="{dash}"'
        if op is not None: a += f' opacity="{op}"'
        if arrow: a += f' marker-end="url(#{self._marker(color)})"'
        self.add(a + "/>")

    def path(self, d, color=None, sw=2, fill="none", dash=None, arrow=False, op=None):
        color = color or PAL["muted"]
        a = f'<path d="{d}" stroke="{color}" stroke-width="{sw}" fill="{fill}" stroke-linecap="round" stroke-linejoin="round"'
        if dash: a += f' stroke-dasharray="{dash}"'
        if op is not None: a += f' opacity="{op}"'
        if arrow: a += f' marker-end="url(#{self._marker(color)})"'
        self.add(a + "/>")

    def circle(self, cx, cy, r, fill="none", stroke=None, sw=2):
        a = f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{fill}"'
        if stroke: a += f' stroke="{stroke}" stroke-width="{sw}"'
        self.add(a + "/>")

    def _marker(self, color):
        if color not in self._mk:
            mid = "ah%d" % len(self._mk)
            self._mk[color] = mid
            self.defs.append(f'<marker id="{mid}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker>')
        return self._mk[color]

    def grad(self, gid, c1, c2, vertical=False):
        x2, y2 = ("0", "1") if vertical else ("1", "0")
        self.defs.append(f'<linearGradient id="{gid}" x1="0" y1="0" x2="{x2}" y2="{y2}"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>')

    def pill(self, x, y, label, color, size=13, pad=10, h=24, filled=False, weight=700):
        w = tw(label, size, weight) + 2 * pad
        if filled:
            self.rect(x, y, w, h, fill=color, rx=h / 2)
            self.text(x + w / 2, y + h / 2 + size * 0.35, label, size, weight, PAL["bg"], "middle")
        else:
            self.rect(x, y, w, h, fill="none", stroke=color, sw=1.5, rx=h / 2)
            self.text(x + w / 2, y + h / 2 + size * 0.35, label, size, weight, color, "middle")
        return w

    # ---- tiny icon set, drawn in a 24x24 box at (x,y) scaled by s
    def icon(self, name, x, y, s=1.0, color=None, sw=1.8):
        color = color or PAL["text"]
        P = {
            "chip": '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 3v3M15 3v3M9 18v3M15 18v3M3 9h3M3 15h3M18 9h3M18 15h3"/>',
            "stack": '<rect x="4" y="4" width="16" height="6" rx="1.5"/><rect x="4" y="14" width="16" height="6" rx="1.5"/><path d="M7.5 7h.01M7.5 17h.01"/>',
            "disk": '<ellipse cx="12" cy="6" rx="7" ry="3"/><path d="M5 6v12c0 1.7 3.1 3 7 3s7-1.3 7-3V6M5 12c0 1.7 3.1 3 7 3s7-1.3 7-3"/>',
            "shield": '<path d="M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6z"/><path d="M9 12l2 2 4-4"/>',
            "lock": '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 018 0v3"/>',
            "bolt": '<path d="M13 3L5 14h6l-1 7 8-11h-6z"/>',
            "nodes": '<circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="6" r="2.5"/><circle cx="12" cy="18" r="2.5"/><path d="M8 7l3 9M16 7l-3 9M8.5 6h7"/>',
            "gear": '<circle cx="12" cy="12" r="3"/><path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M18.4 5.6l-2.1 2.1M7.7 16.3l-2.1 2.1"/>',
            "check": '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l3 3 5-6"/>',
            "cross": '<circle cx="12" cy="12" r="9"/><path d="M9 9l6 6M15 9l-6 6"/>',
            "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
            "brain": '<path d="M9 4a3 3 0 00-3 3 3 3 0 00-2 5 3 3 0 002 5 3 3 0 003 3V4zM15 4a3 3 0 013 3 3 3 0 012 5 3 3 0 01-2 5 3 3 0 01-3 3V4z"/>',
            "monitor": '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
            "plug": '<path d="M9 3v5M15 3v5M6 8h12v3a6 6 0 01-12 0zM12 17v4"/>',
            "doc": '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4M10 12h5M10 16h5"/>',
            "person": '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 4-6 8-6s8 2 8 6"/>',
        }
        self.add(f'<g transform="translate({x:.1f},{y:.1f}) scale({s})" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{P[name]}</g>')

    def save(self, path):
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" role="img" aria-labelledby="t d">'
               f'<title id="t">{html.escape(self.title)}</title><desc id="d">{html.escape(self.desc)}</desc>'
               f'<defs>{"".join(self.defs)}</defs>' + "".join(self.parts) + "</svg>\n")
        with open(path, "w", encoding="utf-8") as f:
            f.write(svg)
        for w in self.warn:
            print("  WARN", os.path.basename(path), w)
        return path
