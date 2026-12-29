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


def sheet(frames, path, frame_h=None):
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
