"""Import des planches externes v8 vers les sprites GBA du moteur.
Sélectionne les cellules classées, les recadre, les met à la taille cible,
quantize en 15 couleurs et assemble les feuilles au format legacy
(héros 16 frames, ennemis 8, boss 6) : aucun changement moteur requis.
Usage : python3 tools_import_v8.py
"""
import json
import sys
import numpy as np
from PIL import Image

SRC = json.load(open("/tmp/v8_sprites.json"))
OUTDIR = "graphics"

# hauteurs cibles (identiques au moteur actuel)
TARGETS = {
    "newa": 48, "oize": 53,
    "gamin": 43, "skateur": 46, "vendeur": 50, "rugbyman": 52,
    "rameur": 63, "marchande": 63, "kebabier": 63,
}
FEET_BOSS = 62
FEET = 55

# sélection étendue v9 : héros 25 frames, ennemis 12, boss 10
# héros : idle x4 | marche x6 | punch1 windup/impact/recover | punch2 w/i/r |
#         finisher w/i/r | kick w/i/r | hurt | special | down
# ennemis : idle x2 | marche x4 | windup | impact | recover | hurt | down | guard
# boss : idle x2 | marche x2 | windup | impact | recover | hurt | special | down
SELECT = {
    "newa": {
        25: ["R01C01", "R01C02", "R01C03", "R05C01",
             "R03C01", "R03C02", "R03C03", "R03C04", "R03C05", "R07C03",
             "R11C01", "R11C03", "R11C05",
             "R12C01", "R12C03", "R12C05",
             "R12C02", "R10C03", "R09C05",
             "R15C01", "R15C03", "R15C05",
             "R14C02", "R18C02", "R19C03"],
    },
    "oize": {
        25: ["R01C01", "R01C02", "R01C03", "R07C01",
             "R03C01", "R03C02", "R03C03", "R03C04", "R03C05", "R03C02",
             "R05C01", "R05C04", "R07C02",
             "R10C01", "R10C03", "R07C03",
             "R08C01", "R10C04", "R01C05",
             "R11C01", "R11C03", "R11C05",
             "R09C01", "R10C05", "R15C03"],
    },
    "gamin": {
        12: ["R03C01", "R03C03",
             "R02C01", "R02C02", "R02C03", "R02C04",
             "R05C01", "R05C03", "R03C05", "R06C01", "R09C02", "R03C02"],
    },
    "skateur": {
        12: ["R01C02", "R01C04",
             "R04C01", "R04C02", "R04C03", "R03C01",
             "R05C01", "R05C05", "R01C01", "R01C03", "R03C02", "R03C03"],
    },
    "vendeur": {
        12: ["R02C01", "R02C02",
             "R03C01", "R03C02", "R03C03", "R03C02",
             "R02C04", "R02C05", "R03C03", "R03C05", "R03C04", "R02C03"],
    },
    "rugbyman": {
        12: ["R02C01", "R02C02",
             "R03C01", "R03C02", "R03C03", "R03C04",
             "R04C03", "R04C04", "R04C05", "R04C02", "R08C01", "R02C05"],
    },
    "rameur": {
        10: ["R02C01", "R02C02", "R01C02", "R01C03",
             "R02C04", "R02C05", "R02C03", "R02C02", "R01C01", "R01C03"],
    },
    "marchande": {
        10: [("rameur", "R04C01"), ("rameur", "R04C02"),
             ("rameur", "R04C03"), ("rameur", "R04C04"),
             ("rameur", "R02C04"), ("rameur", "R02C05"), ("rameur", "R02C03"),
             ("rameur", "R04C05"), ("rameur", "R02C05"), "R01C01"],
    },
    "kebabier": {
        10: ["R02C01", "R02C02", "R01C01", "R01C02",
             "R02C03", "R02C05", "R02C04", "R03C01", "R02C04", "R04C02"],
    },
}

BMP_NAME = {
    "newa": "hero1", "oize": "hero2",
    "gamin": "enemy_fonceur", "skateur": "enemy_lanceur",
    "vendeur": "enemy_defenseur", "rugbyman": "enemy_costaud",
    "rameur": "boss_delegue", "marchande": "boss_cpe", "kebabier": "boss_chef",
}


def despeckle(arr, passes=3):
    """arr : image RGBA numpy ; retire les pixels opaques quasi isolés."""
    for _ in range(passes):
        a = arr[:, :, 3] > 0
        nb = np.zeros_like(a, dtype=int)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                nb += np.roll(np.roll(a, dy, 0), dx, 1)
        lonely = a & (nb <= 1)
        if not lonely.any():
            break
        arr[lonely] = (0, 0, 0, 0)
    return arr


