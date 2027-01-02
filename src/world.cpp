#include "world.hpp"

#include "bn_keypad.h"
#include "bn_string.h"
#include "bn_sprite_tiles_ptr.h"
#include "bn_math.h"
#include "bn_sprite_items_hero1.h"
#include "bn_sprite_items_hero2.h"
#include "bn_sprite_items_paper.h"
#include "bn_sprite_items_tray.h"
#include "bn_sprite_items_impact.h"
#include "bn_sprite_items_shadow.h"
#include "bn_sprite_items_burger.h"
#include "bn_sprite_items_crate.h"
#include "bn_bg_palettes.h"
#include "bn_sprite_items_heart.h"
#include "bn_sprite_items_hpbar.h"
#include "bn_sprite_items_hpbar_gold.h"
#include "bn_sound_items.h"
#include "bn_dmg_music.h"
#include "bn_dmg_music_items_cour.h"
#include "bn_dmg_music_items_couloir.h"
#include "bn_dmg_music_items_cantine.h"
#include "bn_dmg_music_items_boss.h"
#include "bn_dmg_music_items_win.h"
#include "bn_dmg_music_items_lose.h"

namespace game
{
namespace
{
int hero_max_hp(const world& w)
{
    return w.hero_id ? player_max_hp_h2 : player_max_hp_h1;
}

bn::fixed hero_speed(const world& w)
{
    return w.hero_id ? player_speed_h2 : player_speed_h1;
}

int hero_dmg(const world& w, int base)
{
    return w.hero_id ? (base * 3 + 1) / 2 : base;
}

const bn::sprite_item& hero_item(const world& w)
{
    return w.hero_id ? bn::sprite_items::hero2 : bn::sprite_items::hero1;
}

// timings d'attaque par héros : Newa rapide, Oize lourd
int atk_duration(const world& w, pstate s)
{
    bool heavy = w.hero_id != 0;
    switch(s)
    {
    case pstate::ATK1:
    case pstate::ATK2: return heavy ? 18 : 12;
    case pstate::ATK3: return heavy ? 24 : 16;
    case pstate::KICK: return heavy ? 24 : 18;
    default: return heavy ? 30 : 24;   // SPECIAL
    }
}

int atk_hit_at(const world& w, pstate s)
{
    bool heavy = w.hero_id != 0;
    switch(s)
    {
    case pstate::ATK1:
    case pstate::ATK2: return heavy ? 12 : 8;
    case pstate::ATK3: return heavy ? 16 : 11;
    case pstate::KICK: return heavy ? 16 : 11;
    default: return heavy ? 20 : 16;   // SPECIAL
    }
}

void set_frame(bn::optional<bn::sprite_ptr>& spr, const bn::sprite_item& item, int frame)
{
    if(spr)
    {
        spr->set_tiles(item.tiles_item().create_tiles(frame));
    }
}

void spawn_fx(world& w, bn::fixed x, bn::fixed y)
{
    if(w.fxs.full())
    {
        return;
    }
    fxe f;
    f.x = x;
    f.y = y;
    f.timer = 12;
    f.sprite = bn::sprite_items::impact.create_sprite(0, 0, 1);
    w.fxs.push_back(f);
}

void spawn_wave(world& w)
{
    const level_def& lv = level_def_of(w.level);
    const signed char* wave = lv.waves[w.wave_idx];
    for(int i = 0; i < 7 && wave[i] >= 0; ++i)
    {
        entity e;
        e.kind = ekind(wave[i]);
        const enemy_def& d = enemy_def_of(e.kind);
        e.hp = d.hp + w.level;
        bool from_left = w.rng.get_int(2) == 0;
        e.x = from_left ? w.cam_x - 30 - w.rng.get_int(40)
                        : w.cam_x + 270 + w.rng.get_int(40);
        e.y = floor_top + w.rng.get_int(int(floor_bottom - floor_top) + 1);
        e.facing = from_left ? 1 : -1;
        e.orbit_side = w.rng.get_int(2) ? 1 : -1;
        e.guard_ready = (e.kind == ekind::DEFENSEUR);
        e.sprite = d.item->create_sprite(0, 0, 0);
        w.enemies.push_back(e);
    }
    if(w.wave_idx % 2 == 1 && w.wave_idx < 5 && ! w.crates.full())
    {
        crate c;
        c.x = w.cam_x + 220 + w.rng.get_int(30);
        c.y = floor_top + 20 + w.rng.get_int(30);
        c.sprite = bn::sprite_items::crate.create_sprite(0, 0);
        w.crates.push_back(c);
    }
    bn::sound_items::sfx_wave.play_optional();
    ++w.wave_idx;
}

bool all_dead(const world& w)
{
    for(const entity& e : w.enemies)
    {
        if(e.state != estate::DEAD)
        {
            return false;
        }
    }
    return true;
}

void kill_entity(world& w, entity& e, const enemy_def& d)
{
    if(e.state == estate::DEAD)
    {
        return;
    }
    e.state = estate::DEAD;
    e.timer = 36;
    w.score += d.score;
    bn::sound_items::sfx_ko.play_optional();
    spawn_fx(w, e.x, e.y - 16);
    if(! w.pickups.full() &&
       w.rng.get_int(100) < 22 + w.level * 8 +
       (w.difficulty == 0 ? 8 : (w.difficulty == 2 ? -4 : 0)))
    {
        pickup pk;
        pk.x = e.x;
        pk.y = e.y;
        pk.sprite = bn::sprite_items::burger.create_sprite(0, 0);
        w.pickups.push_back(pk);
    }
}

void damage_enemy(world& w, entity& e, int dmg, int dir, bool knockdown)
{
    if(e.state == estate::DEAD || e.state == estate::GRABBED || e.state == estate::FLYING)
    {
        return;
    }
    const enemy_def& d = enemy_def_of(e.kind);

    if(e.guard_ready)
    {
        e.guard_ready = false;
        bn::sound_items::sfx_block.play_optional();
        spawn_fx(w, e.x - dir * 10, e.y - 18);
        if(e.state != estate::DEAD && w.rng.get_int(100) < 55)
        {
            e.state = estate::WINDUP;   // contre du defenseur : punit le spam
            e.timer = 30;
        }
        return;
    }

    e.hp -= dmg;
    w.freeze = 2;
    bn::sound_items::sfx_hurt.play_optional();
    spawn_fx(w, e.x + dir * 8, e.y - 20);

    if(e.hp <= 0)
    {
        kill_entity(w, e, d);
        return;
    }

    if(d.armor && ! knockdown)
    {
        return;
    }

    e.x += dir * 12;
    e.state = knockdown ? estate::DOWN : estate::HURT;
    e.timer = knockdown ? 40 : 14;
}

void damage_boss(world& w, int dmg)
{
    if(! w.boss_active || w.boss.state == estate::DEAD)
    {
        return;
    }
    w.boss.hp -= dmg;
    w.freeze = 2;
    w.boss_hit_flash = 8;
    bn::sound_items::sfx_hurt.play_optional();
    spawn_fx(w, w.boss.x, w.boss.y - 34);
    if(w.boss.hp <= 0)
    {
        w.boss.state = estate::DEAD;
        w.boss.timer = 60;
        w.score += enemy_def_of(w.boss.kind).score;
        bn::sound_items::sfx_ko.play_optional();
    }
}

int count_attackers(const world& w)
{
    int n = 0;
    for(const entity& e : w.enemies)
    {
        if(e.state == estate::WINDUP || e.state == estate::STRIKE)
        {
            ++n;
        }
    }
    return n;
}

int scaled_dmg(const world& w, int dmg)
{
    if(w.difficulty == 0)
    {
        return dmg * 3 / 4;
    }
    if(w.difficulty == 2)
    {
        return dmg * 5 / 4;
    }
    return dmg;
}

void hurt_player(world& w, int dmg, int dir, bool knockdown)
{
    if(w.piframe > 0 || w.pstate_ == pstate::DOWN || w.player_dead ||
       w.pz > 14)   // invulnérable en plein saut
    {
        return;
    }
    w.php -= dmg;
    w.perfect = false;
    w.shake = bn::max(w.shake, 6);
    bn::sound_items::sfx_hurt.play_optional();
    bn::sound_items::sfx_voice_hurt.play_optional();
    spawn_fx(w, w.px, w.py - 20);
    w.px -= dir * 14;
    if(w.php <= 0)
    {
        w.php = 0;
        w.pstate_ = pstate::DOWN;
        w.ptimer = 60;
        w.player_dead = true;
        bn::dmg_music::stop();
        bn::dmg_music::play(bn::dmg_music_items::lose, 1, false);
        return;
    }
    w.pstate_ = knockdown ? pstate::DOWN : pstate::HURT;
    w.ptimer = knockdown ? 44 : 22;
    w.piframe = 50;
}

// -------------------------------------------------------------- projectiles
void spawn_projectile(world& w, bn::fixed x, bn::fixed y, bn::fixed vx, bn::fixed vy,
                       bool tray)
{
    if(w.projectiles.full())
    {
        return;
    }
    projectile p;
    p.x = x;
    p.y = y;
    p.vx = vx;
    p.vy = vy;
    p.life = 200;
    p.arc = tray;
    p.sprite = tray ? bn::sprite_items::tray.create_sprite(0, 0)
                    : bn::sprite_items::paper.create_sprite(0, 0);
    w.projectiles.push_back(p);
}

void projectiles_update(world& w)
{
    for(projectile& p : w.projectiles)
    {
        p.x += p.vx;
        p.y += p.vy;
        if(p.arc)
        {
            p.vy += bn::fixed(0.15);  // gravité du plateau
        }
        --p.life;
        if(p.life <= 0 && p.sprite)
        {
            p.sprite.reset();
        }
    }
    // collisions avec le joueur
    for(projectile& p : w.projectiles)
    {
        if(! p.sprite)
        {
            continue;
        }
        if(bn::abs(p.x - w.px) < 12 && bn::abs(p.y - (w.py - 18)) < 16)
        {
            hurt_player(w, scaled_dmg(w, 2 + w.level), p.vx < 0 ? 1 : -1, false);
            p.sprite.reset();
        }
    }
}

// -------------------------------------------------------------------- joueur
bool player_resolve_hit(world& w, int range, int dmg, bool knockdown, bool both_sides)
{
    bool any_hit = false;

    for(entity& e : w.enemies)
    {
        if(e.state == estate::DEAD || e.state == estate::GRABBED ||
           e.state == estate::FLYING)
        {
            continue;
        }
        bn::fixed dx = (e.x - w.px) * w.pfacing;
        bn::fixed dy = bn::abs(e.y - w.py);
        bool in_arc = both_sides ? bn::abs(e.x - w.px) < range
                                 : (dx >= -4 && dx <= range);
        if(in_arc && dy < 14)
        {
            const enemy_def& d = enemy_def_of(e.kind);
            // saisie : ennemi presque KO + coup de poing => projection
            if(! both_sides && ! knockdown && e.hp <= d.grab_hp &&
               e.state != estate::DOWN)
            {
                e.state = estate::GRABBED;
                e.timer = 22;
                w.grabbed = &e;
                w.pstate_ = pstate::GRAB;
                w.ptimer = 22;
                any_hit = true;
                bn::sound_items::sfx_punch.play_optional();
                break;
            }
            damage_enemy(w, e, dmg, w.pfacing, knockdown);
            any_hit = true;
        }
    }

    // boss
    if(w.boss_active && w.boss.state != estate::DEAD)
    {
        bn::fixed dx = (w.boss.x - w.px) * w.pfacing;
        bn::fixed dy = bn::abs(w.boss.y - w.py);
        bool in_arc = both_sides ? bn::abs(w.boss.x - w.px) < range + 8
                                 : (dx >= -8 && dx <= range + 8);
        if(in_arc && dy < 18)
        {
            damage_boss(w, dmg);
            any_hit = true;
        }
    }

    // projectiles ennemis : destructibles d'un coup
    for(int pi = w.projectiles.size() - 1; pi >= 0; --pi)
    {
        projectile& p = w.projectiles[pi];
        bn::fixed pdx = (p.x - w.px) * w.pfacing;
        bool p_in = both_sides ? bn::abs(p.x - w.px) < range
                               : (pdx >= -6 && pdx <= range + 6);
        if(p_in && bn::abs(p.y - (w.py - 24)) < 28)
        {
            spawn_fx(w, p.x, p.y);
            w.score += 10;
            bn::sound_items::sfx_block.play_optional();
            p.sprite.reset();
            w.projectiles.erase(w.projectiles.begin() + pi);
            any_hit = true;
        }
    }

    // caisses destructibles
    for(crate& c : w.crates)
    {
        if(! c.sprite)
        {
            continue;
        }
        bn::fixed cdx = (c.x - w.px) * w.pfacing;
        bool c_in = both_sides ? bn::abs(c.x - w.px) < range + 10
                               : (cdx >= -10 && cdx <= range + 10);
        if(c_in && bn::abs(c.y - w.py) < 22)
        {
            any_hit = true;
            if(--c.hp <= 0)
            {
                c.sprite.reset();
                w.score += 50;
                bn::sound_items::sfx_ko.play_optional();
                spawn_fx(w, c.x, c.y - 16);
                if(! w.pickups.full())
                {
                    pickup pk;
                    pk.x = c.x;
                    pk.y = c.y;
                    pk.weapon = w.rng.get_int(100) < 40;
                    pk.sprite = pk.weapon
                        ? bn::sprite_items::tray.create_sprite(0, 0)
                        : bn::sprite_items::burger.create_sprite(0, 0);
                    w.pickups.push_back(pk);
                }
            }
            else
            {
                bn::sound_items::sfx_block.play_optional();
            }
        }
    }

    if(any_hit)
    {
        ++w.combo_hits;
        w.combo_timer = 90;
        if(knockdown && w.freeze < 4)
        {
            w.freeze = 4;   // hit-pause arcade
        }
    }

    if(! any_hit && ! both_sides)
    {
        bn::sound_items::sfx_punch.play_optional();
    }
    return any_hit;
}

void player_update(world& w)
{
    if(w.piframe > 0)
    {
        --w.piframe;
    }
    if(w.combo_window > 0)
    {
        --w.combo_window;
    }

    bool can_act = w.pstate_ == pstate::IDLE || w.pstate_ == pstate::WALK;

    if(can_act)
    {
        bn::fixed sp = hero_speed(w);
        bool moving = false;
        // course : double-tap gauche/droite
        if(bn::keypad::left_pressed() || bn::keypad::right_pressed())
        {
            int dir = bn::keypad::left_pressed() ? -1 : 1;
            if(w.last_dir == dir && w.last_dir_tap > 0)
            {
                w.running = true;
            }
            w.last_dir = dir;
            w.last_dir_tap = 16;
        }
        if(w.last_dir_tap > 0)
        {
            --w.last_dir_tap;
        }
        if(bn::keypad::left_held())
        {
            w.px -= sp; w.pfacing = -1; moving = true;
        }
        else if(bn::keypad::right_held())
        {
            w.px += sp; w.pfacing = 1; moving = true;
        }
        if(! moving)
        {
            w.running = false;
        }
        if(w.running)
        {
            sp *= 1.7;
        }
        if(bn::keypad::up_held())
        {
            w.py -= sp; moving = true;
        }
        else if(bn::keypad::down_held())
        {
            w.py += sp; moving = true;
        }
        w.py = bn::clamp(w.py, floor_top, floor_bottom);
        w.pstate_ = moving ? pstate::WALK : pstate::IDLE;

        if(bn::keypad::l_pressed())     // saut
        {
            w.pstate_ = pstate::JUMP;
            w.pvy = bn::fixed(4.8);
            w.pz = bn::fixed(0.1);
            w.air_hit_done = 0;
            w.running = false;
            bn::sound_items::sfx_whistle.play_optional();
            return;
        }
        if(w.running && bn::keypad::a_pressed())   // attaque épaule en course
        {
            w.running = false;
            w.pstate_ = pstate::RUNATK;
            w.ptimer = 16;
            bn::sound_items::sfx_punch.play_optional();
            return;
        }

        bool a_and_b = (bn::keypad::a_pressed() && bn::keypad::b_held()) ||
                       (bn::keypad::b_pressed() && bn::keypad::a_held()) ||
                       (bn::keypad::a_pressed() && bn::keypad::b_pressed());
        if(a_and_b)
        {
            if(w.php > 12)
            {
                w.php -= 10;
                w.pstate_ = pstate::SPECIAL;
                w.ptimer = atk_duration(w, pstate::SPECIAL);
                w.shake = 12;
                bn::sound_items::sfx_special.play_optional();
            }
        }
        else if(bn::keypad::b_pressed())
        {
            if(w.combo_window > 0 && w.combo_step > 0)
            {
                // combo poing-poing-pied : coup de pied lanceur boosté
                w.combo_window = 22;
                bn::sound_items::sfx_whistle.play_optional();
            }
            else
            {
                w.combo_step = 0;
                w.combo_window = 0;
            }
            w.pstate_ = pstate::KICK;
            w.ptimer = atk_duration(w, pstate::KICK);
            bn::sound_items::sfx_punch.play_optional();
        }
        else if(bn::keypad::a_pressed())
        {
            int step = (w.combo_window > 0) ? bn::min(w.combo_step + 1, 3) : 1;
            w.pstate_ = pstate(int(pstate::ATK1) + step - 1);
            w.ptimer = atk_duration(w, w.pstate_);
            w.combo_step = step;
            w.combo_window = 26;
        }
    }
    else if(w.pstate_ >= pstate::ATK1 && w.pstate_ <= pstate::SPECIAL &&
            w.pstate_ != pstate::GRAB && w.pstate_ != pstate::THROW)
    {
        pstate s = w.pstate_;
        int hit_at, range, dmg;
        bool knockdown = false, both = false;
        if(s == pstate::ATK1 || s == pstate::ATK2)
        {
            hit_at = atk_hit_at(w, s); range = 26; dmg = 1;
            if(w.has_weapon)
            {
                range = 34; dmg = 3;
            }
        }
        else if(s == pstate::ATK3)
        {
            hit_at = atk_hit_at(w, s); range = 30; dmg = 2; knockdown = true;
        }
        else if(s == pstate::KICK)
        {
            hit_at = atk_hit_at(w, s); range = 34; dmg = 2; knockdown = true;
            if(w.combo_window > 0 && w.combo_step > 0)
            {
                dmg = 3 + w.combo_step;      // pied combo : lanceur 360°
                both = true;
                w.combo_step = 0;
                w.combo_window = 0;
            }
        }
        else  // SPECIAL
        {
            hit_at = atk_hit_at(w, s); range = 46; dmg = 3; knockdown = true; both = true;
        }

        if(w.ptimer == hit_at)
        {
            w.freeze = both ? 6 : 3;
            bool landed = player_resolve_hit(w, range, hero_dmg(w, dmg), knockdown, both);
            if(s == pstate::KICK)
            {
                bn::sound_items::sfx_voice_kick.play_optional();
            }
            else if(s != pstate::SPECIAL)
            {
                bn::sound_items::sfx_voice_punch.play_optional();
            }
            if(w.has_weapon && landed && (s == pstate::ATK1 || s == pstate::ATK2))
            {
                if(--w.weapon_uses <= 0)
                {
                    w.has_weapon = false;
                    bn::sound_items::sfx_block.play_optional();
                }
            }
        }
        else if(w.ptimer < hit_at - 2 && w.ptimer > 0 &&
                (s == pstate::ATK1 || s == pstate::ATK2 || s == pstate::ATK3) &&
                bn::keypad::a_pressed())
        {
            // annulation de recuperation : enchainement immediat
            int step = (w.combo_window > 0) ? bn::min(w.combo_step + 1, 3) : 1;
            w.pstate_ = pstate(int(pstate::ATK1) + step - 1);
            w.ptimer = atk_duration(w, w.pstate_);
            w.combo_step = step;
            w.combo_window = 26;
            bn::sound_items::sfx_punch.play_optional();
        }
        else
        {
            --w.ptimer;
            if(w.ptimer <= 0)
            {
                w.pstate_ = pstate::IDLE;
            }
        }
    }
    else if(w.pstate_ == pstate::GRAB)
    {
        --w.ptimer;
        if(w.ptimer == 12 && w.grabbed)
        {
            // projection !
            entity* e = w.grabbed;
            e->state = estate::FLYING;
            e->timer = 34;
            e->facing = w.pfacing;
            e->x = w.px + w.pfacing * 20;
            w.grabbed = nullptr;
            w.pstate_ = pstate::THROW;
            w.ptimer = 10;
            bn::sound_items::sfx_throw.play_optional();
        }
        if(w.ptimer <= 0 && w.pstate_ == pstate::GRAB)
        {
            w.pstate_ = pstate::IDLE;
        }
    }
    else if(w.pstate_ == pstate::THROW)
    {
        --w.ptimer;
        if(w.ptimer <= 0)
        {
            w.pstate_ = pstate::IDLE;
        }
    }
    else if(w.pstate_ == pstate::JUMP || w.pstate_ == pstate::AIRKICK)
    {
        // physique de saut + contrôle aérien
        bn::fixed sp = hero_speed(w) * 0.75;
        if(bn::keypad::left_held())
        {
            w.px -= sp; w.pfacing = -1;
        }
        else if(bn::keypad::right_held())
        {
            w.px += sp; w.pfacing = 1;
        }
        if(w.pstate_ == pstate::JUMP && bn::keypad::b_pressed())
        {
            w.pstate_ = pstate::AIRKICK;
            w.ptimer = 20;
            w.air_hit_done = 0;
            bn::sound_items::sfx_punch.play_optional();
        }
        if(w.pstate_ == pstate::AIRKICK)
        {
            --w.ptimer;
            if(w.ptimer == 10 && ! w.air_hit_done)
            {
                w.air_hit_done = 1;
                w.freeze = 3;
                player_resolve_hit(w, 30, hero_dmg(w, 2), true, false);
            }
        }
        w.pz += w.pvy;
        w.pvy -= bn::fixed(0.3);
        if(w.pz <= 0)
        {
            w.pz = 0;
            w.pvy = 0;
            w.pstate_ = pstate::IDLE;
        }
    }
    else if(w.pstate_ == pstate::RUNATK)
    {
        // charge épaule : avance en frappant
        w.px += w.pfacing * 2.2;
        --w.ptimer;
        if(w.ptimer == 10)
        {
            w.freeze = 3;
            player_resolve_hit(w, 30, hero_dmg(w, 2), true, false);
        }
        if(w.ptimer <= 0)
        {
            w.pstate_ = pstate::IDLE;
        }
    }
    else if(w.pstate_ == pstate::HURT || w.pstate_ == pstate::DOWN)
    {
        --w.ptimer;
        if(w.ptimer <= 0 && ! w.player_dead)
        {
            w.pstate_ = pstate::IDLE;
        }
    }

    w.px = bn::max(w.px, bn::fixed(w.cam_x + arena_left));
    w.px = bn::min(w.px, bn::fixed(w.cam_x + arena_right));
}

// ------------------------------------------------------------------- ennemis
void enemies_update(world& w)
{
    int attackers = count_attackers(w);

    for(entity& e : w.enemies)
    {
        if(e.state == estate::DEAD)
        {
            --e.timer;
            if(e.timer <= 0 && e.sprite)
            {
                e.sprite.reset();
            }
            continue;
        }

        if(e.state == estate::GRABBED)
        {
            if(w.pstate_ != pstate::GRAB && w.pstate_ != pstate::THROW)
            {
                // le joueur a lâché prise : l'ennemi se dégage
                e.state = estate::HURT;
                e.timer = 20;
                if(w.grabbed == &e)
                {
                    w.grabbed = nullptr;
                }
                continue;
            }
            // tenu devant le joueur
            e.x = w.px + w.pfacing * 18;
            e.y = w.py;
            e.facing = w.pfacing;
            continue;
        }

        if(e.state == estate::FLYING)
        {
            --e.timer;
            e.x += e.facing * 5;
            for(entity& o : w.enemies)
            {
                if(&o == &e || o.state == estate::DEAD || o.state == estate::GRABBED ||
                   o.state == estate::FLYING)
                {
                    continue;
                }
                if(bn::abs(o.x - e.x) < 20 && bn::abs(o.y - e.y) < 18)
                {
                    o.hp -= 3;
                    o.x += e.facing * 14;
                    spawn_fx(w, o.x, o.y - 18);
                    if(o.hp <= 0)
                    {
                        kill_entity(w, o, enemy_def_of(o.kind));
                    }
                }
            }
            if(w.boss_active && w.boss.state != estate::DEAD &&
               bn::abs(w.boss.x - e.x) < 38 && bn::abs(w.boss.y - e.y) < 24)
            {
                damage_boss(w, 3);
            }
            if(e.timer <= 0)
            {
                w.score += 50;
                e.state = estate::DEAD;
                e.timer = 24;
                bn::sound_items::sfx_ko.play_optional();
                spawn_fx(w, e.x, e.y - 16);
            }
            continue;
        }

        const enemy_def& d = enemy_def_of(e.kind);

        if(e.hp <= d.grab_hp && d.grab_hp > 0 && e.state == estate::ORBIT &&
           w.frames % 24 == 0)
        {
            spawn_fx(w, e.x, e.y - 44);   // indicateur de saisie
        }

        if(e.state == estate::HURT || e.state == estate::DOWN)
        {
            --e.timer;
            if(e.timer <= 0)
            {
                if(e.state == estate::DOWN && w.rng.get_int(100) < 35)
                {
                    e.state = estate::WINDUP;   // wake-up attack
                    e.timer = 18;
                }
                else
                {
                    e.state = estate::ORBIT;
                    e.cooldown = 36;
                    e.guard_ready = (e.kind == ekind::DEFENSEUR);
                }
            }
            continue;
        }

        bn::fixed dx = w.px - e.x;
        bn::fixed dy = w.py - e.y;
        e.facing = dx < 0 ? -1 : 1;

        if(e.state == estate::WINDUP)
        {
            --e.timer;
            if(e.timer <= 10)
            {
                e.state = estate::STRIKE;
                e.timer = 12;
            }
            continue;
        }
        if(e.state == estate::STRIKE)
        {
            --e.timer;
            if(e.timer == 8)
            {
                if(bn::abs(dx) < 26 && bn::abs(dy) < 14)
                {
                    hurt_player(w, scaled_dmg(w, d.damage + w.level), e.facing, d.armor);
                }
            }
            if(e.timer <= 0)
            {
                e.state = estate::ORBIT;
                int cd = 46 + w.rng.get_int(40);
                if(w.php < hero_max_hp(w) / 3)
                {
                    cd = cd * 3 / 2;   // joueur mal en point : on lui laisse souffler
                }
                else if(w.perfect)
                {
                    cd = cd * 3 / 4;   // joueur impeccable : on presse le rythme
                }
                e.cooldown = cd;
            }
            continue;
        }

        if(e.cooldown > 0)
        {
            --e.cooldown;
        }

        // lanceur : garde distance et tire (fuite bornée à l'arène)
        if(d.ranged)
        {
            bn::fixed dist = bn::abs(dx);
            bn::fixed arena_lo = bn::fixed(w.cam_x + 6);
            bn::fixed arena_hi = bn::fixed(w.cam_x + 234);
            if(dist < 40)
            {
                bn::fixed nx = e.x - bn::clamp(dx, -d.speed, d.speed);
                if(nx > arena_lo && nx < arena_hi)
                {
                    e.x = nx;  // s'écarte quand on est dessus, sans sortir de l'écran
                }
                e.state = estate::ORBIT;
            }
            else if(dist < 170 && e.cooldown <= 0)
            {
                bn::fixed vx = dx < 0 ? bn::fixed(-2.6) : bn::fixed(2.6);
                spawn_projectile(w, e.x, e.y - 22, vx, 0, false);
                e.cooldown = 100 + w.rng.get_int(50);
            }
            else
            {
                e.x += bn::clamp(dx, -d.speed, d.speed);
                e.y += bn::clamp(dy, -d.speed, d.speed);
                e.y = bn::clamp(e.y, floor_top, floor_bottom);
                e.state = estate::ORBIT;
            }
            continue;
        }

        // escouade : slot libre => poursuite puis attaque ; sinon orbite
        if(e.state == estate::ORBIT && e.hp == 1 && e.kind != ekind::DEFENSEUR &&
           w.rng.get_int(100) < 2)
        {
            e.state = estate::FLEE;
            e.timer = 45 + w.rng.get_int(30);
            continue;
        }

        if(e.state == estate::FLEE)
        {
            --e.timer;
            e.x -= e.facing * bn::fixed(1.6);
            e.x = bn::clamp(e.x, bn::fixed(w.cam_x - 20), bn::fixed(w.cam_x + 260));
            if(e.timer <= 0)
            {
                e.state = estate::ORBIT;
                e.cooldown = 30;
            }
            continue;
        }

        bool in_range = bn::abs(dx) < 24 && bn::abs(dy) < 12;
        if(in_range && e.cooldown <= 0 && attackers < max_attackers)
        {
            e.state = estate::WINDUP;
            e.timer = d.armor ? 34 : 26;  // le costaud télégraphie plus longtemps
            for(const entity& o : w.enemies)
            {
                if(&o != &e && o.state == estate::WINDUP)
                {
                    e.timer += 14;   // alternance : jamais deux windups synchrones
                    break;
                }
            }
            if(w.rng.get_int(2) == 0)
            {
                bn::sound_items::sfx_voice_windup.play_optional();
            }
            ++attackers;
            continue;
        }
        if(e.cooldown <= 0 && ! in_range && attackers < max_attackers)
        {
            // referme la distance pour prendre le slot d'attaque
            e.x += bn::clamp(dx, -d.speed, d.speed);
            e.y += bn::clamp(dy, -d.speed, d.speed);
            e.y = bn::clamp(e.y, floor_top, floor_bottom);
            e.state = estate::ORBIT;
            continue;
        }

        // orbite autour du joueur (les autres tournent, en contournant par la profondeur)
        if(w.rng.get_int(180) == 0 && bn::abs(dx) > 50)
        {
            e.orbit_side = -e.orbit_side;
        }
        bn::fixed target_x = w.px - e.orbit_side * 72;
        bn::fixed target_y = w.py + (e.orbit_side * 26);
        bn::fixed mx = target_x - e.x;
        bn::fixed my = target_y - e.y;
        if(bn::abs(mx) > 3 || bn::abs(my) > 3)
        {
            e.x += bn::clamp(mx, -d.speed, d.speed);
            e.y += bn::clamp(my, -d.speed, d.speed);
            e.y = bn::clamp(e.y, floor_top, floor_bottom);
        }
        e.state = estate::ORBIT;
    }
}

// ---------------------------------------------------------------------- boss
void boss_update(world& w)
{
    entity& b = w.boss;
    const enemy_def& d = enemy_def_of(b.kind);
    if(w.boss_hit_flash > 0)
    {
        --w.boss_hit_flash;
    }

    if(b.state == estate::DEAD)
    {
        --b.timer;
        return;
    }

    bn::fixed dx = w.px - b.x;
    b.facing = dx < 0 ? -1 : 1;

    switch(b.kind)
    {
    case ekind::BOSS_DELEGUE:
    {
        switch(w.boss_pattern)
        {
        case 0:  // approche
            b.x += bn::clamp(dx, -d.speed, d.speed);
            b.y += bn::clamp(w.py - b.y, -d.speed, d.speed);
            if(--w.boss_ptimer <= 0 || bn::abs(dx) < 48)
            {
                w.boss_pattern = 1;
                w.boss_ptimer = 40;
            }
            break;
        case 1:  // télégraphie la charge
            if(--w.boss_ptimer <= 0)
            {
                w.boss_pattern = 2;
                w.boss_ptimer = 46;
                bn::sound_items::sfx_special.play_optional();
            }
            break;
        case 2:  // charge
            b.x += b.facing * 4.5;
            if(bn::abs(w.px - b.x) < 30 && bn::abs(w.py - b.y) < 16)
            {
                hurt_player(w, scaled_dmg(w, d.damage), b.facing, true);
            }
            if(--w.boss_ptimer <= 0)
            {
                w.boss_pattern = 3;
                w.boss_ptimer = 50;  // essoufflé : vulnérable
            }
            break;
        default:  // essoufflé
            if(--w.boss_ptimer <= 0)
            {
                if(! w.boss_summoned && b.hp < d.hp / 2)
                {
                    w.boss_summoned = 1;
                    for(int i = 0; i < 2; ++i)
                    {
                        entity e;
                        e.kind = ekind::FONCEUR;
                        e.hp = 3;
                        e.x = b.x + (i ? -60 : 60);
                        e.y = floor_top + w.rng.get_int(50);
                        e.facing = e.x < w.px ? 1 : -1;
                        e.sprite = bn::sprite_items::enemy_fonceur.create_sprite(0, 0, 0);
                        w.enemies.push_back(e);
                    }
                    bn::sound_items::sfx_whistle.play_optional();
                }
                w.boss_pattern = 0;
                w.boss_ptimer = 90;
            }
            break;
        }
        break;
    }
    case ekind::BOSS_CPE:
    {
        switch(w.boss_pattern)
        {
        case 0:  // placement
        {
            bn::fixed target = w.px - b.facing * 60;
            b.x += bn::clamp(target - b.x, -d.speed, d.speed);
            if(--w.boss_ptimer <= 0 || bn::abs(target - b.x) < 8)
            {
                w.boss_pattern = 1;
                w.boss_ptimer = 36;
            }
            break;
        }
        case 1:  // sifflet télégraphié
            if(--w.boss_ptimer <= 0)
            {
                w.boss_pattern = 2;
                w.boss_ptimer = 30;
                w.boss_siffl_hits = 0;
                bn::sound_items::sfx_whistle.play_optional();
                w.shake = 8;
            }
            break;
        case 2:  // onde sonique autour d'elle
            if(bn::abs(w.px - b.x) < 52 && bn::abs(w.py - b.y) < 22)
            {
                hurt_player(w, scaled_dmg(w, d.damage), b.facing, true);
            }
            if(w.boss_ptimer % 10 == 0)
            {
                spawn_fx(w, b.x + w.rng.get_int(40) - 20, b.y - 30);
            }
            if(--w.boss_ptimer <= 0)
            {
                if(b.hp < d.hp / 2 && ! w.boss_special_used)
                {
                    w.boss_special_used = 1;
                    w.boss_pattern = 3;  // sprint punitif
                    w.boss_ptimer = 30;
                    bn::sound_items::sfx_special.play_optional();
                }
                else
                {
                    w.boss_pattern = 4;
                    w.boss_ptimer = 46;
                }
            }
            break;
        case 3:  // sprint
            b.x += b.facing * 4;
            if(bn::abs(w.px - b.x) < 32 && bn::abs(w.py - b.y) < 18)
            {
                hurt_player(w, scaled_dmg(w, d.damage), b.facing, true);
            }
            if(--w.boss_ptimer <= 0)
            {
                w.boss_pattern = 4;
                w.boss_ptimer = 40;
            }
            break;
        default:  // repos
            if(--w.boss_ptimer <= 0)
            {
                w.boss_pattern = 0;
                w.boss_ptimer = 80;
            }
            break;
        }
        break;
    }
    default:  // BOSS_CHEF
    {
        switch(w.boss_pattern)
        {
        case 0:  // approche lente
            b.x += bn::clamp(dx, -d.speed, d.speed);
            b.y += bn::clamp(w.py - b.y, -d.speed, d.speed);
            if(bn::abs(dx) < 38 && bn::abs(w.py - b.y) < 14)
            {
                // coup de broche au corps à corps
                hurt_player(w, scaled_dmg(w, d.damage), b.facing, true);
                bn::sound_items::sfx_ko.play_optional();
                spawn_fx(w, b.x + b.facing * 16, b.y - 24);
                w.boss_pattern = 2;
                w.boss_ptimer = 34;
            }
            else if(--w.boss_ptimer <= 0 || bn::abs(dx) < 90)
            {
                w.boss_pattern = 1;
                w.boss_ptimer = 26;
            }
            break;
        case 1:  // télégraphie le lancer
            if(--w.boss_ptimer <= 0)
            {
                w.boss_pattern = 2;
                w.boss_ptimer = 20;
                bn::sound_items::sfx_throw.play_optional();
                bn::fixed vx = (w.px - b.x) / 24;
                spawn_projectile(w, b.x, b.y - 40, vx, bn::fixed(-2), true);
                if(b.hp < d.hp / 2)
                {
                    spawn_projectile(w, b.x, b.y - 40, vx + bn::fixed(0.8), bn::fixed(-2.6), true);
                    spawn_projectile(w, b.x, b.y - 40, vx - bn::fixed(0.8), bn::fixed(-1.4), true);
                }
            }
            break;
        default:  // récupération
            if(--w.boss_ptimer <= 0)
            {
                w.boss_pattern = 0;
                w.boss_ptimer = 70;
            }
            break;
        }
        break;
    }
    }

    b.y = bn::clamp(b.y, floor_top, floor_bottom);
    b.x = bn::max(b.x, bn::fixed(w.cam_x - 20));
    b.x = bn::min(b.x, bn::fixed(w.cam_x + 260));
}

// ------------------------------------------------------------ phases niveau
void boss_intro(world& w)
{
    const level_def& lv = level_def_of(w.level);
    static constexpr ekind rush_order[3] = {
        ekind::BOSS_DELEGUE, ekind::BOSS_CPE, ekind::BOSS_CHEF
    };
    ekind kind = (w.level == 3) ? rush_order[w.boss_rush_idx] : lv.boss;
    const enemy_def& d = enemy_def_of(kind);
    w.boss.kind = kind;
    w.boss.hp = scaled_dmg(w, d.hp * 10) / 10;   // PV boss selon la difficulté
    if(w.boss.hp < 1)
    {
        w.boss.hp = 1;
    }
    w.boss.x = w.cam_x + 250;
    w.boss.y = floor_top + 30;
    w.boss.facing = -1;
    bn::sound_items::sfx_voice_boss.play_optional();
    w.boss.state = estate::ORBIT;
    w.boss.sprite = d.item->create_sprite(0, 0, 0);
    w.boss_active = true;
    w.boss_pattern = 0;
    w.boss_ptimer = 90;
    w.boss_summoned = 0;
    w.boss_special_used = 0;
    bn::dmg_music::stop();
    bn::dmg_music::play(bn::dmg_music_items::boss, 1, true);
}
}

}

