#include "bn_core.h"
#include "bn_sprite_palettes.h"
#include "bn_bg_palettes.h"
#include "bn_keypad.h"
#include "bn_string.h"
#include "bn_sram.h"
#include "bn_optional.h"
#include "bn_vector.h"
#include "bn_sprite_ptr.h"
#include "bn_sprite_text_generator.h"
#include "bn_sprite_items_hero1.h"
#include "bn_sprite_items_hero2.h"
#include "bn_sound_items.h"

#include "world.hpp"

#include "common_fixed_8x8_sprite_font.h"

namespace
{
struct hiscore_data
{
    unsigned magic;
    int score;
};
constexpr unsigned hiscore_magic = 0x504F5254;  // "PORT"

int read_hiscore()
{
    hiscore_data d{0, 0};
    bn::sram::read(d);
    return d.magic == hiscore_magic ? d.score : 0;
}

void write_hiscore(int score)
{
    if(score > read_hiscore())
    {
        hiscore_data d{hiscore_magic, score};
        bn::sram::write(d);
    }
}

enum class scene : unsigned char { TITLE, STORY, SELECT, OPTIONS, PLAY, GAMEOVER, WIN };

void fade_out()
{
    for(int i = 1; i <= 8; ++i)
    {
        bn::bg_palettes::set_fade(bn::color(0, 0, 0), bn::fixed(i) / 8);
        bn::sprite_palettes::set_fade(bn::color(0, 0, 0), bn::fixed(i) / 8);
        bn::core::update();
    }
}

void fade_in()
{
    for(int i = 7; i >= 0; --i)
    {
        bn::bg_palettes::set_fade(bn::color(0, 0, 0), bn::fixed(i) / 8);
        bn::sprite_palettes::set_fade(bn::color(0, 0, 0), bn::fixed(i) / 8);
        bn::core::update();
    }
    bn::bg_palettes::set_fade(bn::color(0, 0, 0), 0);
    bn::sprite_palettes::set_fade(bn::color(0, 0, 0), 0);
}

void gen_centered(bn::sprite_text_generator& tg, bn::vector<bn::sprite_ptr, 64>& out,
                  bn::fixed y, const bn::string_view& text)
{
    tg.set_center_alignment();
    tg.generate(0, y, text, out);
    tg.set_left_alignment();
}
}

