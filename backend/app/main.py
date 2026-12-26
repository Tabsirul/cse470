import asyncio
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.controllers import (
    alert_controller,
    analytics_controller,
    auth_controller,
    badge_controller,
    calendar_controller,
    chat_controller,
    course_controller,
    dispute_controller,
    health_controller,
    map_controller,
    material_controller,
    nlp_controller,
    ocr_controller,
    payment_controller,
    review_controller,
    roadmap_controller,
    session_controller,
    tutor_controller,
    verify_controller,
    waitlist_controller,
    attendance_controller,
)
from app.controllers.issue_controller import router as issue_router
from app.database import get_db
from app.services import alert_service
from app.services.errors import ConflictError, NotFoundError

logger = logging.getLogger(__name__)


def _run_reminder_sweep() -> None:
    gen = get_db()
    db = next(gen)
    try:
        alert_service.dispatch_due_session_reminders(db)
    except Exception as exc:
        logger.warning("Background reminder sweep skipped: %s", exc)
    finally:
        gen.close()


async def _reminder_loop() -> None:
    interval = max(15, settings.alert_poll_interval_seconds)
    while True:
        await asyncio.to_thread(_run_reminder_sweep)
        await asyncio.sleep(interval)


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(_reminder_loop())
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(title="StudyBuddy API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(NotFoundError)
async def not_found_handler(request: Request, exc: NotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(ConflictError)
async def conflict_handler(request: Request, exc: ConflictError):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


app.include_router(health_controller.router)
app.include_router(auth_controller.router)
app.include_router(verify_controller.router)
app.include_router(tutor_controller.router)
app.include_router(course_controller.router)
app.include_router(issue_router)
app.include_router(session_controller.router)
app.include_router(payment_controller.router)
app.include_router(review_controller.router)
app.include_router(dispute_controller.router)
app.include_router(calendar_controller.router)
app.include_router(waitlist_controller.router)
app.include_router(badge_controller.router)
app.include_router(analytics_controller.router)
app.include_router(material_controller.router)
app.include_router(roadmap_controller.router)
app.include_router(nlp_controller.router)
app.include_router(map_controller.router)
app.include_router(chat_controller.router)
app.include_router(ocr_controller.router)
app.include_router(alert_controller.router)
app.include_router(attendance_controller.router)
