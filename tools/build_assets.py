"""Build game sprite sheets from the raw asset packs (run from repo root: python3 tools/build_assets.py ../)."""
import json, sys
from pathlib import Path
from PIL import Image

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else "..").resolve()
OUT = Path(__file__).resolve().parent.parent / "front" / "public" / "assets"
OUT.mkdir(parents=True, exist_ok=True)
CH = SRC / "mp_character_animation_asset_pack_v1.0/mp_character_animation_asset_pack_v1.0/Exported PNGs"

# Characters: 3 male + 3 female, clothes 1..3 -> 18 skins, sheet = 8 idle + 8 run frames (64x64)
skins = []
for sex, s in (("Male", "M"), ("Female", "F")):
    for c in (1, 2, 3):
        for cl in (1, 2, 3):
            d = CH / sex / f"Character {c}" / f"Clothes {cl}"
            sheet = Image.new("RGBA", (64 * 16, 64))
            for i in range(8):
                sheet.paste(Image.open(d / f"Character{c}{s}_{cl}_idle_{i}.png").convert("RGBA"), (64 * i, 0))
                sheet.paste(Image.open(d / f"Character{c}{s}_{cl}_run_{i}.png").convert("RGBA"), (64 * (8 + i), 0))
            name = f"char_{s}{c}_{cl}.png"
            sheet.save(OUT / name)
            skins.append(name)

copy = {
    "GrassTileset/Simplified_GrassHillsWater.png": "grass.png",
    "GrassTileset/Lake_Tileset.png": "lake.png",
    "GrassTileset/Props.png": "props.png",
    "DogMegaPackFree/DogMegaPackFree/Dogs.png": "dogs.png",
    "FreeAnimalPack/FreeAnimalPack/GoldenBarking.png": "golden.png",
    "FreeAnimalPack/FreeAnimalPack/SleepDog.png": "sleepdog.png",
    "FreeAnimalPack/FreeAnimalPack/JumpCattt.png": "jumpcat.png",
    "FreeAnimalPack/FreeAnimalPack/Jumping.png": "rabbit.png",
    "FreeAnimalPack/FreeAnimalPack/PigIdle.png": "pig.png",
    "FreeAnimalPack/FreeAnimalPack/FrogIdle.png": "frog.png",
    "FreeAnimalPack/FreeAnimalPack/BirdFly.png": "bird.png",
    "RetroCatsFree.png/RetroCatsFree.png": "retrocats.png",
}
for src, dst in copy.items():
    Image.open(SRC / src).convert("RGBA").save(OUT / dst)

# Light column (pop-in / pop-out effect): 8 frames of 24x96, pixel-art, soft cream-gold
def light_column():
    import math
    FW, FH, N = 24, 96, 8
    sheet = Image.new("RGBA", (FW * N, FH))
    px = sheet.load()
    rnd = __import__("random").Random(7)
    sparkles = [(rnd.randint(2, FW - 3), rnd.uniform(0, FH), rnd.uniform(0.6, 1.4)) for _ in range(10)]
    for f in range(N):
        ph = f / N
        for y in range(FH):
            v = y / (FH - 1)                      # 0 top .. 1 bottom
            fade = min(1.0, v * 1.6) * (0.55 + 0.45 * v)
            half = 4 + 3 * v + 1.2 * math.sin((v * 3 + ph) * math.tau)
            for x in range(FW):
                d = abs(x + 0.5 - FW / 2)
                if d > half:
                    continue
                core = 1 - d / half
                a = fade * (0.35 + 0.65 * core)
                a = round(a * 4) / 4              # posterise -> pixel-art bands
                if a <= 0:
                    continue
                col = (255, 250, 225) if core > 0.55 else (255, 214, 120)
                px[f * FW + x, y] = (*col, int(255 * a))
        for sx, sy, sp in sparkles:           # sparkles rising
            yy = int((sy - ph * FH * sp) % FH)
            if 0 <= yy < FH:
                px[f * FW + sx, yy] = (255, 255, 255, 255)
                if yy + 1 < FH:
                    px[f * FW + sx, yy + 1] = (255, 236, 170, 200)
    sheet.save(OUT / "light.png")
light_column()

# Blob autotile mask -> (col,row) from the bitmask reference (same layout as Lake_Tileset)
ref = Image.open(SRC / "GrassTileset/Autotile_BitmaskRef1.png").convert("RGBA")
def filled(p):
    r, g, b, a = p
    return a > 0 and not (r > 200 and g > 150) and not (r > 200 and b > 200 and g < 50)
autotile = {}
for ty in range(6):
    for tx in range(9):  # col 9 holds decorated variants (rocks) -> skip
        P = lambda x, y: filled(ref.getpixel((tx * 16 + x, ty * 16 + y)))
        if not P(8, 8):
            continue
        N, E, S, W = P(8, 0), P(15, 8), P(8, 15), P(0, 8)
        m = (N * 1 + (N and E and P(15, 0)) * 2 + E * 4 + (S and E and P(15, 15)) * 8
             + S * 16 + (S and W and P(0, 15)) * 32 + W * 64 + (N and W and P(0, 0)) * 128)
        autotile.setdefault(str(m), [tx, ty])
assert len(autotile) == 47, len(autotile)
(OUT / "manifest.json").write_text(json.dumps({"skins": skins, "autotile": autotile}))
print(f"{len(skins)} skins, {len(autotile)} autotiles -> {OUT}")
