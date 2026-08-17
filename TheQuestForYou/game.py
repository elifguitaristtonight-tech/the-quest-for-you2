"""Main game controller: state machine, gameplay loop, menus, boss fight,
and the final cinematic. THE QUEST FOR YOU."""
import math

import pygame

import audio
import boss as boss_mod
import camera as camera_mod
import enemy as enemy_mod
import level as level_mod
import particles as particles_mod
import player as player_mod
import save_system
import settings
import sprites
import ui

# states
MENU, OPTIONS, CREDITS, PLAYING, PAUSED, GAMEOVER, FINAL = range(7)

KEY_LEFT = (pygame.K_a, pygame.K_LEFT)
KEY_RIGHT = (pygame.K_d, pygame.K_RIGHT)
KEY_RUN = (pygame.K_LSHIFT, pygame.K_RSHIFT)


class Game:
    def __init__(self, screen):
        self.screen = screen
        self.clock = pygame.time.Clock()
        self.running = True
        self.tick = 0
        self.audio = audio.AudioManager()
        self.particles = particles_mod.ParticleSystem()
        self.camera = camera_mod.Camera(settings.SCREEN_W, settings.SCREEN_H)
        self.save = save_system.load()
        self.score = 0

        self.state = MENU
        self.sel = 0
        self.menu_options = []
        self._refresh_main_menu()

        self.current_stage = None
        self.level = None
        self.player = None
        self.enemies = []
        self.boss = None
        self.respawn = (100, 100)
        self.completing = False
        self.door_open = False

        self.banner_msg = None
        self.banner_timer = 0
        self.banner_color = (255, 230, 120)

        self.trans_state = None      # 'out' | 'in'
        self.trans_alpha = 0
        self.trans_cb = None

        # input edges (reset each frame)
        self.e_jump = self.e_attack = self.e_interact = False
        # test hooks
        self.test_actions = None

        # menu background scene
        self._menu_bg = self._make_menu_bg()
        self._menu_clouds = [(i * 320, 80 + (i * 53) % 180, 0.7 + (i % 3) * 0.3) for i in range(6)]

    # ================= menu helpers =================
    def _refresh_main_menu(self):
        opts = ["PLAY"]
        if save_system.has_continue(self.save):
            opts.append("CONTINUE")
        opts += ["OPTIONS", "CREDITS", "QUIT"]
        self.menu_options = opts
        self.sel = 0

    def _make_menu_bg(self):
        s = pygame.Surface((settings.SCREEN_W, settings.SCREEN_H))
        for y in range(settings.SCREEN_H):
            t = y / settings.SCREEN_H
            col = (int(70 + 60 * t), int(50 + 90 * t), int(110 + 90 * t))
            pygame.draw.line(s, col, (0, y), (settings.SCREEN_W, y))
        return s

    # ================= stage loading =================
    def start_new_game(self):
        self.score = 0
        self.load_stage("level1")

    def continue_game(self):
        idx = self.save.get("highest_unlocked", 0)
        idx = max(0, min(idx, len(settings.STAGES) - 1))
        self.score = self.save.get("total_score", 0)
        stage = settings.STAGES[idx]
        if stage == "final":
            stage = "level3"
        self.load_stage(stage)

    def load_stage(self, stage, from_checkpoint=False):
        self.current_stage = stage
        self.completing = False
        self.door_open = False
        self.particles.clear()
        self.enemies = []
        self.boss = None
        self.banner_timer = 0

        if stage == "final":
            self._start_final_scene()
            return

        self.level = level_mod.Level(stage)
        self.camera.resize(self.level.width, self.level.height)
        spawn = self.respawn if from_checkpoint else self.level.spawn
        if not from_checkpoint:
            self.respawn = self.level.spawn
        self.player = player_mod.Player(*spawn)
        self.camera.snap_to(self.player.rect)
        for (ex, ey, kind) in self.level.enemy_spawns:
            self.enemies.append(enemy_mod.Enemy(ex, ey, kind))

        if stage == "boss":
            gx, gy = self.level.boss_spawn or (self.level.width // 2, self.level.height // 2)
            floor_top = self._floor_top_at(gx)
            self.boss = boss_mod.Boss(gx, floor_top, settings.TILE,
                                      self.level.width - settings.TILE)
            self.set_banner("SHADOW GUARDIAN", 120, (200, 120, 255))
            self._boss_intro = 90

        self.state = PLAYING
        self.audio.play_music(stage)

    def _floor_top_at(self, x):
        col = [s for s in self.level.solids if s.left <= x <= s.right]
        return min((r.top for r in col), default=self.level.height - settings.TILE)

    def next_stage(self):
        idx = settings.STAGES.index(self.current_stage)
        if idx + 1 < len(settings.STAGES):
            return settings.STAGES[idx + 1]
        return None

    def _complete_stage(self):
        # record progress
        if self.current_stage not in self.save["completed"]:
            self.save["completed"].append(self.current_stage)
        idx = settings.STAGES.index(self.current_stage)
        self.save["highest_unlocked"] = max(self.save.get("highest_unlocked", 0), idx + 1)
        self.save["total_score"] = self.score
        save_system.save(self.save)
        self._refresh_main_menu()
        nxt = self.next_stage()
        if nxt is None:
            self.state = MENU
            self.audio.play_music(None)
        else:
            self.load_stage(nxt)

    # ================= banners / transitions =================
    def set_banner(self, msg, frames, color=(255, 230, 120)):
        self.banner_msg = msg
        self.banner_timer = frames
        self.banner_color = color

    def start_transition(self, cb):
        if self.trans_state is None:
            self.trans_state = "out"
            self.trans_alpha = 0
            self.trans_cb = cb

    # ================= input =================
    def _handle_events(self):
        self.e_jump = self.e_attack = self.e_interact = False
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                self.running = False
            elif ev.type == pygame.KEYDOWN:
                self._on_keydown(ev.key)

    def _on_keydown(self, key):
        if self.state in (MENU, OPTIONS, CREDITS, GAMEOVER):
            self._menu_keydown(key)
        elif self.state == PAUSED:
            self._pause_keydown(key)
        elif self.state == PLAYING:
            if key == pygame.K_ESCAPE:
                self.state = PAUSED
                self.sel = 0
                self.audio.pause()
            elif key == pygame.K_SPACE:
                self.e_jump = True
            elif key == pygame.K_e:
                self.e_attack = True
                self.e_interact = True
        elif self.state == FINAL:
            if self.final_phase == "options":
                self._final_options_keydown(key)

    def _menu_keydown(self, key):
        opts = self._current_menu_options()
        if key in (pygame.K_UP, pygame.K_w):
            self.sel = (self.sel - 1) % len(opts)
            self.audio.play_sfx("menu")
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.sel = (self.sel + 1) % len(opts)
            self.audio.play_sfx("menu")
        elif key in (pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d) and self.state == OPTIONS:
            self._options_adjust(-1 if key in (pygame.K_LEFT, pygame.K_a) else 1)
        elif key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            self.audio.play_sfx("select")
            self._menu_select(opts[self.sel])
        elif key == pygame.K_ESCAPE and self.state in (OPTIONS, CREDITS):
            self.state = MENU
            self._refresh_main_menu()

    def _current_menu_options(self):
        if self.state == MENU:
            return self.menu_options
        if self.state == OPTIONS:
            return ["MUSIC VOLUME", "SFX VOLUME", "BACK"]
        if self.state == CREDITS:
            return ["BACK"]
        if self.state == GAMEOVER:
            return ["RETRY", "MAIN MENU"]
        return []

    def _options_adjust(self, d):
        if self.sel == 0:
            self.audio.set_music_volume(self.audio.music_volume + d * 0.1)
        elif self.sel == 1:
            self.audio.set_sfx_volume(self.audio.sfx_volume + d * 0.1)
            self.audio.play_sfx("menu")

    def _menu_select(self, opt):
        if self.state == MENU:
            if opt == "PLAY":
                self.start_new_game()
            elif opt == "CONTINUE":
                self.continue_game()
            elif opt == "OPTIONS":
                self.state = OPTIONS
                self.sel = 0
            elif opt == "CREDITS":
                self.state = CREDITS
                self.sel = 0
            elif opt == "QUIT":
                self.running = False
        elif self.state == OPTIONS:
            if opt == "BACK":
                self.state = MENU
                self._refresh_main_menu()
        elif self.state == CREDITS:
            self.state = MENU
            self._refresh_main_menu()
        elif self.state == GAMEOVER:
            if opt == "RETRY":
                self.load_stage(self.current_stage, from_checkpoint=True)
            else:
                self.state = MENU
                self.audio.play_music(None)
                self._refresh_main_menu()

    def _pause_keydown(self, key):
        opts = ["RESUME", "RESTART LEVEL", "MAIN MENU"]
        if key in (pygame.K_UP, pygame.K_w):
            self.sel = (self.sel - 1) % len(opts)
            self.audio.play_sfx("menu")
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.sel = (self.sel + 1) % len(opts)
            self.audio.play_sfx("menu")
        elif key == pygame.K_ESCAPE:
            self.state = PLAYING
            self.audio.resume()
        elif key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            self.audio.play_sfx("select")
            choice = opts[self.sel]
            if choice == "RESUME":
                self.state = PLAYING
                self.audio.resume()
            elif choice == "RESTART LEVEL":
                self.audio.resume()
                self.load_stage(self.current_stage, from_checkpoint=True)
            else:
                self.state = MENU
                self.audio.play_music(None)
                self._refresh_main_menu()

    def _gameplay_input(self):
        if self.test_actions is not None:
            a = self.test_actions
            return {"left": "left" in a, "right": "right" in a, "run": "run" in a,
                    "jump_held": "jump" in a, "jump": self.e_jump, "attack": self.e_attack}
        keys = pygame.key.get_pressed()
        return {
            "left": any(keys[k] for k in KEY_LEFT),
            "right": any(keys[k] for k in KEY_RIGHT),
            "run": any(keys[k] for k in KEY_RUN),
            "jump_held": keys[pygame.K_SPACE],
            "jump": self.e_jump,
            "attack": self.e_attack,
        }

    # ================= update =================
    def update(self):
        self.tick += 1
        self.audio.update()
        if self.banner_timer > 0:
            self.banner_timer -= 1
        self._update_transition()
        if self.state == PLAYING and self.trans_state is None:
            self._update_playing()
        elif self.state == FINAL:
            self._update_final()
        self.particles.update()

    def _update_transition(self):
        if self.trans_state == "out":
            self.trans_alpha += 20
            if self.trans_alpha >= 255:
                self.trans_alpha = 255
                if self.trans_cb:
                    cb = self.trans_cb
                    self.trans_cb = None
                    cb()
                self.trans_state = "in"
        elif self.trans_state == "in":
            self.trans_alpha -= 20
            if self.trans_alpha <= 0:
                self.trans_alpha = 0
                self.trans_state = None

    def _update_playing(self):
        lvl = self.level
        for mp in lvl.moving_platforms:
            mp.update()

        inp = self._gameplay_input()
        solids = lvl.solids_near(self.player.rect)
        self.player.update(inp, solids, lvl.moving_platforms, self.particles, self.audio)

        # enemies
        for e in self.enemies:
            if e.alive:
                e.update(lvl.solids_near(e.rect))
        self.enemies = [e for e in self.enemies if e.alive]

        if not self.player.dying:
            self._player_vs_enemies()
            self._player_vs_collectibles()
            self._player_vs_hazards()
            self._player_vs_checkpoints()
            if self.boss:
                self._update_boss()
            elif lvl.exit_rect and not self.completing:
                if self.player.rect.colliderect(lvl.exit_rect):
                    self._reach_exit()

        # death / fall
        if self.player.rect.top > lvl.height + 100 and not self.player.dying:
            self.player.start_death(self.audio)
        if self.player.dying and not self.player.alive:
            self.state = GAMEOVER
            self.sel = 0

        self.camera.update(self.player.rect)

    def _player_vs_enemies(self):
        p = self.player
        atk = p.get_attack_rect()
        for e in self.enemies:
            if e.dying:
                continue
            if atk and atk.colliderect(e.rect):
                e.take_hit(self.particles, self.audio)
                self.score += 50
                continue
            if p.rect.colliderect(e.rect):
                stomp = p.vy > 0 and (p.rect.bottom - p.vy) <= e.rect.top + 14
                if stomp:
                    e.take_hit(self.particles, self.audio)
                    p.bounce()
                    self.score += 50
                else:
                    p.take_damage(e.rect.centerx, self.particles, self.audio)

    def _player_vs_collectibles(self):
        p = self.player
        for item in self.level.collectibles:
            if item["alive"] and p.rect.colliderect(item["rect"]):
                item["alive"] = False
                if item["type"] == "heart":
                    self.score += settings.HEART_SCORE
                    self.audio.play_sfx("heart")
                    self.particles.collect_heart(item["rect"].centerx, item["rect"].centery)
                else:
                    self.score += settings.STAR_SCORE
                    self.audio.play_sfx("star")
                    self.particles.collect_star(item["rect"].centerx, item["rect"].centery)
        self.level.collectibles = [i for i in self.level.collectibles if i["alive"]]

    def _player_vs_hazards(self):
        p = self.player
        for rect, kind in self.level.hazards:
            if p.rect.colliderect(rect):
                if kind == "water":
                    p.start_death(self.audio)
                else:
                    p.take_damage(rect.centerx, self.particles, self.audio)

    def _player_vs_checkpoints(self):
        for cp in self.level.checkpoints:
            if not cp["active"] and self.player.rect.colliderect(cp["rect"]):
                cp["active"] = True
                self.respawn = (cp["x"], cp["y"] - 4)
                self.set_banner("CHECKPOINT!", 90, (140, 240, 170))
                self.audio.play_sfx("checkpoint")
                self.particles.checkpoint(cp["rect"].centerx, cp["rect"].centery)

    def _reach_exit(self):
        self.completing = True
        self.door_open = True
        self.audio.play_sfx("door")
        self.particles.door(self.level.exit_rect.centerx, self.level.exit_rect.centery)
        self.score += settings.LEVEL_CLEAR_SCORE
        self.audio.play_sfx("transition")
        self.start_transition(self._complete_stage)

    def _update_boss(self):
        b = self.boss
        if getattr(self, "_boss_intro", 0) > 0:
            self._boss_intro -= 1
            if self._boss_intro <= 0:
                b.active = True
        b.update(self.player, self.particles, self.audio)
        p = self.player
        # orbs
        for o in list(b.orbs):
            if o.rect.colliderect(p.rect):
                p.take_damage(o.rect.centerx, self.particles, self.audio)
                if o in b.orbs:
                    b.orbs.remove(o)
        # shockwave
        if b.shock_timer > 0 and p.on_ground and b.shock_rect.colliderect(p.rect):
            p.take_damage(p.rect.centerx, self.particles, self.audio)
        # damage boss
        if not b.dying:
            atk = p.get_attack_rect()
            if b.vulnerable and atk and atk.colliderect(b.rect):
                b.take_damage(self.particles, self.audio)
            elif p.rect.colliderect(b.rect):
                stomp = (b.vulnerable and p.vy > 0 and
                         (p.rect.bottom - p.vy) <= b.get_head_rect().bottom)
                if stomp:
                    b.take_damage(self.particles, self.audio)
                    p.bounce()
                else:
                    p.take_damage(b.rect.centerx, self.particles, self.audio)
        if b.defeated and not self.completing:
            self.completing = True
            self.score += settings.BOSS_SCORE
            self.set_banner("BOSS DEFEATED", 150, (255, 220, 120))
            self.audio.play_sfx("transition")
            self.start_transition(self._complete_stage)

    # ================= final scene =================
    def _start_final_scene(self):
        self.state = FINAL
        self.final_phase = "fadein"
        self.final_t = 0
        self.audio.play_music("final")
        cx = settings.SCREEN_W // 2
        gy = settings.SCREEN_H - 180
        self.prince_x = 160.0
        self.prince_y = gy
        self.princess_x = cx + 150.0
        self.princess_y = gy
        self.meet_x = cx - 60
        self.prince_anim = 0
        self.princess_anim = 0
        self.final_lines = []

    def _update_final(self):
        self.final_t += 1
        self.prince_anim += 1
        self.princess_anim += 1
        ph = self.final_phase
        if ph == "fadein":
            if self.final_t > 60:
                self.final_phase = "walk"
                self.final_t = 0
        elif ph == "walk":
            if self.prince_x < self.meet_x:
                self.prince_x += 1.6
            else:
                self.final_phase = "approach"
                self.final_t = 0
        elif ph == "approach":
            if self.princess_x > self.meet_x + 84:
                self.princess_x -= 1.0
            else:
                self.final_phase = "line1"
                self.final_t = 0
        elif ph == "line1":
            if self.final_t == 1:
                self.final_lines = ["You made it."]
            if self.final_t % 12 == 0:
                self.particles.collect_heart(
                    (self.prince_x + self.princess_x) / 2 + 40, self.princess_y - 40)
            if self.final_t > 180:
                self.final_phase = "line2"
                self.final_t = 0
        elif ph == "line2":
            if self.final_t == 1:
                self.final_lines = ["THE END"]
            if self.final_t > 150:
                self.final_phase = "line3"
                self.final_t = 0
        elif ph == "line3":
            if self.final_t == 1:
                self.final_lines = ["THE END", "A story that has only just begun."]
            if self.final_t > 150:
                self.final_phase = "options"
                self.final_t = 0
                self.sel = 0
        # gentle sparkles
        if self.tick % 20 == 0:
            self.particles.sparkle(
                (self.prince_x + self.princess_x) / 2 + 40,
                self.princess_y - 60 - (self.tick % 40))

    def _final_options_keydown(self, key):
        opts = ["PLAY AGAIN", "MAIN MENU"]
        if key in (pygame.K_UP, pygame.K_w, pygame.K_DOWN, pygame.K_s):
            self.sel ^= 1
            self.audio.play_sfx("menu")
        elif key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            self.audio.play_sfx("select")
            if self.sel == 0:
                self.start_new_game()
            else:
                self.state = MENU
                self.audio.play_music(None)
                self._refresh_main_menu()

    # ================= draw =================
    def draw(self):
        s = self.screen
        if self.state in (MENU, OPTIONS, CREDITS):
            self._draw_menu_bg(s)
            if self.state == MENU:
                self._draw_main_menu(s)
            elif self.state == OPTIONS:
                self._draw_options(s)
            else:
                self._draw_credits(s)
        elif self.state in (PLAYING, PAUSED, GAMEOVER):
            self._draw_world(s)
            if self.state == PAUSED:
                self._draw_pause(s)
            elif self.state == GAMEOVER:
                self._draw_gameover(s)
        elif self.state == FINAL:
            self._draw_final(s)
        ui.fade_overlay(s, self.trans_alpha)

    def _draw_menu_bg(self, s):
        s.blit(self._menu_bg, (0, 0))
        for i, (cx, cy, cs) in enumerate(self._menu_clouds):
            x = (cx + self.tick * (0.4 + cs * 0.3)) % (settings.SCREEN_W + 240) - 120
            self.level and None
            pygame.draw.ellipse(s, (240, 240, 250), (x, cy, int(140 * cs), int(54 * cs)))
            pygame.draw.ellipse(s, (240, 240, 250), (x + 40, cy - 18, int(100 * cs), int(56 * cs)))
        pygame.draw.rect(s, (90, 150, 96), (0, settings.SCREEN_H - 120, settings.SCREEN_W, 120))
        pygame.draw.rect(s, (108, 196, 92), (0, settings.SCREEN_H - 120, settings.SCREEN_W, 16))
        # prince idle
        anim = sprites.SPR["prince"]["idle"]["right"]
        frame = anim[(self.tick // 24) % len(anim)]
        s.blit(pygame.transform.scale(frame, (frame.get_width() * 2, frame.get_height() * 2)),
               (140, settings.SCREEN_H - 120 - frame.get_height() * 2 + 4))
        # sparkles
        for i in range(24):
            sx = (i * 137 + self.tick) % settings.SCREEN_W
            sy = (i * 83 + self.tick // 2) % (settings.SCREEN_H - 160)
            a = 120 + int(100 * math.sin(self.tick * 0.05 + i))
            pygame.draw.rect(s, (255, 255, 230), (sx, sy, 2, 2))

    def _draw_main_menu(self, s):
        ui.draw_menu(s, settings.TITLE, self.menu_options, self.sel,
                     subtitle="A little tale of finding your way home", tick=self.tick)
        ui.text(s, "Arrows/WASD  •  Enter to select", 24, (210, 210, 225),
                (settings.SCREEN_W // 2, settings.SCREEN_H - 40), center=True)

    def _draw_options(self, s):
        ui.text(s, "OPTIONS", 84, (255, 216, 90), (settings.SCREEN_W // 2, 150), center=True)
        rows = [("MUSIC VOLUME", self.audio.music_volume),
                ("SFX VOLUME", self.audio.sfx_volume)]
        y = 320
        for i, (label, val) in enumerate(rows):
            sel = self.sel == i
            col = (255, 230, 120) if sel else (210, 210, 225)
            ui.text(s, ("> " if sel else "  ") + label, 40, col,
                    (settings.SCREEN_W // 2 - 260, y), center=False)
            bar_x, bar_w = settings.SCREEN_W // 2 + 40, 300
            pygame.draw.rect(s, (60, 60, 80), (bar_x, y + 6, bar_w, 26))
            pygame.draw.rect(s, (120, 220, 160), (bar_x, y + 6, int(bar_w * val), 26))
            pygame.draw.rect(s, (255, 255, 255), (bar_x, y + 6, bar_w, 26), 2)
            y += 80
        sel = self.sel == 2
        ui.text(s, ("> BACK <" if sel else "BACK"), 44,
                (255, 230, 120) if sel else (210, 210, 225),
                (settings.SCREEN_W // 2, y + 30), center=True)
        ui.text(s, "Left/Right to adjust", 24, (200, 200, 215),
                (settings.SCREEN_W // 2, settings.SCREEN_H - 40), center=True)

    def _draw_credits(self, s):
        ui.text(s, "CREDITS", 84, (255, 216, 90), (settings.SCREEN_W // 2, 140), center=True)
        lines = [
            "THE QUEST FOR YOU",
            "",
            "A game made with love",
            "",
            "Design & Code: Indie Pixel Studio",
            "Art: Original procedural pixel art",
            "Music: Provided by the storyteller",
            "",
            "For the prince and the princess.",
        ]
        y = 250
        for ln in lines:
            ui.text(s, ln, 32, (225, 225, 240), (settings.SCREEN_W // 2, y), center=True)
            y += 44
        ui.text(s, "Press Enter / Esc to go back", 24, (200, 200, 215),
                (settings.SCREEN_W // 2, settings.SCREEN_H - 40), center=True)

    def _draw_world(self, s):
        lvl = self.level
        lvl.draw_background(s, self.camera, self.tick)
        lvl.draw_tiles(s, self.camera, self.tick)
        for mp in lvl.moving_platforms:
            mp.draw(s, self.camera, lvl.theme)
        # checkpoints
        for cp in lvl.checkpoints:
            spr = sprites.SPR["checkpoint_on"] if cp["active"] else sprites.SPR["checkpoint_off"]
            s.blit(spr, self.camera.apply_pos(cp["x"], cp["y"] - spr.get_height() + settings.TILE))
        # door
        if lvl.door_pos:
            spr = sprites.SPR["door_open"] if self.door_open else sprites.SPR["door_closed"]
            s.blit(spr, self.camera.apply_pos(*lvl.door_pos))
        # collectibles
        for item in lvl.collectibles:
            ui.draw_collectible(s, self.camera, item, self.tick)
        for e in self.enemies:
            e.draw(s, self.camera)
        if self.boss:
            self.boss.draw(s, self.camera)
        self.player.draw(s, self.camera)
        self.particles.draw(s, self.camera)
        ui.draw_hud(s, self.player, self.score, lvl.name)
        if self.boss and self.boss.active and not self.boss.defeated:
            self._draw_boss_health(s)
        if self.banner_timer > 0:
            a = 255 if self.banner_timer > 30 else int(255 * self.banner_timer / 30)
            ui.draw_banner(s, self.banner_msg, a, self.banner_color)

    def _draw_boss_health(self, s):
        bx, by, bw = settings.SCREEN_W // 2 - 200, 84, 400
        pygame.draw.rect(s, (40, 20, 50), (bx - 3, by - 3, bw + 6, 26))
        pygame.draw.rect(s, (80, 40, 90), (bx, by, bw, 20))
        frac = max(0, self.boss.hp / self.boss.max_hp)
        pygame.draw.rect(s, (200, 80, 220), (bx, by, int(bw * frac), 20))
        pygame.draw.rect(s, (240, 200, 255), (bx, by, bw, 20), 2)

    def _draw_pause(self, s):
        ui.fade_overlay(s, 150)
        ui.text(s, "PAUSED", 84, (255, 230, 120), (settings.SCREEN_W // 2, 210), center=True)
        opts = ["RESUME", "RESTART LEVEL", "MAIN MENU"]
        for i, o in enumerate(opts):
            sel = self.sel == i
            ui.text(s, ("> " + o + " <") if sel else o, 50 if sel else 40,
                    (255, 230, 120) if sel else (210, 210, 225),
                    (settings.SCREEN_W // 2, 360 + i * 70), center=True)

    def _draw_gameover(self, s):
        ui.fade_overlay(s, 175)
        ui.text(s, "GAME OVER", 96, (230, 70, 80), (settings.SCREEN_W // 2, 220), center=True)
        opts = ["RETRY", "MAIN MENU"]
        for i, o in enumerate(opts):
            sel = self.sel == i
            ui.text(s, ("> " + o + " <") if sel else o, 54 if sel else 42,
                    (255, 230, 120) if sel else (210, 210, 225),
                    (settings.SCREEN_W // 2, 380 + i * 74), center=True)

    def _draw_final(self, s):
        # warm castle room
        for y in range(settings.SCREEN_H):
            t = y / settings.SCREEN_H
            col = (int(40 + 30 * t), int(28 + 20 * t), int(44 + 18 * t))
            pygame.draw.line(s, col, (0, y), (settings.SCREEN_W, y))
        # stone wall
        for by in range(60, 520, 60):
            for bx in range((by // 60 % 2) * 40, settings.SCREEN_W, 120):
                pygame.draw.rect(s, (70, 60, 82), (bx, by, 116, 56))
                pygame.draw.rect(s, (90, 78, 104), (bx + 3, by + 3, 110, 50))
        # window with moonlight
        pygame.draw.rect(s, (60, 90, 150), (settings.SCREEN_W // 2 - 70, 90, 140, 200))
        pygame.draw.rect(s, (150, 180, 230), (settings.SCREEN_W // 2 - 60, 100, 120, 180))
        pygame.draw.circle(s, (240, 245, 255), (settings.SCREEN_W // 2 + 20, 150), 30)
        # floor + red carpet
        floor_y = settings.SCREEN_H - 120
        pygame.draw.rect(s, (60, 52, 66), (0, floor_y, settings.SCREEN_W, 120))
        pygame.draw.polygon(s, (150, 40, 52),
                            [(settings.SCREEN_W // 2 - 120, settings.SCREEN_H),
                             (settings.SCREEN_W // 2 + 120, settings.SCREEN_H),
                             (settings.SCREEN_W // 2 + 60, floor_y),
                             (settings.SCREEN_W // 2 - 60, floor_y)])
        pygame.draw.polygon(s, (190, 60, 72),
                            [(settings.SCREEN_W // 2 - 100, settings.SCREEN_H),
                             (settings.SCREEN_W // 2 + 100, settings.SCREEN_H),
                             (settings.SCREEN_W // 2 + 50, floor_y),
                             (settings.SCREEN_W // 2 - 50, floor_y)])
        # torches
        for tx in (140, settings.SCREEN_W - 160):
            pygame.draw.rect(s, (90, 60, 40), (tx, 240, 12, 60))
            fh = 16 + int(8 * math.sin(self.tick * 0.3 + tx))
            pygame.draw.polygon(s, (255, 160, 40),
                                [(tx - 6, 240), (tx + 6, 240 - fh), (tx + 18, 240)])
            pygame.draw.polygon(s, (255, 230, 120),
                                [(tx, 240), (tx + 6, 240 - fh * 0.6), (tx + 12, 240)])

        self.particles.draw(s, _NoCam())
        # characters
        moving_prince = self.final_phase in ("walk",)
        moving_princess = self.final_phase == "approach"
        self._blit_char(s, "prince", self.prince_x, self.prince_y,
                        "walk" if moving_prince else ("victory" if self.final_phase in
                        ("line1", "line2", "line3", "options") else "idle"),
                        self.prince_anim, facing=1)
        self._blit_char(s, "princess", self.princess_x, self.princess_y,
                        "walk" if moving_princess else "idle",
                        self.princess_anim, facing=-1)
        # text
        if self.final_phase in ("line1",):
            ui.draw_banner(s, "You made it.", 255, (255, 240, 210), y=200)
        elif self.final_phase in ("line2", "line3", "options"):
            ui.text(s, "THE END", 110, (255, 230, 150), (settings.SCREEN_W // 2, 180), center=True)
            if self.final_phase in ("line3", "options"):
                ui.text(s, "A story that has only just begun.", 40, (240, 220, 235),
                        (settings.SCREEN_W // 2, 270), center=True)
        if self.final_phase == "options":
            opts = ["PLAY AGAIN", "MAIN MENU"]
            for i, o in enumerate(opts):
                sel = self.sel == i
                ui.text(s, ("> " + o + " <") if sel else o, 48 if sel else 38,
                        (255, 230, 120) if sel else (220, 220, 235),
                        (settings.SCREEN_W // 2, 360 + i * 64), center=True)
        ui.fade_overlay(s, max(0, 255 - self.final_t * 5) if self.final_phase == "fadein" else 0)

    def _blit_char(self, s, who, x, y, state, anim, facing):
        data = sprites.SPR[who]
        frames = data.get(state, data["idle"])["right" if facing > 0 else "left"]
        speed = 6 if state in ("walk", "run") else 12
        frame = frames[(anim // speed) % len(frames)]
        fw, fh = frame.get_size()
        big = pygame.transform.scale(frame, (fw * 2, fh * 2))
        s.blit(big, (int(x) - big.get_width() // 2, int(y) - big.get_height()))

    # ================= main loop =================
    def run(self):
        while self.running:
            self._handle_events()
            self.update()
            self.draw()
            pygame.display.flip()
            self.clock.tick(settings.FPS)


class _NoCam:
    def apply_pos(self, x, y):
        return int(x), int(y)

    def apply(self, rect):
        return rect
