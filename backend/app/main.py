import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api import rest, ws
from app.infra.store import Store

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    store = Store()
    store.populate(32)
    app.state.store = store
    stop = asyncio.Event()
    task = asyncio.create_task(ws.simulation(store, stop))
    yield
    stop.set()
    await task


app = FastAPI(title="Pattoune World", lifespan=lifespan)
app.include_router(rest.router)
app.include_router(ws.router)

# Serve the built front (single-image deployment). Mounted last so /api routes win.
static_dir = os.environ.get("STATIC_DIR")
if static_dir and os.path.isdir(static_dir):
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="front")
