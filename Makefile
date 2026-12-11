.PHONY: test check assets up

test:
	cd backend && python3 -m pytest -q

check: test
	cd front && npm run build

# Rebuild sprite sheets from the raw asset packs placed next to this repo
assets:
	python3 tools/build_assets.py ..

up:
	docker compose up --build
