"""Import des planches externes v9 vers les sprites GBA du moteur.

Les planches mélangent sprites complets, pièces détachées (têtes, jambes)
et poses couchées. Ce script :
  1. mesure chaque cellule source (hauteur/largeur du contenu opaque) ;
  2. valide chaque slot avec des candidats classés : un slot 'full' exige un
     personnage entier, un slot 'lying' exige une pose allongée ;
  3. recadre les poses debout par la hauteur et les poses couchées par la
     largeur (fini l'écrasement) ;
  4. assemble les feuilles moteur : héros 25 frames, ennemis 12, boss 10.

Usage : python3 tools_import_v8.py
"""
import json
import sys
import numpy as np
from PIL import Image

SRC = json.load(open("/tmp/v8_sprites.json"))
OUTDIR = "graphics"

TARGETS = {
    "newa": 48, "oize": 53,
    "gamin": 43, "skateur": 46, "vendeur": 50, "rugbyman": 52,
    "rameur": 63, "marchande": 63, "kebabier": 63,
}
FEET_BOSS = 62
FEET = 55

BMP_NAME = {
    "newa": "hero1", "oize": "hero2",
    "gamin": "enemy_fonceur", "skateur": "enemy_lanceur",
    "vendeur": "enemy_defenseur", "rugbyman": "enemy_costaud",
    "rameur": "boss_delegue", "marchande": "boss_cpe", "kebabier": "boss_chef",
}

# slots par type de personnage : (kind, [candidats par ordre de préférence])
# kind : 'f' = personnage complet requis, 'l' = pose allongée requise
SLOTS = {
    "hero": [
        ("f", None), ("f", None), ("f", None), ("f", None),          # 0-3 idle
        ("f", None), ("f", None), ("f", None), ("f", None),
        ("f", None), ("f", None),                                    # 4-9 marche
        ("f", None), ("f", None), ("f", None),                       # 10-12 punch1
        ("f", None), ("f", None), ("f", None),                       # 13-15 punch2
        ("f", None), ("f", None), ("f", None),                       # 16-18 finisher
        ("f", None), ("f", None), ("f", None),                       # 19-21 kick
        ("f", None),                                                # 22 hurt
        ("f", None),                                                # 23 special
        ("l", None),                                                # 24 down
    ],
    "enemy": [
        ("f", None), ("f", None),                                    # 0-1 idle
        ("f", None), ("f", None), ("f", None), ("f", None),          # 2-5 marche
        ("f", None),                                                # 6 windup
        ("f", None),                                                # 7 impact
        ("f", None),                                                # 8 recover
        ("f", None),                                                # 9 hurt
        ("l", None),                                                # 10 down
        ("f", None),                                                # 11 guard
    ],
    "boss": [
        ("f", None), ("f", None),                                    # 0-1 idle
        ("f", None), ("f", None),                                    # 2-3 marche
        ("f", None),                                                # 4 windup
        ("f", None),                                                # 5 impact
        ("f", None),                                                # 6 recover
        ("f", None),                                                # 7 hurt
        ("f", None),                                                # 8 special
        ("l", None),                                                # 9 down
    ],
}

