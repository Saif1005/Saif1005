#!/usr/bin/env python3
"""Build the SVG visuals of the GitHub profile README.

Same visual identity as the portfolio (saif1005.github.io/portfolio_saif):
dark surfaces, Geist / Geist Mono / Instrument Serif, blue-violet accents.

Fonts are subset and embedded in each SVG, so the rendering is identical
everywhere. Edit the content below, then run:

    python3 assets/build.py

Requires: fonttools, brotli, Pillow.
"""
import base64
import html
import io
import os

from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = HERE
FONT_DIR = os.path.join(HERE, "fonts")
PHOTO = os.path.join(HERE, "photo.jpg")

# ---------------------------------------------------------------- palette
BG = "#07080b"
SURFACE = "#0f1116"
SURFACE_2 = "#14171e"
BORDER = "#1f222a"
BORDER_STRONG = "#2b2f38"
TEXT = "#eceef3"
TEXT_2 = "#b9bfcc"
MUTED = "#8c93a3"
DIM = "#646b7b"
ACCENT = "#7c9cff"
AI = "#7c9cff"
ML = "#b18cff"
DS = "#3ddc97"
GOLD = "#f5c26b"

# ---------------------------------------------------------------- fonts
FONT_FILES = {
    "sans4": "Geist-400.ttf",
    "sans5": "Geist-500.ttf",
    "sans6": "Geist-600.ttf",
    "mono4": "GeistMono-400.ttf",
    "mono5": "GeistMono-500.ttf",
    "serif": "InstrumentSerif-400-italic.ttf",
}
FALLBACK = {
    "sans": "-apple-system,'Segoe UI',Helvetica,Arial,sans-serif",
    "mono": "ui-monospace,Menlo,Consolas,monospace",
    "serif": "Georgia,'Times New Roman',serif",
}


class Font:
    def __init__(self, path):
        self.path = path
        self.tt = TTFont(path)
        self.cmap = self.tt.getBestCmap()
        self.hmtx = self.tt["hmtx"]
        self.upm = self.tt["head"].unitsPerEm

    def width(self, text, size, ls=0.0):
        total = 0
        for ch in text:
            glyph = self.cmap.get(ord(ch))
            total += self.hmtx[glyph][0] if glyph else self.upm * 0.5
        return total / self.upm * size + ls * max(len(text) - 1, 0)


FONTS = {k: Font(os.path.join(FONT_DIR, v)) for k, v in FONT_FILES.items()}


def family(key):
    kind = "mono" if key.startswith("mono") else "serif" if key == "serif" else "sans"
    return f"'SA-{key}',{FALLBACK[kind]}"


def wrap(text, key, size, max_w, ls=0.0):
    words, lines, cur = text.split(" "), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if FONTS[key].width(test, size, ls) <= max_w or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def esc(s):
    return html.escape(s, quote=True)


