"""Business rules, free of I/O. The store calls these under its lock."""
import re
from datetime import datetime, timedelta

from .models import Animal, AnimalStatus, Reservation, ReservationStatus

RESERVATION_TTL = timedelta(minutes=3)   # demo value; real shop: to agree with the client
MAX_PETS_FOLLOWING = 3

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^\+?[0-9 .\-]{8,20}$")


class RuleError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def can_follow(animal: Animal | None, player_pets: list[str]) -> None:
    if animal is None:
        raise RuleError("gone", "Cet animal n'est plus disponible.")
    if animal.status != AnimalStatus.AVAILABLE:
        raise RuleError("taken", "Un autre visiteur vient de le choisir.")
    if len(player_pets) >= MAX_PETS_FOLLOWING:
        raise RuleError("too_many", f"Vous avez déjà {MAX_PETS_FOLLOWING} compagnons avec vous.")


def validate_contact(name: str, email: str, phone: str) -> dict[str, str]:
    errors = {}
    if not name.strip():
        errors["name"] = "Indiquez votre nom."
    if not EMAIL_RE.match(email.strip()):
        errors["email"] = "Adresse e-mail invalide."
    if not PHONE_RE.match(phone.strip()):
        errors["phone"] = "Numéro de téléphone invalide."
    return errors


def can_reserve(animal: Animal | None, player_id: str, active: Reservation | None) -> None:
    if animal is None:
        raise RuleError("gone", "Cet animal n'est plus disponible.")
    if active is not None and active.status == ReservationStatus.ACTIVE:
        raise RuleError("already_reserved", "Cet animal vient d'être réservé.")
    if animal.status != AnimalStatus.FOLLOWING or animal.owner != player_id:
        raise RuleError("not_yours", "Cet animal ne vous suit pas.")


def is_expired(reservation: Reservation, now: datetime) -> bool:
    return reservation.status == ReservationStatus.ACTIVE and now >= reservation.expires_at
