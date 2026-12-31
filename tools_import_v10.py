"""Import v10 : planche externe unique + replis sur les cellules v9 vérifiées.

La planche v10 (fond blanc, rangées étiquetées) est la source principale ;
les cellules de l'ancienne planche (/tmp/v8_sprites.json) servent de repli
pour les slots sans candidat fiable (rugbyman entier, poses couchées...).

Usage : python3 tools_import_v10.py
"""
import json
import numpy as np
from PIL import Image

NEW = json.load(open("/tmp/v10_cells.json"))
OLD = json.load(open("/tmp/v8_sprites.json"))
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
KIND_OF = {
    "newa": "hero", "oize": "hero",
    "gamin": "enemy", "skateur": "enemy", "vendeur": "enemy", "rugbyman": "enemy",
    "rameur": "boss", "marchande": "boss", "kebabier": "boss",
}
NSLOT = {"hero": 25, "enemy": 12, "boss": 10}
# slots 'l' = pose couchée (cadrée par la largeur)
LYING = {"hero": {24}, "enemy": {10}, "boss": {9}}

_new_img = None
def new_img():
    global _new_img
    if _new_img is None:
        _new_img = Image.open(NEW["img"]).convert("RGB")
    return _new_img

_new_cells = {c["id"]: c["box"] for c in NEW["cells"]}


def crop_new(cid):
    b = _new_cells[cid]
    cr = np.array(new_img().crop(tuple(b)).convert("RGBA"))
    rgb = cr[:, :, :3].astype(int)
    white = rgb.sum(axis=2) > 700
    cr[white] = (0, 0, 0, 0)
    return cr


def crop_old(section, cid):
    info = OLD[section]
    im = Image.open(info["img"]).convert("RGBA")
    cell = next(c for c in info["cells"] if c["id"] == cid)
    cr = np.array(im.crop(cell["box"]).convert("RGBA"))
    rgb = cr[:, :, :3].astype(int)
    white = rgb.sum(axis=2) > 700
    cr[white] = (0, 0, 0, 0)
    return cr


def bbox(cr):
    a = cr[:, :, 3] > 0
    ys, xs = np.where(a)
    if len(xs) == 0:
        return 0, 0
    return int(ys.max() - ys.min() + 1), int(xs.max() - xs.min() + 1)


def despeckle(arr, passes=3):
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


