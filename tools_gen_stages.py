"""Décors v2 : niveaux inspirés des photos (quais de l'Erdre, marché, rue des commerces).
2 couches par niveau (far/near), 16 couleurs par couche, index 0 = transparent sur near.
Les noms de fichiers restent ceux du moteur (cour/couloir/cantine).
"""
import base64
import io
import json
import os
import random
from PIL import Image, ImageDraw

OUT = os.environ.get("PORTERIE_GRAPHICS", "/workspace/porterie/graphics")
W = H = 256

def make(pal):
    im = Image.new("P", (W, H))
    im.putpalette([v for c in pal for v in c])
    return im, ImageDraw.Draw(im)

def save(im, name, transparent_ok):
    if not transparent_ok:
        px = im.load()
        assert not any(px[x, y] == 0 for y in range(H) for x in range(W)), f"{name}: index 0"
    assert len(im.getcolors()) <= 16, f"{name}: {len(im.getcolors())} couleurs"
    im.save(f"{OUT}/{name}.bmp")
    with open(f"{OUT}/{name}.json", "w") as f:
        json.dump({"type": "regular_bg", "height": H}, f, indent=4)

# ============================================================ sources IA
AI_STAGES = {
    "cour_far": (
        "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"
    ),
    "couloir_far": (
        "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"
        "S/LNnf1/Aa6zgwiAkfyjAAAAAElFTkSuQmCC"
    ),
    "cantine_far": (
        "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"
        "93kAAAAASUVORK5CYII="
    ),
    "cour_near": (
        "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"
    ),
    "couloir_near": (
        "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"
    ),
    "cantine_near": (
        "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"
    ),
}


