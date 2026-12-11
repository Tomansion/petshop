import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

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
