"""In-memory store (RAM only, reset on restart). All mutations go through one asyncio.Lock,
so check-then-set on an animal is atomic: two visitors can never hold the same animal."""
import asyncio
import random
import uuid

from app.domain import catalog, rules, world
from app.domain.clock import Clock, system_clock
from app.domain.models import Animal, AnimalStatus, Player, Reservation, ReservationStatus

SKINS = [f"char_{s}{c}_{cl}.png" for s in "MF" for c in (1, 2, 3) for cl in (1, 2, 3)]
ADJ = ["Curieux", "Joyeux", "Malin", "Rêveur", "Agile", "Calme", "Gourmand", "Rapide"]
NOUN = ["Renard", "Hibou", "Castor", "Hérisson", "Loutre", "Blaireau", "Écureuil", "Faon"]


class Store:
    def __init__(self, clock: Clock = system_clock, seed: int | None = None):
        self.clock = clock
        self.rng = random.Random(seed)
        self.lock = asyncio.Lock()
        self.world = world.build_world()
        self.animals: dict[str, Animal] = {}
        self.players: dict[str, Player] = {}
        self.reservations: dict[str, Reservation] = {}  # by id

    # ---- animals -------------------------------------------------------------------------
    def new_animal(self) -> Animal:
        b = self.rng.choice(catalog.BREEDS)
        x, y = world.random_spot(self.world, self.rng)
        a = Animal(id=uuid.uuid4().hex[:10], sprite=b.sprite, species=b.species, breed=b.breed,
                   name=self.rng.choice(catalog.NAMES), age_months=self.rng.randint(*b.age_months),
                   price=self.rng.randrange(b.price[0], b.price[1] + 1, 5), x=x, y=y,
                   dir=self.rng.choice((-1, 1)))
        self.animals[a.id] = a
        return a

    def populate(self, n: int) -> None:
        for _ in range(n):
            self.new_animal()

    def available(self, species: str | None = None) -> list[Animal]:
        return [a for a in self.animals.values() if a.status == AnimalStatus.AVAILABLE
                and (species is None or a.species == species)]

    def active_reservation(self, animal_id: str) -> Reservation | None:
        return next((r for r in self.reservations.values()
                     if r.animal_id == animal_id and r.status == ReservationStatus.ACTIVE), None)

    # ---- players -------------------------------------------------------------------------
    def add_player(self) -> Player:
        sp = self.world["spawn"]
        x, y = sp["x"], sp["y"]
        for _ in range(50):  # spawn near the shop door, never inside a tree or rock
            cx, cy = sp["x"] + self.rng.uniform(-80, 80), sp["y"] + self.rng.uniform(-20, 40)
            if all(world.is_walkable(self.world, cx + dx, cy) for dx in (-14, 0, 14)):
                x, y = cx, cy
                break
        p = Player(id=uuid.uuid4().hex[:10], skin=self.rng.choice(SKINS),
                   nickname=f"{self.rng.choice(NOUN)} {self.rng.choice(ADJ)}", x=x, y=y)
        self.players[p.id] = p
        return p

    def remove_player(self, pid: str) -> list[Animal]:
        """Pets of a leaving visitor go back to being available where they stand."""
        p = self.players.pop(pid, None)
        freed = []
        for aid in (p.pets if p else []):
            a = self.animals.get(aid)
            if a and a.status == AnimalStatus.FOLLOWING and a.owner == pid:
                a.status, a.owner = AnimalStatus.AVAILABLE, None
                freed.append(a)
        return freed

    # ---- actions (call under self.lock) --------------------------------------------------
    def follow(self, pid: str, aid: str) -> Animal:
        p = self.players[pid]
        a = self.animals.get(aid)
        rules.can_follow(a, p.pets)
        a.status, a.owner = AnimalStatus.FOLLOWING, pid
        p.pets.append(aid)
        return a

    def release(self, pid: str, aid: str) -> Animal | None:
        p = self.players.get(pid)
        a = self.animals.get(aid)
        if not p or not a or a.owner != pid or a.status != AnimalStatus.FOLLOWING:
            return None
        a.status, a.owner = AnimalStatus.AVAILABLE, None
        p.pets.remove(aid)
        return a

    def reserve(self, pid: str, aid: str, name: str, email: str, phone: str) -> Reservation:
        p = self.players[pid]
        a = self.animals.get(aid)
        rules.can_reserve(a, pid, self.active_reservation(aid))
        if not world.in_shop(p.x, p.y):
            raise rules.RuleError("not_in_shop", "Ramenez d'abord l'animal à la boutique.")
        errors = rules.validate_contact(name, email, phone)
        if errors:
            raise rules.RuleError("invalid", " ".join(errors.values()))
        now = self.clock()
        r = Reservation(id=uuid.uuid4().hex[:10], animal_id=aid, name=name.strip(), email=email.strip(),
                        phone=phone.strip(), created_at=now, expires_at=now + rules.RESERVATION_TTL)
        self.reservations[r.id] = r
        p.pets.remove(aid)
        a.status, a.owner, a.reserved_until = AnimalStatus.RESERVED, None, r.expires_at
        # waits in the shop pen
        shop = self.world["shop"]
        a.x = shop["x"] + self.rng.uniform(80, shop["w"] - 80)
        a.y = shop["y"] + self.rng.uniform(60, shop["h"] * 0.45)
        return r

    def expire_due(self) -> list[Animal]:
        now = self.clock()
        back = []
        for r in self.reservations.values():
            if rules.is_expired(r, now):
                r.status = ReservationStatus.EXPIRED
                a = self.animals.get(r.animal_id)
                if a:
                    a.status, a.reserved_until = AnimalStatus.AVAILABLE, None
                    a.x, a.y = world.random_spot(self.world, self.rng)
                    back.append(a)
        return back

    def vendor_pickup(self) -> Animal | None:
        """Simulated vendor: a customer came to collect a reserved animal."""
        active = [r for r in self.reservations.values() if r.status == ReservationStatus.ACTIVE]
        if not active:
            return None
        r = self.rng.choice(active)
        r.status = ReservationStatus.PICKED_UP
        return self.animals.pop(r.animal_id, None)

    def vendor_remove(self) -> tuple[Animal, str | None] | None:
        """Simulated vendor: an animal was sold in store / taken off sale (even if being walked)."""
        pool = [a for a in self.animals.values() if a.status in (AnimalStatus.AVAILABLE, AnimalStatus.FOLLOWING)]
        if not pool:
            return None
        a = self.rng.choice(pool)
        owner = a.owner
        if owner and owner in self.players:
            self.players[owner].pets.remove(a.id)
        del self.animals[a.id]
        return a, owner