def cell_rgba(info, cell_id):
    im = Image.open(info["img"])
    cell = next(c for c in info["cells"] if c["id"] == cell_id)
    cr = np.array(im.crop(cell["box"]).convert("RGBA"))
    # fond blanc -> transparent
    rgb = cr[:, :, :3].astype(int)
    white = rgb.sum(axis=2) > 700
    cr[white] = (0, 0, 0, 0)
    return cr


def place(cr, target_h, feet):
    """Recadre à target_h, pieds sur la ligne, centré ; retourne frame 64x64 RGBA."""
    a = cr[:, :, 3] > 0
    ys, xs = np.where(a)
    if len(xs) == 0:
        return np.zeros((64, 64, 4), dtype=np.uint8)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    crop = cr[y0:y1, x0:x1]
    h, w = crop.shape[:2]
    ratio = target_h / h if h >= target_h * 0.55 else target_h / h
    nw = max(2, min(60, round(w * ratio)))
    nh = max(2, min(feet + 1, round(h * ratio)))
    im = Image.fromarray(crop, "RGBA").resize((nw, nh), Image.NEAREST)
    out = np.zeros((64, 64, 4), dtype=np.uint8)
    ox = max(0, min(64 - nw, 32 - nw // 2))
    oy = max(0, feet - nh + 1)
    out[oy:oy + nh, ox:ox + nw] = np.array(im)
    return out


def quantize_sheet(frames, path, frame_h=64):
    """Palette commune <= 15 couleurs, BMP indexé + json butano."""
    comp = np.concatenate([f.reshape(-1, 4) for f in frames])
    op = comp[comp[:, 3] > 0][:, :3]
    if len(op) == 0:
        return
    img = Image.new("RGB", (len(op), 1))
    img.putdata([tuple(p) for p in op])
    pal_im = img.convert("P", palette=Image.ADAPTIVE, colors=15)
    raw = pal_im.getpalette()[:45]
    colors = []
    for i in range(15):
        c = tuple(raw[i * 3:i * 3 + 3])
        if c != (255, 255, 255) and c not in colors:
            colors.append(c)
    lut = {}
    for f in frames:
        for px in f.reshape(-1, 4):
            key = tuple(px[:3])
            if px[3] > 0 and key not in lut:
                lut[key] = min(colors, key=lambda q: sum((int(u) - int(v)) ** 2 for u, v in zip(key, q)))
    pal = [(255, 0, 255)] + colors
    while len(pal) < 16:
        pal.append((0, 0, 0))
    out = Image.new("P", (64, frame_h * len(frames)))
    out.putpalette([v for c in pal for v in c])
    po = out.load()
    for fi, f in enumerate(frames):
        for y in range(64):
            for x in range(64):
                r, g, b, al = f[y, x]
                if al == 0:
                    po[x, fi * frame_h + y] = 0
                else:
                    near = lut.get((r, g, b))
                    if near is None:
                        near = min(colors, key=lambda q: sum((int(u) - int(v)) ** 2 for u, v in zip((r, g, b), q)))
                    po[x, fi * frame_h + y] = 1 + colors.index(near)
    out.save(path)
    with open(path.replace(".bmp", ".json"), "w") as jf:
        json.dump({"type": "sprite", "height": frame_h}, jf, indent=4)


if __name__ == "__main__":
    for name, sel in SELECT.items():
        n, ids = next(iter(sel.items()))
        info = SRC[name]
        found = {c["id"] for c in info["cells"]}
        missing = [i for i in ids if i not in found]
        if missing:
            print(f"{name}: cellules manquantes {missing} -> repli sur cellule valide")
        frames = []
        last_ok = None
        for cid in ids:
            if isinstance(cid, tuple):
                sec, cid2 = cid
                cr = cell_rgba(SRC[sec], cid2)
                last_ok = cr
            elif cid in found:
                cr = cell_rgba(info, cid)
                last_ok = cr
            else:
                cr = last_ok if last_ok is not None else np.zeros((64, 64, 4), dtype=np.uint8)
            cr = despeckle(cr.copy())
            feet = FEET_BOSS if name in ("rameur", "marchande", "kebabier") else FEET
            frames.append(place(cr, TARGETS[name], feet))
        quantize_sheet(frames, f"{OUTDIR}/{BMP_NAME[name]}.bmp", 64)
        print(f"{name} -> {BMP_NAME[name]}.bmp : {n} frames, cible {TARGETS[name]}px")
    print("import v8 OK")
