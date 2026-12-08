"""Check WCAG text contrast (4.5:1) of the built docs site in both colour schemes.

Usage: mkdocs build --strict && python scripts/check_contrast.py [site_dir] [page ...]
With no page it checks every page of the built site (each index.html under site_dir).
Needs Chrome, Chromium or Edge (set CHROME to its path if it is not found).
Standard library only; not part of CI.

For each page and scheme it loads the page in headless Chrome, finds every visible
text node, takes the computed text colour (with opacity) and the colour of what is
behind it, and prints the lowest ratio per kind of element. Exit 1 if any is
under 4.5. Hover colours cannot be computed without a pointer, so the pairs a
hover produces are checked from the theme variables instead.
"""

import functools
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

SCHEMES = {"light": "default", "dark": "slate"}
MIN = 4.5

# Category -> selector, first match wins.
CATEGORIES = {
    "hero": ".pl-hero", "button": ".md-button", "tabs": ".md-tabs", "header": ".md-header",
    "footer": ".md-footer", "admonition title": ".admonition-title, summary",
    "admonition": ".admonition, details", "card": ".grid.cards", "code": "pre, code",
    "key": "kbd", "table": "table", "tab labels": ".tabbed-labels", "toc": ".md-nav--secondary",
    "nav": ".md-nav", "heading": "h1, h2, h3, h4", "link": "a", "body": ".md-typeset",
}  # fmt: skip

JS = r"""
(d, w, cats) => {
  const cv = document.createElement('canvas'); cv.width = cv.height = 1;
  const cx = cv.getContext('2d', { willReadFrequently: true });
  const rgba = c => { cx.clearRect(0, 0, 1, 1); cx.fillStyle = '#000'; cx.fillStyle = c; cx.fillRect(0, 0, 1, 1);
    const p = cx.getImageData(0, 0, 1, 1).data; return [p[0], p[1], p[2], c === 'transparent' || /^rgba\(.*, 0\)$/.test(c) ? 0 : p[3] / 255]; };
  const over = (f, b) => [0, 1, 2].map(i => f[i] * f[3] + b[i] * (1 - f[3]));
  const lum = c => { const [r, g, b] = c.map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const hex = c => '#' + c.map(v => Math.round(v).toString(16).padStart(2, '0')).join('');
  const bgOf = el => { const chain = []; for (let e = el; e; e = e.parentElement) chain.push(w.getComputedStyle(e).backgroundColor);
    let bg = [255, 255, 255]; for (const c of chain.reverse()) { const v = rgba(c); if (v[3] > 0) bg = over(v, bg); } return bg; };
  const opac = el => { let o = 1; for (let e = el; e; e = e.parentElement) o *= parseFloat(w.getComputedStyle(e).opacity); return o; };
  const out = [], seen = new Set();
  const walker = d.createTreeWalker(d.body, NodeFilter.SHOW_TEXT);
  for (let n; (n = walker.nextNode());) {
    const el = n.parentElement, t = n.textContent.trim();
    if (!t || ['SCRIPT', 'STYLE', 'NOSCRIPT'].includes(el.tagName)) continue;
    const cs = w.getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || !el.getClientRects().length) continue;
    const o = opac(el); if (o < 0.05) continue; // fully faded out (skip link, back-to-top, search panel)
    const bg = bgOf(el), f = rgba(cs.color); f[3] *= o;
    const fg = over(f, bg), r = ratio(fg, bg);
    const cat = Object.keys(cats).find(k => el.closest(cats[k])) || 'other';
    const key = cat + hex(fg) + hex(bg);
    if (!seen.has(key)) { seen.add(key); out.push({ cat, fg: hex(fg), bg: hex(bg), r, text: t.slice(0, 24), tag: el.tagName.toLowerCase() + (el.className ? '.' + String(el.className).split(' ')[0] : '') }); }
  }
  // Hover / focus colours, from the theme variables (rules in Material's CSS).
  const v = n => rgba(w.getComputedStyle(d.body).getPropertyValue(n).trim());
  const page = v('--md-default-bg-color'), acc = v('--md-accent-fg-color'), accBg = v('--md-accent-bg-color');
  const tabs = v('--md-primary-fg-color');
  [['link hover', acc, page], ['button hover', accBg, acc], ['tab hover and active', rgba('#d9a441'), tabs]].forEach(([cat, f, b]) =>
    out.push({ cat, fg: hex(f.slice(0, 3)), bg: hex(b.slice(0, 3)), r: ratio(f, b), text: '(from variables)', tag: '' }));
  // Every syntax colour, even those the checked pages do not use.
  const cb = v('--md-code-bg-color');
  ['number', 'special', 'function', 'constant', 'keyword', 'string', 'name', 'operator', 'punctuation', 'comment', 'generic', 'variable'].forEach(n => {
    const f = v('--md-code-hl-' + n + '-color'); const o = over(f, cb);
    out.push({ cat: 'code token ' + n, fg: hex(o), bg: hex(cb.slice(0, 3)), r: ratio(o, cb), text: '(from variables)', tag: '' }); });
  return out;
}
"""

