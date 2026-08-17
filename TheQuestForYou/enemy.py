"""Enemies: WALKER (ground patrol) and FLYER (predictable flight)."""
import math

import pygame

import sprites


class Enemy:
    def __init__(self, x, y, kind, patrol=140):
        self.kind = kind
        self.alive = True
        self.dying = 0
        self.anim_t = 0
        self.anim_i = 0
        self.facing = -1
        self.spawn_x = float(x)
        self.spawn_y = float(y)
        self.t = 0
        if kind == "walker":
            self.rect = pygame.Rect(int(x), int(y), 40, 32)
            self.vx = -1.4
        else:  # flyer
            self.rect = pygame.Rect(int(x), int(y), 48, 32)
            self.vx = 1.6
        self.patrol = patrol

    def take_hit(self, particles, audio):
        if self.dying:
            return
        self.dying = 22
        color = (120, 170, 100) if self.kind == "walker" else (150, 92, 202)
        particles.enemy_defeat(self.rect.centerx, self.rect.centery, color)
        audio.play_sfx("enemy_defeat")

    def update(self, solids):
        self.t += 1
        if self.dying:
            self.dying -= 1
            if self.dying <= 0:
                self.alive = False
            return
        if self.kind == "walker":
            self._update_walker(solids)
        else:
            self._update_flyer()
        self.anim_t += 1
        if self.anim_t >= 10:
            self.anim_t = 0
            self.anim_i ^= 1

    def _update_walker(self, solids):
        self.rect.x += int(round(self.vx))
        self.facing = 1 if self.vx > 0 else -1
        # wall check
        for s in solids:
            if self.rect.colliderect(s):
                if self.vx > 0:
                    self.rect.right = s.left
                else:
                    self.rect.left = s.right
                self.vx = -self.vx
                return
        # patrol bounds
        if self.rect.centerx < self.spawn_x - self.patrol:
            self.vx = abs(self.vx)
        elif self.rect.centerx > self.spawn_x + self.patrol:
            self.vx = -abs(self.vx)
        # ledge check (turn at edges)
        ahead_x = self.rect.right + 2 if self.vx > 0 else self.rect.left - 2
        probe = pygame.Rect(ahead_x, self.rect.bottom + 1, 2, 6)
        if not any(probe.colliderect(s) for s in solids):
            self.vx = -self.vx

    def _update_flyer(self):
        self.rect.x += int(round(self.vx))
        if self.rect.centerx < self.spawn_x - self.patrol:
            self.vx = abs(self.vx)
        elif self.rect.centerx > self.spawn_x + self.patrol:
            self.vx = -abs(self.vx)
        self.facing = 1 if self.vx > 0 else -1
        self.rect.y = int(self.spawn_y + math.sin(self.t * 0.06) * 46)

    def current_frame(self):
        if self.kind == "walker":
            frame = sprites.SPR["walker"][self.anim_i]
        else:
            frame = sprites.SPR["flyer"][self.anim_i]
        if self.facing > 0:
            frame = pygame.transform.flip(frame, True, False)
        return frame

    def draw(self, surface, camera):
        frame = self.current_frame()
        if self.dying:
            frame = frame.copy()
            frame.set_alpha(max(0, int(255 * (self.dying / 22))))
        fw, fh = frame.get_size()
        x = self.rect.centerx - fw // 2
        y = self.rect.bottom - fh
        surface.blit(frame, camera.apply_pos(x, y))
