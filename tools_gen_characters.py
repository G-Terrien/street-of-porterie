"""Sprites v4 de Street of Porterie — pixel art procédural riche, budget 16 couleurs.

Héros : art 48x48 (16 frames) centré dans frames 64x64 ; ennemis 8 frames, boss 6.
Nouveautés v4 (structure et frames inchangées, indices compatibles world.cpp) :
  - contour global automatique (1 px, vers l'intérieur : silhouette identique) ;
  - ombrage cel automatique, source unique venant du haut (3 tons par matériau) ;
  - membres articulés (épaule-coude-poing, hanche-genou-pied) au lieu de blocs ;
  - séparation des parties (bras avant / tête / arme dessinés en calques avec
    liseré de contour là où ils chevauchent le corps) ;
  - visages expressifs (sourcils, œil + reflet, nez, bouche par expression) ;
  - détails vestimentaires (capuche, casquette, rayures rugby, tablier,
    moustache, barbe, chignon, gants de boxe, poches, semelles).
"""
import base64
import io
import json
import os
from collections import Counter
from PIL import Image, ImageDraw

OUTDIR = os.environ.get("PORTERIE_GRAPHICS", "/workspace/porterie/graphics")
GLOBAL_OUTLINE = (16, 13, 20)
WHITE = (245, 245, 245)
EYE = (30, 25, 35)
MOUTH = (60, 40, 40)

def light(base, k=55):
    return tuple(min(c + k, 255) for c in base)

def dark(base, k=45):
    return tuple(max(c - k, 0) for c in base)


