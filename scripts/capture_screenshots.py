"""Take the documentation screenshots of a running Plumbline, in light and dark.

Usage: python scripts/capture_screenshots.py [base_url]   (default http://localhost:8000)
Needs a running app on a fresh database, a working chat model, and Chrome, Chromium
or Edge (set CHROME to its path if it is not found). Standard library only; local
only, not part of CI. Images go to docs/assets/screens/{name}-{light,dark}.png.

Safety: it refuses to run unless the database holds nothing but the four sample
documents and what this script creates itself (one collection, a few saved chats,
two refused questions, one of them dismissed). Anything else could be real data.
It then creates whatever is missing, so a second run reuses the first run's state.

Colour scheme: Chrome's `--blink-settings=preferredColorScheme=N` sets what the
page's `prefers-color-scheme` media query reports, and the app's dark theme is
that media query. Tested on Chrome 158 for Windows with the operating system in dark
mode: N=1 made the query report light, N=0 made it report dark. The script passes
both values explicitly, so the result does not depend on the system theme.
A real run with the operating system in dark mode gave correct light and dark images.
UNVERIFIED: that N=0 still reports dark when the operating system is in light mode.
"""

import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

from check_contrast import chrome

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/assets/screens"
SIZE = "1280,800"  # window width,height; the same for every image
COLLECTION = "Policies"
IN_COLLECTION = (
    "Returns Policy",
    "Employee Handbook",
)  # title parts of its two documents
# (question, searched collection or None) -> a saved chat each; all need a cited answer.
CHATS = [
    ("What is the general return window?", None),
    ("What is the range of the Trail E-Bike in Eco mode?", None),
    ("What is the footwear return window?", COLLECTION),
]
# Not in the samples: refused, so they land in Unanswered. The second one is dismissed.
REFUSED = [
    "What is the name of the company's CEO?",
    "What is the parental leave policy?",
]
SCHEMES = {"light": 1, "dark": 0}  # preferredColorScheme values, see the docstring

base = "http://localhost:8000"


def call(method: str, path: str, body=None) -> str:
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(
        base + path, data, {"Content-Type": "application/json"}, method=method
    )
    with urllib.request.urlopen(request, timeout=900) as response:
        return response.read().decode()


def get(path: str):
    return json.loads(call("GET", path))


def ask(question: str, scope: list[str] | None = None) -> dict:
    """POST /chat and return its events by name; exits if the model failed."""
    body = {
        "messages": [{"role": "user", "content": question}],
        **({"scope": scope} if scope else {}),
    }
    events = {
        name: json.loads(data)
        for name, data in re.findall(
            r"event: (\w+)\ndata: (.*)", call("POST", "/chat", body)
        )
    }
    if "error" in events:
        sys.exit(
            f"The chat model failed on {question!r}: is Ollama running with the models from the install guide?"
        )
    return events


def check_empty_enough() -> None:
    titles = {
        p.read_text(encoding="utf-8").splitlines()[0].lstrip("# ")
        for p in (ROOT / "evals/corpus-src").glob("*.md")
    }
    ours = {q for q, _ in CHATS} | set(REFUSED)
    found = {
        "documents": {d["title"] for d in get("/documents")} - titles,
        "collections": {c["name"] for c in get("/collections")} - {COLLECTION},
        "chats": {c["title"] for c in get("/conversations")} - ours,
        "unanswered": {i["question"] for i in get("/unanswered")["items"] + get("/unanswered?dismissed=true")["items"]} - set(REFUSED),
    }  # fmt: skip
    extra = {k: len(v) for k, v in found.items() if v}
    if extra:
        sys.exit(
            f"Refusing to run: the database holds more than the sample documents ({extra}). Use a fresh database."
        )


def set_up() -> str:
    """Create what is missing; return the id of the first saved chat."""
    if json.loads(call("POST", "/documents/samples"))["failed"]:
        sys.exit("The sample documents could not be indexed.")
    docs = get("/documents")
    collection = next(
        (c for c in get("/collections") if c["name"] == COLLECTION), None
    ) or json.loads(call("POST", "/collections", {"name": COLLECTION}))
    for d in docs:
        if any(part in d["title"] for part in IN_COLLECTION):
            call("PUT", f"/collections/{collection['id']}/documents/{d['document_id']}")
    have = {c["title"] for c in get("/conversations")}
    for question, scope in CHATS:
        if question not in have and "citations" not in ask(
            question, [collection["id"]] if scope else None
        ):
            sys.exit(
                f"No cited answer to {question!r}: check the chat model, then use a fresh database."
            )
    for question in REFUSED:
        if question not in have and "abstain" not in ask(question):
            sys.exit(
                f"The model answered {question!r}, so it will not appear in Unanswered. Use a fresh database."
            )
    dismissed = [i["question"] for i in get("/unanswered?dismissed=true")["items"]]
    if REFUSED[1] not in dismissed:
        item = next(
            i for i in get("/unanswered")["items"] if i["question"] == REFUSED[1]
        )
        call("POST", f"/unanswered/{item['id']}/dismiss")
    # The welcome screen shows starter questions, which a background job writes.
    for _ in range(120):
        if get("/starter-questions")["questions"]:
            break
        time.sleep(5)
    else:
        sys.exit("No starter questions after 10 minutes: is the model busy or down?")
    return next(
        c["conversation_id"] for c in get("/conversations") if c["title"] == CHATS[0][0]
    )


def main() -> int:
    global base
    base = (sys.argv[1] if len(sys.argv) > 1 else base).rstrip("/")
    try:
        check_empty_enough()
        chat_id = set_up()
    except urllib.error.URLError as error:
        sys.exit(f"Plumbline is not reachable at {base}: {error}")
    pages = {"chat": "/", "answer": f"/app/chats/{chat_id}", "documents": "/app/documents",
             "unanswered": "/app/unanswered", "connectors": "/app/connectors"}  # fmt: skip
    exe = chrome()
    OUT.mkdir(parents=True, exist_ok=True)
    for name, path in pages.items():
        for scheme, value in SCHEMES.items():
            target = OUT / f"{name}-{scheme}.png"
            target.unlink(missing_ok=True)
            with (
                tempfile.TemporaryDirectory() as profile
            ):  # a clean profile: no saved sidebar state
                subprocess.run(
                    [exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={profile}",
                     f"--window-size={SIZE}", "--force-device-scale-factor=1", "--virtual-time-budget=10000",
                     f"--blink-settings=preferredColorScheme={value}", f"--screenshot={target}", base + path],
                    capture_output=True, timeout=120, check=True,
                )  # fmt: skip
            if not target.exists():
                sys.exit(f"Chrome made no image for {path} [{scheme}]")
            print(f"{target.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
