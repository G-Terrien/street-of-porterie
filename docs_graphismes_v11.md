# Prompt d'externalisation — graphismes restants (v11)

À coller dans l'onglet Work, une génération par image.

---

## 1. Troisième couche de parallaxe (une par niveau)

Dessine un plan de décor de jeu GBA (beat'em up, style Final Fight One),
destiné à la couche de premier plan la plus proche (éléments qui défilent
plus vite que le décor, silhouette sombre car contre-jour).

CONTEXTE : [NIVEAU 1 : quais de l'Erdre au couchant — lampadaires, rambardes
en bois, bancs, amarres de bateau / NIVEAU 2 : marché du Linot — poteaux de
stalles, auvents rayés, étals / NIVEAU 3 : rue des commerces de nuit —
lampadaires modernes, arceaux de vélo, poubelles, auvents de kebab].

CONTRAINTES :
- Image 256 x 64 pixels, pixel art propre, palette 15 couleurs maximum.
- Fond 100 % transparent : éléments isolés en silhouette (teinte sombre
  unie avec léger liseré), ESPACÉS pour laisser voir le jeu entre eux
  (occuper environ 30 % de la largeur, jamais de bande pleine).
- Bas des éléments aligné sur le bord inférieur de l'image.
- Aucun texte, aucune signature.

## 2. Bande de sol (une par niveau)

Dessine une texture de sol de rue pour jeu GBA vue de face légèrement
plongée, 256 x 48 pixels, motif TUILEable horizontalement sans couture
visible : [pavés antiques beige-gris pour les quais / dalles béton claires
pour le marché / asphalte sombre avec marquages jaunes pour la rue].
Palette 15 couleurs maximum, liseré supérieur plus clair (rétro-éclairage),
une « ligne des pieds » lisible. Aucun texte.

## 3. Voix digitisées (à générer comme sons, pas images)

Génère des cris de combat courts (0,2 - 0,4 s), style arcade 16 bits
échantillonné 8 kHz mono : "HYA !" (coup de poing), "TCHAK !" (coup de
pied), "AAH !" (touché), "GRRR" (windup ennemi), rire grave de boss.
Fichiers WAV 8 kHz 8 bits mono.