# ============================================================= NIVEAU 1 : LES QUAIS DE L'ERDRE
def stage_erdtre():
    # ---- far : coucher de soleil sur l'Erdre, berge opposée, pont
    pal = [(255, 0, 255),
           (255, 176, 96),   # 1 ciel orangé bas
           (255, 214, 150),  # 2 ciel pêche
           (140, 170, 220),  # 3 ciel bleu haut
           (255, 240, 190),  # 4 soleil
           (90, 130, 95),    # 5 arbres lointains
           (55, 95, 70),     # 6 arbres proches
           (200, 175, 140),  # 7 maisons lointaines
           (150, 110, 95),   # 8 toits
           (235, 235, 240),  # 9 pont/clarté
           (90, 120, 165),   # 10 rivière claire
           (55, 80, 125),    # 11 rivière foncée
           (255, 200, 120),  # 12 reflet soleil
           (40, 60, 100),    # 12 ombres pont
           (255, 120, 90),   # 4 nuages roses
           (120, 150, 190)]  # nuages bleus
    SKY, SKY2, SKY3, SUN, TF, TN, MAISON, TOIT, PONT, EAU, EAU2, REFLET, OMBRE, NU, NUB = range(1, 16)
    im, d = make(pal)
    R = d.rectangle
    rng = random.Random(11)
    R((0, 0, W, 40), fill=SKY3)
    R((0, 40, W, 72), fill=SKY2)
    R((0, 72, W, 118), fill=SKY)
    for _ in range(5):  # nuages
        x, y = rng.randrange(8, 230), rng.randrange(6, 50)
        R((x, y, x + rng.randint(12, 24), y + 4), fill=NU)
        R((x + 3, y - 2, x + 16, y + 1), fill=NUB)
    R((206, 56, 226, 76), fill=SUN)  # soleil
    R((214, 64, 218, 68), fill=SUN)
    # berge opposée : rangée d'arbres + maisons
    R((0, 108, W, 130), fill=TF)
    for x in range(0, W, 18):
        h = rng.randint(10, 22)
        R((x, 118 - h, x + 12, 122), fill=TN)
        R((x + 2, 108, x + 9, 116), fill=TN)
    bx = 0
    while bx < W:  # maisons lointaines
        bw = rng.randint(30, 52)
        R((bx, 100, bx + bw, 122), fill=MAISON)
        R((bx + 2, 96, bx + bw - 2, 102), fill=TOIT)
        for wx in range(bx + 4, bx + bw - 6, 10):
            R((wx, 104, wx + 5, 109), fill=(255, 232, 180))
        bx += bw
    # pont au fond
    R((40, 86, 96, 92), fill=PONT)
    R((150, 86, 216, 92), fill=PONT)
    R((60, 74, 66, 90), fill=PONT)
    R((186, 74, 192, 90), fill=PONT)
    R((40, 90, 96, 96), fill=OMBRE)
    R((150, 90, 216, 96), fill=OMBRE)
    # église Saint-Joseph : tour, flèche, horloge (ref. photo)
    R((10, 66, 30, 122), fill=MAISON)
    R((12, 60, 28, 66), fill=TOIT)
    R((16, 48, 24, 60), fill=TOIT)
    R((19, 42, 21, 48), fill=TOIT)
    R((19, 38, 21, 42), fill=PONT)          # croix
    R((15, 72, 25, 80), fill=PONT)          # horloge
    R((19, 74, 21, 79), fill=OMBRE)         # aiguilles
    R((18, 108, 22, 122), fill=OMBRE)        # porte
    # manoir de la Chantrerie (ref. photo)
    R((220, 84, 252, 122), fill=MAISON)
    R((218, 78, 254, 86), fill=OMBRE)        # toit gris
    R((224, 92, 230, 100), fill=PONT)
    R((236, 92, 242, 100), fill=PONT)
    R((248, 92, 252, 100), fill=PONT)
    R((232, 106, 240, 122), fill=TOIT)      # porte
    # rivière
    R((0, 122, W, H), fill=EAU)
    for y in range(126, 224, 8):  # ondulation
        for x in range(0, W, 40):
            R((x + ((y // 8) % 2) * 8, y, x + 22, y + 1), fill=EAU2)
    R((204, 122, 228, 210), fill=REFLET)  # reflet du soleil
    R((208, 128, 224, 200), fill=(255, 226, 150))
    # skiffs d'aviron sur l'Erdre (ref. photo, écho au boss Le Rameur)
    for x, y in ((28, 132), (140, 148), (196, 168)):
        R((x, y + 6, x + 24, y + 9), fill=TOIT)      # coque
        R((x + 4, y, x + 8, y + 6), fill=OMBRE)      # rameur 1
        R((x + 13, y, x + 17, y + 6), fill=OMBRE)     # rameur 2
        R((x - 2, y + 4, x + 4, y + 5), fill=EAU2)   # avirons
        R((x + 20, y + 4, x + 26, y + 5), fill=EAU2)
        R((x - 6, y + 9, x + 30, y + 10), fill=EAU2) # sillage
    save(im, "cour_far", False)

    # ---- near : quai, rambardes bois, bancs, bateau amarré
    pal2 = [(255, 0, 255),
            (168, 158, 148),  # 1 pierre du quai
            (140, 132, 124),  # 2 joints
            (196, 186, 176),  # 3 pavé clair
            (110, 80, 55),    # 4 bois
            (150, 112, 72),  # 5 bois clair
            (60, 55, 52),    # 6 ombre
            (90, 110, 130),  # 7 bateau coque
            (220, 225, 230), # 8 mât/blanc
            (230, 170, 70),  # 9 lampion
            (95, 125, 90),   # 10 pot de fleurs vert
            (235, 120, 120), # 11 fleurs
            (180, 175, 170), # 12 lampe
            (250, 240, 190), # 13 lumière
            (105, 98, 92),   # 14 bord pierre
            (152, 144, 136)]  # 15 pavé foncé (contraste faible)
    PIERRE, JOINT, PAVE, BOIS, BOIS2, OMB, COQUE, BLANC, LAMP, PLANTE, FLEUR, LAMP2, LUM, BORD, PAVE2 = range(1, 16)
    im, d = make(pal2)
    R = d.rectangle
    rng = random.Random(21)
    # arbre du quai (ref. photo : chemin bordé d'arbres)
    R((16, 108, 22, 146), fill=BOIS)          # tronc
    R((6, 88, 34, 110), fill=PLANTE)          # feuillage
    R((10, 80, 30, 92), fill=PLANTE)
    R((14, 84, 26, 90), fill=PLANTE)
    # quai (sol) à partir de la rangée 158
    R((0, 158, W, H), fill=PIERRE)
    for y in range(158, H, 8):  # pavés
        for x in range(0, W, 16):
            if (x + y) % 32 == 0:
                R((x + 1, y + 1, x + 14, y + 6), fill=PAVE)
            else:
                R((x + 1, y + 1, x + 14, y + 6), fill=PAVE2)
    R((0, 158, W, 160), fill=BORD)
    R((0, 250, W, 252), fill=OMB)
    # rambardes en bois le long du quai (au-dessus du sol, décor de fond)
    R((0, 146, W, 152), fill=BOIS)
    R((0, 146, W, 147), fill=BOIS2)
    for x in range(4, W, 24):
        R((x, 142, x + 4, 158), fill=BOIS2)
        R((x, 142, x + 1, 158), fill=BOIS)
    # bancs
    for bx in (28, 150):
        R((bx, 138, bx + 36, 143), fill=BOIS2)
        R((bx, 138, bx + 36, 139), fill=BOIS)
        R((bx + 2, 143, bx + 5, 152), fill=OMF2 if False else BOIS)
        R((bx + 31, 143, bx + 34, 152), fill=BOIS)
    # bateau amarré à droite
    R((196, 130, 250, 152), fill=COQUE)
    R((200, 126, 246, 132), fill=BLANC)
    R((218, 92, 221, 130), fill=BLANC)   # mât
    for ly in (100, 112, 124):            # lampions
        R((206, ly, 214, ly + 6), fill=LAMP)
        R((222, ly + 2, 230, ly + 8), fill=LAMP)
    # pots de fleurs
    for px_ in (60, 110):
        R((px_, 148, px_ + 8, 156), fill=PLANTE)
        R((px_ + 1, 144, px_ + 7, 149), fill=FLEUR)
    # lampadaire
    R((124, 100, 128, 146), fill=LAMP2)
    R((116, 94, 136, 100), fill=LAMP2)
    R((120, 96, 132, 98), fill=LUM)
    save(im, "cour_near", True)

# ============================================================= NIVEAU 2 : LE MARCHÉ DU LINOT
def stage_marche():
    # ---- far : mairie/église + maisons + ÉCOLE + place
    pal = [(255, 0, 255),
           (150, 192, 235),  # 1 ciel matinal
           (205, 228, 250),  # 2 ciel clair
           (235, 235, 240),  # 3 nuages
           (205, 190, 165),  # 4 pierre
           (170, 155, 135),  # 5 pierre ombre
           (120, 95, 80),    # 6 toits
           (95, 125, 90),    # 7 arbres
           (60, 90, 65),     # 8 arbres sombres
           (100, 140, 200),  # 9 volets
           (240, 240, 245),  # 10 églité/blanc
           (200, 60, 55),   # 11 bannières rouges
           (240, 200, 80),  # 12 doré
           (150, 150, 158), # 13 gris ardoise
           (255, 246, 214), # 14 soleil mur
           (90, 75, 65)]    # 15 bois
    SKY, SKY2, NU, PIERRE, PIERRE2, TOIT, ARB, ARB2, VOLET, EGL, BAN, DORE, ARDOISE, MUR, WOOD = range(1, 16)
    im, d = make(pal)
    R = d.rectangle
    rng = random.Random(5)
    R((0, 0, W, 58), fill=SKY)
    R((0, 0, W, 24), fill=SKY2)
    for _ in range(5):
        x, y = rng.randrange(10, 220), rng.randrange(4, 30)
        R((x, y, x + rng.randint(14, 26), y + 4), fill=NU)
    # rangée de maisons de ville
    bx = 0
    while bx < W:
        bw = rng.randint(34, 58)
        R((bx, 60, bx + bw, 130), fill=PIERRE)
        R((bx, 56, bx + bw, 62), fill=TOIT)
        for wy in range(66, 122, 16):
            for wx in range(bx + 4, bx + bw - 8, 14):
                R((wx, wy, wx + 9, wy + 9), fill=MUR)
                R((wx, wy, wx + 9, wy + 2), fill=VOLET if rng.random() < 0.5 else ARDOISE)
        R((bx, 128, bx + bw, 130), fill=PIERRE2)
        bx += bw
    R((0, 130, W, H), fill=PIERRE2)   # mur bas de la place
    R((0, 130, W, 133), fill=PIERRE)
    # église/beffroi central à flèche pointue (Saint-Jo, ref. photo)
    R((96, 20, 140, 66), fill=EGL)
    R((106, 10, 130, 24), fill=ARDOISE)     # clocher
    R((110, 4, 126, 10), fill=ARDOISE)      # flèche
    R((114, 0, 122, 4), fill=ARDOISE)        # pointe
    R((100, 66, 136, 70), fill=PIERRE2)
    R((108, 30, 128, 44), fill=MUR)      # horloge
    R((112, 34, 124, 40), fill=ARDOISE)
    # arbres
    for tx in (16, 180, 236):
        R((tx, 92, tx + 22, 130), fill=ARB)
        R((tx + 3, 84, tx + 18, 96), fill=ARB2)
        R((tx + 9, 128, tx + 12, 138), fill=WOOD)
    # bannières de marché
    for fx in range(8, W, 34):
        R((fx, 108, fx + 18, 116), fill=BAN if (fx // 34) % 2 == 0 else DORE)
        R((fx, 116, fx + 18, 118), fill=WOOD)
    # panneau ÉCOLE LE LINOT
    R((150, 118, 214, 132), fill=WOOD)
    R((153, 121, 211, 129), fill=MUR)
    R((180, 124, 184, 130), fill=WOOD)
    save(im, "couloir_far", False)

    # ---- near : étals rayés, caisses de fruits, parasols
    pal2 = [(255, 0, 255),
            (120, 80, 55),    # 1 bois étal
            (160, 115, 70),   # 2 bois clair
            (225, 60, 60),    # 3 store rouge
            (245, 240, 235),  # 4 store blanc
            (70, 62, 55),     # 5 ombre
            (240, 200, 70),   # 6 fruits jaunes
            (215, 95, 60),     # 7 oranges
            (190, 60, 70),    # 8 pommes
            (120, 180, 90),   # 9 légumes verts
            (170, 175, 185),  # 10 caisses
            (205, 200, 195),  # 11 sol clair
            (150, 148, 145),  # 12 sol joints
            (168, 164, 158),  # 13 sol foncé (contraste faible)
            (250, 180, 80),   # 14 pain
            (230, 230, 235)]  # 15 nappe
    BOIS, BOIS2, STO, STOB, OMB, FJ, FO, FP, LEG, CAISSE, SOL, JOINT, SOL2, PAIN, NAPPE = range(1, 16)
    im, d = make(pal2)
    R = d.rectangle
    rng = random.Random(7)
    # sol : place pavée
    R((0, 156, W, H), fill=SOL)
    for y in range(156, H, 10):
        for x in range(0, W, 20):
            if (x + y) % 40 == 0:
                R((x + 1, y + 1, x + 18, y + 8), fill=SOL2)
    for y in range(160, H, 10):
        R((0, y, W, y + 1), fill=JOINT)
    R((0, 156, W, 158), fill=OMB)
    # étals de marché
    for sx in (6, 96, 186):
        # auvent rayé
        for i in range(9):
            col = STO if i % 2 == 0 else STOB
            R((sx + i * 7, 118, sx + i * 7 + 7, 126), fill=col)
        R((sx, 124, sx + 63, 128), fill=OMB)
        # table + nappe
        R((sx + 2, 132, sx + 60, 144), fill=BOIS)
        R((sx + 2, 132, sx + 60, 136), fill=NAPPE)
        # caisses de fruits
        for cx in (sx + 4, sx + 24, sx + 44):
            R((cx, 122, cx + 14, 132), fill=CAISSE)
            kind = rng.choice([FJ, FO, FP, LEG])
            for i in range(3):
                R((cx + 2 + i * 4, 124 + (i % 2), cx + 4 + i * 4, 126 + (i % 2)), fill=kind)
        # pieds
        R((sx + 4, 144, sx + 7, 156), fill=BOIS2)
        R((sx + 56, 144, sx + 59, 156), fill=BOIS2)
    # panneau "BURGERS" posé (teaser du but)
    R((30, 146, 86, 156), fill=NAPPE)
    R((34, 138, 82, 146), fill=BOIS2)
    R((38, 141, 78, 143), fill=STO)
    # cageots au sol
    R((140, 148, 168, 158), fill=CAISSE)
    R((144, 150, 152, 154), fill=LEG)
    R((156, 150, 164, 154), fill=FO)
    # pain
    for bx in (216, 232):
        R((bx, 148, bx + 12, 158), fill=PAIN)
        R((bx + 2, 150, bx + 10, 152), fill=BOIS2)
    save(im, "couloir_near", True)

# ============================================================= NIVEAU 3 : LA RUE DES COMMERCES
def stage_rue():
    # ---- far : façades de boutiques (KEBAB, brasserie UFO, enseignes)
    pal = [(255, 0, 255),
           (150, 175, 205),  # 1 ciel crépuscule
           (105, 120, 165),  # 2 ciel haut
           (230, 220, 190),  # 3 façade beige
           (195, 170, 150),  # 4 façade ombre
           (160, 90, 70),    # 5 brique
           (70, 75, 95),     # 6 devanture sombre
           (255, 210, 80),   # 7 enseigne jaune (UFO)
           (225, 70, 60),    # 8 enseigne rouge (KEBAB)
           (240, 240, 245),  # 9 néons blancs
           (120, 200, 120),  # 10 néon vert
           (90, 80, 75),     # 11 store baissé
           (250, 190, 90),   # 12 lumière vitrine
           (180, 180, 188), # 13 devanture métal
           (255, 140, 60),   # 14 orange néon
           (60, 62, 80)]     # 15 nuit
    SKY, SKY2, FAC, FAC2, BRIQ, DEV, EJA, ERO, NEB, NEG, STORE, LUM, METAL, NEO, NUIT = range(1, 16)
    im, d = make(pal)
    R = d.rectangle
    rng = random.Random(31)
    R((0, 0, W, 44), fill=SKY)
    R((0, 0, W, 18), fill=SKY2)
    for _ in range(4):  # fenêtres immeubles illuminées
        x, y = rng.randrange(10, 230), rng.randrange(4, 24)
        R((x, y, x + 4, y + 3), fill=EJA)
    # immeubles haussmanniens
    bx = 0
    while bx < W:
        bw = rng.randint(46, 70)
        R((bx, 36, bx + bw, 150), fill=FAC if rng.random() < 0.5 else FAC2)
        R((bx, 32, bx + bw, 38), fill=METAL)
        for wy in range(44, 96, 18):
            for wx in range(bx + 5, bx + bw - 10, 16):
                R((wx, wy, wx + 10, wy + 11), fill=SKY2)
                if rng.random() < 0.5:
                    R((wx + 1, wy + 1, wx + 4, wy + 4), fill=LUM)
        R((bx + 2, 96, bx + bw - 2, 150), fill=DEV)  # rez-de-chaussée
        bx += bw
    # fresque de quartier sur une façade (ref. photo)
    R((96, 44, 148, 92), fill=FAC)
    R((104, 52, 122, 66), fill=ERO)
    R((124, 58, 140, 74), fill=NEG)
    R((108, 70, 126, 84), fill=EJA)
    R((128, 48, 138, 56), fill=NEB)
    R((0, 150, W, H), fill=NUIT)     # chaussée au fond
    R((0, 150, W, 154), fill=METAL)  # trottoir opposé
    for x in range(0, W, 36):        # marquage central
        R((x, 190, x + 16, 196), fill=LUM)
    for x in range(6, W, 48):        # reflets de vitrines sur la chaussée
        R((x, 210, x + 20, 212), fill=NEO)
    # enseigne MICROBRASSERIE UFO
    R((12, 100, 88, 116), fill=DEV)
    R((14, 100, 86, 114), fill=EJA)
    R((20, 104, 80, 110), fill=NEB)
    R((16, 116, 84, 118), fill=EJA)                     # halo néon UFO
    # terrasse de la brasserie, côté opposé (ref. photo)
    R((20, 140, 40, 146), fill=LUM)
    R((28, 146, 32, 150), fill=NUIT)
    R((46, 142, 58, 148), fill=LUM)
    R((50, 148, 54, 150), fill=NUIT)
    # TATA BO BUN (enseigne colorée, ref. photo)
    R((92, 98, 138, 114), fill=ERO)
    R((95, 101, 135, 111), fill=NEB)
    R((95, 104, 135, 106), fill=NEG)
    R((99, 107, 131, 109), fill=EJA)
    R((95, 114, 135, 116), fill=NEG)                    # halo néon Tata Bo Bun
    # KEBAB
    R((144, 98, 196, 116), fill=ERO)
    R((148, 102, 192, 112), fill=NEB)
    R((146, 116, 194, 118), fill=ERO)                   # halo néon kebab
    # vitrine du burger (le but !) — enseigne burger
    R((200, 98, 252, 150), fill=METAL)
    R((204, 102, 248, 130), fill=LUM)
    R((214, 108, 238, 120), fill=ERO)      # burger enseigne
    R((222, 112, 230, 116), fill=NEB)
    R((216, 104, 236, 122), fill=DEV)
    # BIBLIOTHÈQUE 1001 PAGES (enseigne à livres, ref. photo)
    R((206, 84, 246, 94), fill=NEG)
    R((209, 87, 243, 91), fill=NEB)
    for bx, bc in ((212, ERO), (218, EJA), (224, ERO), (230, EJA), (236, ERO)):
        R((bx, 88, bx + 3, 91), fill=bc)   # tranches de livres
    save(im, "cantine_far", False)

    # ---- near : trottoir, scooter, panonceaux, feux
    pal2 = [(255, 0, 255),
            (195, 190, 185),  # 1 trottoir
            (165, 160, 156),  # 2 joints
            (140, 138, 140),  # 3 bordures
            (60, 62, 75),     # 4 scooter
            (200, 55, 55),    # 5 scooter rouge
            (235, 235, 240),  # 6 casier vélo
            (255, 230, 120),  # 7 passage piéton
            (85, 85, 95),     # 8 poubelle
            (170, 130, 85),   # 9 sable/pierre
            (100, 100, 110),  # 10 poteau
            (240, 200, 80),   # 11 feu orange
            (90, 160, 90),    # 12 feu vert
            (150, 90, 60),    # 13 brique potelet
            (215, 210, 205),  # 14 caniveau
            (70, 70, 78)]     # 15 ombre
    TROT, JOINT, BORD, SCOOT, SCOOT2, VELO, PIETO, POUB, SABLE, POTEAU, FORANGE, FVERT, BRIQ, CANI, OMB = range(1, 16)
    im, d = make(pal2)
    R = d.rectangle
    rng = random.Random(41)
    R((0, 156, W, H), fill=TROT)
    for y in range(160, H, 12):
        R((0, y, W, y + 1), fill=JOINT)
    for x in range(0, W, 32):
        R((x, 156, x, H), fill=JOINT)
    R((0, 156, W, 159), fill=BORD)
    R((0, 252, W, 254), fill=CANI)
    # passage piéton (petits trottants, éclairés)
    for x in range(24, 240, 24):
        R((x, 200, x + 14, 250), fill=PIETO)
    # scooter garé
    R((30, 130, 74, 152), fill=SCOOT2)
    R((34, 122, 46, 134), fill=SCOOT)
    R((52, 118, 56, 152), fill=SCOOT)
    R((20, 146, 30, 152), fill=OMB)      # roue
    R((70, 146, 80, 152), fill=OMB)
    R((44, 112, 50, 122), fill=SABLE)    # rétro
    # arceaux vélo
    for vx in (120, 136, 152):
        R((vx, 142, vx + 3, 158), fill=VELO)
        R((vx, 142, vx + 3, 143), fill=OMB)
    # poubelle
    R((200, 138, 218, 158), fill=POUB)
    R((198, 136, 220, 140), fill=OMB)
    # potelet + feu
    R((176, 118, 180, 158), fill=POTEAU)
    R((172, 108, 184, 120), fill=OMB)
    R((175, 110, 181, 116), fill=FVERT)
    R((175, 116, 181, 118), fill=FORANGE)
    # potelets brique
    for bx in (96, 216):
        R((bx, 148, bx + 4, 158), fill=BRIQ)
        R((bx - 2, 146, bx + 6, 149), fill=OMB)
    save(im, "cantine_near", True)

if __name__ == "__main__":
    stage_erdtre()
    stage_marche()
    stage_rue()
    # couches IA : remplacent les versions procédurales quand disponibles
    for name, b in AI_STAGES.items():
        im = Image.open(io.BytesIO(base64.b64decode(b)))
        assert im.size == (256, 256), f"{name}: {im.size} != 256x256"
        transparent_ok = name.endswith("_near")
        save(im, name, transparent_ok)
    print("stages v2 OK")
