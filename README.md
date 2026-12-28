# Street of Porterie — beat 'em up procédural pour Game Boy Advance

Homebrew GBA écrit en C++ avec le moteur [Butano](https://github.com/GValiente/butano),
jouable sur émulateur (mGBA, RetroArch) et sur consoles portables rétro
(TrimUI Smart Pro via RetroArch/mGBA, etc.).

## Principe du jeu

Vous êtes un justicier de rue affrontant des vagues de voyous **générées
procéduralement** : nombre d'ennemis, points de vie, vitesse, dégâts et côtés
d'apparition varient à chaque vague selon un algorithme déterministe.

- **Croix directionnelle** : se déplacer (x : avancer, y : profondeur de la rue)
- **A** : coup de poing
- **B** : coup de pied (portée plus longue)
- **START** : lancer la partie / recommencer

Chaque vague nettoyée soigne un peu le héros (+15 HP). Le score augmente de
100 par ennemi mis KO. Combat en 2.5D : les coups ne portent que si l'ennemi
est à votre profondeur dans la rue.

## Compiler

Prérequis :

1. [devkitPro](https://devkitpro.org/) avec le paquet `gba-dev`
   (devkitARM + grit + mmutil), variables `DEVKITPRO`/`DEVKITARM` définies.
2. Python 3 avec Pillow (uniquement pour regénérer les assets).
3. Cloner [Butano](https://github.com/GValiente/butano) dans le dossier
   parent : `../butano`.

```bash
make -j8
```

Produit `street_of_porterie.gba` (~150 Ko), ROM valide corrigée par `gbafix`.

## Regénérer les assets

- `tools_gen_assets.py` : sprites du héros et des ennemis (pixel-art 32x32,
  4 poses chacun) + effets sonores (punch, KO, blessé, vague) en `.wav`.
- `tools_gen_street.py` : décor de rue procédural 256x256, palette 16 couleurs
  maîtrisée (l'index 0 est réservé à la transparence).
- Police : `common_fixed_8x8_font` du projet Butano (exemples).

## Structure

- `src/main.cpp` — tout le jeu : machine à états (titre, combat, game over),
  génération procédurale des vagues, IA ennemie, HUD.
- `graphics/` — BMP 16 couleurs + fichiers de configuration grit (`.json`).
- `audio/` — SFX `.wav` convertis par mmutil (backend maxmod).

## Installation sur TrimUI Smart Pro

Copier `street_of_porterie.gba` dans le dossier des ROMs GBA (`roms/gba` selon la
firmware), puis lancer via RetroArch (cœur mGBA ou gpSP).
