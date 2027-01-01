# Street of Porterie — beat 'em up GBA professionnel

Homebrew Game Boy Advance en C++ (moteur [Butano](https://github.com/GValiente/butano)),
jouable sur émulateur (mGBA, RetroArch), dans le navigateur via la page EmulatorJS du
dépôt Tools, et sur consoles portables rétro (TrimUI Smart Pro…).

## L'histoire

Envie de burgers ! Newa et Oize traversent le quartier de Porterie (Nantes)
pour aller chercher leurs burgers : les quais de l'Erdre au couchant,
le marché du Linot puis la rue des commerces. Sur le chemin : gamins en
trottinette, vendeurs du marché, skateurs lanceurs de canettes, rugbymen
et trois boss : **Le Rameur**, **La Marchande** et **Le Kebabier** —
avant le boss rush final du **Dernier Service**.

## Contrôles

- **Croix** : déplacement (x : avancer, y : profondeur de la rue)
- **A** : coup de poing (combo ×3, le 3e est un finisher ; **A pendant la
  récupération annule l'animation et enchaîne**)
- **B** : coup de pied (longue portée, met à terre ; **B en l'air :
  coup de pied sauté**)
- **A+B** : coup spécial tournoyant — coûte 10 PV, touche tout autour
- **L** : saut (invulnérable en plein vol, contrôle aérien)
- **Double-tap gauche/droite** : course (×1,7) ; **A en courant :
  attaque épaule**
- **START** : valider / **pause en jeu** / continuer

## Systèmes de jeu (niveau « studio »)

- **Escouades** : 2 attaquants actifs maximum, les autres tournent autour du
  joueur (modèle Streets of Rage 2) ; windups décalés pour ne jamais frapper
  à l'unisson, et difficulté adaptative (les ennemis pressent un joueur
  impeccable, respirent quand il est au fond de sa barre).
- **4 types d'ennemis** : fonceur, défenseur (pare le premier coup), lanceur
  (canettes destructibles d'un coup, garde distance), costaud
  (super-armure, frappes lourdes).
- **Saisie/projection** : un ennemi presque KO attrapé d'un coup de poing est
  projecté et balaie ses collègues.
- **Arme ramassable** : les caisses destructibles lâchent une planche
  (40 %) — 5 coups à dégâts ×3, ou un burger qui soigne.
- **Game feel** : hit stop à l'impact, recul, invincibilité clignotante,
  secousse d'écran, étoiles d'impact, intro de boss animée (barre de vie
  qui se remplit) et « KO ! » à la mort.
- **4 niveaux** : quais de l'Erdre au couchant, marché du Linot, rue des
  commerces crépusculaire, puis « Le Dernier Service » (boss rush) —
  3 couches de parallaxe (lointain, proche, silhouettes de premier plan
  qui défilent devant les personnages), sols texturés, teinte d'ambiance
  par niveau.
- **4 boss** : les trois boss à patterns télégraphiés (charge, sifflet
  sonique, broche double) puis le triple assaut final.
- **Progression** : 3 vies, 2 continues avec compte à rebours, chrono,
  bonus de temps, hi-score en SRAM.
- **2 héros jouables** : Newa (rapide et vif) et Oize (lent et fort :
  plus de PV, +50 % de dégâts, coups plus lents), timings d'attaque par
  héros, ombres portées, vraies poses de chute.
- **Audio** : musiques chiptune DMG (mod2gbt) + thème de boss + jingles
  victoire/défaite, effets sonores maxmod et **voix digitisées** (HYA,
  TCHAK, AAH, GRRR, rire de boss).

## Compiler

Prérequis : [devkitPro](https://devkitpro.org/) (`gba-dev`), Python 3 + Pillow,
et le clone de [Butano](https://github.com/GValiente/butano) dans `../butano`.

```bash
make -j8
```

Produit `street_of_porterie.gba` (~630 Ko).

## Regénérer les assets

- `tools_gen_characters.py` — sprites héros/ennememis/boss 64x64, projectiles,
  étoiles d'impact, cœurs et barres de vie (génération procédurale de repli).
- `tools_gen_stages.py` — niveaux × 2 couches de parallaxe, palettes maîtrisées
  (index 0 réservé à la transparence).
- `tools_gen_music.py` — morceaux MOD 4 canaux (convertis par mod2gbt).
- `tools_gen_sfx.py` — SFX .wav synthétisés.
- `tools_gen_voices_v12.py` — voix digitisées (synthèse carré + bruit).
- `tools_import_v10.py` — import des planches de sprites externes (cellules
  détectées + sélection par slot, replis sur cellules vérifiées).
- `tools_import_bg_v11.py` — import des décors externes (silhouettes de
  premier plan, bandes de sol).
- Police : `common_fixed_8x8_font` (exemples Butano).

## Architecture du code

- `src/data.hpp` — données pures : stats d'ennemis, tables de vagues,
  définitions de niveaux (données séparées de la logique).
- `src/world.hpp/.cpp` — machine à états joueur/ennemis/boss (saut, course,
  combos avec annulation, arme), escouades, projectiles destructibles,
  phases de niveau, boss rush, rendu et HUD.
- `src/main.cpp` — scènes (titre, histoire, sélection, jeu, pause, continue,
  victoire) avec fondus, SRAM.

## Installation sur TrimUI Smart Pro

Copier `street_of_porterie.gba` dans `roms/gba` et lancer via RetroArch (mGBA).
