import asyncio
from datetime import datetime, timedelta, timezone

import pytest

from app.domain import rules, world
from app.domain.models import AnimalStatus
from app.infra.store import Store


class FakeClock:
    def __init__(self):
        self.now = datetime(2026, 12, 11, 10, tzinfo=timezone.utc)

    def __call__(self):
        return self.now


def make():
    clock = FakeClock()
    s = Store(clock=clock, seed=1)
    s.populate(5)
    return s, clock


def go_to_shop(s, pid):
    shop = s.world["shop"]
    s.players[pid].x, s.players[pid].y = shop["x"] + 50, shop["y"] + 50


def test_F01_world_is_fixed_and_spawn_walkable():
    w1, w2 = world.build_world(), world.build_world()
    assert w1 is w2
    assert world.is_walkable(w1, w1["spawn"]["x"], w1["spawn"]["y"])


def test_F01_filter_by_species():
    s, _ = make()
    sp = next(iter(s.animals.values())).species
    assert all(a.species == sp for a in s.available(sp))


def test_R1_two_visitors_cannot_take_same_animal():
    s, _ = make()
    a, b = s.add_player(), s.add_player()
    aid = next(iter(s.animals))
    s.follow(a.id, aid)
    with pytest.raises(rules.RuleError) as e:
        s.follow(b.id, aid)
    assert e.value.code == "taken"


def test_R1_concurrent_follow_one_winner():
    async def run():
        s, _ = make()
        players = [s.add_player() for _ in range(20)]
        aid = next(iter(s.animals))
        ok = 0

        async def attempt(p):
            nonlocal ok
            async with s.lock:
                await asyncio.sleep(0)
                try:
                    s.follow(p.id, aid)
                    ok += 1
                except rules.RuleError:
                    pass
        await asyncio.gather(*(attempt(p) for p in players))
        return ok
    assert asyncio.run(run()) == 1


def test_F04_reserve_requires_shop_and_valid_contact():
    s, _ = make()
    p = s.add_player()
    aid = next(iter(s.animals))
    s.follow(p.id, aid)
    p.x, p.y = 10, 10
    with pytest.raises(rules.RuleError) as e:
        s.reserve(p.id, aid, "Ana", "ana@ex.fr", "0601020304")
    assert e.value.code == "not_in_shop"
    go_to_shop(s, p.id)
    with pytest.raises(rules.RuleError) as e:
        s.reserve(p.id, aid, "Ana", "pas-un-mail", "0601020304")
    assert e.value.code == "invalid"
    r = s.reserve(p.id, aid, "Ana", "ana@ex.fr", "06 01 02 03 04")
    assert s.animals[aid].status == AnimalStatus.RESERVED
    assert s.active_reservation(aid) is r


def test_R2_reservation_expires_and_animal_returns():
    s, clock = make()
    p = s.add_player()
    aid = next(iter(s.animals))
    s.follow(p.id, aid)
    go_to_shop(s, p.id)
    s.reserve(p.id, aid, "Ana", "ana@ex.fr", "0601020304")
    assert s.expire_due() == []
    clock.now += rules.RESERVATION_TTL + timedelta(seconds=1)
    back = s.expire_due()
    assert [a.id for a in back] == [aid]
    assert s.animals[aid].status == AnimalStatus.AVAILABLE


def test_leaving_player_frees_pets():
    s, _ = make()
    p = s.add_player()
    aid = next(iter(s.animals))
    s.follow(p.id, aid)
    assert [a.id for a in s.remove_player(p.id)] == [aid]
    assert s.animals[aid].status == AnimalStatus.AVAILABLE


def test_spawn_is_never_inside_an_obstacle():
    s, _ = make()
    for _ in range(100):
        p = s.add_player()
        assert world.is_walkable(s.world, p.x, p.y)


def test_F01_every_path_tile_is_reachable_from_the_shop():
    from collections import deque
    w = world.build_world()
    T = w["tile"]
    ok = lambda x, y: world.is_walkable(w, (x + .5) * T, (y + .7) * T)
    start = (int(w["spawn"]["x"] // T), int(w["spawn"]["y"] // T))
    seen, q = {start}, deque([start])
    while q:
        x, y = q.popleft()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n not in seen and 0 <= n[0] < w["width"] and 0 <= n[1] < w["height"] and ok(*n):
                seen.add(n)
                q.append(n)
    assert all(tuple(p) in seen for p in w["paths"])
