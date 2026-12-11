"""Demo catalogue: which breeds exist, with their sprite and plausible price/age ranges."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Breed:
    sprite: str
    species: str
    breed: str
    price: tuple[int, int]
    age_months: tuple[int, int]


BREEDS: list[Breed] = [
    Breed("dalmatian", "Chien", "Dalmatien", (650, 950), (2, 8)),
    Breed("labrador", "Chien", "Labrador", (700, 1100), (2, 6)),
    Breed("husky", "Chien", "Husky", (800, 1300), (2, 7)),
    Breed("rottweiler", "Chien", "Rottweiler", (750, 1200), (2, 6)),
    Breed("golden", "Chien", "Golden Retriever", (900, 1400), (2, 6)),
    Breed("dachshund", "Chien", "Teckel", (550, 900), (2, 9)),
    Breed("tabby", "Chat", "Européen tigré", (120, 300), (2, 12)),
    Breed("siamese", "Chat", "Siamois", (500, 900), (3, 10)),
    Breed("angora", "Chat", "Angora turc", (600, 1000), (3, 10)),
    Breed("rabbit", "Lapin", "Lapin bélier", (60, 120), (2, 8)),
    Breed("pig", "Cochon nain", "Mini-cochon", (250, 450), (3, 12)),
    Breed("frog", "Grenouille", "Rainette verte", (25, 45), (4, 18)),
    Breed("bird", "Oiseau", "Moineau domestique", (30, 60), (3, 14)),
]

NAMES = [
    "Biscotte", "Caramel", "Filou", "Pistache", "Nougat", "Praline", "Moka", "Réglisse",
    "Câlin", "Pompon", "Grisou", "Noisette", "Choupette", "Tigrou", "Plume", "Sushi",
    "Cookie", "Pixel", "Mistral", "Olive", "Paprika", "Ficelle", "Patapouf", "Brioche",
]

SPECIES = sorted({b.species for b in BREEDS})
