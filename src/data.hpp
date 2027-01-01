#pragma once
// Données de jeu de Street of Porterie : types d'ennemis, niveaux, vagues.

#include "bn_fixed.h"
#include "bn_sprite_item.h"
#include "bn_regular_bg_item.h"
#include "bn_dmg_music_item.h"

#include "bn_sprite_items_enemy_fonceur.h"
#include "bn_sprite_items_enemy_defenseur.h"
#include "bn_sprite_items_enemy_lanceur.h"
#include "bn_sprite_items_enemy_costaud.h"
#include "bn_sprite_items_boss_delegue.h"
#include "bn_sprite_items_boss_cpe.h"
#include "bn_sprite_items_boss_chef.h"
#include "bn_regular_bg_items_cour_far.h"
#include "bn_regular_bg_items_cour_near.h"
#include "bn_regular_bg_items_couloir_far.h"
#include "bn_regular_bg_items_couloir_near.h"
#include "bn_regular_bg_items_cantine_far.h"
#include "bn_regular_bg_items_cantine_near.h"
#include "bn_sprite_items_cour_fg.h"
#include "bn_sprite_items_couloir_fg.h"
#include "bn_sprite_items_cantine_fg.h"
#include "bn_dmg_music_items_cour.h"
#include "bn_dmg_music_items_couloir.h"
#include "bn_dmg_music_items_cantine.h"
#include "bn_dmg_music_items_boss.h"
#include "bn_dmg_music_items_win.h"
#include "bn_dmg_music_items_lose.h"

namespace sp = bn::sprite_items;

namespace game
{
constexpr int player_max_hp_h1 = 90;   // Newa : rapide
constexpr int player_max_hp_h2 = 120;  // Oize : costaud
constexpr bn::fixed player_speed_h1 = 1.9;
constexpr bn::fixed player_speed_h2 = 1.4;

enum class ekind : unsigned char
{
    FONCEUR, DEFENSEUR, LANCEUR, COSTAUD,
    BOSS_DELEGUE, BOSS_CPE, BOSS_CHEF
};

struct enemy_def
{
    int hp;
    bn::fixed speed;
    int damage;
    int score;
    const bn::sprite_item* item;
    int frames;      // 6 (ennemi) ou 4 (boss)
    int attack_range;
    int grab_hp;     // seuil de saisissable (0 = jamais)
    bool armor;      // pas de recul sur coup normal
    bool ranged;     // lance des projectiles
    bool is_boss;
};

inline const enemy_def& enemy_def_of(ekind k)
{
    static constexpr enemy_def defs[] = {
        // FONCEUR
        { 4,  1.6, 4,  100,  &sp::enemy_fonceur,   6, 24, 1, false, false, false },
        // DEFENSEUR
        { 6,  1.0, 5,  150,  &sp::enemy_defenseur, 6, 24, 2, false, false, false },
        // LANCEUR
        { 4,  1.1, 3,  150,  &sp::enemy_lanceur,   6, 22, 2, false, true,  false },
        // COSTAUD
        { 9,  0.7, 7,  250,  &sp::enemy_costaud,   6, 26, 3, true,  false, false },
        // BOSS DELEGUE
        { 40, 1.3, 8,  1000, &sp::boss_delegue,   4, 34, 0, true,  false, true  },
        // BOSS CPE
        { 50, 1.4, 7,  1500, &sp::boss_cpe,       4, 34, 0, true,  false, true  },
        // BOSS CHEF
        { 60, 0.9, 8,  2000, &sp::boss_chef,      4, 34, 0, true,  false, true  },
    };
    return defs[int(k)];
}

struct level_def
{
    const bn::regular_bg_item* far_bg;
    const bn::regular_bg_item* near_bg;
    const bn::sprite_item* fg_bg;
    const bn::dmg_music_item* music;
    const char* title;
    const char* subtitle;
    // 4 vagues ; -1 = fin des vagues (boss)
    signed char waves[6][7];  // [vague][slot] : -1 rien, sinon ekind (boss interdits)
    ekind boss;
    const char* boss_name;
    const char* boss_line;
};

inline const level_def& level_def_of(int level_index)
{
    constexpr int def_count = 4;
    if(level_index < 0 || level_index >= def_count)
    {
        level_index = def_count - 1;
    }
    static constexpr level_def defs[] = {
        { // Niveau 1 : la cour
            &bn::regular_bg_items::cour_far, &bn::regular_bg_items::cour_near,
            &bn::sprite_items::cour_fg,
            &bn::dmg_music_items::cour, "NIVEAU 1", "LES QUAIS DE L'ERDRE",
            { { 0, 0, -1, -1, -1, -1, -1 },
              { 0, 0, 0, -1, -1, -1, -1 },
              { 0, 0, 1, -1, -1, -1, -1 },
              { 0, 0, 1, -1, -1, -1, -1 },
              { 0, 1, 1, -1, -1, -1, -1 },
              { 0, 0, 0, 1, -1, -1, -1 } },
            ekind::BOSS_DELEGUE,
            "LE RAMEUR", "CES QUAIS SONT A MOI !" 
        },
        { // Niveau 2 : les couloirs
            &bn::regular_bg_items::couloir_far, &bn::regular_bg_items::couloir_near,
            &bn::sprite_items::couloir_fg,
            &bn::dmg_music_items::couloir, "NIVEAU 2", "LE MARCHE",
            { { 0, 0, 2, -1, -1, -1, -1 },
              { 1, 2, 2, -1, -1, -1, -1 },
              { 0, 0, 3, 2, -1, -1, -1 },
              { 1, 3, 2, -1, -1, -1, -1 },
              { 0, 3, 2, -1, -1, -1, -1 },
              { 1, 3, 2, -1, -1, -1, -1 } },
            ekind::BOSS_CPE,
            "LA MARCHANDE", "PERSONNE PASSE SANS PAYER !" 
        },
        { // Niveau 3 : la cantine
            &bn::regular_bg_items::cantine_far, &bn::regular_bg_items::cantine_near,
            &bn::sprite_items::cantine_fg,
            &bn::dmg_music_items::cantine, "NIVEAU 3", "LA RUE DES COMMERCES",
            { { 2, 2, -1, -1, -1, -1, -1 },
              { 0, 3, -1, -1, -1, -1, -1 },
              { 1, 2, 0, -1, -1, -1, -1 },
              { 3, 2, -1, -1, -1, -1, -1 },
              { 0, 3, 2, -1, -1, -1, -1 },
              { 3, 1, 2, -1, -1, -1, -1 } },
            ekind::BOSS_CHEF,
            "LE KEBABIER", "PAS DE BURGER POUR TOI !" 
        },
        { // Niveau 4 : le dernier service — boss rush, décors réutilisés
            &bn::regular_bg_items::cantine_far, &bn::regular_bg_items::cantine_near,
            &bn::sprite_items::cantine_fg,
            &bn::dmg_music_items::cantine, "NIVEAU 4", "LE DERNIER SERVICE",
            { { 3, 2, 1, 0, -1, -1, -1 },
              { 3, 2, 2, 1, -1, -1, -1 },
              { 3, 3, 2, 1, -1, -1, -1 },
              { 0, 3, 2, -1, -1, -1, -1 },
              { 3, 2, 1, 0, -1, -1, -1 },
              { 3, 3, 2, -1, -1, -1, -1 } },
            ekind::BOSS_CHEF,
            "LES TROIS BOS", "PERSONNE NE PART AVEC UN BURGER !" 
        }
    };
    return defs[level_index];
}

constexpr int level_count = 4;
}
