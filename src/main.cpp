#include "bn_core.h"
#include "bn_keypad.h"
#include "bn_random.h"
#include "bn_string.h"
#include "bn_fixed.h"
#include "bn_vector.h"
#include "bn_sprite_ptr.h"
#include "bn_sprite_tiles_ptr.h"
#include "bn_bg_palette_ptr.h"
#include "bn_sprite_text_generator.h"
#include "bn_regular_bg_ptr.h"
#include "bn_regular_bg_items_street.h"
#include "bn_sprite_items_hero.h"
#include "bn_sprite_items_enemy.h"
#include "bn_sound_items.h"
#include "bn_math.h"

#include "common_fixed_8x8_sprite_font.h"

namespace
{
constexpr bn::fixed floor_top = 100;   // minimal feet y (screen)
constexpr bn::fixed floor_bottom = 152; // maximal feet y (screen)
constexpr bn::fixed player_speed = 1.6;
constexpr int player_max_hp = 100;

enum class entity_state { idle, walk, attack, hurt, dead };

struct fighter
{
    bn::fixed x;            // world x
    bn::fixed y;            // feet screen y (depth)
    bn::fixed hp;
    int facing = 1;
    entity_state state = entity_state::idle;
    int timer = 0;
    int cooldown = 0;
    int anim_timer = 0;
    bn::optional<bn::sprite_ptr> sprite;
};

void refresh_sprite(fighter& f, bool is_hero, int cam_x)
{
    int frame = 0;
    switch(f.state)
    {
    case entity_state::walk:  frame = 1; break;
    case entity_state::attack: frame = 2; break;
    case entity_state::hurt:
    case entity_state::dead:  frame = 3; break;
    default: frame = 0; break;
    }

    if(! f.sprite)
    {
        f.sprite = is_hero ? bn::sprite_items::hero.create_sprite(frame, 0, 0)
                           : bn::sprite_items::enemy.create_sprite(frame, 0, 0);
    }
    else
    {
        if(is_hero)
            f.sprite->set_tiles(bn::sprite_items::hero.tiles_item().create_tiles(frame));
        else
            f.sprite->set_tiles(bn::sprite_items::enemy.tiles_item().create_tiles(frame));
    }

    f.sprite->set_x(f.x - cam_x - 120);
    f.sprite->set_y(f.y - 16 - 80);
    f.sprite->set_horizontal_flip(f.facing < 0);

    if(f.state == entity_state::dead)
    {
        f.sprite->set_vertical_flip(true);
        f.sprite->set_y(f.y - 8 - 80);
    }
}

struct wave_config
{
    int count = 0;
    int enemy_hp = 0;
    bn::fixed enemy_speed = 0;
    int enemy_damage = 0;
};

wave_config generate_wave(int wave_number)
{
    wave_config cfg;
    cfg.count = bn::min(2 + wave_number / 2, 7);
    cfg.enemy_hp = 2 + wave_number / 2;
    cfg.enemy_speed = bn::fixed(0.7) + bn::fixed(wave_number) / bn::fixed(16);
    if(cfg.enemy_speed > bn::fixed(1.7))
    {
        cfg.enemy_speed = bn::fixed(1.7);
    }
    cfg.enemy_damage = 4 + wave_number / 3;
    return cfg;
}

}