# candidats par personnage : liste parallèle aux slots ci-dessus.
# IMPORTANT : seules des cellules visuellement VERIFIEES COMPLETES sont
# listées (les planches mélangent sprites complets et pièces détachées).
SELECT = {
    "newa": [
        ["R01C01"], ["R01C02"], ["R01C03"], ["R01C04"],
        ["R03C01"], ["R03C02"], ["R03C03"], ["R03C04"], ["R03C05"], ["R07C01"],
        ["R11C01"], ["R11C03"], ["R11C05"],
        ["R12C01"], ["R12C03"], ["R12C05"],
        ["R05C05", "R12C02"], ["R10C03", "R10C02"], ["R09C05", "R11C04"],
        ["R15C01"], ["R15C03"], ["R01C03"],
        ["R14C04", "R14C05", "R09C05"],
        ["R18C01", "R18C03", "R10C04"],
        ["R20C02", "R19C03", "R20C01"],
    ],
    "oize": [
        ["R01C01"], ["R01C02"], ["R01C03"], ["R01C05"],
        ["R03C01"], ["R03C02"], ["R03C03"], ["R03C04"], ["R03C05"], ["R03C01"],
        ["R01C04"], ["R03C03"], ["R01C03"],
        ["R01C05"], ["R03C04"], ["R01C02"],
        ["R04C01"], ["R03C05"], ["R01C01"],
        ["R04C02"], ["R03C02"], ["R01C04"],
        ["R04C03", "R04C04"],
        ["R04C04", "R04C05"],
        ["R15C03", "R15C05", "R15C04", "R15C02"],
    ],
    "gamin": [
        ["R02C01"], ["R02C03"],
        ["R02C02"], ["R02C04"], ["R02C05"], ["R02C01"],
        ["R04C01"],
        ["R04C02"],
        ["R04C03"],
        ["R08C01", "R08C03"],
        ["R09C02", "R08C02"],
        ["R04C01", "R02C01"],
    ],
    "skateur": [
        ["R01C02"], ["R01C04"],
        ["R01C01"], ["R01C05"], ["R01C03"], ["R01C01"],
        ["R01C01"],
        ["R01C05"],
        ["R01C04"],
        ["R01C03"],
        ["R01C03"],
        ["R01C02"],
    ],
    "vendeur": [
        ["R02C01"], ["R02C02"],
        ["R02C03"], ["R02C01"], ["R02C02"], ["R02C03"],
        ["R02C04"],
        ["R02C05"],
        ["R02C03"],
        ["R02C05"],
        ["R02C05"],
        ["R02C03"],
    ],
    "rugbyman": [
        ["R02C01"], ["R02C02"],
        ["R07C01", "R02C03"], ["R07C02", "R02C04"], ["R07C03", "R02C05"], ["R02C03"],
        ["R04C03"],
        ["R04C04"],
        ["R04C05", "R04C01"],
        ["R04C02", "R04C01"],
        ["R04C02"],
        ["R02C05", "R02C03"],
    ],
    "rameur": [
        ["R02C01"], ["R02C02"],
        ["R02C02"], ["R02C03"],
        ["R02C04"],
        ["R02C05"],
        ["R02C03"],
        ["R02C01"],
        ["R02C04"],
        [("marchande", "R01C02"), ("marchande", "R01C03"), "R02C02"],
    ],
    "marchande": [
        [("rameur", "R04C01")], [("rameur", "R04C02")],
        [("rameur", "R04C03")], [("rameur", "R04C04")],
        [("rameur", "R02C04")],
        [("rameur", "R02C05")],
        [("rameur", "R02C03")],
        [("rameur", "R04C05")],
        [("rameur", "R02C05")],
        ["R01C01", "R01C02", "R01C03"],
    ],
    "kebabier": [
        ["R02C01"], ["R02C02"],
        ["R02C04"], ["R02C05"],
        ["R02C03"],
        ["R02C04"],
        ["R02C05"],
        ["R02C02"],
        ["R02C04"],
        ["R04C02"],
    ],
}

KIND_OF = {
    "newa": "hero", "oize": "hero",
    "gamin": "enemy", "skateur": "enemy", "vendeur": "enemy", "rugbyman": "enemy",
    "rameur": "boss", "marchande": "boss", "kebabier": "boss",
}


def cell_meta(info, cell_id):
    im = Image.open(info["img"]).convert("RGBA")
    cell = next(c for c in info["cells"] if c["id"] == cell_id)
    cr = np.array(im.crop(cell["box"]))
    rgb = cr[:, :, :3].astype(int)
    white = rgb.sum(axis=2) > 700
    cr[white] = (0, 0, 0, 0)
    a = cr[:, :, 3] > 0
    ys, xs = np.where(a)
    if len(xs) == 0:
        return cr, 0, 0
    return cr, int(ys.max() - ys.min() + 1), int(xs.max() - xs.min() + 1)


