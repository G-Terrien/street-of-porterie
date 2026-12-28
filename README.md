# Street of Porterie — beat 'em up GBA professionnel

Homebrew Game Boy Advance en C++ (moteur [Butano](https://github.com/GValiente/butano)),
jouable sur émulateur (mGBA, RetroArch), dans le navigateur via la page EmulatorJS du
dépôt Tools, et sur consoles portables rétro (TrimUI Smart Pro…).

## L'histoire

Envie de burgers ! Newa et Oize traversent le quartier de Porterie (Nantes)
pour aller chercher leurs burgers : les quais de l'Erdre au couchant,
le marché du Linot puis la rue des commerces. Sur le chemin : gamins en
trottinette, vendeurs du marché, skateurs lanceurs de canettes, rugbymen
et trois boss : **Le Rameur**, **La Marchande** et **Le Kebabier**.

## Contrôles

- **Croix** : déplacement (x : avancer, y : profondeur de la rue)
- **A** : coup de poing (chaîne en combo ×3, le 3e est un finisher)
- **B** : coup de pied (longue portée, met à terre)
- **A+B** : coup spécial tournoi de sac à burgers — coûte 10 PV, touche tout autour
- **START** : valider / continuer

## Systèmes de jeu (niveau « studio »)

- **Escouades** : 2 attaquants actifs maximum, les autres tournent autour du joueur
  (modèle Streets of Rage 2) ; poursuite télégraphiée avant chaque attaque.
- **4 types d'ennemis** : fonceur, défenseur (pare le premier coup), lanceur
  (projets de papier, garde distance), costaud (super-armure, frappes lourdes).
- **Saisie/projection** : un ennemi presque KO attrapé d'un coup de poing est
  projeté et balaie ses collègues.
- **Game feel** : hit stop à l'impact, recul, invincibilité clignotante,
  secousse d'écran, étoiles d'impact.
- **3 niveaux parallaxe** (cour / couloirs / cantine) à 2 couches défilantes,
  palettes 16 couleurs, caméra à avance monotone façon beat 'em up arcade.
- **3 boss** à patterns télégraphiés et phases (charge, sifflet sonique, plateaux).
- **Progression** : 3 vies, 2 continues avec compte à rebours, hi-score en SRAM.
- **2 héros jouables** : Newa (rapide et vif) et Oize (lent et fort :
  plus de PV, +50 % dégâts), sprites 64x64 à 12 frames d'animation,
  ombres portées et contours propres (rendu façon Final Fight One).
- **Audio** : 3 musiques chiptune DMG (mod2gbt) + thème de boss + jingles
  victoire/défaite, 8 effets sonores maxmod.

## Compiler

Prérequis : [devkitPro](https://devkitpro.org/) (`gba-dev`), Python 3 + Pillow,
et le clone de [Butano](https://github.com/GValiente/butano) dans `../butano`.

```bash
make -j8
```

Produit `street_of_porterie.gba` (~270 Ko).

## Regénérer les assets

- `tools_gen_characters.py` — sprites héros (8 poses), ennemis (6 poses), boss 64x64,
  projectiles, étoiles d'impact, cœurs et barres de vie.
- `tools_gen_stages.py` — 3 niveaux × 2 couches de parallaxe, palettes maîtrisées
  (index 0 réservé à la transparence).
- `tools_gen_music.py` — 6 morceaux MOD 4 canaux (convertis par mod2gbt).
- `tools_gen_sfx.py` — 8 SFX .wav synthétisés.
- Police : `common_fixed_8x8_font` (exemples Butano).

## Architecture du code

- `src/data.hpp` — données pures : stats d'ennemis, tables de vagues, définitions
  de niveaux (données séparées de la logique).
- `src/world.hpp/.cpp` — machine à états joueur/ennemis/boss, escouades,
  projectiles, phases de niveau, rendu et HUD.
- `src/main.cpp` — scènes (titre, sélection, jeu, continue, victoire), SRAM.

## Installation sur TrimUI Smart Pro

Copier `street_of_porterie.gba` dans `roms/gba` et lancer via RetroArch (mGBA).