class SVG:
    def __init__(self, w, h, title):
        self.w, self.h, self.title = w, h, title
        self.defs, self.body = [], []
        self.used = {k: set() for k in FONTS}

    def add(self, s):
        self.body.append(s)

    def define(self, s):
        self.defs.append(s)

    def text(self, x, y, s, key, size, fill, ls=0.0, anchor="start", extra=""):
        self.used[key].update(s)
        a = f' text-anchor="{anchor}"' if anchor != "start" else ""
        l = f' letter-spacing="{ls}"' if ls else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family(key)}" font-size="{size}" '
                 f'fill="{fill}"{l}{a}{extra}>{esc(s)}</text>')

    def runs(self, x, y, runs):
        """runs: list of (text, font_key, size, fill, letter_spacing)."""
        spans = []
        for s, key, size, fill, ls in runs:
            self.used[key].update(s)
            l = f' letter-spacing="{ls}"' if ls else ""
            spans.append(f'<tspan font-family="{family(key)}" font-size="{size}" fill="{fill}"{l}>{esc(s)}</tspan>')
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" xml:space="preserve">{"".join(spans)}</text>')

    def font_css(self):
        rules = []
        for key, chars in self.used.items():
            if not chars:
                continue
            opts = subset.Options()
            opts.flavor = "woff2"
            opts.layout_features = ["kern", "liga", "calt"]
            opts.name_IDs = []
            opts.notdef_outline = True
            tt = TTFont(FONTS[key].path)
            sub = subset.Subsetter(opts)
            sub.populate(text="".join(sorted(chars | {" "})))
            sub.subset(tt)
            buf = io.BytesIO()
            tt.flavor = "woff2"
            tt.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode()
            rules.append(f"@font-face{{font-family:'SA-{key}';src:url(data:font/woff2;base64,{b64}) format('woff2');}}")
        return "".join(rules)

    def save(self, name):
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
               f'width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" role="img" '
               f'aria-label="{esc(self.title)}">'
               f'<title>{esc(self.title)}</title>'
               f'<style>{self.font_css()}</style>'
               f'<defs>{"".join(self.defs)}</defs>'
               f'{"".join(self.body)}</svg>')
        path = os.path.join(OUT, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(svg)
        print(f"{name:28s} {len(svg) / 1024:6.1f} KB")


# ---------------------------------------------------------------- shared pieces
ICONS = {
    "ai": ('<path d="M12 3l1.8 4.9L19 9.7l-5.2 1.8L12 16.5l-1.8-5L5 9.7l5.2-1.8z"/>'
           '<path d="M19 15v4M21 17h-4M5 3v3M6.5 4.5h-3"/>'),
    "ml": '<path d="m12 2 10 5-10 5L2 7z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/>',
    "ds": '<path d="M3 3v18h18"/><path d="M8 17v-5M13 17V7M18 17v-8"/>',
    "research": '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/><path d="M11 8v6M8 11h6"/>',
    "arrow_ur": '<path d="M7 17 17 7M8 7h9v9"/>',
    "arrow_r": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "download": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/><path d="M12 15V3"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
}
LINKEDIN = ('<path d="M20.45 20.45h-3.55v-5.57c0-1.33-.03-3.04-1.85-3.04-1.86 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41'
            'v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28zM5.34 7.43a2.06 2.06 0 1 1 0-4.13 '
            '2.06 2.06 0 0 1 0 4.13zM7.12 20.45H3.56V9h3.56v11.45zM22.22 0H1.77C.79 0 0 .77 0 1.73v20.54C0 23.23.79 '
            '24 1.77 24h20.45c.98 0 1.78-.77 1.78-1.73V1.73C24 .77 23.2 0 22.22 0z"/>')


def icon(svg, name, x, y, size, color, stroke=1.8):
    s = size / 24
    svg.add(f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.4f})" fill="none" stroke="{color}" '
            f'stroke-width="{stroke / s * s:.2f}" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</g>')