def section_cells(name):
    """(id -> (h, w)) pour toutes les cellules de la section."""
    info = SRC[name]
    out = {}
    im = Image.open(info["img"]).convert("RGBA")
    for c in info["cells"]:
        cr = np.array(im.crop(c["box"]))
        rgb = cr[:, :, :3].astype(int)
        white = rgb.sum(axis=2) > 700
        a = (cr[:, :, 3] > 0) & ~white
        ys, xs = np.where(a)
        out[c["id"]] = (0, 0) if len(xs) == 0 else (
            int(ys.max() - ys.min() + 1), int(xs.max() - xs.min() + 1))
    return out


def is_full(h, w, maxh):
    return h >= 0.6 * maxh and 0.4 <= w / max(h, 1) <= 1.45


def is_lying(h, w):
    return h > 0 and w / h > 1.4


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


def place(cr, target_h, feet, source_w, source_h):
    """Frame 64x64 : debout -> calée par la hauteur, pieds sur la ligne ;
    allongée -> calée par la largeur, bas du corps sur la ligne."""
    a = cr[:, :, 3] > 0
    ys, xs = np.where(a)
    if len(xs) == 0:
        return np.zeros((64, 64, 4), dtype=np.uint8)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    crop = cr[y0:y1, x0:x1]
    h, w = crop.shape[:2]
    lying = source_w / max(source_h, 1) > 1.4
    if lying:
        nw = min(58, w)
        nh = max(2, min(feet + 1, round(h * nw / w)))
    else:
        ratio = target_h / h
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


def resolve(name, kind, slot_idx, cand, cells_meta, fallback_pool):
    """Choisit le premier candidat valide ; sinon repli global."""
    want_lying = SLOTS[kind][slot_idx][0] == "l"
    maxh = max(h for h, w in cells_meta.values())
    for cid in cand:
        sec, cid2 = cid if isinstance(cid, tuple) else (name, cid)
        if sec not in SRC:
            continue
        meta = section_cache[sec]
        if cid2 not in meta:
            continue
        h, w = meta[cid2]
        ok = (is_lying(h, w) and h >= 0.25 * maxh) if want_lying \
            else (is_full(h, w, maxh) and not is_lying(h, w))
        if ok:
            return sec, cid2, h, w
    # repli : meilleure cellule du type voulu dans la section
    pool = [(cid, cells_meta[cid]) for cid in cells_meta
            if cells_meta[cid][0] > 0]
    if want_lying:
        lying = [(c, m) for c, m in pool
                 if is_lying(*m) and m[0] >= 0.25 * maxh]
        if lying:
            c, (h, w) = max(lying, key=lambda t: t[1][0])
            return name, c, h, w
        if pool:
            c, (h, w) = max(pool, key=lambda t: t[1][0])
            return name, c, h, w
    else:
        full = [(c, m) for c, m in pool
                if is_full(m[0], m[1], maxh) and not is_lying(*m)]
        if full:
            c, (h, w) = max(full, key=lambda t: t[1][0])
            return name, c, h, w
        if pool:
            c, (h, w) = max(pool, key=lambda t: t[1][0])
            return name, c, h, w
    return name, None, 0, 0


section_cache = {n: section_cells(n) for n in SRC}

if __name__ == "__main__":
    for name, sel in SELECT.items():
        kind = KIND_OF[name]
        cells_meta = section_cache[name]
        frames = []
        report = []
        for i, cand in enumerate(sel):
            sec, cid2, h, w = resolve(name, kind, i, cand, cells_meta, None)
            if cid2 is None:
                frames.append(np.zeros((64, 64, 4), dtype=np.uint8))
                report.append(f"slot{i}:VIDE")
                continue
            cr, _, _ = cell_meta(SRC[sec], cid2)
            cr = despeckle(cr.copy())
            feet = FEET_BOSS if kind == "boss" else FEET
            frames.append(place(cr, TARGETS[name], feet, w, h))
            mark = "" if (sec, cid2) in [(s, c) for s, c in
                                        [(x if isinstance(x, tuple) else (name, x)) for x in cand]] else "!"
            report.append(f"{i}:{sec}/{cid2}{mark}")
        quantize_sheet(frames, f"{OUTDIR}/{BMP_NAME[name]}.bmp", 64)
        print(f"{name} -> {BMP_NAME[name]} : {len(frames)} frames")
        print("   " + " ".join(report))
    print("import v9 OK")
