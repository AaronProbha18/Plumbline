"""The Vite dev proxy list must match the API's route prefixes (#163)."""

import json
from pathlib import Path

from plumbline.api.app import app

PROXY = Path(__file__).parents[2] / "frontend" / "dev-proxy.json"


def test_dev_proxy_lists_every_api_prefix():
    listed = set(json.loads(PROXY.read_text(encoding="utf-8")))
    # OpenAPI holds only API routes: /docs, /redoc, /openapi.json, the /app/* SPA
    # fallback and the static UI mount are not in it, so none need excluding.
    routes = {"/" + path.split("/")[1] for path in app.openapi()["paths"]}

    missing = sorted(routes - listed)
    stale = sorted(listed - routes)
    assert not missing, f"API route prefix missing from dev-proxy.json: {missing}"
    assert not stale, f"dev-proxy.json prefix with no API route: {stale}"
