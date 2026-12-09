from contextlib import asynccontextmanager

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import EXTENSION_ORIGIN, TICK_SECONDS
from backend.notify.dispatch import dispatch
from backend.routes import jobs, matches, notifications, profile, sources
from backend.scheduler import poll


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        poll, "interval", seconds=TICK_SECONDS, max_instances=1, coalesce=True
    )
    scheduler.start()
    scheduler.add_job(
        dispatch, "interval", seconds=TICK_SECONDS, max_instances=1, coalesce=True
    )
    yield
    scheduler.shutdown()


app = FastAPI(title="CareerPulse", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[EXTENSION_ORIGIN] if EXTENSION_ORIGIN else [],
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(sources.router)
app.include_router(jobs.router)
app.include_router(profile.router)
app.include_router(matches.router)
app.include_router(notifications.router)