int main()
{
    bn::core::init();
    bn::bg_palettes::set_transparent_color(bn::color(3, 3, 12));

    bn::sprite_text_generator text_generator(common::fixed_8x8_sprite_font);
    bn::vector<bn::sprite_ptr, 64> ui_sprites;
    int story_page = 0;
    game::world w;
    scene sc = scene::TITLE;
    int hiscore = read_hiscore();
    int continue_timer = 0;
    int death_pause = 0;
    bool paused = false;
    bn::optional<bn::sprite_ptr> sel_h1, sel_h2;

    auto build_title = [&]()
    {
        ui_sprites.clear();
        gen_centered(text_generator, ui_sprites, -44, "STREET OF PORTERIE");
        gen_centered(text_generator, ui_sprites, -32, "EN ROUTE POUR LES BURGERS");
        gen_centered(text_generator, ui_sprites, 0, "START : JOUER");
        gen_centered(text_generator, ui_sprites, 70, "SELECT : OPTIONS");
        gen_centered(text_generator, ui_sprites, 14, "A POING  B PIED");
        gen_centered(text_generator, ui_sprites, 26, "L SAUT  A+B SPECIAL");
        bn::string<24> hi_txt = "RECORD ";
        hi_txt += bn::to_string<10>(hiscore);
        gen_centered(text_generator, ui_sprites, 48, hi_txt);
        bn::string<24> df_txt = "B : DIFFICULTE ";
        df_txt += w.difficulty == 0 ? "FACILE" : (w.difficulty == 1 ? "NORMAL" : "ARCADE");
        gen_centered(text_generator, ui_sprites, 60, df_txt);
    };

    auto build_select = [&]()
    {
        ui_sprites.clear();
        gen_centered(text_generator, ui_sprites, -50, "CHOISIS TON HEROS");
        gen_centered(text_generator, ui_sprites, 30,
                     w.hero_id ? "OIZE : LENT ET FORT" : "NEWA : RAPIDE ET VIF");
        gen_centered(text_generator, ui_sprites, 42,
                     w.hero_id ? "FRAPPES ET VIE ++" : "VITESSE ++");
        gen_centered(text_generator, ui_sprites, 58, "GAUCHE/DROITE puis A");
        gen_centered(text_generator, ui_sprites, 70,
                     w.two_player ? "MODE : 2 JOUEURS ALTERNES" : "SELECT : 2 JOUEURS");
    };

    auto build_options = [&]()
    {
        ui_sprites.clear();
        gen_centered(text_generator, ui_sprites, -50, "OPTIONS");
        bn::string<28> df = "DIFFICULTE : ";
        df += w.difficulty == 0 ? "FACILE" : (w.difficulty == 1 ? "NORMAL" : "ARCADE");
        gen_centered(text_generator, ui_sprites, -20, df);
        gen_centered(text_generator, ui_sprites, -4,
                     w.two_player ? "MODE : 2 JOUEURS ALTERNES" : "MODE : 1 JOUEUR");
        gen_centered(text_generator, ui_sprites, 16, "B : EFFACER LE RECORD");
        gen_centered(text_generator, ui_sprites, 36, "START : RETOUR");
        gen_centered(text_generator, ui_sprites, 52, "GAUCHE/DROITE : DIFFICULTE");
        gen_centered(text_generator, ui_sprites, 64, "A : MODE JOUEURS");
    };

    auto build_story = [&](int page)
    {
        ui_sprites.clear();
        if(page == 0)
        {
            gen_centered(text_generator, ui_sprites, -20, "CE SOIR, NEWA ET OIZE");
            gen_centered(text_generator, ui_sprites, -8, "VEULENT S'ACHETER");
            gen_centered(text_generator, ui_sprites, 4, "DES BURGERS.");
        }
        else if(page == 1)
        {
            gen_centered(text_generator, ui_sprites, -20, "MAIS LA FILE DU KEBAB");
            gen_centered(text_generator, ui_sprites, -8, "EST BARREEE");
            gen_centered(text_generator, ui_sprites, 4, "PAR DES LASCARS !");
        }
        else
        {
            gen_centered(text_generator, ui_sprites, -20, "EN ROUTE POUR");
            gen_centered(text_generator, ui_sprites, -8, "LES BURGERS !");
        }
        gen_centered(text_generator, ui_sprites, 40, "A/START : SUITE");
    };

    build_title();

    while(true)
    {
        if(sc == scene::TITLE)
        {
            if(bn::keypad::b_pressed())
            {
                w.difficulty = (w.difficulty + 1) % 3;
                build_title();
            }
            if(bn::keypad::start_pressed())
            {
                fade_out();
                ui_sprites.clear();
                sc = scene::STORY;
                story_page = 0;
                build_story(story_page);
                fade_in();
            }
            if(bn::keypad::select_pressed())
            {
                ui_sprites.clear();
                sc = scene::OPTIONS;
                build_options();
            }
        }
        else if(sc == scene::OPTIONS)
        {
            if(bn::keypad::left_pressed() || bn::keypad::right_pressed())
            {
                w.difficulty = (w.difficulty + 1) % 3;
                bn::sound_items::sfx_punch.play_optional();
                build_options();
            }
            if(bn::keypad::a_pressed())
            {
                w.two_player = ! w.two_player;
                bn::sound_items::sfx_whistle.play_optional();
                build_options();
            }
            if(bn::keypad::b_pressed())
            {
                write_hiscore(0);
                hiscore = 0;
                bn::sound_items::sfx_ko.play_optional();
                build_options();
            }
            if(bn::keypad::start_pressed())
            {
                ui_sprites.clear();
                sc = scene::TITLE;
                build_title();
            }
        }
        else if(sc == scene::STORY)
        {
            if(bn::keypad::a_pressed() || bn::keypad::start_pressed())
            {
                ++story_page;
                if(story_page >= 3)
                {
                    ui_sprites.clear();
                    sc = scene::SELECT;
                    sel_h1 = bn::sprite_items::hero1.create_sprite(-50, -6, 0);
                    sel_h2 = bn::sprite_items::hero2.create_sprite(50, -6, 0);
                    build_select();
                }
                else
                {
                    build_story(story_page);
                }
            }
        }
        else if(sc == scene::SELECT)
        {
            if(bn::keypad::left_pressed() || bn::keypad::right_pressed())
            {
                w.hero_id = w.hero_id ? 0 : 1;
                bn::sound_items::sfx_punch.play_optional();
                build_select();
            }
            if(bn::keypad::select_pressed())
            {
                w.two_player = ! w.two_player;
                bn::sound_items::sfx_whistle.play_optional();
                build_select();
            }
            if(sel_h1)
            {
                sel_h1->set_visible(w.hero_id == 0);
                sel_h1->set_y(-6);
            }
            if(sel_h2)
            {
                sel_h2->set_visible(w.hero_id == 1);
            }
            if(bn::keypad::a_pressed())
            {
                fade_out();
                sel_h1.reset();
                sel_h2.reset();
                ui_sprites.clear();
                w.level = 0;
                w.score = 0;
                w.lives = 3;
                w.continues = 2;
                bn::bg_palettes::set_transparent_color(bn::color(0, 0, 0));
                game::world_start(w);
                sc = scene::PLAY;
                fade_in();
            }
        }
        else if(sc == scene::PLAY)
        {
            if(bn::keypad::start_pressed())
            {
                paused = ! paused;
            }
            if(paused)
            {
                ui_sprites.clear();
                gen_centered(text_generator, ui_sprites, 0, "PAUSE");
                bn::core::update();
                continue;
            }
            bool level_done = false;
            bool player_dead = false;
            game::world_update(w, level_done, player_dead);
            game::world_draw(w);

            ui_sprites.clear();
            game::hud(w, text_generator, ui_sprites);

            if(player_dead && death_pause == 0)
            {
                death_pause = 80;  // laisse l'animation de chute se jouer
            }
            if(death_pause > 0)
            {
                --death_pause;
                if(death_pause == 0)
                {
                    --w.lives;
                    if(w.lives > 0)
                    {
                        if(w.two_player)
                        {
                            w.hero_id = w.hero_id ? 0 : 1;   // l'autre joueur prend le relais
                        }
                        game::world_start(w);  // respawn au début du niveau
                    }
                    else
                    {
                        game::world_clear(w);
                        if(w.continues > 0)
                        {
                            fade_out();
                            sc = scene::GAMEOVER;
                            bn::bg_palettes::set_transparent_color(bn::color(8, 2, 2));
                            continue_timer = 9 * 60;
                            ui_sprites.clear();
                            gen_centered(text_generator, ui_sprites, -60, "GAME OVER");
                            gen_centered(text_generator, ui_sprites, -30, "CONTINUE ?");
                            fade_in();
                        }
                        else
                        {
                            write_hiscore(w.score);
                            hiscore = read_hiscore();
                            sc = scene::TITLE;
                            build_title();
                        }
                    }
                }
            }

            if(level_done && death_pause == 0)
            {
                for(int i = 1; i <= 8; ++i)
                {
                    bn::bg_palettes::set_fade(bn::color(0, 0, 0), bn::fixed(i) / 8);
                    bn::sprite_palettes::set_fade(bn::color(0, 0, 0), bn::fixed(i) / 8);
                    bn::core::update();
                }
                ++w.level;
                if(w.level >= game::level_count)
                {
                    game::world_clear(w);
                    write_hiscore(w.score);
                    hiscore = read_hiscore();
                    sc = scene::WIN;
                    bn::bg_palettes::set_transparent_color(bn::color(20, 10, 2));
                    ui_sprites.clear();
                    bn::string<20> fin = "SCORE ";
                    fin += bn::to_string<10>(w.score);
                    gen_centered(text_generator, ui_sprites, -30, "LES BURGERS SONT SAUVES !");
                    gen_centered(text_generator, ui_sprites, -10, "VICTOIRE !");
                    gen_centered(text_generator, ui_sprites, 16, fin);
                    gen_centered(text_generator, ui_sprites, 40, "START : MENU");
                }
                else
                {
                    game::world_start(w);
                }
                paused = false;
                for(int i = 7; i >= 0; --i)
                {
                    bn::bg_palettes::set_fade(bn::color(0, 0, 0), bn::fixed(i) / 8);
                    bn::sprite_palettes::set_fade(bn::color(0, 0, 0), bn::fixed(i) / 8);
                    bn::core::update();
                }
                bn::bg_palettes::set_fade(bn::color(0, 0, 0), 0);
                bn::sprite_palettes::set_fade(bn::color(0, 0, 0), 0);
            }
        }
        else if(sc == scene::GAMEOVER)
        {
            --continue_timer;
            bn::string<20> cd = "START : ";
            cd += bn::to_string<4>(continue_timer / 60 + 1);
            ui_sprites.clear();
            gen_centered(text_generator, ui_sprites, -30, "CONTINUE ?");
            gen_centered(text_generator, ui_sprites, 0, cd);
            gen_centered(text_generator, ui_sprites, 30, "CREDITS RESTANTS :");
            gen_centered(text_generator, ui_sprites, 42, bn::to_string<4>(w.continues).c_str());
            if(bn::keypad::start_pressed())
            {
                fade_out();
                --w.continues;
                w.lives = 3;
                ui_sprites.clear();
                bn::bg_palettes::set_transparent_color(bn::color(0, 0, 0));
                game::world_start(w);
                sc = scene::PLAY;
                fade_in();
            }
            else if(continue_timer <= 0)
            {
                write_hiscore(w.score);
                hiscore = read_hiscore();
                ui_sprites.clear();
                bn::bg_palettes::set_transparent_color(bn::color(3, 3, 12));
                sc = scene::TITLE;
                build_title();
            }
        }
        else if(sc == scene::WIN)
        {
            if(bn::keypad::start_pressed())
            {
                ui_sprites.clear();
                bn::bg_palettes::set_transparent_color(bn::color(3, 3, 12));
                sc = scene::TITLE;
                build_title();
            }
        }

        bn::core::update();
    }

    return 0;
}
