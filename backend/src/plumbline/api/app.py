import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from plumbline.answering.retrieval import DEFAULT_TOP_K
from plumbline.api.deps import get_embeddings, get_llm, make_retriever
from plumbline.api.errors import register
from plumbline.core.errors import JobFailed
from plumbline.core.settings import Settings
from plumbline.features.chat import routes as chat
from plumbline.features.collections import routes as collections
from plumbline.features.conversations import routes as conversations
from plumbline.features.documents import routes as documents
from plumbline.features.documents import service as documents_service
from plumbline.features.feedback import routes as feedback
from plumbline.features.jobs import routes as jobs
from plumbline.features.quality import routes as quality
from plumbline.features.starter_questions import routes as starter_questions
from plumbline.features.starter_questions import service as starter_questions_service
from plumbline.features.system import routes as system
from plumbline.features.unanswered import routes as unanswered
from plumbline.features.unanswered import service as unanswered_service
from plumbline.infra.db import make_pool
from plumbline.infra.jobs import STARTUP_DB_WAIT, Handler, InProcessJobRunner

log = logging.getLogger(__name__)


def _recheck_all_handler(settings: Settings) -> Handler:
    """Re-check all, run on the job's own connection with the models the routes use."""
    embeddings, llm = get_embeddings(settings), get_llm(settings)

    def handler(conn, payload, progress):
        return unanswered_service.recheck_all(
            conn,
            payload,
            retriever=make_retriever(conn, embeddings, model=settings.embeddings),
            llm=llm,
            threshold=settings.abstain_threshold,
            progress=progress,
        )

    return handler


def _starter_questions_handler(settings: Settings) -> Handler:
    """Starter questions, run on the job's own connection with the models the routes use."""
    embeddings, llm = get_embeddings(settings), get_llm(settings)

    def handler(conn, payload, progress):
        return starter_questions_service.sweep(
            conn,
            llm,
            make_retriever(conn, embeddings, model=settings.embeddings),
            settings.abstain_threshold,
            DEFAULT_TOP_K,  # the chat's own top_k: the check asks what answering would retrieve
            progress,
        )

    return handler


def _re_embed_handler(settings: Settings) -> Handler:
    """Re-embed, run on the job's own connection with the model the routes use."""
    embeddings = get_embeddings(settings)

    def handler(conn, payload, progress):
        if not settings.embeddings:
            raise JobFailed("no embedding model configured")
        return documents_service.re_embed(
            conn,
            payload,
            embeddings=embeddings,
            model=settings.embeddings,
            progress=progress,
        )

    return handler


def create_app() -> FastAPI:
    settings = Settings.from_env()  # fails fast on an invalid variable

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        pool = make_pool(settings)
        pool.open(wait=False)  # the app still starts while Postgres is down
        app.state.pool = pool
        runner = InProcessJobRunner(
            pool,
            {
                "recheck_all": _recheck_all_handler(settings),
                "starter_questions": _starter_questions_handler(settings),
                "re_embed": _re_embed_handler(settings),
            },
        )
        try:
            runner.recover_interrupted()
        except Exception:  # Postgres down: start anyway, recover on the next start
            log.exception("could not recover interrupted jobs; skipped")
        else:
            # Documents from before the model was recorded are taken to be in the
            # configured model, once; it then names the model they are checked against.
            # With no model configured there is nothing to record or check.
            if settings.embeddings:
                try:
                    with pool.connection(timeout=STARTUP_DB_WAIT) as conn:
                        filled = documents_service.fill_unrecorded_models(
                            conn, settings.embeddings
                        )
                    if filled:
                        # warning, not info: nothing here configures INFO logging
                        log.warning(
                            "recorded embedding model %s on %d documents that had none",
                            settings.embeddings,
                            filled,
                        )
                except Exception:
                    log.exception("could not record the embedding model; skipped")
            # Documents the sweep missed (uploaded during it, before it existed, or
            # left by an interrupted one) wait for no upload. Never blocks startup.
            try:
                with pool.connection(timeout=STARTUP_DB_WAIT) as conn:
                    pending = starter_questions_service.has_unprocessed(conn)
                if pending:
                    runner.submit("starter_questions", {})
            except Exception:
                log.exception("could not queue the starter questions sweep; skipped")
        app.state.job_runner = runner
        try:
            yield
        finally:
            runner.shutdown()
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
        starter_questions,
        feedback,
        jobs,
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
