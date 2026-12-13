#!/usr/bin/env python3
"""Build the Kubernetes cheat sheets as PNG images.

Each sheet is written as HTML into src/, then rendered with headless Chrome
and trimmed to its content. Run:  python3 build.py
"""
import html
import os
import subprocess
import sys

from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "src")
WIDTH = 1600
CHROME = "google-chrome"

CSS = """
* { box-sizing: border-box; }
body { margin: 0; background: #ffffff; font-family: 'DejaVu Sans', Arial, sans-serif;
       color: #1d2330; width: %dpx; }
header { background: #326ce5; color: #fff; padding: 26px 40px 22px; }
header h1 { margin: 0; font-size: 36px; letter-spacing: .3px; }
header p { margin: 6px 0 0; font-size: 16px; opacity: .92; }
main { padding: 26px 40px 10px; display: grid; grid-template-columns: 1fr 1fr; gap: 22px; }
.card { border: 1px solid #d7dde8; border-radius: 10px; padding: 16px 18px 14px;
        break-inside: avoid; background: #fbfcfe; }
.card.wide { grid-column: 1 / -1; }
.card h2 { margin: 0 0 10px; font-size: 19px; color: #326ce5; }
.row { display: flex; gap: 12px; align-items: flex-start; padding: 4px 0;
       border-bottom: 1px dotted #e1e6ef; }
.row:last-child { border-bottom: none; }
.row code { flex: 0 0 auto; max-width: 62%%; white-space: pre-wrap; word-break: break-word; }
.row span { font-size: 14px; line-height: 1.35; padding-top: 2px; }
code { font-family: 'DejaVu Sans Mono', monospace; font-size: 13px; background: #eef2fa;
       color: #1b3a7a; padding: 2px 6px; border-radius: 4px; }
pre { background: #0f1b33; color: #e6edf9; padding: 12px 14px; border-radius: 8px;
      font-size: 13px; line-height: 1.45; margin: 6px 0 0; white-space: pre-wrap; }
table { width: 100%%; border-collapse: collapse; font-size: 14px; }
th { text-align: left; background: #eef2fa; color: #1b3a7a; padding: 6px 8px; }
td { padding: 6px 8px; border-top: 1px solid #e1e6ef; vertical-align: top; line-height: 1.35; }
td code { font-size: 12.5px; }
p.note { margin: 6px 0 0; font-size: 14px; line-height: 1.4; }
.tag { display: inline-block; font-size: 12px; background: #fff4d6; color: #7a5300;
       padding: 2px 8px; border-radius: 10px; margin-right: 6px; }
footer { padding: 6px 40px 18px; font-size: 12px; color: #6b7587; }
""" % WIDTH


def esc(s):
    return html.escape(s, quote=False)


def render_items(items):
    out = []
    for cmd, desc in items:
        out.append(f'<div class="row"><code>{esc(cmd)}</code><span>{esc(desc)}</span></div>')
    return "\n".join(out)


def render_table(rows):
    head, *body = rows
    th = "".join(f"<th>{esc(c)}</th>" for c in head)
    trs = []
    for r in body:
        tds = []
        for c in r:
            tds.append(f"<td>{c if c.startswith('<code>') else esc(c)}</td>")
        trs.append("<tr>" + "".join(tds) + "</tr>")
    return f"<table><tr>{th}</tr>{''.join(trs)}</table>"


def code_tag(s):
    return f"<code>{esc(s)}</code>"


def render_card(block):
    parts = []
    if "rows" in block:
        parts.append(render_items(block["rows"]))
    if "table" in block:
        rows = [block["table"][0]] + [
            [code_tag(c) if i == 0 and block.get("code_first") else c for i, c in enumerate(r)]
            for r in block["table"][1:]
        ]
        parts.append(render_table(rows))
    if "pre" in block:
        parts.append(f"<pre>{esc(block['pre'])}</pre>")
    if "note" in block:
        parts.append(f'<p class="note">{esc(block["note"])}</p>')
    cls = "card wide" if block.get("wide") else "card"
    return f'<section class="{cls}"><h2>{esc(block["h"])}</h2>' + "\n".join(parts) + "</section>"


def build_html(sheet):
    cards = "\n".join(render_card(b) for b in sheet["blocks"])
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><title>{esc(sheet['title'])}</title>
<style>{CSS}</style></head>
<body>
<header><h1>{esc(sheet['title'])}</h1><p>{esc(sheet['subtitle'])}</p></header>
<main>
{cards}
</main>
<footer>{esc(sheet['footer'])}</footer>
</body></html>"""


def screenshot(html_path, png_path):
    tall = 3200
    subprocess.run([
        CHROME, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
        f"--window-size={WIDTH},{tall}", f"--screenshot={png_path}",
        "file://" + html_path,
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # Trim the empty space below the content.
    img = Image.open(png_path).convert("RGB")
    bg = Image.new("RGB", img.size, (255, 255, 255))
    bbox = ImageChops.difference(img, bg).getbbox()
    bottom = bbox[3] if bbox else img.height
    img.crop((0, 0, img.width, min(img.height, bottom + 24))).save(png_path, optimize=True)


from sheets import SHEETS  # noqa: E402


def main():
    only = set(sys.argv[1:])
    for name, sheet in SHEETS:
        if only and name not in only:
            continue
        html_path = os.path.join(SRC, name + ".html")
        png_path = os.path.join(HERE, name + ".png")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(build_html(sheet))
        screenshot(html_path, png_path)
        print("wrote", png_path)


if __name__ == "__main__":
    main()