int main()
{
    bn::core::init();

    bn::random rng;
    bn::sprite_text_generator text_generator(common::fixed_8x8_sprite_font);

    bn::regular_bg_ptr bg = bn::regular_bg_items::street.create_bg(0, -48);


    bn::string<16> hud_lines[3];
    bn::vector<bn::sprite_ptr, 128> hud_sprites;

    fighter player;
    player.hp = player_max_hp;

    int score = 0;
    int wave_number = 0;
    wave_config cfg;
    bn::vector<fighter, 8> enemies;

    int cam_x = 0;
    int announce_timer = 0;
    bool game_over = false;
    bool in_title = true;

    auto clear_enemies = [&]()
    {
        for(fighter& e : enemies)
        {
            if(e.sprite)
            {
                e.sprite->set_visible(false);
                e.sprite.reset();
            }
        }
        enemies.clear();
    };

    auto start_wave = [&]()
    {
        ++wave_number;
        cfg = generate_wave(wave_number);
        clear_enemies();
        for(int i = 0; i < cfg.count; ++i)
        {
            fighter e;
            e.hp = cfg.enemy_hp;
            bool from_left = rng.get_int(2) == 0;
            e.x = from_left ? cam_x - 24 - rng.get_int(40)
                            : cam_x + 264 + rng.get_int(40);
            e.y = floor_top + bn::fixed(rng.get_int(int(floor_bottom - floor_top) + 1));
            e.facing = from_left ? 1 : -1;
            enemies.push_back(e);
        }
        bn::sound_items::sfx_wave.play();
        announce_timer = 90;
    };

    auto reset_game = [&]()
    {
        score = 0;
        wave_number = 0;
        game_over = false;
        player.hp = player_max_hp;
        player.x = 120;
        player.y = 130;
        player.facing = 1;
        player.state = entity_state::idle;
        cam_x = 0;
        start_wave();
    };

    // Title screen
    hud_sprites.clear();
    text_generator.set_center_alignment(); text_generator.generate(0, -44, "STREET OF PORTERIE", hud_sprites); text_generator.set_left_alignment();
    text_generator.set_center_alignment(); text_generator.generate(0, -20, "PROCEDURAL BRAWLER", hud_sprites); text_generator.set_left_alignment();
    text_generator.set_center_alignment(); text_generator.generate(0, 8, "A PUNCH  B KICK", hud_sprites); text_generator.set_left_alignment();
    text_generator.set_center_alignment(); text_generator.generate(0, 24, "DPAD MOVE", hud_sprites); text_generator.set_left_alignment();
    text_generator.set_center_alignment(); text_generator.generate(0, 48, "PRESS START", hud_sprites); text_generator.set_left_alignment();

    while(true)
    {
        if(in_title)
        {
            if(bn::keypad::start_pressed())
            {
                hud_sprites.clear();
                in_title = false;
                reset_game();
            }
        }
        else if(game_over)
        {
            if(bn::keypad::start_pressed())
            {
                hud_sprites.clear();
                reset_game();
                game_over = false;
            }
        }
        else
        {
            // ----- player update -----
            bool moving = false;
            if(player.state != entity_state::hurt && player.state != entity_state::attack)
            {
                if(bn::keypad::left_held())
                {
                    player.x -= player_speed;
                    player.facing = -1;
                    moving = true;
                }
                else if(bn::keypad::right_held())
                {
                    player.x += player_speed;
                    player.facing = 1;
                    moving = true;
                }
                if(bn::keypad::up_held())
                {
                    player.y -= player_speed;
                    moving = true;
                }
                else if(bn::keypad::down_held())
                {
                    player.y += player_speed;
                    moving = true;
                }

                if(bn::keypad::a_pressed())
                {
                    player.state = entity_state::attack;
                    player.timer = 14;
                    bn::sound_items::sfx_punch.play();
                }
                else if(bn::keypad::b_pressed())
                {
                    player.state = entity_state::attack;
                    player.timer = 20;
                    bn::sound_items::sfx_punch.play();
                }
                else if(moving)
                {
                    player.state = entity_state::walk;
                }
                else
                {
                    player.state = entity_state::idle;
                }
            }
            else
            {
                --player.timer;
                if(player.timer <= 0)
                {
                    if(player.state == entity_state::hurt)
                    {
                        player.cooldown = 10;
                    }
                    player.state = entity_state::idle;
                }
            }

            player.y = bn::clamp(player.y, floor_top, floor_bottom);
            player.x = bn::max(player.x, bn::fixed(cam_x + 12));
            player.x = bn::min(player.x, bn::fixed(cam_x + 228));

            // ----- attack resolution -----
            if(player.state == entity_state::attack && player.timer == 8)
            {
                bn::fixed range = 30;
                for(fighter& e : enemies)
                {
                    if(e.state == entity_state::dead)
                    {
                        continue;
                    }
                    bn::fixed dx = e.x - player.x;
                    bn::fixed dy = e.y - player.y;
                    if(dx * player.facing >= bn::fixed(4) && dx * player.facing <= range &&
                       bn::abs(dy) < 12)
                    {
                        e.hp -= 2;
                        e.x += player.facing * 14;
                        bn::sound_items::sfx_hurt.play();
                        if(e.hp <= 0)
                        {
                            e.state = entity_state::dead;
                            e.timer = 40;
                            score += 100;
                            bn::sound_items::sfx_ko.play();
                        }
                        else
                        {
                            e.state = entity_state::hurt;
                            e.timer = 16;
                        }
                    }
                }
            }

            // ----- enemies update -----
            for(fighter& e : enemies)
            {
                if(e.state == entity_state::dead)
                {
                    --e.timer;
                    if(e.timer <= 0 && e.sprite)
                    {
                        e.sprite.reset();
                    }
                    continue;
                }

                if(e.state == entity_state::hurt)
                {
                    --e.timer;
                    if(e.timer <= 0)
                    {
                        e.state = entity_state::idle;
                    }
                }
                else if(e.state == entity_state::attack)
                {
                    --e.timer;
                    if(e.timer == 10)
                    {
                        bn::fixed dx = player.x - e.x;
                        bn::fixed dy = player.y - e.y;
                        if(bn::abs(dx) < 26 && bn::abs(dy) < 12 &&
                           player.state != entity_state::hurt)
                        {
                            player.hp -= cfg.enemy_damage;
                            player.x -= e.facing * 18;
                            player.state = entity_state::hurt;
                            player.timer = 24;
                            bn::sound_items::sfx_hurt.play();
                        }
                    }
                    if(e.timer <= 0)
                    {
                        e.state = entity_state::idle;
                        e.cooldown = 40 + rng.get_int(30);
                    }
                }
                else if(player.state != entity_state::hurt)
                {
                    bn::fixed dx = player.x - e.x;
                    bn::fixed dy = player.y - e.y;
                    e.facing = dx < 0 ? -1 : 1;
                    if(bn::abs(dx) < 22 && bn::abs(dy) < 10)
                    {
                        if(e.cooldown > 0)
                        {
                            --e.cooldown;
                        }
                        else
                        {
                            e.state = entity_state::attack;
                            e.timer = 22;
                        }
                    }
                    else
                    {
                        e.x += bn::clamp(dx, -cfg.enemy_speed, cfg.enemy_speed);
                        e.y += bn::clamp(dy, -cfg.enemy_speed, cfg.enemy_speed);
                        e.y = bn::clamp(e.y, floor_top, floor_bottom);
                        e.state = entity_state::walk;
                    }
                }

                // bounce dead enemies off camera edges
                e.x = bn::max(e.x, bn::fixed(cam_x - 40));
                e.x = bn::min(e.x, bn::fixed(cam_x + 280));
            }

            // ----- camera -----
            int target_cam = (player.x.integer() - 120);
            cam_x = (cam_x * 3 + target_cam + 3) / 4;
            bg.set_x(8 - cam_x);
            bg.set_y(-48);

            // ----- draw entities -----
            refresh_sprite(player, true, cam_x);
            for(fighter& e : enemies)
            {
                if(e.state != entity_state::dead || e.timer > 0)
                {
                    refresh_sprite(e, false, cam_x);
                    if(e.state == entity_state::dead && e.sprite)
                    {
                        e.sprite->set_tiles(bn::sprite_items::enemy.tiles_item().create_tiles(3));
                        if((e.timer / 4) % 2 == 0 && e.sprite)
                        {
                            e.sprite->set_visible(false);
                        }
                        else if(e.sprite)
                        {
                            e.sprite->set_visible(true);
                        }
                    }
                }
            }

            // ----- wave / game over transitions -----
            bool all_dead = true;
            for(fighter& e : enemies)
            {
                if(e.state != entity_state::dead)
                {
                    all_dead = false;
                    break;
                }
            }
            if(all_dead && enemies.empty() == false && announce_timer <= 0)
            {
                // let the KO flash finish before cleaning up
                bool flash_done = true;
                for(fighter& e : enemies)
                {
                    if(e.timer > 0)
                    {
                        flash_done = false;
                    }
                }
                if(flash_done)
                {
                    start_wave();
                    player.hp = bn::min(player.hp + 15, bn::fixed(player_max_hp));
                }
            }

            if(player.hp <= 0)
            {
                game_over = true;
                hud_sprites.clear();
                clear_enemies();
                if(player.sprite)
                {
                    player.sprite->set_tiles(bn::sprite_items::hero.tiles_item().create_tiles(3));
                }
            }

            if(announce_timer > 0)
            {
                --announce_timer;
            }

            // ----- HUD -----
            hud_sprites.clear();
            hud_lines[0] = "HP ";
            hud_lines[0] += bn::to_string<16>(bn::max(player.hp.integer(), 0));
            hud_lines[1] = "WAVE ";
            hud_lines[1] += bn::to_string<16>(wave_number);
            hud_lines[2] = "SCORE ";
            hud_lines[2] += bn::to_string<16>(score);
            text_generator.generate(-116, -76, hud_lines[0], hud_sprites);
            text_generator.set_right_alignment();
            text_generator.generate(116, -76, hud_lines[1], hud_sprites);
            text_generator.set_left_alignment();
            text_generator.generate(-116, 68, hud_lines[2], hud_sprites);
            if(announce_timer > 0)
            {
                text_generator.set_center_alignment(); text_generator.generate(0, -30, "WAVE INCOMING", hud_sprites); text_generator.set_left_alignment();
            }
        }

        if(game_over && ! in_title)
        {
            hud_sprites.clear();
            text_generator.set_center_alignment(); text_generator.generate(0, -20, "GAME OVER", hud_sprites); text_generator.set_left_alignment();
            text_generator.set_center_alignment(); text_generator.generate(0, 0, "PRESS START", hud_sprites); text_generator.set_left_alignment();
            text_generator.set_center_alignment(); text_generator.generate(0, 20, "SCORE ", hud_sprites); text_generator.set_left_alignment();
        }

        bn::core::update();
    }

    return 0;
}
