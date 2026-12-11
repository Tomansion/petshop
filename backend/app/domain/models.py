from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class AnimalStatus(str, Enum):
    AVAILABLE = "available"    # on the map, free to pick
    FOLLOWING = "following"    # follows a visitor (temporary hold, not a reservation)
    RESERVED = "reserved"      # reserved, waiting in the shop to be picked up


class ReservationStatus(str, Enum):
    ACTIVE = "active"
    PICKED_UP = "picked_up"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


@dataclass
class Animal:
    id: str
    sprite: str
    species: str
    breed: str
    name: str
    age_months: int
    price: int
    x: float
    y: float
    dir: int = 1
    status: AnimalStatus = AnimalStatus.AVAILABLE
    owner: str | None = None
    reserved_until: datetime | None = None

    def public(self) -> dict:
        return {
            "id": self.id, "sprite": self.sprite, "species": self.species, "breed": self.breed,
            "name": self.name, "age_months": self.age_months, "price": self.price,
            "x": round(self.x, 1), "y": round(self.y, 1), "dir": self.dir,
            "status": self.status.value, "owner": self.owner,
            "reserved_until": self.reserved_until.isoformat() if self.reserved_until else None,
        }


@dataclass
class Reservation:
    id: str
    animal_id: str
    name: str
    email: str
    phone: str
    created_at: datetime
    expires_at: datetime
    status: ReservationStatus = ReservationStatus.ACTIVE


@dataclass
class Player:
    id: str
    skin: str
    nickname: str
    x: float
    y: float
    dir: int = 1
    moving: bool = False
    pets: list[str] = field(default_factory=list)

    def public(self) -> dict:
        return {"id": self.id, "skin": self.skin, "nickname": self.nickname,
                "x": round(self.x, 1), "y": round(self.y, 1), "dir": self.dir, "moving": self.moving}
