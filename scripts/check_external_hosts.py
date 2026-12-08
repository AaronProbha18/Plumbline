"""Fail if the built docs site makes the browser load anything from another host.

Usage: mkdocs build --strict && python scripts/check_external_hosts.py [site_dir]
Standard library only.

Scans the HTML, CSS and JS in the built site for things a browser loads:
  HTML  src / data / srcset of media, script, iframe; href of <link> that
        loads (stylesheet, preload, preconnect, icon, ...); inline <style> and
        style="" (as CSS); inline <script> (as JS)
  CSS   url(...) and @import
  JS    any quoted http(s):// or //host string, which covers import(), import
        ... from, importScripts, new Worker, fetch and script loaders (their
        names are minified in Material's bundle, so strings are the signal)
Ignored: <a href> (a reader clicks it), data: URIs, source maps, the search
index JSON (page text, not loaded).
"""

import re
import sys
from html.parser import HTMLParser
from pathlib import Path

# <link rel> values that make the browser fetch or connect.
LOADING_RELS = {
    "stylesheet", "preload", "prefetch", "modulepreload", "preconnect",
    "dns-prefetch", "icon", "shortcut", "apple-touch-icon", "manifest", "mask-icon",
}  # fmt: skip
EXTERNAL = re.compile(r"^\s*(https?:)?//", re.IGNORECASE)
CSS_URL = re.compile(r"""url\(\s*(['"]?)(.*?)\1\s*\)""", re.IGNORECASE | re.DOTALL)
CSS_IMPORT = re.compile(r"""@import\s+(?:url\()?\s*['"]?([^'")\s;]+)""", re.IGNORECASE)
JS_URL = re.compile(
    r"""["'`](https?://[A-Za-z0-9][^"'`\s]*|//[A-Za-z0-9-]+\.[^"'`\s]*)"""
)

# JS strings that are not loaded with this site's configuration. Matched by
# prefix, only in JS, and always printed so they are never hidden.
JS_NOT_LOADED = {
    "http://www.w3.org/": "XML namespace identifier, never fetched",
    "https://unpkg.com/mermaid": "Material loads it only when the page has a "
    ".mermaid block; Mermaid is not enabled (diagrams are committed SVGs)",
    "https://unpkg.com/resize-observer-polyfill": "Material loads it only in "
    "browsers without ResizeObserver (not current ones)",
    "https://api.github.com/": "Material's repo facts; only fetched when the "
    "header has a repo link, which is checked for in the HTML below",
    "http://lunrjs.com": "licence comment in the search worker",
    "http://tartarus.org/": "licence comment in the search worker",
    "https://bit.ly/": "comment in the search worker",
}  # fmt: skip


class _Html(HTMLParser):
    def __init__(self):
        super().__init__()
        self.found: list[tuple[str, str]] = []  # (what, url)
        self.css: list[str] = []
        self.js: list[str] = []
        self._tag = ""

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        self._tag = tag
        if tag == "link":
            if LOADING_RELS & set(a.get("rel", "").lower().split()) and "href" in a:
                self.found.append((f"<link rel={a['rel']}> href", a["href"]))
        else:
            for k in ("src", "data"):
                if k in a:
                    self.found.append((f"<{tag}> {k}", a[k]))
            for part in a.get("srcset", "").split(","):
                if part.strip():
                    self.found.append((f"<{tag}> srcset", part.split()[0]))
        if "style" in a:
            self.css.append(a["style"])

    def handle_endtag(self, tag):
        self._tag = ""

    def handle_data(self, data):
        if self._tag == "style":
            self.css.append(data)
        elif self._tag == "script":
            self.js.append(data)


def _css(text: str):
    for _, url in CSS_URL.findall(text):
        yield "CSS url()", url
    for url in CSS_IMPORT.findall(text):
        yield "CSS @import", url


def scan(site: Path):
    """Return (errors, allowed) as lists of 'file: what -> url' strings."""
    errors, allowed = [], []
    for f in sorted(site.rglob("*")):
        if f.suffix not in {".html", ".css", ".js"}:
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        rel = f.relative_to(site).as_posix()
        hits = []
        if f.suffix == ".html":
            p = _Html()
            p.feed(text)
            if 'data-md-component="source"' in text:
                errors.append(
                    f"{rel}: header repo link -> Material fetches repo facts from api.github.com (remove repo_url)"
                )
            hits += p.found
            hits += [h for c in p.css for h in _css(c)]
            hits += [("JS string", u) for j in p.js for u in JS_URL.findall(j)]
        elif f.suffix == ".css":
            hits += _css(text)
        else:
            hits += [("JS string", u) for u in JS_URL.findall(text)]
        for what, url in hits:
            if not EXTERNAL.match(url):
                continue
            reason = next(
                (
                    r
                    for p, r in JS_NOT_LOADED.items()
                    if what == "JS string" and url.startswith(p)
                ),
                None,
            )
            (allowed if reason else errors).append(
                f"{rel}: {what} -> {url}" + (f"  [{reason}]" if reason else "")
            )
    return errors, allowed


def main() -> int:
    site = Path(sys.argv[1] if len(sys.argv) > 1 else "site")
    if not site.is_dir():
        print(f"{site}: not found; run mkdocs build first")
        return 2
    errors, allowed = scan(site)
    for line in sorted(set(allowed)):
        print("allowed:", line)
    print("\n".join(sorted(set(errors))) or "no external hosts loaded")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
