"""Normalisation des sprites de Street of Porterie :
- hiérarchie de tailles (Oize > ennemis massifs > Newa > gamin)
- frames alignées : pieds ligne 55, centrées
- cycle de marche naturel : frames alternées en miroir (contact/passe)
Usage : python3 tools_normalize_sprites.py [dossier_graphics=graphics]
"""
import sys
import os
from PIL import Image

GDIR = sys.argv[1] if len(sys.argv) > 1 else "graphics"

FEET = 55          # ligne de sol (art 64x64)
FEET_BOSS = 62     # les boss sont ancrés plus bas par le moteur
CENTER = 31        # centre horizontal cible

# hauteurs cibles (debout) par personnage
TARGETS = {
    "hero1": 48,          # Newa agile (référence)
    "hero2": 53,          # Oize costaud
    "enemy_fonceur": 43,  # gamin
    "enemy_defenseur": 50,  # vendeur massif
    "enemy_lanceur": 46,  # skateur
    "enemy_costaud": 52,  # rugbyman
    "boss_delegue": 63,
    "boss_cpe": 63,
    "boss_chef": 63,
}

# frames de marche (miroir alterné : [a, b, flip(a), flip(b)])
WALK_FRAMES = {
    "hero1": [2, 3, 4, 5],
    "hero2": [2, 3, 4, 5],
    "enemy_fonceur": [1, 2, 3, 1],
    "enemy_defenseur": [1, 2, 3, 1],
    "enemy_lanceur": [1, 2, 3, 1],
    "enemy_costaud": [1, 2, 3, 1],
}


def frame_bboxes(im, n, h):
    """Boîtes englobantes de chaque frame."""
    out = []
    for i in range(n):
        px = im.crop((0, i * h, h, (i + 1) * h)).load()
        pts = [(x, y) for x in range(h) for y in range(h) if px[x, y] != 0]
        if pts:
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            out.append((min(xs), min(ys), max(xs), max(ys)))
        else:
            out.append(None)
    return out


def rescale_frame(crop, target_h):
    """Redimensionne (hauteur) en préservant la palette, retourne (frame, ratio)."""
    w, h = crop.size
    if h == 0:
        return crop, 1.0
    nw = max(2, round(w * target_h / h))
    im = crop.resize((nw, target_h), Image.NEAREST)
    return im, target_h / h


def process(name, target_h, n, walk, feet=FEET):
    path = os.path.join(GDIR, name + ".bmp")
    im = Image.open(path)
    src = im.copy()
    # palette préservée : on travaille en P avec la même palette
    pal = im.getpalette()
    out = Image.new("P", (64, 64 * n))
    out.putpalette(pal)
    boxes = frame_bboxes(src, n, 64)
    ref_h = target_h
    frames = []
    for i in range(n):
        box = boxes[i]
        g = Image.new("P", (64, 64))
        g.putpalette(pal)
        if box:
            x0, y0, x1, y1 = box
            crop = src.crop((x0, i * 64 + y0, x1 + 1, i * 64 + y1 + 1))
            fh = y1 - y0 + 1
            if fh >= 30:
                ratio = ref_h / fh      # pose debout : hauteur cible
            else:
                ratio = ref_h / 48.0    # pose accroupie/couchée : facteur global
            nw = max(2, round(crop.size[0] * ratio))
            nh = max(2, round(crop.size[1] * ratio))
            crop = crop.resize((nw, nh), Image.NEAREST)
            g.paste(crop, (CENTER - nw // 2, feet - nh + 1))
        frames.append(g)
    # cycle de marche naturel : alternance miroir
    if walk:
        a, b, c, d = walk
        if c is not None and c != a and frames[a] is not None:
            flipped = frames[a].transpose(Image.FLIP_LEFT_RIGHT)
            frames[c] = flipped
        if d is not None and d != b and frames[b] is not None:
            flipped = frames[b].transpose(Image.FLIP_LEFT_RIGHT)
            frames[d] = flipped
    for i in range(n):
        out.paste(frames[i], (0, i * 64))
    out.save(path)
    hs = []
    for i, bx in enumerate(frame_bboxes(out, n, 64)):
        hs.append(bx[3] - bx[1] + 1 if bx else 0)
    print(f"{name}: cible {ref_h}px, hauteurs normalisées {hs}")


if __name__ == "__main__":
    for name, th in TARGETS.items():
        n = 16 if name.startswith("hero") else (8 if name.startswith("enemy") else 6)
        walk = WALK_FRAMES.get(name)
        feet = FEET_BOSS if name.startswith("boss") else FEET
        process(name, th, n, walk, feet)
    print("normalisation OK")