def icon_box(svg, name, x, y, color, size=44):
    svg.add(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="12" fill="{SURFACE_2}" stroke="{BORDER_STRONG}"/>')
    svg.add(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="12" fill="{color}" opacity="0.08"/>')
    icon(svg, name, x + (size - 21) / 2, y + (size - 21) / 2, 21, color)


def card(svg, x, y, w, h, rx=18, fill=SURFACE, stroke=BORDER):
    svg.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}" stroke="{stroke}"/>')


def chip(svg, x, y, label, key="sans4", size=13, h=28, pad=11, fill=SURFACE_2, color=TEXT_2, rx=8):
    w = FONTS[key].width(label, size) + 2 * pad
    svg.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" rx="{rx}" fill="{fill}" stroke="{BORDER_STRONG}"/>')
    svg.text(x + pad, y + h / 2 + size * 0.36, label, key, size, color)
    return w


def chips_flow(svg, x, y, max_w, labels, gap=8, **kw):
    """Lay chips left to right, wrapping lines. Returns the bottom y."""
    h = kw.get("h", 28)
    cx, cy = x, y
    for label in labels:
        w = FONTS[kw.get("key", "sans4")].width(label, kw.get("size", 13)) + 2 * kw.get("pad", 11)
        if cx + w > x + max_w and cx > x:
            cx, cy = x, cy + h + gap
        chip(svg, cx, cy, label, **kw)
        cx += w + gap
    return cy + h


def chips_height(labels, max_w, gap=8, key="sans4", size=13, h=28, pad=11):
    cx, rows = 0, 1
    for label in labels:
        w = FONTS[key].width(label, size) + 2 * pad
        if cx + w > max_w and cx > 0:
            cx, rows = 0, rows + 1
        cx += w + gap
    return rows * h + (rows - 1) * gap


# ================================================================ HEADER
def fit(text, key, size, max_w, ls=0.0, min_size=9):
    while FONTS[key].width(text, size, ls) > max_w and size > min_size:
        size -= 0.25
    return size


def build_header():
    W, H = 900, 372
    svg = SVG(W, H, "Saif Akkari — AI Engineer · ML Engineer · Data Scientist")
    svg.define(f'<clipPath id="c"><rect width="{W}" height="{H}" rx="22"/></clipPath>')
    svg.define('<pattern id="g" width="40" height="40" patternUnits="userSpaceOnUse">'
               '<path d="M40 0H0V40" fill="none" stroke="#ffffff" stroke-opacity="0.045"/></pattern>')
    svg.define('<radialGradient id="gm" cx="0.35" cy="0.3" r="0.65"><stop offset="0" stop-color="#fff"/>'
               '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>')
    svg.define(f'<mask id="m"><rect width="{W}" height="{H}" fill="url(#gm)"/></mask>')
    svg.define('<radialGradient id="glow1"><stop offset="0" stop-color="#5b7cfa" stop-opacity="0.38"/>'
               '<stop offset="1" stop-color="#5b7cfa" stop-opacity="0"/></radialGradient>')
    svg.define('<radialGradient id="glow2"><stop offset="0" stop-color="#b18cff" stop-opacity="0.22"/>'
               '<stop offset="1" stop-color="#b18cff" stop-opacity="0"/></radialGradient>')
    svg.define('<linearGradient id="tf" x1="0" y1="0" x2="0" y2="1"><stop offset="0.2" stop-color="#ffffff"/>'
               '<stop offset="1" stop-color="#b4bccc"/></linearGradient>')
    svg.define('<linearGradient id="ac" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#a9bcff"/>'
               '<stop offset="0.5" stop-color="#7c9cff"/><stop offset="1" stop-color="#b18cff"/></linearGradient>')
    svg.define('<linearGradient id="ov" x1="0" y1="0" x2="0" y2="1"><stop offset="0.5" stop-color="#07080b" stop-opacity="0"/>'
               '<stop offset="1" stop-color="#07080b" stop-opacity="0.9"/></linearGradient>')

    svg.add('<g clip-path="url(#c)">')
    svg.add(f'<rect width="{W}" height="{H}" fill="{BG}"/>')
    svg.add(f'<rect width="{W}" height="{H}" fill="url(#g)" mask="url(#m)"/>')
    svg.add('<ellipse cx="290" cy="-40" rx="500" ry="300" fill="url(#glow1)"/>')
    svg.add('<ellipse cx="800" cy="400" rx="330" ry="220" fill="url(#glow2)"/>')
    svg.add('</g>')
    svg.add(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="21.5" fill="none" stroke="{BORDER_STRONG}"/>')

    x0, left_max = 44, 600
    label = "Open to new opportunities"
    pw = 34 + FONTS["sans5"].width(label, 13) + 16
    svg.add(f'<rect x="{x0}" y="40" width="{pw:.1f}" height="32" rx="16" fill="#3ddc97" fill-opacity="0.07" '
            f'stroke="#3ddc97" stroke-opacity="0.3"/>')
    svg.add(f'<circle cx="{x0 + 17}" cy="56" r="4" fill="{DS}"/>')
    svg.add(f'<circle cx="{x0 + 17}" cy="56" r="4" fill="none" stroke="{DS}">'
            '<animate attributeName="r" values="4;11" dur="2.4s" repeatCount="indefinite"/>'
            '<animate attributeName="stroke-opacity" values="0.8;0" dur="2.4s" repeatCount="indefinite"/></circle>')
    svg.text(x0 + 31, 60.5, label, "sans5", 13, TEXT_2)

    svg.text(x0, 110, "SAIF AKKARI · AI ENGINEER", "mono4", 12.5, MUTED, ls=1.5)
    l1 = "I design, train and deploy"
    s1 = fit(l1, "sans6", 44, left_max - x0, ls=-1.4)
    svg.text(x0, 160, l1, "sans6", s1, "url(#tf)", ls=-1.4)
    svg.runs(x0, 212, [("AI systems", "serif", s1 * 1.17, "url(#ac)", 0),
                       (" in production.", "sans6", s1, "url(#tf)", -1.4)])

    cx = x0
    for name, color in (("AI Engineer", AI), ("ML Engineer", ML), ("Data Scientist", DS)):
        w = 29 + FONTS["sans5"].width(name, 14) + 14
        svg.add(f'<rect x="{cx:.1f}" y="236" width="{w:.1f}" height="34" rx="10" fill="{SURFACE}" stroke="{BORDER_STRONG}"/>')
        svg.add(f'<rect x="{cx + 14:.1f}" y="249.5" width="7" height="7" rx="2" fill="{color}"/>')
        svg.text(cx + 29, 258, name, "sans5", 14, TEXT)
        cx += w + 8

    svg.add(f'<line x1="{x0}" y1="294" x2="{left_max}" y2="294" stroke="{BORDER_STRONG}"/>')
    fx = x0
    for k, v in (("BASED IN", "Tunisia"), ("EDUCATION", "Master's in Data Science"), ("FOCUS", "LLMs · ML · MLOps")):
        svg.text(fx, 320, k, "mono4", 11, DIM, ls=1.2)
        svg.text(fx, 342, v, "sans4", 14, TEXT_2)
        fx += max(FONTS["sans4"].width(v, 14), FONTS["mono4"].width(k, 11, 1.2)) + 40

    # portrait
    px, py, pw_, ph = 652, 36, 212, 300
    svg.define(f'<clipPath id="p"><rect x="{px}" y="{py}" width="{pw_}" height="{ph}" rx="18"/></clipPath>')
    im = Image.open(PHOTO).convert("RGB")
    im = im.resize((360, int(360 * im.height / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=80, optimize=True, progressive=True)
    b64 = base64.b64encode(buf.getvalue()).decode()
    ih = pw_ * im.height / im.width
    svg.add(f'<rect x="{px - 6}" y="{py - 6}" width="{pw_ + 12}" height="{ph + 12}" rx="23" fill="#ffffff" fill-opacity="0.025"/>')
    svg.add(f'<g clip-path="url(#p)"><rect x="{px}" y="{py}" width="{pw_}" height="{ph}" fill="{SURFACE}"/>'
            f'<image x="{px}" y="{py - (ih - ph) * 0.3:.1f}" width="{pw_}" height="{ih:.1f}" '
            f'href="data:image/jpeg;base64,{b64}" xlink:href="data:image/jpeg;base64,{b64}"/>'
            f'<rect x="{px}" y="{py}" width="{pw_}" height="{ph}" fill="url(#ov)"/></g>')
    svg.add(f'<rect x="{px}" y="{py}" width="{pw_}" height="{ph}" rx="18" fill="none" stroke="#ffffff" stroke-opacity="0.14"/>')
    cy = py + ph - 64
    svg.add(f'<rect x="{px + 10}" y="{cy}" width="{pw_ - 20}" height="54" rx="12" fill="#0c0e13" fill-opacity="0.84" '
            f'stroke="#ffffff" stroke-opacity="0.1"/>')
    svg.text(px + 24, cy + 23, "Saif Akkari", "sans6", 14.5, TEXT)
    sub = "AI · ML · Data Science"
    svg.text(px + 24, cy + 41, sub, "sans4", fit(sub, "sans4", 12, pw_ - 48), MUTED)
    svg.save("header.svg")


# ================================================================ KPIs
def build_kpis():
    W = 900
    items = [
        ("Master's", "in Data Science, highest honours"),
        ("7/7", "correct risk levels on the 1000 Genomes cohort"),
        ("98.6%", "sentences verified after LoRA fine-tuning of BioGPT"),
        ("R² 0.91", "LightGBM model served through an API"),
    ]
    cw = W / 4
    labels = [wrap(l, "sans4", 13, cw - 48) for _, l in items]
    H = int(82 + max(len(l) for l in labels) * 18 + 16)
    svg = SVG(W, H, "Key figures")
    card(svg, 0.5, 0.5, W - 1, H - 1, rx=16, fill="#0b0d12", stroke=BORDER_STRONG)
    for i, ((v, _), lines) in enumerate(zip(items, labels)):
        x = i * cw + 24
        if i:
            svg.add(f'<line x1="{i * cw:.1f}" y1="1" x2="{i * cw:.1f}" y2="{H - 1}" stroke="{BORDER_STRONG}"/>')
        svg.text(x, 56, v, "sans6", 29, TEXT, ls=-0.8)
        for j, line in enumerate(lines):
            svg.text(x, 82 + j * 18, line, "sans4", 13, MUTED)
    svg.save("kpis.svg")


# ================================================================ EXPERTISE
PILLARS = [
    ("ai", AI, "AI · 01", "AI Engineering",
     "Reliable LLM applications: RAG, agents and multi-agent systems, instrumented, evaluated and deployed.",
     ["RAG and multimodal RAG (text, images, documents)",
      "LangChain / LangGraph agents: ReAct, tool calling",
      "Multi-agent systems, MCP / FastMCP, A2A",
      "Evaluation and improvement with LangSmith"],
     "GPT · Claude · Llama · Mistral · FAISS · ChromaDB · Pinecone"),
    ("ml", ML, "ML · 02", "ML Engineering",
     "From model to service: training, fine-tuning, experiment tracking, packaging and deployment.",
     ["PyTorch training, LoRA fine-tuning (BioGPT, Llama)",
      "Experiment tracking with MLflow, automated tests",
      "Model APIs with FastAPI, Docker containers",
      "CI/CD with GitHub Actions, AWS EC2 deployment"],
     "PyTorch · Hugging Face · MLflow · FastAPI · Docker · AWS"),
    ("ds", DS, "DS · 03", "Data Science",
     "From raw data to decisions: preparation, feature engineering, modelling and rigorous validation.",
     ["Cleaning medical, genomic and industrial data",
      "Feature engineering, leakage-free validation",
      "Tabular and time-series models (XGBoost, LightGBM, LSTM, TFT)",
      "SQL, ETL / ELT, Spark, exploratory analysis"],
     "Pandas · NumPy · scikit-learn · XGBoost · SQL · Spark"),
]
RESEARCH = [
    ("Small reasoning model", "New SLM architecture inspired by HRM"),
    ("Federated learning", "ActiveAvance: defence against gradient poisoning"),
    ("Agent interoperability", "Agent-to-Agent (A2A) protocol in practice"),
    ("Verified generation", "BioGPT output checked sentence by sentence"),
]


def build_expertise():
    W, gap, pad = 900, 16, 22
    cw = (W - 2 * gap) / 3
    inner = cw - 2 * pad

    def layout(p):
        _, _, _, _, desc, items, tools = p
        y_title = 22 + 42 + 38
        d = wrap(desc, "sans4", 14, inner)
        y_desc = y_title + 27
        y_div = y_desc + (len(d) - 1) * 21 + 20
        y_item, rows = y_div + 30, []
        for it in items:
            lines = wrap(it, "sans4", 13.5, inner - 26)
            rows.append((y_item, lines))
            y_item += len(lines) * 20 + 10
        t = wrap(tools, "mono4", 11.5, inner)
        return d, y_title, y_desc, y_div, rows, t, y_item + 8

    layouts = [layout(p) for p in PILLARS]
    ch = max(l[-1] + len(l[5]) * 18 + 14 for l in layouts)

    rb_y = ch + gap
    left_w = 300
    grid_x = left_w + 24
    cell_w = (W - grid_x - 22) / 2
    cells = [(t, wrap(d, "sans4", 13, cell_w - 32)) for t, d in RESEARCH]
    row_h = [max(len(cells[i][1]), len(cells[i + 1][1])) * 18 + 44 for i in (0, 2)]
    intro = wrap("I keep up with the state of the art in AI and turn new ideas into working prototypes, "
                 "with measurable results.", "sans4", 14, left_w - 22 - 58)
    rb_h = max(22 + sum(row_h) + 22, 140 + len(intro) * 21 + 10)
    H = int(rb_y + rb_h + 1)

    svg = SVG(W, H, "Expertise: AI Engineering, ML Engineering, Data Science, research mindset")
    for i, (p, l) in enumerate(zip(PILLARS, layouts)):
        name, color, num, title, _, _, _ = p
        d, y_title, y_desc, y_div, rows, tools, _ = l
        x = i * (cw + gap)
        card(svg, x + 0.5, 0.5, cw - 1, ch)
        icon_box(svg, name, x + pad, 22, color, size=42)
        svg.text(x + cw - pad, 47, num, "mono4", 11.5, DIM, ls=0.8, anchor="end")
        svg.text(x + pad, y_title, title, "sans6", 20, TEXT, ls=-0.4)
        for j, line in enumerate(d):
            svg.text(x + pad, y_desc + j * 21, line, "sans4", 14, MUTED)
        svg.add(f'<line x1="{x + pad:.1f}" y1="{y_div}" x2="{x + cw - pad:.1f}" y2="{y_div}" stroke="{BORDER_STRONG}"/>')
        for yy, lines in rows:
            svg.add(f'<rect x="{x + pad:.1f}" y="{yy - 12}" width="16" height="16" rx="5" fill="{color}" fill-opacity="0.14"/>')
            icon(svg, "check", x + pad + 3, yy - 9, 10, color, stroke=3)
            for j, line in enumerate(lines):
                svg.text(x + pad + 26, yy + j * 20, line, "sans4", 13.5, TEXT_2)
        ty = ch - 14 - (len(tools) - 1) * 18 - 4
        for j, line in enumerate(tools):
            svg.text(x + pad, ty + j * 18, line, "mono4", 11.5, DIM)

    card(svg, 0.5, rb_y, W - 1, rb_h)
    icon_box(svg, "research", 22, rb_y + 22, GOLD, size=42)
    tx = 22 + 42 + 16
    svg.text(tx, rb_y + 37, "RESEARCH MINDSET", "mono4", 11.5, GOLD, ls=1.3)
    svg.text(tx, rb_y + 66, "Curious by default,", "sans6", 20, TEXT, ls=-0.4)
    svg.text(tx, rb_y + 92, "rigorous by method.", "sans6", 20, TEXT, ls=-0.4)
    for j, line in enumerate(intro):
        svg.text(tx, rb_y + 122 + j * 21, line, "sans4", 14, MUTED)
    gy, gh = rb_y + 22, sum(row_h)
    svg.add(f'<rect x="{grid_x}" y="{gy}" width="{2 * cell_w:.1f}" height="{gh}" rx="12" fill="{BG}" stroke="{BORDER_STRONG}"/>')
    svg.add(f'<line x1="{grid_x + cell_w:.1f}" y1="{gy}" x2="{grid_x + cell_w:.1f}" y2="{gy + gh}" stroke="{BORDER_STRONG}"/>')
    svg.add(f'<line x1="{grid_x}" y1="{gy + row_h[0]}" x2="{grid_x + 2 * cell_w:.1f}" y2="{gy + row_h[0]}" stroke="{BORDER_STRONG}"/>')
    for i, (t, lines) in enumerate(cells):
        cx = grid_x + (i % 2) * cell_w + 16
        cy = gy + (row_h[0] if i >= 2 else 0) + 27
        svg.text(cx, cy, t, "sans6", 14, TEXT)
        for j, line in enumerate(lines):
            svg.text(cx, cy + 21 + j * 18, line, "sans4", 13, MUTED)
    svg.save("expertise.svg")


# ================================================================ PROJECT CARDS
PROJECTS = [
    ("project-germlineiq.svg", "HEALTHCARE · GENOMICS", "GermlineIQ",
     "Multi-agent platform that turns sequencing data (FASTQ / VCF) into a hereditary breast cancer risk report, "
     "with versioned risk rules and a LoRA-tuned BioGPT whose output is verified sentence by sentence.",
     [("7/7", "correct risk levels"), ("98.6%", "verified sentences"), ("129", "automated tests")],
     ["LangGraph", "MCP", "BioGPT · LoRA", "GATK / Parabricks", "FastAPI", "Next.js"],
     "github.com/Saif1005/genomie-project"),
    ("project-soma-i.svg", "INDUSTRY · DECISION SUPPORT", "SOMA-I",
     "Decision-support system for an industrial group: a ReAct LLM orchestrator routes requests to specialised "
     "agents exposed through MCP, with RAG over company data and an ERP connection.",
     [("6", "specialised agents"), ("CI/CD", "to AWS EC2"), ("ERP", "SQL Server link")],
     ["LangGraph", "RAG", "MCP", "XLM-R", "TFT", "FastAPI", "AWS EC2"],
     "github.com/Saif1005/harnes_back-end_pfe"),
    ("project-airquality.svg", "MLOPS · TIME SERIES", "Air Quality MLOps",
     "End-to-end MLOps pipeline for multi-output pollutant prediction: feature engineering, 7 models compared, "
     "MLflow tracking, leakage-free validation and a containerised FastAPI service.",
     [("R² 0.91", "LightGBM"), ("7", "models compared"), ("76", "features")],
     ["PyTorch", "LightGBM", "XGBoost", "MLflow", "FastAPI", "Docker"],
     "github.com/Saif1005/AirQuality_Project"),
    ("project-rag.svg", "GENERATIVE AI · PRODUCTION", "Multimodal RAG",
     "Assistant that searches text, images and documents: multimodal indexing, embeddings, vector store and "
     "semantic search, served with FastAPI and deployed to production on AWS at Onrtech.",
     [("3", "modalities"), ("API", "FastAPI service"), ("Prod", "on AWS")],
     ["OpenAI API", "Vision", "ChromaDB", "FastAPI", "Docker", "AWS"],
     "saif1005.github.io/portfolio_saif"),
]


def build_projects():
    W, pad = 440, 22
    inner = W - 2 * pad
    mw = inner / 3
    chip_kw = dict(gap=6, key="mono4", size=11, h=23, pad=8)

    hs = [(wrap(p[3], "sans4", 13.5, inner), chips_height(p[5], inner, **chip_kw),
           max(len(wrap(l, "sans4", 11.5, mw - 24)) for _, l in p[4])) for p in PROJECTS]
    max_d = max(len(d) for d, _, _ in hs)
    max_t = max(t for _, t, _ in hs)
    max_ml = max(m for _, _, m in hs)
    y_title = 74
    y_desc = y_title + 29
    y_met = y_desc + (max_d - 1) * 20 + 24
    met_h = 46 + max_ml * 15
    y_tags = y_met + met_h + 18
    y_link = y_tags + max_t + 34
    H = int(y_link + 22)

    for p, (d, _, _) in zip(PROJECTS, hs):
        fname, cat, title, _, metrics, tags, link = p
        svg = SVG(W, H, f"{title} — {cat.title()}")
        card(svg, 0.5, 0.5, W - 1, H - 1, rx=16)
        svg.text(pad, 42, cat, "mono4", 11, DIM, ls=1.1)
        svg.add(f'<rect x="{W - pad - 30}" y="22" width="30" height="30" rx="9" fill="{SURFACE_2}" stroke="{BORDER_STRONG}"/>')
        icon(svg, "arrow_ur", W - pad - 30 + 8, 22 + 8, 14, TEXT_2)
        svg.text(pad, y_title, title, "sans6", 21, TEXT, ls=-0.5)
        for j, line in enumerate(d):
            svg.text(pad, y_desc + j * 20, line, "sans4", 13.5, MUTED)
        svg.add(f'<rect x="{pad}" y="{y_met}" width="{inner}" height="{met_h}" rx="11" fill="{BG}" stroke="{BORDER_STRONG}"/>')
        for i, (v, l) in enumerate(metrics):
            mx = pad + i * mw
            if i:
                svg.add(f'<line x1="{mx:.1f}" y1="{y_met}" x2="{mx:.1f}" y2="{y_met + met_h}" stroke="{BORDER_STRONG}"/>')
            svg.text(mx + 12, y_met + 26, v, "sans6", 17, TEXT, ls=-0.3)
            for j, line in enumerate(wrap(l, "sans4", 11.5, mw - 24)):
                svg.text(mx + 12, y_met + 44 + j * 15, line, "sans4", 11.5, MUTED)
        chips_flow(svg, pad, y_tags, inner, tags, rx=7, **chip_kw)
        svg.add(f'<line x1="{pad}" y1="{y_link - 22}" x2="{W - pad}" y2="{y_link - 22}" stroke="{BORDER}"/>')
        svg.text(pad, y_link, link, "mono4", 12, ACCENT)
        lw = FONTS["mono4"].width(link, 12)
        icon(svg, "arrow_ur", pad + lw + 6, y_link - 10.5, 12, ACCENT, stroke=2)
        svg.save(fname)


# ================================================================ STACK
STACK = [
    ("LLMs & generative AI", ["GPT", "Claude", "Llama", "Mistral", "BioGPT", "Hugging Face", "Prompt engineering", "Ollama"]),
    ("RAG & agents", ["RAG", "Multimodal RAG", "LangChain", "LangGraph", "MCP / FastMCP", "A2A", "Tool calling", "LangSmith"]),
    ("Machine & deep learning", ["PyTorch", "scikit-learn", "XGBoost", "LightGBM", "LSTM", "Transformers", "TFT", "LoRA", "Federated Learning"]),
    ("MLOps & cloud", ["FastAPI", "Docker", "GitHub Actions", "MLflow", "Airflow", "AWS EC2 · S3", "BigQuery", "Linux", "pytest"]),
    ("Data", ["SQL", "Pandas", "NumPy", "PostgreSQL", "MySQL", "SQL Server", "MongoDB", "Spark", "Hadoop", "ETL / ELT"]),
    ("Vector search & languages", ["FAISS", "ChromaDB", "Pinecone", "Embeddings", "Python", "TypeScript", "Java", "C++"]),
]


def build_stack():
    W, gap, pad = 900, 16, 20
    cw = (W - 2 * gap) / 3
    inner = cw - 2 * pad
    kw = dict(gap=7, key="sans4", size=13, h=28, pad=10)
    hs = [chips_height(c, inner, **kw) for _, c in STACK]
    row_h = [max(hs[0:3]) + 70, max(hs[3:6]) + 70]
    H = int(sum(row_h) + gap + 1)
    svg = SVG(W, H, "Tech stack")
    for i, (title, items) in enumerate(STACK):
        r, c = divmod(i, 3)
        x = c * (cw + gap)
        y = 0.5 + (row_h[0] + gap if r else 0)
        card(svg, x + 0.5, y, cw - 1, row_h[r] - 1, rx=16)
        svg.text(x + pad, y + 33, title.upper(), "mono5", 11.5, TEXT_2, ls=1.1)
        chips_flow(svg, x + pad, y + 50, inner, items, **kw)
    svg.save("stack.svg")


# ================================================================ BUTTONS & CONTACT
def build_buttons():
    specs = [
        ("btn-portfolio.svg", "View portfolio", "arrow_r", "right", True),
        ("btn-resume.svg", "Download resume", "download", "left", False),
        ("btn-linkedin.svg", "LinkedIn", "linkedin", "left", False),
        ("btn-email.svg", "Email me", "mail", "left", False),
    ]
    for fname, label, ic, side, primary in specs:
        tw = FONTS["sans5"].width(label, 15)
        W, H = int(tw + 20 + 26 + 18 + 2), 46
        svg = SVG(W, H, label)
        fill, color = (TEXT, "#0a0c10") if primary else (SURFACE, TEXT)
        stroke = TEXT if primary else BORDER_STRONG
        svg.add(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{fill}" stroke="{stroke}"/>')
        if side == "left":
            ix, tx = 18, 18 + 26
        else:
            ix, tx = 18 + tw + 10, 18
        if ic == "linkedin":
            svg.add(f'<g transform="translate({ix},{H / 2 - 8}) scale({16 / 24:.4f})" fill="{color}">{LINKEDIN}</g>')
        else:
            icon(svg, ic, ix, H / 2 - 8.5, 17, color, stroke=1.9)
        svg.text(tx, H / 2 + 5.2, label, "sans5", 15, color)
        svg.save(fname)


def build_contact():
    W, H = 900, 236
    svg = SVG(W, H, "Hiring for AI, ML or data? Let's talk.")
    svg.define('<linearGradient id="cb" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#10131b"/>'
               '<stop offset="0.6" stop-color="#0b0d12"/></linearGradient>')
    svg.define('<radialGradient id="cg"><stop offset="0" stop-color="#5b7cfa" stop-opacity="0.28"/>'
               '<stop offset="1" stop-color="#5b7cfa" stop-opacity="0"/></radialGradient>')
    svg.define(f'<clipPath id="cc"><rect width="{W}" height="{H}" rx="22"/></clipPath>')
    svg.add('<g clip-path="url(#cc)">')
    svg.add(f'<rect width="{W}" height="{H}" fill="url(#cb)"/>')
    svg.add('<ellipse cx="800" cy="-20" rx="340" ry="230" fill="url(#cg)"/>')
    svg.add('</g>')
    svg.add(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="21.5" fill="none" stroke="{BORDER_STRONG}"/>')
    svg.text(44, 58, "CONTACT", "mono4", 12, MUTED, ls=1.4)
    svg.text(44, 104, "Hiring for AI, ML or data?", "sans6", 36, TEXT, ls=-1.1)
    svg.text(44, 148, "Let's talk.", "serif", 44, "#c3cfff")
    for j, line in enumerate(wrap("Open to AI Engineer, ML Engineer and Data Scientist roles. "
                                  "Reach me by email or on LinkedIn.", "sans4", 15, 500)):
        svg.text(44, 184 + j * 22, line, "sans4", 15, TEXT_2)
    x1, x2 = 600, W - 44
    rows = (("EMAIL", "saifakkari.sa@gmail.com"), ("PHONE", "+216 25 265 458"), ("LINKEDIN", "akkari-saif-3b8811238"))
    top = 62
    for i, (k, v) in enumerate(rows):
        y = top + i * 46
        svg.add(f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{BORDER_STRONG}"/>')
        svg.text(x1, y + 28, k, "mono4", 11, DIM, ls=1.1)
        svg.text(x2, y + 28, v, "sans4", 14, TEXT_2, anchor="end")
    svg.add(f'<line x1="{x1}" y1="{top + 3 * 46}" x2="{x2}" y2="{top + 3 * 46}" stroke="{BORDER_STRONG}"/>')
    svg.save("contact.svg")


if __name__ == "__main__":
    build_header()
    build_kpis()
    build_expertise()
    build_projects()
    build_stack()
    build_buttons()
    build_contact()