class Pen:
    """Peintre pixel : formes, membres épais, calques, contour et cel automatiques."""

    def __init__(self, w, h):
        self.im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.mats = set()          # couleurs « matériaux » éligibles au cel

    # ------------------------------------------------ primitives de base
    def px(self, x, y, col):
        self.d.rectangle((x, y, x, y), fill=tuple(col) + (255,))

    def plain(self, x0, y0, x1, y1, col):
        if x1 < x0:
            x0, x1 = x1, x0
        if y1 < y0:
            y0, y1 = y1, y0
        self.d.rectangle((x0, y0, x1, y1), fill=tuple(col) + (255,))

    def rect(self, x0, y0, x1, y1, col):
        """Rectangle « matériau » : enregistre la couleur pour le cel."""
        self.mats.add(tuple(col))
        self.plain(x0, y0, x1, y1, col)

    def rrect(self, x0, y0, x1, y1, col, r=1):
        """Rectangle aux coins arrondis (r pixels coupés en escalier)."""
        self.rect(x0, y0, x1, y1, col)
        for i in range(r):
            k = r - i
            self.clear(x0 + i, y0 + i)
            self.clear(x1 - i, y0 + i)
            self.clear(x0 + i, y1 - i)
            self.clear(x1 - i, y1 - i)

    def clear(self, x, y):
        self.d.rectangle((x, y, x, y), fill=(0, 0, 0, 0))

    def dither(self, x0, y0, x1, y1, col, step=2):
        c = tuple(col) + (255,)
        for y in range(y0, y1 + 1):
            for x in range(x0 + (y % step), x1 + 1, step):
                self.d.rectangle((x, y, x, y), fill=c)

    def limb(self, pts, w, col):
        """Membre épais : pinceau à coins arrondis suivant une polyligne
        de jointures (extrémités bombées, style référence)."""
        c = tuple(col)
        self.mats.add(c)
        h = max(w // 2, 0)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = max(abs(x1 - x0), abs(y1 - y0)) * 2 + 1
            for i in range(n + 1):
                t = i / n
                x = int(round(x0 + (x1 - x0) * t))
                y = int(round(y0 + (y1 - y0) * t))
                self.plain(x - h, y - h, x - h + w - 1, y - h + w - 1, c)
                if w >= 4:                      # coins arrondis sans trouer dessous
                    for cx, cy in ((x - h, y - h), (x - h + w - 1, y - h),
                                   (x - h, y - h + w - 1), (x - h + w - 1, y - h + w - 1)):
                        if self.im.getpixel((cx, cy))[:3] == c:
                            self.clear(cx, cy)

    def smear(self, x0, y0, x1, y1):
        """Traits de vitesse blancs derrière un coup."""
        for y in range(y0, y1 + 1, 3):
            self.d.rectangle((x0, y, x1, y + 1), fill=WHITE + (255,))

    # ------------------------------------------------ calque avec liseré
    def part(self, draw_fn):
        """Dessine une pièce (bras avant, tête, arme) sur un calque, ajoute un
        liseré de contour là où elle chevauche le corps déjà dessiné."""
        layer = Pen(self.im.width, self.im.height)
        draw_fn(layer)
        layer.finish()
        lp = layer.im.load()
        bp = self.im.load()
        W, H = self.im.size
        for y in range(H):
            for x in range(W):
                if lp[x, y][3] != 0:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < W and 0 <= ny < H and lp[nx, ny][3] > 0:
                        if bp[x, y][3] > 0:
                            bp[x, y] = GLOBAL_OUTLINE + (255,)
                        break
        self.im.alpha_composite(layer.im)

    # --------------------------------------- contour global + cel (finition)
    def finish(self):
        W, H = self.im.size
        px = self.im.load()
        solid = [[px[x, y][3] > 0 for x in range(W)] for y in range(H)]
        # contour intérieur : tout pixel opaque voisin du vide
        for y in range(H):
            for x in range(W):
                if solid[y][x] and px[x, y][:3] != GLOBAL_OUTLINE:
                    if ((x == 0 or not solid[y][x - 1]) or
                            (x == W - 1 or not solid[y][x + 1]) or
                            (y == 0 or not solid[y - 1][x]) or
                            (y == H - 1 or not solid[y + 1][x])):
                        px[x, y] = GLOBAL_OUTLINE + (255,)
        # cel : soleil en haut à gauche — éclairci les bords haut/gauche,
        # assombri les bords bas/droite, coins en ton de base (3 tons max)
        lmap = {c: light(c, 55) for c in self.mats}
        dmap = {c: dark(c, 45) for c in self.mats}
        for y in range(H):
            for x in range(W):
                r, g, b, a = px[x, y]
                if a == 0 or (r, g, b) == GLOBAL_OUTLINE or (r, g, b) not in self.mats:
                    continue
                up_edge = y == 0 or not solid[y - 1][x] or px[x, y - 1][:3] == GLOBAL_OUTLINE
                dn_edge = y == H - 1 or not solid[y + 1][x] or px[x, y + 1][:3] == GLOBAL_OUTLINE
                lf_edge = x == 0 or not solid[y][x - 1] or px[x, y - 1][:3] == GLOBAL_OUTLINE
                rt_edge = x == W - 1 or not solid[y][x + 1] or px[x, y + 1][:3] == GLOBAL_OUTLINE
                lit = up_edge or lf_edge
                shade = dn_edge or rt_edge
                if lit and not shade:
                    px[x, y] = lmap[(r, g, b)] + (255,)
                elif shade and not lit:
                    px[x, y] = dmap[(r, g, b)] + (255,)


def _merge_colors(colors, max_n):
    colors = list(colors)
    while len(colors) > max_n:
        best = None
        for i in range(len(colors)):
            for j in range(i + 1, len(colors)):
                d = sum((a - b) ** 2 for a, b in zip(colors[i], colors[j]))
                if best is None or d < best[0]:
                    best = (d, i, j)
        _, i, j = best
        a, b = colors[i], colors[j]
        colors[i] = tuple((x + y) // 2 for x, y in zip(a, b))
        del colors[j]
    return colors


def finalize(im, path, frame_h=None):
    colors = []
    for c in im.getdata():
        if c[3] > 0 and c[:3] not in colors:
            colors.append(c[:3])
    if len(colors) > 15:
        colors = _merge_colors(colors, 15)
    assert len(colors) <= 15, f"{path}: {len(colors)} couleurs (> 15)"
    assert (255, 0, 255) not in colors, f"{path}: magenta opaque interdit"
    pal = [(255, 0, 255)] + colors
    while len(pal) < 16:
        pal.append((0, 0, 0))
    out = Image.new("P", im.size)
    out.putpalette([v for c in pal for v in c])
    po = out.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = im.getpixel((x, y))
            if a == 0:
                po[x, y] = 0
            elif (r, g, b) in colors:
                po[x, y] = 1 + colors.index((r, g, b))
            else:
                near = min(colors, key=lambda q: sum((u - v) ** 2 for u, v in zip((r, g, b), q)))
                po[x, y] = 1 + colors.index(near)
    out.save(path)
    h = frame_h if frame_h else im.height
    with open(path.replace(".bmp", ".json"), "w") as f:
        json.dump({"type": "sprite", "height": h}, f, indent=4)


def pad64(frames):
    out = []
    for f in frames:
        g = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        g.paste(f, (8, 8))
        out.append(g)
    return out


def despeckle(frame):
    w, h = frame.size
    src = frame.load()
    to_clear = []
    for y in range(h):
        for x in range(w):
            if src[x, y][3] == 0:
                continue
            nb = 0
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3] > 0:
                        nb += 1
            if nb <= 1:
                to_clear.append((x, y))
    for x, y in to_clear:
        src[x, y] = (0, 0, 0, 0)
    if to_clear and getattr(frame, "_despeckle_pass", 0) < 3:
        frame._despeckle_pass = getattr(frame, "_despeckle_pass", 0) + 1
        return despeckle(frame)
    return frame


def sheet(frames, path, frame_h=None):
    frames = [despeckle(f) for f in frames]
    im = Image.new("RGBA", (frames[0].width, frames[0].height * len(frames)))
    for i, f in enumerate(frames):
        im.paste(f, (0, i * f.height))
    finalize(im, path, frame_h)


# ============================================================ tête + visage
def draw_face(p, cx, cy, look, expr="neutral", facing=1):
    """Tête référence : visage 13x11, grands yeux brillants à pupille blanche,
    sourcil, nez, bouche expressive, coiffe détaillée. cy = sommet du visage."""
    hair, skin = look["hair"], look["skin"]
    sh = dark(skin)

    # capuche baissée / capuche / chignon dessinés SOUS le visage
    if look.get("hood_down"):                     # capuche baissée (Newa)
        p.rrect(cx - 8, cy + 8, cx + 8, cy + 15, look["torso"], r=2)
        p.plain(cx - 8, cy + 14, cx + 8, cy + 15, dark(look["torso"]))
    if look.get("hood"):
        p.rrect(cx - 8, cy - 4, cx + 7, cy + 5, look["torso"], r=2)
        p.plain(cx - 8, cy + 5, cx + 7, cy + 6, dark(look["torso"]))
    if look.get("bun"):
        p.rrect(cx - 3, cy - 7, cx + 4, cy - 3, hair, r=2)
        p.rrect(cx - 7, cy - 4, cx + 7, cy + 2, hair, r=2)
        p.plain(cx - 7, cy + 2, cx - 6, cy + 8, hair)
        p.plain(cx + 6, cy + 2, cx + 7, cy + 6, hair)

    # visage 13x11
    p.rrect(cx - 6, cy, cx + 6, cy + 10, skin, r=2)
    p.px(cx + 6, cy + 6, sh)                     # nez
    p.px(cx - 5, cy + 6, sh)                     # oreille
    p.plain(cx - 4, cy + 10, cx + 4, cy + 10, sh)  # ombre du menton

    # sourcil
    if expr in ("angry", "focus"):
        p.px(cx + 1, cy + 3, EYE)
        p.plain(cx + 2, cy + 2, cx + 5, cy + 2, EYE)
    elif expr == "hurt":
        p.plain(cx + 1, cy + 3, cx + 2, cy + 2, EYE)
        p.px(cx + 4, cy + 3, EYE)
    else:
        p.plain(cx + 1, cy + 2, cx + 4, cy + 2, EYE)

    # grand œil brillant (pupille blanche, style référence)
    if expr == "effort":
        p.plain(cx + 2, cy + 5, cx + 4, cy + 5, EYE)   # œil fermé
    else:
        p.plain(cx + 2, cy + 4, cx + 4, cy + 6, EYE)
        p.px(cx + 3, cy + 5, WHITE)
        p.px(cx + 4, cy + 4, WHITE)

    # bouche
    if expr in ("shout", "effort"):
        p.plain(cx + 2, cy + 8, cx + 5, cy + 10, MOUTH)
        p.px(cx + 3, cy + 8, WHITE)
    elif expr == "hurt":
        p.plain(cx + 2, cy + 9, cx + 4, cy + 9, MOUTH)
        p.px(cx + 5, cy + 8, MOUTH)
    elif expr == "grin":
        p.plain(cx + 2, cy + 8, cx + 5, cy + 9, MOUTH)
        p.px(cx + 4, cy + 8, WHITE)
    else:
        p.plain(cx + 3, cy + 9, cx + 5, cy + 9, sh)

    # moustache / barbe
    if look.get("mustache"):
        p.plain(cx + 1, cy + 7, cx + 5, cy + 8, dark(hair))
    if look.get("beard"):
        p.plain(cx - 4, cy + 7, cx + 6, cy + 10, hair)
        p.plain(cx + 3, cy + 9, cx + 5, cy + 9, sh)

    # coiffe
    if look.get("toque"):                                 # toque (Kebabier)
        p.rrect(cx - 6, cy - 9, cx + 5, cy - 2, WHITE, r=1)
        p.plain(cx - 6, cy - 2, cx + 5, cy - 1, (215, 215, 220))
        p.plain(cx - 5, cy - 8, cx + 4, cy - 7, (215, 215, 220))
    elif look.get("hat"):                                   # bonnet
        col = look["hat"]
        p.rrect(cx - 7, cy - 3, cx + 7, cy + 2, col, r=2)
        p.plain(cx - 7, cy + 1, cx + 7, cy + 2, dark(col))
        p.px(cx, cy - 4, WHITE)
    elif look.get("cap"):                                   # casquette
        col = look["cap"]
        p.rrect(cx - 7, cy - 3, cx + 6, cy + 2, col, r=2)
        p.plain(cx + 3, cy + 1, cx + 9, cy + 2, col)        # visière
        p.plain(cx + 3, cy + 1, cx + 9, cy + 1, light(col))
        p.px(cx - 1, cy - 3, light(col))
    elif look.get("hood"):
        col = look["torso"]
        p.rrect(cx - 7, cy - 3, cx + 6, cy + 2, col, r=1)  # capuche posée
        p.plain(cx - 7, cy + 2, cx + 6, cy + 3, dark(col))
        p.px(cx - 2, cy + 9, WHITE)                         # cordons
        p.px(cx + 1, cy + 9, WHITE)
    elif not look.get("bun"):
        p.rrect(cx - 7, cy - 3, cx + 7, cy + 2, hair, r=2)  # cheveux
        p.plain(cx - 7, cy + 2, cx - 6, cy + 4, hair)       # patte
        if look.get("spiky"):
            for i, sx in enumerate(range(cx - 5, cx + 7, 3)):
                ty = max(cy - 5 + (i % 2), 0)
                p.plain(sx, ty, sx, cy - 4, hair)
                p.px(sx, ty, light(hair))

    if look.get("hood_down"):                     # cordons rouges (Newa)
        p.px(cx - 2, cy + 9, (198, 42, 46))
        p.px(cx + 1, cy + 9, (198, 42, 46))
    p.plain(cx - 2, cy + 11, cx + 2, cy + 12, skin)          # cou
    p.plain(cx - 2, cy + 12, cx + 2, cy + 12, sh)


def draw_arm(p, sh, elb, hnd, look, fist=True, big=False):
    """Bras fuselé : deltoïde bombé, biceps, avant-bras plus fin, poing lisible."""
    sleeve = look["skin"] if look.get("skin_top") else look["torso"]
    fore = look["skin"] if look.get("skin_top") else sleeve
    fi = look.get("glove", look["skin"])
    p.limb([sh, sh], 6, sleeve)                         # bombé du deltoïde
    p.limb([sh, elb], 5, sleeve)                        # bras (biceps)
    p.limb([elb, hnd], 4, fore)                          # avant-bras plus fin
    p.px(elb[0], elb[1] + 1, dark(sleeve))              # pli du coude
    bx = (sh[0] + elb[0]) // 2
    by = min(sh[1], elb[1]) - 1
    p.px(bx, by, light(sleeve))                         # reflet du biceps
    if fist:
        r = 3 if big else 2
        p.rrect(hnd[0] - r, hnd[1] - r, hnd[0] + r, hnd[1] + r, fi, r=1)
        p.plain(hnd[0] - r + 1, hnd[1] - r, hnd[0] + r - 1, hnd[1] - r, light(fi))
        p.px(hnd[0] + r - 1, hnd[1] - r + 1, dark(fi))  # phalange
        if look.get("glove_pad"):                     # bande des gants de boxe
            p.plain(hnd[0] - r, hnd[1] + r - 1, hnd[0] + r, hnd[1] + r, look["glove_pad"])
            p.plain(hnd[0] - r, hnd[1] - r + 1, hnd[0] - r + 1, hnd[1] + r - 2,
                    look["glove_pad"])                 # pouce du gant


def draw_leg(p, hip, knee, ank, look, boot_h=4):
    """Jambe fuselée : cuisse large, mollet fin, pied détaillé.
    Le bas du pied = ank.y + boot_h (ligne de base inchangée).
    look["shorts"] : short + mollets nus ; look["barefoot"] : pieds nus orteils."""
    PA = look["pants"]
    p.limb([hip, knee], 6, PA)                          # cuisse
    if look.get("shorts"):
        mid = (knee[0], (knee[1] + ank[1]) // 2)
        p.limb([knee, mid], 4, look["skin"])            # mollet nu
        p.limb([mid, ank], 4, look["skin"])
        fold = dark(look["skin"])
        foot = look["skin"]
    else:
        p.limb([knee, ank], 4, PA)
        fold = dark(PA)
        foot = look["boots"]
    p.px(knee[0], knee[1] + 1, fold)                    # pli du genou
    ax, ay = ank
    if look.get("barefoot"):                            # pied nu + orteils
        p.rrect(ax - 3, ay, ax + 4, ay + boot_h, foot, r=1)
        p.plain(ax + 1, ay + boot_h, ax + 4, ay + boot_h, dark(foot))
        p.px(ax + 3, ay + boot_h - 1, dark(foot))        # orteils
        p.px(ax + 1, ay + boot_h - 1, dark(foot))
        p.px(ax - 3, ay + 1, dark(foot))                 # talon
    else:                                               # bottine : nez + semelle
        p.rrect(ax - 3, ay, ax + 4, ay + boot_h, foot, r=1)
        p.plain(ax + 1, ay, ax + 4, ay + 1, light(foot))
        p.plain(ax - 3, ay + boot_h, ax + 4, ay + boot_h, dark(foot))


# ============================================================ torse
def draw_torso(p, cx, top, bot, w, look):
    """Torse trapézoïdal : épaules larges, taille resserrée (style référence)."""
    skin = look["skin"]
    skin_top = look.get("skin_top", False)
    col = skin if skin_top else look["torso"]
    hw = w // 2
    ww = max(hw - 3, 3)                            # taille bien resserrée
    p.rect(cx - hw, top, cx + hw, top + 5, col)    # carrure (épaules)
    p.rect(cx - hw + 1, top + 6, cx + hw - 1, bot - 4, col)
    p.rect(cx - ww, bot - 3, cx + ww, bot, col)    # taille
    p.px(cx - hw, top, dark(col))                 # épaules tombées
    p.px(cx + hw, top, dark(col))
    p.clear(cx - hw, top + 6)                     # échancrure de taille
    p.clear(cx + hw, top + 6)
    if look.get("camo"):                           # taches de camouflage (Oize)
        for ox, oy in ((cx - 4, bot - 6), (cx + 1, bot - 8), (cx - 1, bot - 3),
                       (cx + 3, bot - 4), (cx - 5, bot - 2)):
            p.px(ox, oy, (35, 70, 40))
            p.px(ox + 1, oy, (120, 150, 80))
    if skin_top:                                   # torse nu (Oize)
        p.plain(cx - hw + 2, top + 2, cx - 1, top + 2, light(skin))   # pecs
        p.plain(cx + 1, top + 2, cx + hw - 2, top + 2, light(skin))
        p.plain(cx - hw + 2, top + 3, cx + hw - 2, top + 3, dark(skin))
        p.plain(cx - hw + 3, top + 4, cx + hw - 3, top + 4, dark(skin))
        p.plain(cx, top + 6, cx, bot - 2, dark(skin))      # ligne des abdos
        for ay2 in range(top + 7, bot - 2, 3):            # carrés d'abdos
            p.px(cx - 2, ay2, dark(skin))
            p.px(cx + 2, ay2 + 1, dark(skin))
        p.px(cx - hw + 2, top + 6, light(skin))            # reflet oblique
    else:
        p.dither(cx - hw + 2, top + 5, cx + hw - 2, bot - 3, light(col), step=3)
        p.plain(cx - hw + 1, top, cx + hw - 1, top + 1, dark(col))   # col
        if look.get("shirt"):                        # tee-shirt sous la veste
            p.plain(cx - 3, top + 1, cx + 3, top + 3, look["shirt"])
        EM = look.get("emblem")
        if EM and look.get("dino"):                # T-rex + crâne (Newa)
            p.plain(cx - 3, top + 3, cx + 2, top + 5, WHITE)
            p.px(cx - 1, top + 4, EM)
            p.px(cx + 1, top + 4, EYE)
            p.plain(cx - 4, top + 7, cx + 2, top + 10, EM)
            p.plain(cx - 3, top + 7, cx, top + 9, light(EM))
            p.px(cx + 3, top + 10, EM)             # queue
            p.plain(cx - 4, top + 11, cx - 2, top + 11, (208, 48, 52))
        elif EM:                                   # emblème simple
            p.plain(cx - 3, top + 4, cx + 3, top + 7, EM)
            p.plain(cx - 2, top + 5, cx - 1, top + 7, light(EM))
        if look.get("stripes"):                    # maillot rugby à bandes
            p.plain(cx - hw + 1, top + 3, cx + hw - 1, top + 4, WHITE)
            p.plain(cx - hw + 1, top + 8, cx + hw - 1, top + 9, WHITE)
        if look.get("vest"):                      # gilet ouvert
            p.plain(cx - hw, top, cx - hw + 2, bot, dark(col))
            p.plain(cx + hw - 2, top, cx + hw, bot, dark(col))
        if look.get("apron"):                     # tablier (à pois pour la Marchande)
            p.plain(cx - 4, top + 4, cx + 4, bot, look["apron"])
            p.plain(cx - 4, top + 4, cx + 4, top + 5, light(look["apron"]))
            p.plain(cx - 4, bot - 1, cx + 4, bot, dark(look["apron"]))
            if look.get("apron_dots"):
                for dx, dy in ((-3, 7), (1, 8), (-1, 11), (2, 6), (-2, 13)):
                    p.px(cx + dx, top + dy, look["apron_dots"])
        if look.get("hem"):                       # liseré à pois (Newa)
            p.plain(cx - hw + 1, bot - 2, cx + hw - 1, bot, (198, 42, 46))
            for hx in range(cx - hw + 2, cx + hw - 2, 4):
                p.px(hx, bot - 1, WHITE)
    p.plain(cx - ww, bot, cx + ww, bot, dark(look["pants"]))  # ceinture


# ============================================================ héros 48x48
HERO_POSES = ["idle1", "idle2", "walk1", "walk2", "walk3", "walk4",
              "p_windup", "p_impact", "p_recover", "p2_impact",
              "finisher", "k_windup", "k_impact", "hurt", "special", "down"]

# jambes : (hanche, genou, cheville) avant / arrière — sol : cheville y=43
LEGS = {
    "stand":  (((28, 30), (28, 37), (28, 43)), ((20, 30), (20, 37), (20, 43))),
    "wide":   (((29, 30), (30, 37), (31, 43)), ((19, 30), (18, 37), (17, 43))),
    "step1":  (((28, 30), (31, 36), (33, 43)), ((20, 30), (17, 36), (15, 43))),
    "step2":  (((27, 30), (28, 37), (29, 43)), ((21, 30), (21, 36), (20, 43))),
    "step3":  (((20, 30), (17, 36), (15, 43)), ((28, 30), (31, 36), (33, 43))),
    "step4":  (((21, 30), (21, 36), (20, 43)), ((27, 30), (28, 37), (29, 43))),
    "lunge":  (((28, 30), (32, 35), (34, 43)), ((20, 30), (16, 36), (12, 43))),
    "passk":  (((22, 30), (21, 37), (21, 43)), ((27, 30), (30, 33), (31, 38))),
}
# bras : (épaule, coude, main) avant / arrière — épaule y=16
ARMS = {
    "guard":  (((29, 16), (31, 21), (30, 17)), ((19, 16), (17, 21), (18, 17))),
    "walkA":  (((29, 16), (31, 21), (30, 26)), ((19, 16), (17, 20), (16, 24))),
    "walkB":  (((29, 16), (27, 21), (26, 25)), ((19, 16), (21, 20), (22, 24))),
    "windup": (((29, 16), (25, 18), (27, 13)), ((19, 16), (21, 21), (22, 25))),
    "up":     (((29, 16), (31, 12), (30, 8)),  ((19, 16), (17, 12), (18, 8))),
    "side":   (((29, 16), (36, 15), (42, 15)), ((19, 16), (12, 15), (6, 15))),
    "low":    (((29, 16), (32, 20), (31, 24)), ((19, 16), (24, 20), (27, 23))),
}


def hero48(look):
    frames = []
    for pose in HERO_POSES:
        p = Pen(48, 48)
        cx, bob, lean = 24, 0, 0
        legs, arm_f, arm_b = "stand", "guard", "guard"
        expr, fist_big, reach, smear = "focus", False, 0, False
        kick = False

        if pose == "idle2":
            bob = 1
        elif pose == "walk1":
            legs, arm_f, arm_b, bob, lean = "step1", "walkB", "walkA", 1, 1
        elif pose == "walk2":
            legs, arm_f, arm_b = "step2", "walkA", "walkB"
        elif pose == "walk3":
            legs, arm_f, arm_b, bob, lean = "step3", "walkA", "walkB", 1, 1
        elif pose == "walk4":
            legs, arm_f, arm_b = "step4", "walkB", "walkA"
        elif pose == "p_windup":
            legs, lean, arm_f, expr = "wide", -2, "windup", "angry"
        elif pose == "p_impact":
            legs, lean, reach, smear, expr = "lunge", 3, 12, True, "effort"
        elif pose == "p_recover":
            legs, lean, reach = "lunge", 1, 10
        elif pose == "p2_impact":
            legs, lean, reach, smear, expr, arm_b = "lunge", 3, 12, True, "effort", "low"
        elif pose == "finisher":
            legs, lean, reach, smear, expr, fist_big = "lunge", 4, 12, True, "effort", True
        elif pose == "k_windup":
            legs, lean, arm_f, arm_b, expr = "passk", -2, "walkB", "walkA", "grin"
        elif pose == "k_impact":
            kick, lean, arm_f, arm_b, expr = True, 2, "walkB", "walkA", "effort"
        elif pose == "hurt":
            legs, lean, arm_f, arm_b, expr = "passk", -3, "up", "up", "hurt"
        elif pose == "special":
            legs, arm_f, arm_b, expr = "wide", "side", "side", "shout"
        elif pose == "down":
            pass

        top = 14 + bob
        cxh = cx + lean

        if pose == "down":                          # à terre, de profil
            skin = look["skin"]
            col = skin if look.get("skin_top") else look["torso"]
            p.rrect(15, 39, 34, 46, col, r=2)                       # torse
            p.limb([(33, 43), (39, 42), (44, 41)], 5, look["pants"])  # jambes
            p.rrect(43, 38, 47, 43, look["boots"], r=1)
            p.limb([(15, 42), (9, 40), (5, 38)], 4, col)             # bras
            p.rrect(3, 36, 7, 40, skin, r=1)                         # main
            p.part(lambda lp: _head_lying(lp, look))
            p.finish()
            frames.append(p.im)
            continue

        # ---- jambes
        if kick:
            draw_leg(p, (22, 30), (21, 37), (21, 43), look)          # appui
            kl = [(27, 30), (33, 27), (38, 24)]                      # jambe tendue
            if look.get("shorts"):
                p.limb([kl[0], kl[1]], 5, look["pants"])
                p.limb([kl[1], kl[2]], 5, look["skin"])
            else:
                p.limb(kl, 5, look["pants"])
            p.rrect(37, 21, 43, 26, look["boots"], r=1)               # pied
            p.plain(37, 25, 43, 26, dark(look["boots"]))
        else:
            front, back = LEGS[legs]
            draw_leg(p, *back, look=look)
            draw_leg(p, *front, look=look)

        # ---- torse
        tw = 22 if look.get("big") else 16
        draw_torso(p, cxh, top, 30, tw, look)

        # ---- bras
        sh_f = (cxh + 5, top + 2)
        sh_b = (cxh - 5, top + 2)
        if pose == "special":
            for s in (-1, 1):
                draw_arm(p, (cxh + s * 5, top + 2),
                         (cxh + s * 13, top + 1), (cxh + s * 19, top + 1), look)
            p.smear(4, top, 8, top + 8)
            p.smear(40, top, 44, top + 8)
        elif reach:
            draw_arm(p, sh_b, (cxh - 8, top + 6), (cxh - 9, top + 10), look)
            p.part(lambda lp: draw_arm(
                lp, sh_f, (cxh + 5 + reach // 2, top + 3),
                (cxh + 5 + reach, top + 3), look, big=fist_big))
            if smear:
                p.smear(cxh + 14, top - 3, cxh + 17, top + 9)
        else:
            f, b = ARMS[arm_f][0], ARMS[arm_b][1]
            draw_arm(p, (sh_b[0], b[0][1] + bob), (b[1][0] + lean, b[1][1] + bob),
                     (b[2][0] + lean, b[2][1] + bob), look)
            p.part(lambda lp: draw_arm(
                lp, (sh_f[0], f[0][1] + bob), (f[1][0] + lean, f[1][1] + bob),
                (f[2][0] + lean, f[2][1] + bob), look))

        # ---- tête
        p.part(lambda lp: draw_face(lp, cxh, top - 11, look, expr))

        p.finish()
        frames.append(p.im)
    return frames


def _head_lying(p, look):
    """Tête de profil pour la pose « à terre »."""
    hair, skin = look["hair"], look["skin"]
    p.rrect(5, 36, 14, 45, skin, r=2)
    p.plain(2, 37, 5, 45, hair)                     # cheveux derrière
    p.rrect(3, 34, 12, 38, hair, r=2)
    p.px(12, 40, EYE)
    p.px(13, 39, WHITE)
    p.plain(12, 43, 14, 43, dark(skin))
    if look.get("hat"):
        p.rrect(2, 33, 12, 37, look["hat"], r=2)
    elif look.get("hood"):
        p.rrect(1, 33, 12, 38, look["torso"], r=2)


# ============================================================ ennemis 48x48
ENEMY_POSES = ["idle", "walk1", "walk2", "walk3", "atk_windup", "atk_impact", "hurt", "down"]

SCOOT_METAL = (95, 95, 105)
CRATE_WOOD = (150, 110, 70)


def _gamin_scooter(p, pose, look, cxh, top, bob):
    """Gamin turbulent sur sa trottinette (ref. histoire du quartier).
    Roues au sol à y=47 : ligne de base inchangée."""
    M = SCOOT_METAL
    # plateau + roues
    p.plain(cxh - 9, 44, cxh + 9, 45, M)
    p.plain(cxh + 8, 41, cxh + 10, 44, M)
    p.rrect(cxh - 7, 45, cxh - 4, 47, GLOBAL_OUTLINE, r=1)
    p.rrect(cxh + 5, 45, cxh + 8, 47, GLOBAL_OUTLINE, r=1)
    p.px(cxh - 6, 46, light(M))
    p.px(cxh + 6, 46, light(M))
    # colonne + guidon
    p.limb([(cxh + 9, 43), (cxh + 8, 20)], 2, M)
    p.plain(cxh + 3, 19, cxh + 12, 20, M)
    p.plain(cxh + 3, 19, cxh + 4, 20, dark(M))
    p.plain(cxh + 11, 19, cxh + 12, 20, dark(M))

    # jambes : sur le plateau (pieds à y=44), coup de pied au sol en poussée
    if pose in ("walk1", "walk3"):
        draw_leg(p, (21, 30), (16, 36), (13, 42), look)      # jambe qui pousse
        draw_leg(p, (26, 30), (28, 34), (26, 40), look)      # pied sur le plateau
    elif pose == "hurt":
        draw_leg(p, (20, 30), (17, 36), (15, 43), look)
        draw_leg(p, (27, 30), (29, 35), (31, 40), look)
    else:
        draw_leg(p, (21, 30), (19, 34), (22, 40), look)
        draw_leg(p, (26, 30), (28, 34), (26, 40), look)

    draw_torso(p, cxh, top, 30, 14, look)

    # bras : mains au guidon, sauf attaque / douleur
    sh_f, sh_b = (cxh + 5, top + 2), (cxh - 5, top + 2)
    if pose == "atk_windup":
        draw_arm(p, sh_b, (cxh + 8, top + 6), (cxh + 6, 21), look)
        p.part(lambda lp: draw_arm(lp, sh_f, (cxh + 1, top + 4),
                                   (cxh + 4, top - 1), look))
    elif pose == "atk_impact":
        draw_arm(p, sh_b, (cxh + 8, top + 6), (cxh + 6, 21), look)
        p.part(lambda lp: draw_arm(lp, sh_f, (cxh + 11, top + 3),
                                   (cxh + 17, top + 3), look))
        p.smear(cxh + 19, top - 1, cxh + 22, top + 8)
    elif pose == "hurt":
        draw_arm(p, sh_b, (cxh - 8, top - 2), (cxh - 9, top - 6), look)
        draw_arm(p, sh_f, (cxh + 8, top - 2), (cxh + 9, top - 6), look)
    else:
        draw_arm(p, sh_b, (cxh - 1, top + 6), (cxh + 5, 21), look)
        p.part(lambda lp: draw_arm(lp, sh_f, (cxh + 9, top + 5),
                                   (cxh + 8, 21), look))


def _vendeur_crate(p, pose, look, cxh, top, bob):
    """Vendeur massif et lent : caisse en bouclier (défenseur)."""
    W = CRATE_WOOD
    sh_f, sh_b = (cxh + 5, top + 2), (cxh - 5, top + 2)
    if pose == "atk_windup":                      # caisse levée au-dessus de la tête
        draw_arm(p, sh_b, (cxh - 3, top - 2), (cxh - 1, top - 5), look)
        draw_arm(p, sh_f, (cxh + 3, top - 2), (cxh + 1, top - 5), look)
        p.part(lambda lp: _crate(lp, cxh - 5, top - 9))
    elif pose == "atk_impact":                    # caisse projetée en avant
        draw_arm(p, sh_b, (cxh - 8, top + 6), (cxh - 9, top + 10), look)
        p.part(lambda lp: (draw_arm(lp, sh_f, (cxh + 10, top + 4),
                                    (cxh + 15, top + 4), look, fist=False),
                           _crate(lp, cxh + 13, top)))
        p.smear(cxh + 24, top + 1, cxh + 27, top + 10)
    elif pose == "hurt":                         # bras levés, caisse au sol
        draw_arm(p, sh_b, (cxh - 8, top - 2), (cxh - 9, top - 6), look)
        draw_arm(p, sh_f, (cxh + 8, top - 2), (cxh + 9, top - 6), look)
        p.part(lambda lp: _crate(lp, cxh + 8, 40))
    else:                                        # garde : caisse tenue devant
        draw_arm(p, sh_b, (cxh - 1, top + 6), (cxh + 1, 26), look)
        draw_arm(p, sh_f, (cxh + 9, top + 5), (cxh + 11, 26), look)
        p.part(lambda lp: _crate(lp, cxh + 1, 23))


def _crate(p, x, y):
    """Caisse en bois 10x8 en (x, y) (coin haut-gauche)."""
    W = CRATE_WOOD
    p.rrect(x, y, x + 9, y + 7, W, r=1)
    p.plain(x + 1, y + 2, x + 8, y + 2, dark(W))
    p.plain(x + 1, y + 5, x + 8, y + 5, dark(W))
    p.px(x + 1, y + 1, light(W))

def enemy48(look):
    frames = []
    for pose in ENEMY_POSES:
        p = Pen(48, 48)
        cx, bob, lean = 24, 0, 0
        legs, arm_f, arm_b = "stand", "guard", "guard"
        expr, reach, smear = "focus", 0, False

        if look.get("leany"):                     # skateur : posture penchée
            lean = -2 if pose == "idle" else (-1 if pose in ("walk1", "walk3") else 1)
        if pose == "walk1":
            legs, arm_f, arm_b, bob = "step1", "walkB", "walkA", 1
        elif pose == "walk2":
            legs, arm_f, arm_b = "step2", "walkA", "walkB"
        elif pose == "walk3":
            legs, arm_f, arm_b, bob = "step3", "walkA", "walkB", 1
        elif pose == "atk_windup":
            legs, lean, arm_f, expr = "wide", -2, "windup", "angry"
        elif pose == "atk_impact":
            legs, lean, reach, smear, expr = "lunge", 3, 13, True, "effort"
        elif pose == "hurt":
            legs, lean, arm_f, arm_b, expr = "passk", -3, "up", "up", "hurt"
        elif pose == "down":
            pass

        top = 14 + bob
        cxh = cx + lean

        if pose == "down":
            skin = look["skin"]
            col = skin if look.get("skin_top") else look["torso"]
            p.rrect(15, 39, 34, 46, col, r=2)
            p.limb([(33, 43), (39, 42), (44, 41)], 5, look["pants"])
            p.rrect(43, 38, 47, 43, look["boots"], r=1)
            p.limb([(15, 42), (9, 40), (5, 38)], 4, col)
            p.rrect(3, 36, 7, 40, skin, r=1)
            if look.get("scooter"):              # trottinette tombée à côté
                p.plain(8, 46, 20, 47, (90, 90, 100))
                p.rrect(6, 44, 9, 47, (40, 40, 48), r=1)
                p.rrect(19, 44, 22, 47, (40, 40, 48), r=1)
                p.plain(8, 43, 22, 44, (90, 90, 100))
            if look.get("crate"):                 # caisse tombée
                p.rrect(36, 40, 46, 46, (150, 110, 70), r=1)
                p.plain(36, 43, 46, 43, dark((150, 110, 70)))
            p.part(lambda lp: _head_lying(lp, look))
            p.finish()
            frames.append(p.im)
            continue

        if look.get("scooter"):                  # gamin : à terre ? non — sur sa trottinette
            _gamin_scooter(p, pose, look, cxh, top, bob)
            p.part(lambda lp: draw_face(lp, cxh, top - 11, look,
                                       {"idle": "focus", "atk_windup": "angry",
                                        "atk_impact": "effort", "hurt": "hurt"}.get(pose, "focus")))
            p.finish()
            frames.append(p.im)
            continue

        front, back = LEGS[legs]
        draw_leg(p, *back, look=look)
        draw_leg(p, *front, look=look)

        tw = 20 if look.get("big") else 14
        draw_torso(p, cxh, top, 30, tw, look)

        sh_f = (cxh + 5, top + 2)
        sh_b = (cxh - 5, top + 2)
        if look.get("crate") and pose != "down":
            _vendeur_crate(p, pose, look, cxh, top, bob)
        elif reach:
            draw_arm(p, sh_b, (cxh - 8, top + 6), (cxh - 9, top + 10), look)
            if look.get("weapon"):                  # batte / caisse
                def _w(lp):
                    draw_arm(lp, sh_f, (cxh + 4 + reach // 2, top + 3),
                             (cxh + 4 + reach, top + 3), look, fist=False)
                    lp.limb([(cxh + 4 + reach, top + 3), (cxh + 9 + reach, top)],
                            3, dark(look.get("emblem", look["torso"])))
                p.part(_w)
            else:
                p.part(lambda lp: draw_arm(
                    lp, sh_f, (cxh + 5 + reach // 2, top + 3),
                    (cxh + 5 + reach, top + 3), look))
            if smear:
                p.smear(cxh + 14, top - 3, cxh + 17, top + 9)
        else:
            f, b = ARMS[arm_f][0], ARMS[arm_b][1]
            draw_arm(p, (sh_b[0], b[0][1] + bob), (b[1][0] + lean, b[1][1] + bob),
                     (b[2][0] + lean, b[2][1] + bob), look)
            if pose == "atk_windup" and look.get("thrower"):
                def _t(lp):                          # boule de papier levée
                    draw_arm(lp, (sh_f[0], f[0][1] + bob),
                             (f[1][0] + lean, f[1][1] + bob),
                             (f[2][0] + lean, f[2][1] + bob), look, fist=False)
                    hx, hy = f[2][0] + lean, f[2][1] + bob
                    lp.rrect(hx - 2, hy - 2, hx + 2, hy + 2, WHITE, r=1)
                    lp.px(hx - 1, hy - 1, (200, 200, 210))
                p.part(_t)
            else:
                p.part(lambda lp: draw_arm(
                    lp, (sh_f[0], f[0][1] + bob), (f[1][0] + lean, f[1][1] + bob),
                    (f[2][0] + lean, f[2][1] + bob), look))

        p.part(lambda lp: draw_face(lp, cxh, top - 11, look, expr))
        p.finish()
        frames.append(p.im)
    return frames


# ============================================================ boss 64x64
BOSS_POSES = ["idle", "walk1", "hurt", "attack", "special", "walk2"]

B_LEGS = {
    "stand": (((36, 40), (36, 49), (36, 57)), ((28, 40), (28, 49), (28, 57))),
    "step1": (((36, 40), (39, 47), (41, 57)), ((28, 40), (25, 47), (23, 57))),
    "step2": (((35, 40), (36, 49), (37, 57)), ((29, 40), (27, 47), (26, 57))),
    "wide":  (((37, 40), (39, 49), (40, 57)), ((27, 40), (25, 49), (24, 57))),
}

def boss64(look):
    frames = []
    for pose in BOSS_POSES:
        p = Pen(64, 64)
        cx, bob, lean = 32, 0, 0
        legs = "stand"
        expr = "angry"
        top = 20 + bob

        if pose == "walk1":
            legs, bob = "step1", 1
        elif pose == "walk2":
            legs = "step2"
        elif pose == "hurt":
            lean, legs, expr = -4, "wide", "hurt"
        elif pose == "attack":
            lean, legs, expr = 4, "wide", "effort"
        elif pose == "special":
            lean, legs, expr = 2, "wide", "shout"
        top = 20 + bob
        cxh = cx + lean

        front, back = B_LEGS[legs]
        for hip, knee, ank in (back, front):
            p.limb([hip, knee], 7, look["pants"])
            p.limb([knee, ank], 6, look["pants"])
            p.rrect(ank[0] - 4, ank[1], ank[0] + 4, ank[1] + 5, look["boots"], r=1)
            p.plain(ank[0] - 4, ank[1] + 5, ank[0] + 4, ank[1] + 5, dark(look["boots"]))

        draw_torso(p, cxh, top, 40, 21, look)

        sh_f = (cxh + 9, top + 3)
        sh_b = (cxh - 9, top + 3)
        if pose == "attack":
            draw_arm(p, sh_b, (cxh - 13, top + 9), (cxh - 12, top + 14), look)
            if look.get("weapon"):
                def _w(lp):
                    draw_arm(lp, sh_f, (cxh + 14, top + 4), (cxh + 19, top + 4), look, fist=False)
                    if look.get("oar"):              # rame : manche + pale
                        lp.limb([(cxh + 17, top + 4), (cxh + 26, top + 2)], 3, (120, 80, 40))
                        lp.rrect(cxh + 24, top - 4, cxh + 27, top + 6, (150, 100, 50), r=1)
                    else:                            # broche : pique + viande en rotation
                        lp.limb([(cxh + 19, top + 4), (cxh + 19, top - 10)], 2, (150, 100, 50))
                        lp.rrect(cxh + 16, top - 10, cxh + 22, top + 2, (170, 100, 60), r=1)
                        lp.plain(cxh + 17, top - 7, cxh + 21, top - 6, (140, 60, 40))
                        lp.plain(cxh + 17, top - 3, cxh + 21, top - 2, (140, 60, 40))
                        lp.px(cxh + 18, top - 8, (220, 160, 90))
                        lp.px(cxh + 19, top, (220, 160, 90))
                p.part(_w)
            else:
                p.part(lambda lp: draw_arm(
                    lp, sh_f, (cxh + 14, top + 4), (cxh + 19, top + 4), look))
            p.smear(cxh + 21, top - 2, cxh + 26, top + 10)
        elif pose == "special":
            for s in (-1, 1):
                draw_arm(p, (cxh + s * 9, top + 3), (cxh + s * 16, top + 2),
                         (cxh + s * 22, top + 2), look)
            p.smear(4, top, 9, top + 10)
            p.smear(54, top, 59, top + 10)
            for ex, ey in ((cxh - 15, top - 5), (cxh + 15, top - 5),
                           (cxh - 16, 44), (cxh + 16, 44)):
                p.plain(ex, ey, ex + 1, ey + 1, WHITE)      # éclat radial
        elif pose == "hurt":
            draw_arm(p, sh_b, (cxh - 13, top - 4), (cxh - 12, top - 8), look)
            draw_arm(p, sh_f, (cxh + 13, top - 4), (cxh + 12, top - 8), look)
        else:
            draw_arm(p, sh_b, (cxh - 13, top + 6), (cxh - 12, top + 12), look)
            p.part(lambda lp: draw_arm(
                lp, sh_f, (cxh + 13, top + 6), (cxh + 12, top + 12), look))

        p.rect(cxh - 2, top - 4, cxh + 2, top - 1, look["skin"])   # cou
        if look.get("whistle"):                  # sifflet de la Marchande
            p.px(cxh - 1, top, dark((240, 230, 180)))
            p.px(cxh - 1, top + 1, dark((240, 230, 180)))
            p.px(cxh, top + 2, (240, 200, 60))
            p.px(cxh, top + 3, (200, 160, 40))
        p.part(lambda lp: draw_face(lp, cxh, top - 14, look, expr))
        p.finish()
        frames.append(p.im)
    return frames


# ============================================================ petits objets
def burger16():
    p = Pen(16, 16)
    bun = (225, 160, 80)
    p.rrect(2, 2, 13, 6, bun, r=2)                       # pain haut
    p.dither(3, 2, 12, 5, light(bun), step=2)
    for sx in (4, 7, 10):                               # sésame
        p.px(sx, 3, (240, 210, 140))
    p.plain(3, 7, 12, 7, (240, 200, 60))                 # fromage
    p.px(4, 8, (240, 200, 60)); p.px(11, 8, (240, 200, 60))
    p.rrect(2, 8, 13, 10, (150, 80, 50), r=1)            # steak
    p.plain(3, 11, 12, 11, (110, 190, 90))               # salade
    p.px(5, 12, (110, 190, 90)); p.px(9, 12, (110, 190, 90))
    p.rrect(2, 12, 13, 14, bun, r=1)                     # pain bas
    p.plain(3, 14, 12, 14, dark(bun))
    p.finish()
    return p.im


def shadow32():
    p = Pen(32, 8)
    for x in range(4, 28):
        for y in range(1, 7):
            dx, dy = x - 16, y - 4
            if (dx * dx) / 144 + (dy * dy) / 9 <= 1:
                p.px(x, y, (35, 30, 40))
    for x in range(4, 28, 2):                            # bord adouci
        for y in (1, 6):
            dx, dy = x - 16, y - 4
            if (dx * dx) / 144 + (dy * dy) / 9 <= 1.6:
                p.px(x, y, (35, 30, 40))
    return p.im


def impact16x3():
    import math
    frames = []
    for i in range(3):
        p = Pen(16, 16)
        r = 3 + i * 2
        for a in range(0, 360, 45 if i < 2 else 22):
            x = 8 + int((r + 1) * math.cos(math.radians(a)))
            y = 8 + int((r + 1) * math.sin(math.radians(a)))
            p.px(x, y, WHITE)
            p.px(8 + int(r * math.cos(math.radians(a)) * 0.5),
                 8 + int(r * math.sin(math.radians(a)) * 0.5),
                 (255, 230, 120))
        if i == 2:
            p.rrect(6, 6, 9, 9, WHITE, r=1)
            p.px(7, 7, (255, 230, 120))
        p.finish()
        frames.append(p.im)
    return frames


def heart8():
    p = Pen(8, 8)
    rows = [".OO..OO.",
            "ORLOOLRO",
            "ORRRRRRO",
            "ORRRRRRO",
            ".ORRRRO.",
            "..ORRO..",
            "...OO..."]
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c == "O":
                p.px(x, y, GLOBAL_OUTLINE)
            elif c == "R":
                p.px(x, y, (210, 40, 50))
            elif c == "L":
                p.px(x, y, (255, 120, 120))
    return p.im


def hpbar8(gold=False):
    p = Pen(8, 8)
    fill = (240, 180, 40) if gold else (210, 40, 50)
    p.rrect(0, 1, 7, 6, fill, r=1)
    p.plain(1, 2, 6, 2, light(fill, 40))
    p.plain(1, 5, 6, 5, dark(fill, 40))
    p.px(6, 2, dark(fill, 60))
    return p.im


def paper16():
    p = Pen(16, 16)
    p.rrect(2, 2, 13, 13, (235, 235, 240), r=1)
    p.plain(2, 2, 12, 2, (250, 250, 252))               # bord plié
    p.plain(12, 2, 13, 4, (200, 200, 210))               # coin replié
    for y in (5, 8, 11):                                # lignes
        p.plain(4, y, 11, y, (170, 175, 190))
    p.plain(2, 13, 13, 13, (190, 190, 200))
    p.finish()
    return p.im


def tray16():
    p = Pen(16, 16)
    tray_col = (150, 160, 175)
    p.rrect(1, 3, 14, 13, tray_col, r=1)
    p.plain(2, 3, 13, 4, light(tray_col, 30))
    p.rrect(3, 6, 7, 8, dark(tray_col, 30), r=1)        # compartiment
    p.rrect(9, 6, 13, 11, dark(tray_col, 30), r=1)
    p.rrect(3, 10, 7, 12, dark(tray_col, 30), r=1)
    p.px(5, 7, light(tray_col, 60))
    p.finish()
    return p.im


# ============================================================ sources IA
# Pipeline validé : une génération IA par pose, convertie en art 48x48
# (pieds sur la ligne 47, palette partagée de 15 couleurs), embarquée en
# base64. Le script reste autonome et textuel ; finalize() applique les
# mêmes contrôles (<= 15 couleurs, index 0 transparent).
AI_FRAMES = {
    "hero2": [
        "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"
        "AElFTkSuQmCC",
        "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"
        "dXgFJAAAAABJRU5ErkJggg==",
        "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"
        "RU5ErkJggg==",
        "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"
        "Qgue/wFrMLPCf1TdWQAAAABJRU5ErkJggg==",
        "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"
        "RU5ErkJggg==",
        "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"
        "WnQAAAAASUVORK5CYII=",
        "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"
        "vULApRIAAAAASUVORK5CYII=",
        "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"
        "TkSuQmCC",
        "iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAYAAABXAvmHAAAEsklEQVR42u2WX2hbZRiHn9MN53osJQdcw0gLbTE2TZGRdYQx"
        "u6Fz0HTQMubGbKeM0d0MRBC80DFGL+zFNtnmhaINY2xLqsFSW1kjlkzoH3A0q0XSJB6JwaaWdIWE2p2wCu7zIjvHpN3EiFAv"
        "znOVnO+c872/9/2973fAxMTExMTExMTExMTExMTExMTExMTExKREpFIf0DRNDN3qJzIURLJX0dp2jJZde6WNErC5lJuX1AnR"
        "e/EdAoPDrKbhwVcZhLq4oRUoScClnkvcDN1hixW2WOG404Nkr9pQAWX/9MbxqTFxM3QHgNU0nNhUwdlDNQh1kTM9p4WmaeJ/"
        "XYFUUuVBLkNlncJqGq79sYInPMfZQzXEwnNMR+/+qwA0TRPT0bukkirVtfaS+0kqpQJv9p5iIZTi6XKFq688h2JTcDTXADD4"
        "0AlAda2dhsoynrW/KD0pYFmWpfGpMfH1yGd0V/5urCXCCe61d9F5tFsqWYCeCZ3HZULTNLHnuIuFUIrKOoXPW91k5jPciaUB"
        "8BxoxGK1GIHoYgDiyw9JJVUAIkNBRnKRvPB9LVhtFaTnVwDIprPEXZ4nVmN8akwUXpcKF9ZaRs/o2v8nT3VyYlMFbocVxaYA"
        "YLFa1gUSHI2iNTQykougJTWOON1G4DoX5e3UN9eTCCeob64vesf8njeKRIxPjYnVK+eKqrRZX3A17iT36/dc7vcj1EUkexWB"
        "wWGOON2cPVSDbWGFRDjBWCzNNydajY2stgruv3CYZ34YID2/QjadxWK1GNYCkEfL+CQNI7WRdRbQq3evvQuGfVhtO8ims/nn"
        "J6/jD3hFda2dVFLFNnmdREFSjQro2W/ZtVfyB7xiNjYNQN8H16isU/i4Ke/34GgUz4FGHM01pOdX8N+YBDAqkZnPUN9cb1TA"
        "0Zxv8JM/FgeuW1CulVkIpfICfstJ/oBXRIaCvCxlAIrepVvztlDo9Q1IS+qEGJ2J/2Uhf8ArAGZj0zgdrqINZ2PTCHWRV6sx"
        "Mjv55YyRPV2EvmGhDfqmsutss5a28iaaOjwAdBx8Db3JU0mVbcM+w6ZfpKDXNyABvNd1WMjxaHEF1o4y/SUA24Z9RRkJjkYB"
        "ePvdVkOQvlFhT+z2jaAlNeRaef1EenT96vNNRdf1JtZj2jbsA2DLWz00VJZxf+SaEYNUGHzn0W5jvN2aCdFW3mTMed0OwdEo"
        "boeVe+1dzMamKR/+FrfDWuRnAK2hETke5cpPvxh2WRu4zuC+FhLhBIpNwWK1rBOqW6epw8Puhe+w2iqIhecY2FqF5A94RWHg"
        "Ql2kqcPD+f4L68Zc31QWyV6F0+EypkBhldaeAf6AV5zvv4CW1Fj+Oe/ryjrF+L19fzVaUgPgiNONHI/S+foerLaKx1otFp4z"
        "BHqXn+L9cx9Jmwvnvj/gFRE1aGRpNQ195VnkG5Pk2l/izKfXkWW5aDb/3cmpi9SbcyQX4eCO/QDcmgkZwi57P6TzaLfkD3hF"
        "31AQ+cakUVUAxaYwsLWK8kfVV2wKTle+Z6QzPaeF/klcOIEAWtuO4WrcmR+FawL/L1hSJ0R8+eG6JBSeSa7GnUV768NGb3Zp"
        "SZ0Ql/v9RUFv5Pd9qfwJjklePcOa9X4AAAAASUVORK5CYII=",
    ],
    "hero1": [
        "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"
        "YII=",
        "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"
        "tTniSwxuuQAAAABJRU5ErkJggg==",
        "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"
        "IsAnWyd/AAAAAElFTkSuQmCC",
        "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"
        "RU5ErkJggg==",
        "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"
        "f1VRVPwXWMbN0iB8uJ4AAAAASUVORK5CYII=",
        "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"
        "RK5CYII=",
        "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"
        "RU5ErkJggg==",
        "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"
        "yh8wNrP/A9CjtPFrVfRlAAAAAElFTkSuQmCC",
        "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"
        "XIAPh2bWlPkf/Gc0vBEyFogAAAAASUVORK5CYII=",
        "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",
    ],
    "enemy_fonceur": [
        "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"
        "1Qf5L0w02s+0jZSEAAAAAElFTkSuQmCC",
        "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"
        "RK5CYII=",
        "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"
        "eNZWLeOeAAAAAElFTkSuQmCC",
    ],
    "enemy_defenseur": [
        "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"
        "3b56yq70fz/Zz0gLjjIVAAAAAElFTkSuQmCC",
        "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"
        "yR7GK9yRAAAAAElFTkSuQmCC",
        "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"
        "rkJggg==",
    ],
    "enemy_lanceur": [
        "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"
        "D/DTpszAFcN9AAAAAElFTkSuQmCC",
        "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"
        "6PIAAAAASUVORK5CYII=",
        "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",
    ],
    "enemy_costaud": [
        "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"
        "YjBeEkptjwkAAAAASUVORK5CYII=",
        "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"
        "xu3RhQAAAABJRU5ErkJggg==",
        "iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAYAAABXAvmHAAAJo0lEQVR4nK1ZbUxTWRp+Lg7SBtZd"
        "8dIKQ0EtmtZukK5809BiaGIczIJojImZYTb7w91N0I0DGRNnXaPZcXRNRv/sbjYZGWNidmZZyYoT"
        "E5kZShDQgRSYqTRj60fbBVousNF2QQme/XE5h9sPoL3wJE1v770993nO+3He814OawCL0UT8ZB2e"
        "OR0o0evgJ+sAAM+cDgDAzKzArcVzYiFptQOcOniIdNq7OTU3jxM1VSjTZqI2TwU1N4+ZWYFrztet"
        "Bc8lIXtmlAqezMwKnCbHQLSbNqJMm4nq7FR2vcMXwqft32JmVuDovWvCOAKyLBC6cYG8eHwXFqOJ"
        "HC3eGUUeAKqzU1Gi18FiNBEAaDzeRNaAbxRkCeB//Wckawo59+Q01nvGUJ2ditLCRVfp8IXQ1ePC"
        "nZM1KNNmYovOgF9yE0yMFEoFT74+0UBCNy4QpYJPWGTCZqXuoC8wEzU3z2afCrg9lYT96W/Y/ben"
        "kvB+88WoQFYqeFKi16HT3h12/kyxiZx92B03r4QtQIkEp4Soa339TmQ8eYS+fif7/ddr/8aJmiq8"
        "e6SBKBU8m+mZWYHrtHdzSgVPTh08RE4dPESUCp6cfdjNxbLUUpAVWNIANuzKR5M2BQDQ1eNCZXke"
        "ADCL9PU72XH9P4agSkvBVrcLtjlxLEW2Bk3aFHT4QgCAXvcYOu3dXLyWkC0AAEr0IrEHI06U6HUw"
        "JwO2OcCcDFSW56G0UMesAQDnbC7mMhajiXxkzkOHL8QSABXR5gpgZNDGshcVEyubvSVHAE2N1AXM"
        "Vit2bMvGNIB8AE8DE3jtCwEQyXf1uPDF63XI1WigJ2YSnBLgnpwGAJyu3S0Z2YkOXwhqbh4jCxOU"
        "o8sjZ2+2cNLnSkXIEkAHoeQbrMbwG7QZaB3yAz4PIzhNMgAAO7Zl47+BCXw38hQdvhBKC5d+Tqe9"
        "m4O9GxajiZRpM5llpPckHMRKBU9ePL6LSPI97gn0uCfYcWZaElw/zcH5tgEAQLk2g42xr2wncjVZ"
        "WO8ZCxu7q8eFT9u/Zb8tRhOxGE3EnCz+VnPzUak4YQscqqvBhu17sUVnQIPViNYhPzLTkhhBKuJA"
        "fS0A4F+tbQAWxf34xIfhrl58ZM5D6eEaNu75tgH0zolu0mnvhibHQGiK7upxYb1nDGXaTPwnORWw"
        "d7P/JRTEmhwD8XocnCbHQOrq9jFCAPATVRa773fvHcD44H1kPHnEMtD5tgHsqiwKWyOk5G88fASv"
        "x8HNeftJsqaQk848hW0OKNNm4uN/fsl4J+RClHRVRREuf3AY5doMPPeO4rl3FD8M9ONlYJSR35/+"
        "JiyVnq7dHZN8X78Tve4xeD0OTqngyYbte7HUimxOhmgBCRIScPmDw1AqeLKvbCcAoL5uD8786p2w"
        "e8YH72Oo67slx5CmVSmxUwcPkfZjNaCfOycX3YuuLbEQdwwoFTxJ1hRySgVPetwT2Pz0FSq2pqC+"
        "bg8A4KveRwgEX6Hlnh0l/rEwotL1gB5Lz9E1IxKV5Xno6nHhnM3FzimCr8LuiTsG9AVmMjJo4zQ5"
        "BlJVUYSfqTJQrs3A5oKKhUAVM03rkB87v3/ACEhFAOEW6PCFcLp2d9hqTdHX72TrR2TqlCWg8XgT"
        "uXrlEqdU8OTaxWYAYsahQUxBg1n5v0kAwNtzoah0GQmpBahAKfkzxSby2fg06MRdvXJJ3kJGg2tz"
        "QQUqtqZg89NXGB+8DwBouWfHc+8o4B0FAORqRCEBvAWoNeI1iEWgEPCz0oOCzjgFJa8vMJOzD0UL"
        "XPc4ojgl7ELUAtT3AaD11jcARIuMBd/gZWCUEY7EX67+CZbKCo5OiFQILfDck9PwehycxWgikeW2"
        "LAHS6jMtnYfVXMyu0TgAwKwRCy337Lh7+ybXeLyJ/P1v19CcrwOtNqllpTVOvNvQuARYjCZCK84/"
        "XvkE44P3xVpnAS8D4mxT/89MS2LiKL7qfcSOry8UZ5HEvz7RQM7ZXHgw4oy7k5GwBQy78tFgNaK+"
        "bg9ab32z6PsrYGTQxr17pIFQ8pHjS4UkghX/IN1C0j7PFp0BAGA1F0fVQGPBxdWWxgJNg6shuioB"
        "1y424/3miwAAXqWGdtNGPBhZzOe8Sg3Drnzs2JYdJujHJz7Y7t0Dr1IjLZ1nQuIJzjURIHUdISD6"
        "vNlqhWNoGELAD16lBj2/HHiVmh1TIUu5U6JIeD9A638pqeVA7xMCfggBP4JTAvQFZnL9Zgsnp40S"
        "iWUF0F3Xk/ufA1j0femsrySEEi/R69B+rAYtB4pQm6eCvsBMZmYFbrUNr2VXYupC+397mQDAz3cX"
        "smCVYiVXas7XoblxsbosLQTQNoBczRHycdEmXJXLHnG6kGNoGIBY3wx39TLC8fh/+7EaNDfWRJXR"
        "1dmpcAwNI/Xohwn1gSKxrAUWOmfQbtqIlgNFAIDSd8SZ7Ot34pzNBffkNBMSaQnamZbWOdKq82jx"
        "TrSl8yS/shidkm1iIojLAjm66A1FaaEOd06KPk3jwOtxcDRO6DlKnNb2ff1OZo3q7FQEpwRcvXJJ"
        "thWWFeCenEboxgUSiNhESEmUFuqg3bQRvEoNpYInI4M2zmy1AgAuDjthmxMbWlSItOKUHsvFknlY"
        "WkwpFTxpP1bDHiqt38+3DYS9BwCiV9rIqpNaAwA+G59m+2E5K3TMGJA2rk7UVIVdo9mEWqDXPYaZ"
        "WSGs9KVCaEyIbjXPyNPvczYXvB4HF7pxgaQe/VDWohYlgDauNmzfS8xWK6qzU9j+VWpyuk/N+EUJ"
        "NJPTYaUBnUkhADIzK3DBKYEgnccDddZCy1EEbS/+5k70Rl+2AACgm3cA+NwPQEK+q0fsLPuJuGOy"
        "AMTrcSw7e9JV+Hk6D0DcmaWl84AH+PJWu2wBMUvbF4/vYlvFe8z8am4+bPtnmxP7lisVZbFqKSkW"
        "LL2q6nRFCzxzOgCdAV+8Fq8Fp4S4t3vLoUSvC3vOmoAOpi8wE6WCj/pocgwEEF8DxTse/V+scda8"
        "mIvcuFDwKjXMVitLd4m8w4rlHoZd+VAqeBJvRbscwgRYjCYS+e6LV6nh9Ti4u7dvJpSr6ew2Hm8i"
        "sarXmVmBq6oogsVokvV2kiKMDDUthRDwL7tArSSABjAdi+7MaAZaruMmS4C+wMwEUEvQ2Us0U0S2"
        "YqTI1WSxRkCuJguzPi/o66pEnxNVC9GOWlo6j7R0HjOzAivQ5CI4JbCP9Dn0WXRBk4OwNBqcEvAc"
        "iyLoPmA1kLpMriYLjqFhOCLijC5ochAVA9RXKVZTaC2FOW8/+cPvP0Ho7S04UF/LWo1y8H8r2zhJ"
        "6hq+uwAAAABJRU5ErkJggg==",
        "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",
    ],
    "boss_delegue": [
        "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"
        "mQAAAABJRU5ErkJggg==",
        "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",
    ],
    "boss_cpe": [
        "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"
        "N8CyjAtRHgAAAABJRU5ErkJggg==",
        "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"
        "gg==",
        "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"
        "zv/P8H9lECr38pI3vQAAAABJRU5ErkJggg==",
        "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"
        "SUVORK5CYII=",
        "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"
        "TiaSn3qJkGAAAAAASUVORK5CYII=",
        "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"
        "F6TqE/y/x78BHcqykuP3LrcAAAAASUVORK5CYII=",
    ],
    "boss_chef": [
        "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"
        "AABJRU5ErkJggg==",
        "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",
    ],
}


AI_NORMALISE = {
    "enemy_costaud": {2},   # walk2 : fond opaque + silhouette ~35% trop petite
    "boss_delegue": {1},     # walk1 : ~24% trop grand par rapport au set
}


def _bbox(im):
    px = im.load()
    w, h = im.size
    rows = [y for y in range(h) if any(px[x, y][3] > 0 for x in range(w))]
    cols = [x for x in range(w) if any(px[x, y][3] > 0 for y in range(h))]
    if not rows:
        return None
    return (cols[0], rows[0], cols[-1], rows[-1])


def _ai_clean(im):
    """Efface un fond opaque parasite (flood-fill depuis les bords de l'art).

    Certains lots IA encadrent le personnage d'un aplat de couleur : cette
    couleur domine, touche les bords de la zone d'art et masque la
    transparence. On la retire uniquement dans la région connectée aux bords.
    """
    px = im.load()
    w, h = im.size
    border = [(x, 0) for x in range(w)] + [(x, h - 1) for x in range(w)] + \
             [(0, y) for y in range(h)] + [(w - 1, y) for y in range(h)]
    opaque = [px[x, y][:3] for x, y in border if px[x, y][3] > 0]
    if not opaque:
        return im
    bg = Counter(opaque).most_common(1)[0][0]
    total = sum(1 for y in range(h) for x in range(w)
                if px[x, y][3] > 0 and px[x, y][:3] == bg)
    if total < 0.25 * w * h:
        return im
    seen = set((x, y) for x, y in border if px[x, y][3] > 0 and px[x, y][:3] == bg)
    stack = list(seen)
    while stack:
        x, y = stack.pop()
        px[x, y] = (0, 0, 0, 0)
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen:
                if px[nx, ny][3] > 0 and px[nx, ny][:3] == bg:
                    seen.add((nx, ny))
                    stack.append((nx, ny))
    return im


def _ai_rescale(im, ref_h, base_bottom):
    """Remet une frame à l'échelle du set, pieds ancrés sur la ligne médiane."""
    bb = _bbox(im)
    if bb is None:
        return im
    bh = bb[3] - bb[1] + 1
    if abs(bh - ref_h) <= max(2, ref_h * 0.06):
        return im
    f = ref_h / bh
    crop = im.crop((bb[0], bb[1], bb[2] + 1, bb[3] + 1))
    scaled = crop.resize((max(1, round(crop.width * f)), ref_h), Image.NEAREST)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    cx = (bb[0] + bb[2]) // 2
    out.paste(scaled, (cx - scaled.width // 2, base_bottom + 1 - scaled.height))
    return out


def _ai_load(name, size):
    """Décode les frames IA, nettoie les fonds, rééchelonne les frames listées."""
    frames = []
    for b in AI_FRAMES[name]:
        im = Image.open(io.BytesIO(base64.b64decode(b))).convert("RGBA")
        assert im.size == (size, size), f"{name}: frame {im.size} != {size}x{size}"
        frames.append(_ai_clean(im))
    targets = AI_NORMALISE.get(name, set())
    if targets:
        refs = []
        for i, fr in enumerate(frames):
            if i in targets:
                continue
            bb = _bbox(fr)
            if bb and bb[3] - bb[1] + 1 >= 30:
                refs.append(bb)
        if refs:
            refs.sort(key=lambda b: b[3] - b[1] + 1)
            ref_h = refs[len(refs) // 2][3] - refs[len(refs) // 2][1] + 1
            bottoms = sorted(b[3] for b in refs)
            base_bottom = bottoms[len(bottoms) // 2]
            for i in sorted(t for t in targets if t < len(frames)):
                frames[i] = _ai_rescale(frames[i], ref_h, base_bottom)
    return frames


def sheet_ai_boss(name, path, frame_h=64):
    """Feuille verticale d'un boss IA : frames 64x64, pas de marge (8,8)."""
    frames = _ai_load(name, 64)
    sheet(frames, path, frame_h)


def sheet_ai_mixed(name, proc_frames, path, frame_h=64):
    """Feuille mixte : frames IA disponibles, repli procédural pour les autres."""
    ai = _ai_load(name, 48) if name in AI_FRAMES else []
    frames = []
    for i, f in enumerate(proc_frames):
        if i < len(ai):
            frames.append(ai[i])
        else:
            frames.append(f)
    sheet(pad64(frames), path, frame_h)


def sheet_ai(name, path, frame_h=64):
    """Feuille verticale construite depuis les frames IA embarquées."""
    sheet(pad64(_ai_load(name, 48)), path, frame_h)


# ============================================================ looks
if __name__ == "__main__":
    os.makedirs(OUTDIR, exist_ok=True)

    # Newa : veste marine à dinosaure (motif vert/rouge), tee-shirt vert,
    #         short beige, pieds nus, bonnet rouge (hero1, ref. planche 30373)
    newa = dict(hair=(139, 90, 43), skin=(244, 205, 168), torso=(30, 42, 74),
                pants=(224, 208, 164), boots=(244, 205, 168), emblem=(72, 176, 82),
                dino=True, hem=True, shorts=True, barefoot=True,
                hood_down=True, shirt=(45, 90, 60))
    # Oize : torse nu, short camo, gants de boxe blancs à bande noire (hero2, ref. 30374)
    oize = dict(hair=(55, 38, 28), skin=(245, 195, 155), torso=(245, 195, 155),
                pants=(70, 115, 65), boots=(245, 195, 155), skin_top=True,
                spiky=True, big=True, camo=True, barefoot=True,
                glove=(240, 238, 230), glove_pad=(40, 40, 45))

    if "hero1" in AI_FRAMES:                       # Newa : 12 poses IA + repli
        sheet_ai_mixed("hero1", hero48(newa), f"{OUTDIR}/hero1.bmp", 64)
    else:
        sheet(pad64(hero48(newa)), f"{OUTDIR}/hero1.bmp", 64)
    if "hero2" in AI_FRAMES:
        sheet_ai("hero2", f"{OUTDIR}/hero2.bmp", 64)
    else:
        sheet(pad64(hero48(oize)), f"{OUTDIR}/hero2.bmp", 64)

    # Ennemis : gamin trottinette / vendeur (caisse) / skateur / rugbyman
    gamin = dict(hair=(60, 45, 35), skin=(240, 200, 160), torso=(230, 120, 60),
                 pants=(70, 90, 160), boots=(240, 240, 240), hood=True, scooter=True)
    vendeur = dict(hair=(120, 90, 60), skin=(220, 170, 130), torso=(160, 120, 90),
                   pants=(80, 70, 65), boots=(60, 50, 45), vest=True, big=True,
                   mustache=True, apron=(205, 200, 185), crate=True)
    skateur = dict(hair=(40, 40, 45), skin=(230, 185, 145), torso=(150, 60, 130),
                   pants=(50, 50, 60), boots=(230, 80, 60), cap=(150, 60, 130),
                   thrower=True, leany=True)
    rugbyman = dict(hair=(200, 160, 60), skin=(200, 150, 110), torso=(120, 130, 140),
                    pants=(20, 20, 30), boots=(20, 20, 30), big=True, spiky=True,
                    stripes=True)

    for look, name in ((gamin, "enemy_fonceur"), (vendeur, "enemy_defenseur"),
                       (skateur, "enemy_lanceur"), (rugbyman, "enemy_costaud")):
        if name in AI_FRAMES:          # ennemis IA + repli procédural au frame près
            sheet_ai_mixed(name, enemy48(look), f"{OUTDIR}/{name}.bmp", 64)
        else:
            sheet(pad64(enemy48(look)), f"{OUTDIR}/{name}.bmp", 64)

    # Boss : Le Rameur / La Marchande / Le Kebabier
    rameur = dict(hair=(50, 40, 35), skin=(220, 170, 125), torso=(180, 130, 60),
                  pants=(60, 55, 50), boots=(40, 35, 30), weapon=True, oar=True,
                  beard=True, emblem=(150, 100, 50))
    marchande = dict(hair=(140, 100, 70), skin=(235, 190, 150), torso=(200, 80, 90),
                    pants=(90, 60, 70), boots=(60, 45, 40), bun=True, whistle=True,
                    apron=(240, 230, 180), apron_dots=(200, 80, 90),
                    emblem=(240, 230, 180))
    kebabier = dict(hair=(35, 30, 30), skin=(210, 160, 115), torso=(70, 70, 80),
                    pants=(50, 45, 40), boots=(50, 45, 40), weapon=True, toque=True,
                    mustache=True, apron=(230, 225, 215), emblem=(190, 70, 60))

    for look, name in ((rameur, "boss_delegue"), (marchande, "boss_cpe"),
                       (kebabier, "boss_chef")):
        if name in AI_FRAMES:            # boss IA (art 64x64, pieds ligne 62)
            sheet_ai_boss(name, f"{OUTDIR}/{name}.bmp", 64)
        else:
            sheet(boss64(look), f"{OUTDIR}/{name}.bmp", 64)

    sheet([burger16()], f"{OUTDIR}/burger.bmp", 16)
    sheet([shadow32()], f"{OUTDIR}/shadow.bmp", 8)
    sheet(impact16x3(), f"{OUTDIR}/impact.bmp", 16)
    sheet([heart8()], f"{OUTDIR}/heart.bmp", 8)
    sheet([hpbar8()], f"{OUTDIR}/hpbar.bmp", 8)
    sheet([hpbar8(gold=True)], f"{OUTDIR}/hpbar_gold.bmp", 8)
    sheet([paper16()], f"{OUTDIR}/paper.bmp", 16)
    sheet([tray16()], f"{OUTDIR}/tray.bmp", 16)
    print("sprites v4 OK")
