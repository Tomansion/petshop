# Pattoune World : le parc des compagnons

Démonstrateur multijoueur en 2D, vu du dessus. On apparaît dans un parc sous les traits d'un personnage tiré au hasard. On y croise les animaux disponibles de l'animalerie, on choisit son coup de cœur, il nous suit et on le ramène à la **Boutique Pattoune** pour le réserver. Le retrait et le paiement se font en magasin.

- **Front** : Vue 3 + Vite, rendu sur canvas avec zoom ×2 (`front/src/game/`), interface aux couleurs de la charte Pattoune (`pt-*`).
- **Carte** : un parc en labyrinthe de canaux, ponts, haies, clôtures et bosquets autour d'une place centrale (`backend/app/domain/world.py`). Un test vérifie que tous les chemins restent accessibles depuis la boutique.
- **Back** : FastAPI (REST + WebSocket `/api/ws`). Le stockage est uniquement en mémoire et la carte est générée avec une graine fixe.
- **Multijoueur** : chaque visiteur voit les autres et leurs compagnons en temps réel.

## Lancer

```bash
docker compose up --build
```
Front : http://localhost:8011, API : http://localhost:8010/docs.

Développement : `cd backend && uvicorn app.main:app --port 8010 --reload`, puis `cd front && npm install && npm run dev`. Vite relaie `/api`, WebSocket compris.

## Jouer
| Action | Touche |
|---|---|
| Marcher | Flèches, ZQSD, WASD, ou clic sur la carte |
| Emmener l'animal proche | `E` ou clic sur l'animal |
| Réserver (dans l'enclos de la boutique) | `R` ou bouton « Réserver » |
| Repérer une espèce | Pastilles du panneau (flèche orange au-dessus des animaux) |

## Règles métier (voir `spec.md`)
- **Un animal ne peut suivre qu'un seul visiteur.** Le serveur prend et vérifie l'animal sous un même verrou : en cas de clics simultanés, un seul gagne, l'autre reçoit « Un autre visiteur vient de le choisir ».
- Un visiteur garde **3 compagnons** au plus. S'il se déconnecte, ses compagnons redeviennent disponibles.
- La réservation exige d'être dans la boutique et de donner un nom, un e-mail et un téléphone valides. Elle dure **3 minutes** dans la démo (`RESERVATION_TTL`). Passé ce délai, l'animal retourne dans le parc.
- **Vendeur simulé** (`simulation` dans `backend/app/api/ws.py`). Toutes les ~20 s, il ajoute un animal, en vend un en magasin (même s'il est en balade) ou remet une réservation à sa famille. Chaque apparition ou disparition se fait dans une colonne de lumière.
- Le nom, l'e-mail et le téléphone des clients ne sont jamais journalisés.

## Arborescence
```
backend/app/domain/   règles (rules.py), catalogue, carte (world.py), horloge injectable
backend/app/infra/    store.py : stockage en mémoire + verrou
backend/app/api/      rest.py, ws.py (hub WebSocket + vendeur simulé)
front/src/game/       moteur canvas : carte, caméra, collisions, sprites
front/src/components/ fiche animal, formulaire de réservation
front/public/assets/  sprites générés par tools/build_assets.py
tools/build_assets.py assemble les planches à partir des packs d'assets bruts (`make assets`)
```

## Tests
`make test` lance les tests du back : règles, concurrence, expiration, API et WebSocket.
