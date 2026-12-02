import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from plumbline.api.errors import register
from plumbline.config import check_legacy_env
from plumbline.features.chat import routes as chat
from plumbline.features.collections import routes as collections
from plumbline.features.conversations import routes as conversations
from plumbline.features.documents import routes as documents
from plumbline.features.feedback import routes as feedback
from plumbline.features.quality import routes as quality
from plumbline.features.system import routes as system
from plumbline.features.unanswered import routes as unanswered


def create_app() -> FastAPI:
    check_legacy_env()
    app = FastAPI(title="Plumbline")
    register(app)
    for feature in (
        system,
        quality,
        documents,
        chat,
        conversations,
        collections,
        unanswered,
        feedback,
    ):
        app.include_router(feature.router)
    # Production image: serve the built UI on the same origin. Mounted last so API routes win.
    _ui_dir = os.environ.get("PLUMBLINE_UI_DIR")
    if _ui_dir and os.path.isdir(_ui_dir):
        # Client-side pages live under /app/, so a shared link loads the SPA. Only this
        # prefix falls back to index.html; mistyped API paths still 404.
        @app.get("/app/{path:path}", include_in_schema=False)
        def spa(path: str) -> FileResponse:
            return FileResponse(Path(_ui_dir) / "index.html")

        app.mount("/", StaticFiles(directory=_ui_dir, html=True), name="ui")
    return app


app = create_app()
