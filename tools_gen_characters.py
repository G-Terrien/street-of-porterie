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

    sheet(pad64(hero48(newa)), f"{OUTDIR}/hero1.bmp", 64)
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
