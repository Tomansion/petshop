"""Fixed demo map: a park laid out as a maze of canals, bridges, hedges and fences.

Generated from a constant seed so every visitor sees the same world.
Coordinates are in world pixels; one tile = TILE px.
grid[y][x]: 0 = grass, 1 = water, 2 = bridge (walkable, drawn over water).
"""
import random
from functools import lru_cache

TILE = 48
CELL = 12                     # maze cell size, in tiles
CW, CH = 8, 6                 # maze size, in cells
W, H = CW * CELL, CH * CELL   # 96 x 72 tiles
SEED = 20261211

# Central plaza (2x2 cells) holding the shop
PLAZA = {(3, 2), (4, 2), (3, 3), (4, 3)}
SHOP = {"x": 42 * TILE, "y": 31 * TILE, "w": 12 * TILE, "h": 9 * TILE}

RADIUS = {"tree": 20, "pine": 16, "rock": 14, "bush": 12}


def _in_shop_area(px: float, py: float, margin: float = 0) -> bool:
    return (SHOP["x"] - margin <= px <= SHOP["x"] + SHOP["w"] + margin
            and SHOP["y"] - margin <= py <= SHOP["y"] + SHOP["h"] + margin)


def _node(c):
    return "plaza" if c in PLAZA else c


def _maze(rng):
    """Randomised DFS over cells (plaza = one node), plus extra loops. Returns open edges."""
    cells = [(x, y) for y in range(CH) for x in range(CW)]
    nbrs = {}
    for x, y in cells:
        for dx, dy in ((1, 0), (0, 1)):
            o = (x + dx, y + dy)
            if o[0] < CW and o[1] < CH and _node((x, y)) != _node(o):
                nbrs.setdefault(_node((x, y)), []).append(((x, y), o))
                nbrs.setdefault(_node(o), []).append((o, (x, y)))
    seen, stack, open_edges = {"plaza"}, ["plaza"], set()
    while stack:
        n = stack[-1]
        cand = [(a, b) for a, b in nbrs.get(n, []) if _node(b) not in seen]
        if not cand:
            stack.pop()
            continue
        a, b = rng.choice(cand)
        open_edges.add(frozenset((a, b)))
        seen.add(_node(b))
        stack.append(_node(b))
    all_edges = {frozenset(e) for v in nbrs.values() for e in v}
    for e in sorted(all_edges - open_edges, key=sorted):
        if rng.random() < 0.3:   # loops: a park, not a punishment
            open_edges.add(e)
    return all_edges, open_edges