namespace game
{

// teinte d'ambiance par niveau : Erdre au couchant, marché au matin,
// rue des commerces crépusculaire
void apply_level_tint(const world& w)
{
    switch(w.level)
    {
    case 0:
        bn::bg_palettes::set_fade(bn::color(24, 12, 4), bn::fixed(0.12));
        break;
    case 1:
        bn::bg_palettes::set_fade(bn::color(8, 12, 24), bn::fixed(0.10));
        break;
    default:
        bn::bg_palettes::set_fade(bn::color(16, 4, 20), bn::fixed(0.15));
        break;
    }
}

void world_start(world& w)
{
    const level_def& lv = level_def_of(w.level);
    w.far_bg.reset();
    w.near_bg.reset();
    w.fg_sprites.clear();
    bn::bg_palettes::set_fade(bn::color(0, 0, 0), 0);
    w.far_bg = lv.far_bg->create_bg(8, -16);
    w.near_bg = lv.near_bg->create_bg(8, -48);
    for(int i = 0; i < 5; ++i)
    {
        bn::sprite_ptr sp = lv.fg_bg->create_sprite(0, 48, i % 4);
        sp.set_bg_priority(0);
        w.fg_sprites.push_back(bn::move(sp));
    }
    apply_level_tint(w);
    w.px = 120;
    w.py = 128;
    w.pz = 0;
    w.pvy = 0;
    w.running = false;
    w.last_dir_tap = 0;
    w.last_dir = 0;
    w.air_hit_done = 0;
    w.boss_ko_timer = 0;
    w.boss_rush_idx = 0;
    w.has_weapon = false;
    w.weapon_uses = 0;
    if(w.weapon_sprite)
    {
        w.weapon_sprite->set_visible(false);
    }
    w.pfacing = 1;
    w.php = hero_max_hp(w);
    w.pstate_ = pstate::IDLE;
    w.piframe = 0;
    w.combo_window = 0;
    w.combo_step = 0;
    w.grabbed = nullptr;
    w.enemies.clear();
    w.projectiles.clear();
    w.fxs.clear();
    w.pickups.clear();
    for(crate& c : w.crates)
    {
        c.sprite.reset();
    }
    w.crates.clear();
    w.combo_hits = 0;
    w.combo_timer = 0;
    w.bonus_pool = 0;
    w.wave_delay = 0;
    w.time_left = 240 * 60;
    w.boss_active = false;
    if(w.boss.sprite)
    {
        w.boss.sprite.reset();
    }
    if(w.bshadow)
    {
        w.bshadow.reset();
    }
    w.cam_x = 0;
    w.shake = 0;
    w.freeze = 0;
    w.phase_ = wphase::INTRO;
    w.phase_timer = 110;
    w.wave_idx = 0;
    w.level_done = false;
    w.player_dead = false;
    bn::dmg_music::stop();
    bn::dmg_music::play(*lv.music, 1, true);
}

void world_clear(world& w)
{
    w.fg_sprites.clear();
    w.weapon_sprite.reset();
    if(w.psprite)
    {
        w.psprite.reset();
    }
    if(w.pshadow)
    {
        w.pshadow.reset();
    }
    for(entity& e : w.enemies)
    {
        if(e.sprite)
        {
            e.sprite.reset();
        }
        if(e.shadow)
        {
            e.shadow.reset();
        }
    }
    w.enemies.clear();
    if(w.boss.sprite)
    {
        w.boss.sprite.reset();
    }
    if(w.bshadow)
    {
        w.bshadow.reset();
    }
    for(projectile& p : w.projectiles)
    {
        if(p.sprite)
        {
            p.sprite.reset();
        }
    }
    w.projectiles.clear();
    for(fxe& f : w.fxs)
    {
        if(f.sprite)
        {
            f.sprite.reset();
        }
    }
    w.fxs.clear();
    for(pickup& pk : w.pickups)
    {
        if(pk.sprite)
        {
            pk.sprite.reset();
        }
    }
    w.pickups.clear();
    for(crate& c : w.crates)
    {
        c.sprite.reset();
    }
    w.crates.clear();
    w.far_bg.reset();
    w.near_bg.reset();
    bn::dmg_music::stop();
}

void world_update(world& w, bool& out_level_done, bool& out_player_dead)
{
    out_level_done = false;
    out_player_dead = false;

    if(w.freeze > 0)  // hit stop
    {
        --w.freeze;
        return;
    }
    ++w.frames;
    if(w.shake > 0)
    {
        --w.shake;
    }
    if(w.boss_ko_timer > 0)
    {
        --w.boss_ko_timer;
    }

    // phases
    switch(w.phase_)
    {
    case wphase::INTRO:
        if(--w.phase_timer <= 0)
        {
            w.phase_ = wphase::WAVES;
            spawn_wave(w);
        }
        break;
    case wphase::WAVES:
        if(all_dead(w))
        {
            if(w.wave_idx < 6)
            {
                if(w.wave_delay == 0)
                {
                    w.wave_delay = 80;   // "GO ->" clignote pendant la pause
                }
                else if(--w.wave_delay == 0)
                {
                    spawn_wave(w);
                }
            }
            else
            {
                w.phase_ = wphase::BOSS_INTRO;
                w.phase_timer = 140;
                bn::bg_palettes::set_fade(bn::color(8, 4, 16), bn::fixed(0.3));
            }
        }
        else
        {
            w.wave_delay = 0;
        }
        break;
    case wphase::BOSS_INTRO:
        if(--w.phase_timer <= 0)
        {
            boss_intro(w);
            w.phase_ = wphase::BOSS;
        }
        break;
    case wphase::BOSS:
        if(w.boss.state == estate::DEAD && w.boss.timer <= 0)
        {
            if(w.level == 3 && w.boss_rush_idx < 2)
            {
                // boss rush : le suivant entre en scène
                ++w.boss_rush_idx;
                w.boss_ko_timer = 60;
                boss_intro(w);
                break;
            }
            w.phase_ = wphase::CLEAR;
            w.boss_ko_timer = 90;
            bn::bg_palettes::set_fade(bn::color(0, 0, 0), 0);
            w.bonus_pool = (w.time_left / 60) * 10;
            w.phase_timer = 130 + (w.bonus_pool / 10) * 3;
            bn::dmg_music::stop();
            bn::dmg_music::play(bn::dmg_music_items::win, 1, false);
        }
        break;
    case wphase::CLEAR:
        --w.phase_timer;
        if(w.bonus_pool > 0 && (w.frames % 3) == 0)
        {
            w.score += 10;
            w.bonus_pool -= 10;
            bn::sound_items::sfx_block.play_optional();
        }
        if(w.phase_timer <= 0 && w.bonus_pool <= 0)
        {
            out_level_done = true;
            return;
        }
        break;
    default:
        break;
    }

    if(w.time_left > 0)
    {
        --w.time_left;
    }
    else if(! w.player_dead && w.pstate_ != pstate::DOWN)
    {
        w.php = 0;
        w.pstate_ = pstate::DOWN;
        w.ptimer = 60;
        w.player_dead = true;
        bn::dmg_music::stop();
        bn::dmg_music::play(bn::dmg_music_items::lose, 1, false);
    }

    if(w.combo_timer > 0)
    {
        --w.combo_timer;
        if(w.combo_timer == 0)
        {
            w.combo_hits = 0;
        }
    }

    if(! w.player_dead)
    {
        player_update(w);
    }
    out_player_dead = w.player_dead;
    enemies_update(w);

    // aucun ennemi ne sort de l'écran : il se fait coincer aux bords
    for(entity& e : w.enemies)
    {
        if(e.state != estate::DEAD && e.state != estate::GRABBED)
        {
            e.x = bn::clamp(e.x, bn::fixed(w.cam_x + 6), bn::fixed(w.cam_x + 234));
        }
    }

    // purge des ennemis KO terminés (clignotement fini)
    for(int i = w.enemies.size() - 1; i >= 0; --i)
    {
        entity& e = w.enemies[i];
        if(e.state == estate::DEAD && e.timer <= 0 && ! e.sprite)
        {
            if(w.grabbed == &e)
            {
                w.grabbed = nullptr;
            }
            w.enemies.erase(w.enemies.begin() + i);
        }
    }
    if(w.boss_active)
    {
        boss_update(w);
    }
    projectiles_update(w);

    for(pickup& pk : w.pickups)
    {
        if(! pk.sprite)
        {
            continue;
        }
        if(bn::abs(pk.x - w.px) < 14 && bn::abs(pk.y - w.py) < 12)
        {
            if(pk.weapon && ! w.has_weapon)
            {
                w.has_weapon = true;
                w.weapon_uses = 5;
                bn::sound_items::sfx_block.play_optional();
            }
            else if(! pk.weapon)
            {
                w.php = bn::min(w.php + 30, hero_max_hp(w));
                bn::sound_items::sfx_special.play_optional();
            }
            else
            {
                continue;   // deja arme : laisse la planche au sol
            }
            pk.sprite.reset();
        }
    }
    for(int i = w.pickups.size() - 1; i >= 0; --i)
    {
        if(! w.pickups[i].sprite)
        {
            w.pickups.erase(w.pickups.begin() + i);
        }
    }

    // fx
    for(fxe& f : w.fxs)
    {
        --f.timer;
        if(f.timer <= 0 && f.sprite)
        {
            f.sprite.reset();
        }
    }

    // caméra amortie à avance monotone, verrouillée pendant les vagues
    bool wave_active = w.phase_ == wphase::WAVES && ! all_dead(w);
    int target = wave_active ? w.cam_x : (w.px.integer() - 120);
    w.cam_x = bn::max(w.cam_x, (w.cam_x * 3 + target + 2) / 4);
}

void world_draw(world& w)
{
    int sx = 0, sy = 0;
    if(w.shake > 0)
    {
        sx = w.rng.get_int(5) - 2;
        sy = w.rng.get_int(5) - 2;
    }

    if(w.far_bg)
    {
        w.far_bg->set_x(8 - w.cam_x / 2 + sx);
        w.far_bg->set_y(-16 + sy / 2);
    }
    if(w.near_bg)
    {
        w.near_bg->set_x(8 - w.cam_x + sx);
        w.near_bg->set_y(-48 + sy);
    }
    if(! w.fg_sprites.empty())
    {
        int off = ((w.cam_x * 3) / 2) % 256;
        for(int i = 0; i < w.fg_sprites.size(); ++i)
        {
            w.fg_sprites[i].set_x(-off + i * 64 - 120 + sx * 2);
            w.fg_sprites[i].set_y(48 + sy);
        }
    }

    // joueur
    const bn::sprite_item& hi = hero_item(w);
    if(! w.psprite)
    {
        w.psprite = hi.create_sprite(0, 0, 0);
    }
    int pframe = 0;
    switch(w.pstate_)
    {
    case pstate::IDLE: pframe = (w.frames / 20) % 4; break;
    case pstate::WALK: pframe = 4 + ((w.frames / (w.running ? 3 : 5)) % 6); break;
    case pstate::ATK1:
    case pstate::ATK2:
    case pstate::ATK3:
    case pstate::KICK:
    {
        int base = w.pstate_ == pstate::ATK1 ? 10
                 : w.pstate_ == pstate::ATK2 ? 13
                 : w.pstate_ == pstate::ATK3 ? 16 : 19;
        int hit_at = atk_hit_at(w, w.pstate_);
        pframe = w.ptimer > hit_at ? base
               : (w.ptimer > hit_at - 3 ? base + 1 : base + 2);
        break;
    }
    case pstate::HURT: pframe = 22; break;
    case pstate::SPECIAL: pframe = 23; break;
    case pstate::DOWN: pframe = 24; break;
    case pstate::GRAB: pframe = 13; break;
    case pstate::THROW: pframe = 17; break;
    case pstate::JUMP: pframe = 19; break;
    case pstate::AIRKICK: pframe = 20; break;
    case pstate::RUNATK: pframe = w.ptimer > 10 ? 13 : 14; break;
    default: pframe = 0; break;
    }
    set_frame(w.psprite, hi, pframe);
    w.psprite->set_x(w.px - w.cam_x - 120 + sx);
    w.psprite->set_y(w.py - 16 - 80 + sy - w.pz);
    w.psprite->set_horizontal_flip(w.pfacing < 0);
    bool blink = (w.piframe > 0) && ((w.frames / 4) % 2 == 0);
    w.psprite->set_visible(! blink);
    if(! w.pshadow)
    {
        w.pshadow = bn::sprite_items::shadow.create_sprite(0, 0);
    }
    w.pshadow->set_x(w.px - w.cam_x - 120 + sx);
    w.pshadow->set_y(w.py - 78 + sy);

    // planche en main pendant les coups de poing
    if(! w.weapon_sprite)
    {
        w.weapon_sprite = bn::sprite_items::tray.create_sprite(0, 0);
    }
    bool show_wpn = w.has_weapon && w.pstate_ >= pstate::ATK1 &&
                    w.pstate_ <= pstate::ATK3;
    w.weapon_sprite->set_visible(show_wpn);
    if(show_wpn)
    {
        w.weapon_sprite->set_x(w.px + w.pfacing * 20 - w.cam_x - 120 + sx);
        w.weapon_sprite->set_y(w.py - 34 - 80 + sy - w.pz);
        w.weapon_sprite->set_horizontal_flip(w.pfacing < 0);
    }

    // ennemis
    for(entity& e : w.enemies)
    {
        if(! e.sprite)
        {
            continue;
        }
        const enemy_def& d = enemy_def_of(e.kind);
        int frame = 0;
        switch(e.state)
        {
        case estate::ORBIT: frame = 2 + ((w.frames / 7) % 4); break;
        case estate::FLEE: frame = 2 + ((w.frames / 4) % 4); break;
        case estate::WINDUP: frame = e.kind == ekind::DEFENSEUR ? 11 : 6; break;
        case estate::STRIKE: frame = 7; break;
        case estate::HURT:
        case estate::GRABBED: frame = 9; break;
        case estate::DOWN:
        case estate::FLYING: frame = 10; break;
        default: frame = (w.frames / 24) % 2; break;
        }
        set_frame(e.sprite, *d.item, frame);
        e.sprite->set_x(e.x - w.cam_x - 120 + sx);
        e.sprite->set_y(e.y - 16 - 80 + sy);
        e.sprite->set_horizontal_flip(e.facing < 0);
        bool eblink = (e.state == estate::DEAD) && ((e.timer / 4) % 2 == 0);
        e.sprite->set_visible(! eblink);
        if(! e.shadow)
        {
            e.shadow = bn::sprite_items::shadow.create_sprite(0, 0);
        }
        e.shadow->set_x(e.x - w.cam_x - 120 + sx);
        e.shadow->set_y(e.y - 78 + sy);
        e.shadow->set_visible(e.state != estate::DEAD && e.state != estate::FLYING);
    }

    // boss
    if(w.boss_active && w.boss.sprite)
    {
        const enemy_def& d = enemy_def_of(w.boss.kind);
        int frame = 0;
        if(w.boss.state == estate::DEAD)
        {
            frame = 9;
        }
        else if(w.boss_hit_flash > 0)
        {
            frame = 7;
        }
        else if(w.boss_pattern == 1 || w.boss_pattern == 2)
        {
            frame = w.boss_ptimer > 28 ? 4 : (w.boss_ptimer > 14 ? 5 : 6);
        }
        else if(w.boss_pattern == 3)
        {
            frame = 8;
        }
        else
        {
            frame = 2 + ((w.frames / 8) % 2);
        }
        set_frame(w.boss.sprite, *d.item, frame);
        w.boss.sprite->set_x(w.boss.x - w.cam_x - 120 + sx);
        w.boss.sprite->set_y(w.boss.y - 32 - 80 + sy);
        w.boss.sprite->set_horizontal_flip(w.boss.facing < 0);
        bool bblink = (w.boss.state == estate::DEAD) && ((w.boss.timer / 4) % 2 == 0);
        w.boss.sprite->set_visible(! bblink);
        if(! w.bshadow)
        {
            w.bshadow = bn::sprite_items::shadow.create_sprite(0, 0);
            w.bshadow->set_scale(2);
        }
        w.bshadow->set_x(w.boss.x - w.cam_x - 120 + sx);
        w.bshadow->set_y(w.boss.y - 78 + sy);
        w.bshadow->set_visible(w.boss.state != estate::DEAD);
    }

    // projectiles
    for(projectile& p : w.projectiles)
    {
        if(! p.sprite)
        {
            continue;
        }
        p.sprite->set_x(p.x - w.cam_x - 120 + sx);
        p.sprite->set_y(p.y - 80 + sy);
        if(p.life <= 0)
        {
            p.sprite.reset();
        }
    }
    // purge
    for(int i = w.projectiles.size() - 1; i >= 0; --i)
    {
        if(! w.projectiles[i].sprite)
        {
            w.projectiles.erase(w.projectiles.begin() + i);
        }
    }

    // caisses
    for(crate& c : w.crates)
    {
        if(! c.sprite)
        {
            continue;
        }
        c.sprite->set_x(c.x - w.cam_x - 120 + sx);
        c.sprite->set_y(c.y - 14 - 80 + sy);
    }

    // pickups
    for(pickup& pk : w.pickups)
    {
        if(! pk.sprite)
        {
            continue;
        }
        pk.sprite->set_x(pk.x - w.cam_x - 120 + sx);
        pk.sprite->set_y(pk.y - 16 - 80 + sy);
    }

    // fx
    for(fxe& f : w.fxs)
    {
        if(! f.sprite)
        {
            continue;
        }
        int frame = (12 - f.timer) / 4;
        set_frame(f.sprite, bn::sprite_items::impact, frame);
        f.sprite->set_x(f.x - w.cam_x - 120 + sx);
        f.sprite->set_y(f.y - 80 + sy);
        if(f.timer <= 0)
        {
            f.sprite.reset();
        }
    }
    for(int i = w.fxs.size() - 1; i >= 0; --i)
    {
        if(! w.fxs[i].sprite)
        {
            w.fxs.erase(w.fxs.begin() + i);
        }
    }
}

void hud(world& w, bn::sprite_text_generator& tg, bn::vector<bn::sprite_ptr, 64>& out)
{
    // cœurs (vies)
    for(int i = 0; i < 3; ++i)
    {
        bn::sprite_ptr h = bn::sprite_items::heart.create_sprite(-116 + i * 10, -70);
        h.set_visible(i < w.lives);
        out.push_back(bn::move(h));
    }

    // barre de vie : 12 segments
    int max_hp = w.hero_id ? player_max_hp_h2 : player_max_hp_h1;
    int seg = (w.php * 12 + max_hp - 1) / max_hp;
    for(int i = 0; i < 12; ++i)
    {
        bn::sprite_ptr s = bn::sprite_items::hpbar.create_sprite(-116 + i * 8, -60);
        s.set_visible(i < seg);
        out.push_back(bn::move(s));
    }

    // score
    bn::string<16> score_txt = "SCORE ";
    score_txt += bn::to_string<8>(w.score);
    tg.set_right_alignment();
    tg.generate(116, -70, score_txt, out);
    tg.set_left_alignment();

    // chrono (clignote dans les 30 dernières secondes)
    if(w.time_left > 30 * 60 || (w.frames / 8) % 2 == 0)
    {
        bn::string<16> time_txt = "TEMPS ";
        time_txt += bn::to_string<4>(w.time_left / 60);
        tg.set_center_alignment();
        tg.generate(0, -70, time_txt, out);
        tg.set_left_alignment();
    }

    // combo
    if(w.combo_hits >= 2 && w.combo_timer > 0)
    {
        tg.set_center_alignment();
        bn::string<10> cb = bn::to_string<3>(w.combo_hits);
        cb += " HITS";
        tg.generate(-96, 32, cb, out);
        tg.set_left_alignment();
    }

    // annonces de phase
    const level_def& lv = level_def_of(w.level);
    if(w.phase_ == wphase::INTRO)
    {
        tg.set_center_alignment();
        tg.generate(0, -20, lv.title, out);
        tg.generate(0, -8, lv.subtitle, out);
        tg.set_left_alignment();
    }
    else if(w.phase_ == wphase::WAVES && w.wave_delay > 0 &&
            (w.frames / 8) % 2 == 0)
    {
        tg.set_center_alignment();
        tg.generate(100, 40, "GO", out);
        tg.set_left_alignment();
    }
    else if(w.phase_ == wphase::BOSS_INTRO)
    {
        tg.set_center_alignment();
        tg.generate(0, -30, lv.boss_name, out);
        tg.generate(0, -18, lv.boss_line, out);
        if((w.frames / 8) % 2 == 0)
        {
            tg.generate(0, 4, "ATTENTION !", out);
        }
        tg.set_left_alignment();
    }
    else if(w.phase_ == wphase::CLEAR)
    {
        tg.set_center_alignment();
        bn::string<20> bonus = "BONUS ";
        bonus += bn::to_string<8>(w.bonus_pool);
        tg.generate(0, -18, bonus, out);
        if(w.perfect)
        {
            tg.generate(0, -4, "PARFAIT !", out);
        }
        tg.set_left_alignment();
    }

    // barre du boss (se remplit pendant l'intro)
    if((w.phase_ == wphase::BOSS_INTRO || w.phase_ == wphase::BOSS) &&
       w.boss.state != estate::DEAD)
    {
        const enemy_def& d = enemy_def_of(w.boss_active ? w.boss.kind
                                    : level_def_of(w.level).boss);
        int bmax = d.hp;
        int bseg = (w.boss.hp * 16 + bmax - 1) / bmax;
        if(w.phase_ == wphase::BOSS_INTRO)
        {
            bseg = bn::min(16, (140 - w.phase_timer) / 5);
        }
        for(int i = 0; i < 16; ++i)
        {
            bn::sprite_ptr s = bn::sprite_items::hpbar_gold.create_sprite(-64 + i * 8, 68);
            s.set_visible(i < bseg);
            out.push_back(bn::move(s));
        }
    }

    // KO ! a la mort du boss
    if(w.boss_ko_timer > 0)
    {
        tg.set_center_alignment();
        tg.generate(0, -44, "KO !", out);
        tg.set_left_alignment();
    }
}

}
