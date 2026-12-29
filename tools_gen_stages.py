"""Décors v2 : niveaux inspirés des photos (quais de l'Erdre, marché, rue des commerces).
2 couches par niveau (far/near), 16 couleurs par couche, index 0 = transparent sur near.
Les noms de fichiers restent ceux du moteur (cour/couloir/cantine).
"""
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
    print("stages v2 OK")
