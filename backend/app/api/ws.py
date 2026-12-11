"""WebSocket hub: presence, movement relay and game actions."""
import asyncio
import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.domain import rules, world
from app.domain.models import AnimalStatus

log = logging.getLogger("pattoune.ws")
router = APIRouter()


class Hub:
    def __init__(self):
        self.sockets: dict[str, WebSocket] = {}

    async def send(self, pid: str, msg: dict) -> None:
        ws = self.sockets.get(pid)
        if ws:
            try:
                await ws.send_text(json.dumps(msg))
            except Exception:  # noqa: BLE001 - socket died, cleanup happens in its own handler
                pass

    async def broadcast(self, msg: dict, exclude: str | None = None) -> None:
        data = json.dumps(msg)
        for pid, ws in list(self.sockets.items()):
            if pid != exclude:
                try:
                    await ws.send_text(data)
                except Exception:  # noqa: BLE001
                    pass


hub = Hub()


@router.websocket("/api/ws")
async def game_socket(ws: WebSocket):
    store = ws.app.state.store
    await ws.accept()
    async with store.lock:
        p = store.add_player()
        hub.sockets[p.id] = ws
        snapshot = {
            "type": "welcome", "you": p.public(),
            "players": [o.public() | {"pets": o.pets} for o in store.players.values() if o.id != p.id],
            "animals": [a.public() for a in store.animals.values()],
        }
    await ws.send_text(json.dumps(snapshot))
    await hub.broadcast({"type": "player_join", "player": p.public()}, exclude=p.id)
    log.info("player %s joined (%d online)", p.id, len(hub.sockets))
    try:
        while True:
            msg = json.loads(await ws.receive_text())
            await handle(store, p.id, msg)
    except (WebSocketDisconnect, json.JSONDecodeError):
        pass
    finally:
        hub.sockets.pop(p.id, None)
        async with store.lock:
            freed = store.remove_player(p.id)
        await hub.broadcast({"type": "player_leave", "id": p.id})
        for a in freed:
            await hub.broadcast({"type": "animal_update", "animal": a.public()})
        log.info("player %s left", p.id)


async def handle(store, pid: str, msg: dict) -> None:
    kind = msg.get("type")
    if kind == "move":
        p = store.players.get(pid)
        if not p:
            return
        p.x, p.y = float(msg.get("x", p.x)), float(msg.get("y", p.y))
        p.dir, p.moving = (1 if msg.get("dir", 1) >= 0 else -1), bool(msg.get("moving"))
        pets = []
        for pet in msg.get("pets", [])[: rules.MAX_PETS_FOLLOWING]:
            a = store.animals.get(pet.get("id"))
            if a and a.owner == pid and a.status == AnimalStatus.FOLLOWING:
                a.x, a.y, a.dir = float(pet["x"]), float(pet["y"]), (1 if pet.get("dir", 1) >= 0 else -1)
                pets.append({"id": a.id, "x": a.x, "y": a.y, "dir": a.dir})
        await hub.broadcast({"type": "player_move", "id": pid, "x": p.x, "y": p.y, "dir": p.dir,
                             "moving": p.moving, "pets": pets}, exclude=pid)
    elif kind == "follow":
        try:
            async with store.lock:
                a = store.follow(pid, str(msg.get("id")))
            await hub.broadcast({"type": "animal_update", "animal": a.public()})
        except rules.RuleError as e:
            await hub.send(pid, {"type": "error", "code": e.code, "message": e.message})
    elif kind == "release":
        async with store.lock:
            a = store.release(pid, str(msg.get("id")))
        if a:
            await hub.broadcast({"type": "animal_update", "animal": a.public()})
    elif kind == "reserve":
        try:
            async with store.lock:
                r = store.reserve(pid, str(msg.get("id")), str(msg.get("name", "")),
                                  str(msg.get("email", "")), str(msg.get("phone", "")))
                a = store.animals[r.animal_id]
            # never log customer name / e-mail / phone
            log.info("reservation %s on animal %s", r.id, a.id)
            await hub.send(pid, {"type": "reserved", "animal": a.public(),
                                 "expires_at": r.expires_at.isoformat()})
            await hub.broadcast({"type": "animal_update", "animal": a.public()})
        except rules.RuleError as e:
            await hub.send(pid, {"type": "error", "code": e.code, "message": e.message})


async def simulation(store, stop: asyncio.Event) -> None:
    """Background 'vendor': restocks, sells in store, hands over reservations, expires holds."""
    tick = 0
    while not stop.is_set():
        try:
            await asyncio.wait_for(stop.wait(), timeout=2)
            return
        except asyncio.TimeoutError:
            pass
        tick += 1
        events = []
        async with store.lock:
            for a in store.expire_due():
                events.append({"type": "animal_update", "animal": a.public(), "reason": "expired"})
            if tick % 10 == 0:  # every ~20 s
                roll = store.rng.random()
                n_avail = len(store.available())
                if n_avail < 25 or roll < 0.45:
                    a = store.new_animal()
                    events.append({"type": "animal_add", "animal": a.public()})
                elif roll < 0.75 and n_avail > 18:
                    res = store.vendor_remove()
                    if res:
                        a, owner = res
                        events.append({"type": "animal_remove", "id": a.id, "owner": owner,
                                       "reason": "sold", "name": a.name})
                else:
                    a = store.vendor_pickup()
                    if a:
                        events.append({"type": "animal_remove", "id": a.id, "owner": None,
                                       "reason": "picked_up", "name": a.name})
        for e in events:
            await hub.broadcast(e)