# sélection : liste parallèle aux slots (héros 25, ennemis 12, boss 10).
# "Cxx" = cellule de la planche v10 ; ("old", section, id) = repli v9.
SELECT = {
    "newa": [
        ["C01"], ["C02"], ["C03"], ["C04"],                      # idle
        ["C09"], ["C10"], ["C11"], ["C12"], ["C13"], ["C14"],    # marche
        ["C21"], ["C22b"], ["C23"],                              # punch1
        ["C33"], ["C34"], ["C36"],                               # punch2
        ["C35"], ("old", "newa", "R12C02"), ["C36"],             # finisher
        ["C37a"], ["C38"], ["C37b"],                             # kick
        ["C25"],                                                  # hurt
        ("old", "newa", "R18C03"),                                # special
        ["C26b"],                                                 # down
    ],
    "oize": [
        ["C73"], ["C74"], ["C75"], ["C76"],                      # idle
        ["C77"], ["C78"], ["C79"], ["C77"], ["C78"], ["C79"],    # marche
        ["C82"], ["C83"], ("old", "oize", "R01C04"),             # punch1
        ["C84"], ["C85a"], ("old", "oize", "R01C05"),           # punch2
        ["C85b"], ["C83"], ("old", "oize", "R01C03"),           # finisher
        ("old", "oize", "R03C02"), ["C86"], ("old", "oize", "R01C04"),  # kick
        ("old", "oize", "R04C03"),                                # hurt
        ("old", "oize", "R04C04"),                                # special
        ("old", "oize", "R15C03"),                                # down
    ],
    "gamin": [
        ["C27"], ["C28"],                                        # idle
        ["C29"], ["C30"], ["C31"], ["C32"],                      # marche
        ["C31"],                                                  # windup
        ["C32"],                                                  # impact
        ["C30"],                                                  # recover
        ("old", "gamin", "R08C01"),                                # hurt
        ("old", "gamin", "R09C02"),                                # down
        ["C27"],                                                  # guard
    ],
    "skateur": [
        ["C40"], ["C41"],                                        # idle
        ["C42"], ["C43"], ["C44"], ["C39b"],                     # marche
        ["C44"],                                                  # windup
        ("old", "skateur", "R01C01"),                             # impact
        ["C43"],                                                  # recover
        ["C45"],                                                  # hurt
        ["C46"],                                                  # down
        ["C42"],                                                  # guard
    ],
    "vendeur": [
        ["C54a"], ["C54b"],                                      # idle
        ["C54c"], ["C54d"], ["C54e"], ["C47"],                   # marche
        ["C57"],                                                  # windup
        ["C56"],                                                  # impact
        ["C55"],                                                  # recover
        ["C48"],                                                  # hurt
        ["C48"],                                                  # down (chute)
        ("old", "vendeur", "R02C03"),                             # guard
    ],
    "rugbyman": [
        ("old", "rugbyman", "R02C01"), ("old", "rugbyman", "R02C02"),
        ("old", "rugbyman", "R02C03"), ("old", "rugbyman", "R02C04"),
        ("old", "rugbyman", "R02C05"), ("old", "rugbyman", "R02C03"),
        ("old", "rugbyman", "R04C03"), ("old", "rugbyman", "R04C04"),
        ("old", "rugbyman", "R04C05"), ("old", "rugbyman", "R04C02"),
        ("old", "rugbyman", "R04C02"), ("old", "rugbyman", "R02C05"),
    ],
    "rameur": [
        ["C61"], ["C62"],                                        # idle
        ["C63"], ["C64"],                                        # marche
        ["C65"],                                                  # windup
        ("old", "rameur", "R02C05"),                              # impact
        ("old", "rameur", "R02C03"),                               # recover
        ("old", "rameur", "R02C01"),                                # hurt
        ("old", "rameur", "R02C04"),                                # special
        ("old", "marchande", "R01C02"),                            # down
    ],
    "marchande": [
        ("old", "rameur", "R04C01"), ("old", "rameur", "R04C02"),
        ("old", "rameur", "R04C03"), ("old", "rameur", "R04C04"),
        ("old", "rameur", "R02C04"), ("old", "rameur", "R02C05"),
        ("old", "rameur", "R02C03"), ("old", "rameur", "R04C05"),
        ("old", "rameur", "R02C05"), ("old", "marchande", "R01C01"),
    ],
    "kebabier": [
        ["C90"], ["C91"],                                        # idle
        ["C92"], ["C93"],                                        # marche
        ["C96"],                                                  # windup
        ["C94"],                                                  # impact
        ["C95"],                                                  # recover
        ["C92"],                                                  # hurt
        ["C96"],                                                  # special
        ["C97"],                                                  # down
    ],
}


def get_cr(ref):
    if isinstance(ref, (list, tuple)) and len(ref) == 1:
        ref = ref[0]
    if isinstance(ref, tuple) and ref[0] == "rot":
        cr = crop_new(ref[1])
        return np.rot90(cr), _new_cells[ref[1]]
    if isinstance(ref, str):
        return crop_new(ref), _new_cells[ref]
    _, sec, cid = ref
    info = OLD[sec]
    cell = next(c for c in info["cells"] if c["id"] == cid)
    cr = crop_old(sec, cid)
    h, w = bbox(cr)
    return cr, [0, 0, w, h]


if __name__ == "__main__":
    for name, sel in SELECT.items():
        kind = KIND_OF[name]
        n = NSLOT[kind]
        assert len(sel) == n, f"{name}: {len(sel)} slots != {n}"
        frames = []
        for i, ref in enumerate(sel):
            cr, box = get_cr(ref)
            cr = despeckle(cr.copy())
            h, w = bbox(cr)
            feet = FEET_BOSS if kind == "boss" else FEET
            frames.append(place(cr, TARGETS[name], feet, w, h))
            r2 = ref[0] if isinstance(ref, (list, tuple)) and len(ref) == 1 else ref
            tag = r2 if isinstance(r2, str) else "/".join(str(x) for x in r2[1:])
            print(f"  {i:2d} {tag} {h}x{w}")
        quantize_sheet(frames, f"{OUTDIR}/{BMP_NAME[name]}.bmp", 64)
        print(f"{name} -> {BMP_NAME[name]} : {n} frames")
    print("import v10 OK")
