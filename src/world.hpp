#pragma once
// Monde de jeu : entités, projectiles, effets, interface scènes <-> gameplay.

#include "bn_fixed.h"
#include "bn_optional.h"
#include "bn_sprite_ptr.h"
#include "bn_regular_bg_ptr.h"
#include "bn_vector.h"
#include "bn_random.h"
#include "bn_sprite_text_generator.h"

#include "data.hpp"

namespace game
{
constexpr bn::fixed floor_top = 84;
constexpr bn::fixed floor_bottom = 148;
constexpr int arena_left = 24;
constexpr int arena_right = 216;
constexpr int max_attackers = 2;  // escouade : 2 attaquants actifs max

enum class estate : unsigned char
{
    ORBIT, WINDUP, STRIKE, HURT, DOWN, GRABBED, FLYING, DEAD, FLEE
};

enum class pstate : unsigned char
{
    IDLE, WALK, ATK1, ATK2, ATK3, KICK, GRAB, THROW, HURT, DOWN, SPECIAL,
    JUMP, AIRKICK, RUNATK
};

enum class fxkind : unsigned char { SPARK, BLOCKED };

struct entity
{
    ekind kind = ekind::FONCEUR;
    bn::fixed x, y;
    int facing = 1;
    estate state = estate::ORBIT;
    int timer = 0;
    int cooldown = 0;
    int hp = 1;
    bool guard_ready = false;
    int orbit_side = 1;
    bn::optional<bn::sprite_ptr> sprite;
    bn::optional<bn::sprite_ptr> shadow;
};
struct projectile
{
    bn::fixed x, y, vx, vy;
    bool arc = false;   // retombe (plateau)
    int life = 0;
    bn::optional<bn::sprite_ptr> sprite;
};

struct pickup
{
    bn::fixed x, y;
    bool weapon = false;   // planche ramassable au lieu de burger
    bn::optional<bn::sprite_ptr> sprite;
};

struct crate
{
    bn::fixed x, y;
    int hp = 2;
    bn::optional<bn::sprite_ptr> sprite;
};

struct fxe
{
    bn::fixed x, y;
    fxkind kind = fxkind::SPARK;
    int timer = 0;
    bn::optional<bn::sprite_ptr> sprite;
};

enum class wphase : unsigned char { INTRO, WAVES, BOSS_INTRO, BOSS, CLEAR, DEAD };

struct world
{
    int level = 0;
    int score = 0;
    int lives = 3;
    int continues = 2;
    int hero_id = 0;
    bool level_done = false;
    bool player_dead = false;

    bn::optional<bn::regular_bg_ptr> far_bg;
    bn::optional<bn::regular_bg_ptr> near_bg;
    bn::vector<bn::sprite_ptr, 5> fg_sprites;   // couche premier plan (parallaxe)

    pstate pstate_ = pstate::IDLE;
    bn::fixed px = 120, py = 128;
    bn::fixed pz = 0;         // hauteur de saut (pixels)
    bn::fixed pvy = 0;        // vitesse verticale de saut
    bool running = false;     // course (double-tap)
    int last_dir_tap = 0;     // fenêtre double-tap
    int last_dir = 0;
    int air_hit_done = 0;
    int boss_ko_timer = 0;
    int pfacing = 1;
    int php = 90;
    int ptimer = 0;
    int piframe = 0;
    int combo_window = 0;
    int combo_step = 0;
    bn::optional<bn::sprite_ptr> psprite;
    bn::optional<bn::sprite_ptr> pshadow;
    entity* grabbed = nullptr;

    bn::vector<entity, 10> enemies;
    entity boss;
    bn::optional<bn::sprite_ptr> bshadow;
    bool boss_active = false;
    int boss_hit_flash = 0;

    bn::vector<projectile, 6> projectiles;
    bn::vector<fxe, 6> fxs;
    bn::vector<pickup, 4> pickups;

    bool has_weapon = false;   // planche ramassee : coups boostes
    int weapon_uses = 0;
    bn::optional<bn::sprite_ptr> weapon_sprite;

    bn::random rng;
    int frames = 0;
    int cam_x = 0;
    int shake = 0;
    int freeze = 0;

    wphase phase_ = wphase::INTRO;
    int phase_timer = 0;
    int wave_idx = 0;
    int wave_delay = 0;
    int time_left = 0;
    int boss_pattern = 0;
    int boss_ptimer = 0;
    int boss_summoned = 0;
    int boss_special_used = 0;
    int boss_rush_idx = 0;
    int boss_siffl_hits = 0;

    bn::vector<crate, 2> crates;
    int combo_hits = 0;
    int combo_timer = 0;
    bool perfect = true;
    int bonus_pool = 0;
    int difficulty = 1;
    bool two_player = false;
};

void world_start(world& w);
void world_update(world& w, bool& out_level_done, bool& out_player_dead);
void world_draw(world& w);
void world_clear(world& w);
void hud(world& w, bn::sprite_text_generator& tg, bn::vector<bn::sprite_ptr, 64>& out);
}