WRAPPER = """<!doctype html><iframe id=f src="/{page}" style="width:1280px;height:900px;border:0"></iframe><pre id=o></pre>
<script>f.onload = () => {{ const d = f.contentDocument; d.body.setAttribute('data-md-color-scheme', '{scheme}');
d.head.insertAdjacentHTML('beforeend', '<style>*{{transition:none!important}}</style>');
setTimeout(() => {{ o.textContent = 'RESULT' + JSON.stringify(({js})(d, f.contentWindow, {cats})) + 'END'; }}, 500); }};</script>"""


def chrome() -> str:
    for c in [
        os.environ.get("CHROME"),
        *(shutil.which(n) for n in ("google-chrome", "chromium", "chrome", "msedge")),
    ]:
        if c:
            return c
    for c in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"):  # fmt: skip
        if Path(c).exists():
            return c
    sys.exit("Chrome not found; set CHROME to its path")


def main() -> int:
    args = sys.argv[1:]
    site = Path(args[0] if args else "site")
    pages = args[1:] or sorted(
        p.relative_to(site).as_posix() for p in site.rglob("index.html")
    )
    exe = chrome()
    page = {"p": ""}

    class Handler(http.server.SimpleHTTPRequestHandler):
        def do_GET(self):
            if self.path.startswith("/__contrast"):
                body = WRAPPER.format(
                    page=page["p"], scheme=page["s"], js=JS, cats=json.dumps(CATEGORIES)
                ).encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                super().do_GET()

        def log_message(self, *a):
            pass

    server = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(Handler, directory=str(site))
    )
    threading.Thread(target=server.serve_forever, daemon=True).start()
    bad = 0
    for pg in pages:
        for name, scheme in SCHEMES.items():
            page.update(p=pg, s=scheme)
            dom = subprocess.run(
                [exe, "--headless=new", "--disable-gpu", "--virtual-time-budget=8000", "--dump-dom",
                 f"http://127.0.0.1:{server.server_port}/__contrast.html"],
                capture_output=True, text=True, timeout=120, check=True,
            ).stdout  # fmt: skip
            if "RESULT" not in dom:
                print(f"{pg} [{name}]: no result from Chrome")
                bad += 1
                continue
            rows = json.loads(
                dom.split("RESULT", 1)[1]
                .split("END", 1)[0]
                .replace("&lt;", "<")
                .replace("&gt;", ">")
                .replace("&amp;", "&")
            )
            low = {}
            for r in rows:
                if r["cat"] not in low or r["r"] < low[r["cat"]]["r"]:
                    low[r["cat"]] = r
            print(f"\n{pg} [{name}]: {len(rows)} colour pairs")
            for cat, r in sorted(low.items()):
                ok = r["r"] >= MIN
                bad += not ok
                print(
                    f"  {'ok  ' if ok else 'FAIL'} {cat:22} {r['r']:5.2f}  {r['fg']} on {r['bg']}  {r['tag']} {r['text']!r}"
                )
            for r in rows:
                if r["r"] < MIN and r is not low.get(r["cat"]):
                    bad += 1
                    print(
                        f"  FAIL {r['cat']:22} {r['r']:5.2f}  {r['fg']} on {r['bg']}  {r['tag']} {r['text']!r}"
                    )
    print("\ncontrast ok" if not bad else f"\n{bad} pair(s) under {MIN}:1")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
