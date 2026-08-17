"""SHADOW GUARDIAN boss. 3 HP, telegraphed attack patterns, vulnerable windows."""
import pygame

import sprites


class Orb:
    def __init__(self, x, y, vx, vy):
        self.rect = pygame.Rect(int(x) - 9, int(y) - 9, 18, 18)
        self.vx = vx
        self.vy = vy
        self.life = 210
        self.t = 0

    def update(self):
        self.rect.x += int(round(self.vx))
        self.rect.y += int(round(self.vy))
        self.life -= 1
        self.t += 1
        return self.life > 0

    def draw(self, surface, camera):
        sx, sy = camera.apply_pos(self.rect.centerx, self.rect.centery)
        r = 9 + int((self.t % 10) < 5)
        pygame.draw.circle(surface, (60, 30, 90), (sx, sy), r + 3)
        pygame.draw.circle(surface, (170, 90, 230), (sx, sy), r)
        pygame.draw.circle(surface, (230, 190, 255), (sx, sy), max(1, r - 4))


class Boss:
    def __init__(self, x, floor_top, arena_left, arena_right):
        self.rect = pygame.Rect(int(x), int(floor_top) - 150, 80, 104)
        self.floor_top = floor_top
        self.arena_left = arena_left
        self.arena_right = arena_right
        self.hover_y = floor_top - 300
        self.hp = 3
        self.max_hp = 3
        self.mode = "rise"
        self.timer = 60
        self.t = 0
        self.vulnerable = False
        self.hit_flash = 0
        self.hit_invuln = 0
        self.dying = 0
        self.defeated = False
        self.active = False   # becomes True after intro
        self.orbs = []
        self.shock_timer = 0
        self.shock_rect = pygame.Rect(0, 0, 0, 0)
        self.attack_type = "volley"
        self.anim_i = 0
        self.anim_t = 0

    # ---------------- combat ----------------
    def get_head_rect(self):
        return pygame.Rect(self.rect.x + 8, self.rect.y, self.rect.w - 16, 30)

    def take_damage(self, particles, audio):
        if not self.vulnerable or self.hit_invuln > 0 or self.dying:
            return False
        self.hp -= 1
        self.hit_flash = 12
        self.hit_invuln = 30
        audio.play_sfx("boss_damage")
        particles.boss_attack(self.rect.centerx, self.rect.centery)
        if self.hp <= 0:
            self.dying = 150
            self.vulnerable = False
            audio.play_sfx("boss_defeat")
            particles.boss_defeat(self.rect.centerx, self.rect.centery)
        return True

    # ---------------- update ----------------
    def update(self, player, particles, audio):
        self.t += 1
        self.anim_t += 1
        if self.anim_t >= 12:
            self.anim_t = 0
            self.anim_i ^= 1
        if self.hit_flash > 0:
            self.hit_flash -= 1
        if self.hit_invuln > 0:
            self.hit_invuln -= 1
        self.orbs = [o for o in self.orbs if o.update()]
        if self.shock_timer > 0:
            self.shock_timer -= 1

        if self.dying > 0:
            self.dying -= 1
            self.rect.y += 1
            if self.t % 6 == 0:
                particles.boss_defeat(self.rect.centerx + (self.t % 40 - 20),
                                      self.rect.centery)
            if self.dying <= 0:
                self.defeated = True
            return
        if not self.active:
            return

        getattr(self, f"_mode_{self.mode}")(player, particles, audio)

    def _mode_rise(self, player, particles, audio):
        if self.rect.y > self.hover_y:
            self.rect.y -= 5
        else:
            self.mode = "hover"
            self.timer = 80
            self.vulnerable = False

    def _mode_hover(self, player, particles, audio):
        import math
        dx = player.rect.centerx - self.rect.centerx
        self.rect.x += max(-2.2, min(2.2, dx * 0.05))
        self.rect.x = max(self.arena_left, min(self.arena_right - self.rect.w, self.rect.x))
        self.rect.y = int(self.hover_y + math.sin(self.t * 0.05) * 12)
        self.timer -= 1
        if self.timer <= 0:
            self.mode = "telegraph"
            self.timer = 50

    def _mode_telegraph(self, player, particles, audio):
        if self.t % 4 == 0:
            particles.boss_attack(self.rect.centerx, self.rect.centery + 10)
        self.timer -= 1
        if self.timer <= 0:
            if self.attack_type == "volley":
                self._fire_volley(player, audio)
                self.mode = "descend"
                self.slam = False
            else:
                self.mode = "charge"
                self.timer = 45
                self.slam = True

    def _fire_volley(self, player, audio):
        import math
        audio.play_sfx("boss_attack")
        cx, cy = self.rect.centerx, self.rect.centery + 20
        px, py = player.rect.centerx, player.rect.centery
        base = math.atan2(py - cy, px - cx)
        for off in (-0.35, 0.0, 0.35):
            a = base + off
            self.orbs.append(Orb(cx, cy, math.cos(a) * 5.2, math.sin(a) * 5.2))

    def _mode_charge(self, player, particles, audio):
        dx = player.rect.centerx - self.rect.centerx
        self.rect.x += max(-6, min(6, dx))
        self.rect.x = max(self.arena_left, min(self.arena_right - self.rect.w, self.rect.x))
        self.timer -= 1
        if self.timer <= 0:
            self.mode = "descend"

    def _mode_descend(self, player, particles, audio):
        self.rect.y += 10
        if self.rect.bottom >= self.floor_top:
            self.rect.bottom = self.floor_top
            if getattr(self, "slam", False):
                audio.play_sfx("boss_attack")
                particles.boss_attack(self.rect.centerx, self.floor_top)
                self.shock_timer = 24
                self.shock_rect = pygame.Rect(self.arena_left, self.floor_top - 30,
                                              self.arena_right - self.arena_left, 34)
            self.mode = "vulnerable"
            self.timer = 120
            self.vulnerable = True

    def _mode_vulnerable(self, player, particles, audio):
        import math
        self.rect.y = int(self.floor_top - self.rect.h + math.sin(self.t * 0.15) * 3)
        if self.t % 8 == 0:
            particles.sparkle(self.rect.centerx, self.rect.y)
        self.timer -= 1
        if self.timer <= 0:
            self.vulnerable = False
            self.mode = "rise"
            self.attack_type = "volley" if self.attack_type == "charge" else "charge"

    # ---------------- draw ----------------
    def draw(self, surface, camera):
        if self.shock_timer > 0:
            r = camera.apply(self.shock_rect)
            s = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
            a = int(160 * (self.shock_timer / 24))
            s.fill((180, 90, 230, a))
            surface.blit(s, r.topleft)
        for o in self.orbs:
            o.draw(surface, camera)
        if self.hit_flash > 0:
            frame = sprites.SPR["boss"]["hurt"][0]
        elif self.mode in ("telegraph", "charge") or self.mode == "descend":
            frame = sprites.SPR["boss"]["attack"][0]
        elif self.vulnerable:
            frame = sprites.SPR["boss"]["idle"][1]
        else:
            frame = sprites.SPR["boss"]["idle"][self.anim_i]
        if self.dying > 0:
            frame = frame.copy()
            frame.set_alpha(max(0, int(255 * (self.dying / 150))))
        fw, fh = frame.get_size()
        x = self.rect.centerx - fw // 2
        y = self.rect.bottom - fh
        surface.blit(frame, camera.apply_pos(x, y))