@lru_cache(maxsize=1)
def build_world() -> dict:
    rng = random.Random(SEED)
    grid = [[0] * W for _ in range(H)]
    reserved = [[False] * W for _ in range(H)]   # paths: kept free of obstacles
    objects, fences = [], []

    def water(x, y, v=1):
        if 0 <= x < W and 0 <= y < H and grid[y][x] != 2:
            grid[y][x] = v

    def reserve(x, y, v=True):
        if 0 <= x < W and 0 <= y < H and reserved[y][x] != "wall":
            reserved[y][x] = v

    # Outer moat
    for y in range(H):
        for x in range(W):
            if min(x, y, W - 1 - x, H - 1 - y) < 2:
                grid[y][x] = 1

    all_edges, open_edges = _maze(rng)
    doors = {c: [] for c in [(x, y) for y in range(CH) for x in range(CW)]}

    for e in sorted(all_edges, key=sorted):
        a, b = sorted(e)
        vertical = a[1] == b[1]   # cells side by side -> vertical border
        if vertical:
            bx, y0 = b[0] * CELL, a[1] * CELL
            span = [(bx - 1, y0 + i) for i in range(CELL)] + [(bx, y0 + i) for i in range(CELL)]
        else:
            by, x0 = b[1] * CELL, a[0] * CELL
            span = [(x0 + i, by - 1) for i in range(CELL)] + [(x0 + i, by) for i in range(CELL)]
        is_open = e in open_edges
        style = rng.random()
        if is_open and style < 0.7 or not is_open and style < 0.7:
            for x, y in span:
                water(x, y)
            if is_open:   # bridge across the canal
                k = rng.randint(4, CELL - 5)
                if vertical:
                    for x in (bx - 1, bx):
                        grid[a[1] * CELL + k][x] = 2
                    door = (bx - 2, a[1] * CELL + k), (bx + 1, a[1] * CELL + k)
                else:
                    for y in (by - 1, by):
                        grid[y][a[0] * CELL + k] = 2
                    door = (a[0] * CELL + k, by - 2), (a[0] * CELL + k, by + 1)
                doors[a].append(door[0])
                doors[b].append(door[1])
        else:
            # no canal: a hedge (closed) or a fence with a gate (open)
            k = rng.randint(4, CELL - 5)
            if vertical:
                line = [(bx, a[1] * CELL + i) for i in range(1, CELL - 1)]
            else:
                line = [(a[0] * CELL + i, by) for i in range(1, CELL - 1)]
            if is_open:
                gate = line[k - 1]
                doors[a].append(gate)
                doors[b].append(gate)
                for i, (x, y) in enumerate(line):
                    if abs(i - (k - 1)) > 1:
                        fences.append({"x": x * TILE, "y": y * TILE, "w": TILE, "h": TILE,
                                       "dir": "v" if vertical else "h"})
                        reserve(x, y, "wall")
            else:
                for x, y in line:
                    reserve(x, y, "wall")   # hedge
                    kind = rng.choice(("bush", "bush", "tree", "pine"))
                    objects.append({"kind": kind, "x": x * TILE + TILE // 2, "y": y * TILE + TILE - 6,
                                    "r": RADIUS[kind]})

    # canal crossings: fill corners where canals meet
    for cy in range(1, CH):
        for cx in range(1, CW):
            x, y = cx * CELL, cy * CELL
            ring = [grid[y - 1][x - 2], grid[y - 1][x + 1], grid[y - 2][x - 1], grid[y + 1][x - 1]]
            if sum(1 for v in ring if v == 1) >= 2:
                for dx in (-1, 0):
                    for dy in (-1, 0):
                        water(x + dx, y + dy)

    # Plaza: clear everything, ring of path around the shop
    px0, py0 = 3 * CELL + 1, 2 * CELL + 1
    for y in range(py0, py0 + 2 * CELL - 2):
        for x in range(px0, px0 + 2 * CELL - 2):
            grid[y][x] = 0
            reserved[y][x] = True

    # Paths inside each cell: from its centre to every door (L-shaped)
    for c, ds in doors.items():
        if c in PLAZA:
            cx, cy = (px0 + CELL - 1, py0 + CELL - 1)
            ds = [d for d in ds]
        else:
            cx, cy = c[0] * CELL + CELL // 2, c[1] * CELL + CELL // 2
        for dx_, dy_ in ds:
            x, y = cx, cy
            while x != dx_:
                for o in (-1, 0, 1):
                    reserve(x, y + o)
                x += 1 if dx_ > x else -1
            while y != dy_:
                for o in (-1, 0, 1):
                    reserve(x + o, y)
                y += 1 if dy_ > y else -1
            reserve(x, y)

    # Small ponds in some cells (fenced on one side)
    for c in doors:
        if c in PLAZA or rng.random() > 0.35:
            continue
        ox = c[0] * CELL + rng.choice((3, CELL - 4))
        oy = c[1] * CELL + rng.choice((3, CELL - 4))
        r = rng.uniform(1.4, 2.2)
        for y in range(oy - 3, oy + 4):
            for x in range(ox - 3, ox + 4):
                if (x - ox) ** 2 + (y - oy) ** 2 <= r * r and 2 <= x < W - 2 and 2 <= y < H - 2 \
                        and not reserved[y][x]:
                    grid[y][x] = 1

    # Park planting: alleys lined with bushes, tree groves, open lawns, a few rocks
    def is_path(x, y):
        return 0 <= x < W and 0 <= y < H and reserved[y][x] is True and grid[y][x] == 0
    taken = set()
    def plant(kind, x, y, jitter=4):
        if grid[y][x] or reserved[y][x] or (x, y) in taken:
            return
        taken.add((x, y))
        objects.append({"kind": kind, "x": x * TILE + TILE // 2 + rng.randint(-jitter, jitter),
                        "y": y * TILE + TILE - 6 + rng.randint(-3, 2), "r": RADIUS[kind]})
    for c in doors:
        if c in PLAZA:
            continue
        x0, y0 = c[0] * CELL, c[1] * CELL
        for _ in range(rng.randint(2, 3)):          # groves
            gx, gy = x0 + rng.randint(2, CELL - 3), y0 + rng.randint(2, CELL - 3)
            kind = rng.choice(("tree", "pine"))
            for y in range(gy - 2, gy + 3):
                for x in range(gx - 2, gx + 3):
                    if (x - gx) ** 2 + (y - gy) ** 2 <= 4.5 and rng.random() < 0.8:
                        plant(kind if rng.random() < 0.8 else "bush", x, y)
    for y in range(2, H - 2):
        for x in range(2, W - 2):
            if grid[y][x] or reserved[y][x]:
                continue
            along = any(is_path(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if along and rng.random() < 0.55:
                plant("bush", x, y, 2)
            elif rng.random() < 0.035:
                plant("rock", x, y)
            elif rng.random() < 0.05:
                plant(rng.choice(("tree", "pine")), x, y)

    # Plaza decoration: bushes in the four corners, away from the shop
    for (x, y) in ((px0 + 1, py0 + 1), (px0 + 2 * CELL - 4, py0 + 1),
                   (px0 + 1, py0 + 2 * CELL - 4), (px0 + 2 * CELL - 4, py0 + 2 * CELL - 4)):
        for dx in (0, 1):
            objects.append({"kind": "bush", "x": (x + dx) * TILE + TILE // 2, "y": y * TILE + TILE - 6, "r": 12})
            reserved[y][x + dx] = "wall"

    objects.sort(key=lambda o: o["y"])
    paths = [(x, y) for y in range(H) for x in range(W)
             if reserved[y][x] is True and grid[y][x] == 0
             and not _in_shop_area((x + .5) * TILE, (y + .5) * TILE, TILE)]
    spawn = {"x": SHOP["x"] + SHOP["w"] / 2, "y": SHOP["y"] + SHOP["h"] + 2 * TILE}
    return {"tile": TILE, "width": W, "height": H, "grid": grid, "objects": objects,
            "fences": fences, "shop": SHOP, "spawn": spawn, "paths": paths}


def is_walkable(world: dict, px: float, py: float) -> bool:
    tx, ty = int(px // TILE), int(py // TILE)
    if not (0 <= tx < W and 0 <= ty < H) or world["grid"][ty][tx] == 1:
        return False
    for f in world["fences"]:
        if f["dir"] == "h":
            hit = f["x"] <= px < f["x"] + f["w"] and f["y"] + 14 <= py < f["y"] + 40
        else:
            hit = f["x"] + 12 <= px < f["x"] + 36 and f["y"] <= py < f["y"] + f["h"]
        if hit:
            return False
    return all((o["x"] - px) ** 2 + (o["y"] - py) ** 2 > o["r"] ** 2 for o in world["objects"])


def random_spot(world: dict, rng: random.Random) -> tuple[float, float]:
    """A free spot on a path: always reachable from the shop."""
    for _ in range(200):
        tx, ty = rng.choice(world["paths"])
        px, py = (tx + .5) * TILE, (ty + .7) * TILE
        if is_walkable(world, px, py):
            return px, py
    return world["spawn"]["x"], world["spawn"]["y"]


def in_shop(px: float, py: float) -> bool:
    return _in_shop_area(px, py)
