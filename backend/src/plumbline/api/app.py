from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from plumbline.api.errors import register
from plumbline.core.settings import Settings
from plumbline.features.chat import routes as chat
from plumbline.features.collections import routes as collections
from plumbline.features.conversations import routes as conversations
from plumbline.features.documents import routes as documents
from plumbline.features.feedback import routes as feedback
from plumbline.features.quality import routes as quality
from plumbline.features.system import routes as system
from plumbline.features.unanswered import routes as unanswered
from plumbline.infra.db import make_pool


def create_app() -> FastAPI:
    settings = Settings.from_env()  # fails fast on an invalid variable

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        pool = make_pool(settings)
        pool.open(wait=False)  # the app still starts while Postgres is down
        app.state.pool = pool
        try:
            yield
        finally:
            pool.close()

    app = FastAPI(title="Plumbline", lifespan=lifespan)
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
    ui_dir = settings.ui_dir
    if ui_dir and ui_dir.is_dir():
        # Client-side pages live under /app/, so a shared link loads the SPA. Only this
        # prefix falls back to index.html; mistyped API paths still 404.
        @app.get("/app/{path:path}", include_in_schema=False)
        def spa(path: str) -> FileResponse:
            return FileResponse(ui_dir / "index.html")

        app.mount("/", StaticFiles(directory=ui_dir, html=True), name="ui")
    return app


app = create_app()
