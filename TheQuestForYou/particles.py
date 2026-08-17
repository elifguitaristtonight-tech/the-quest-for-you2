"""Lightweight pixel-art particle system."""
import random

import pygame


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "color", "size", "grav")

    def __init__(self, x, y, vx, vy, life, color, size, grav=0.0):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.life = life
        self.max_life = life
        self.color = color
        self.size = size
        self.grav = grav

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += self.grav
        self.life -= 1
        return self.life > 0


class ParticleSystem:
    def __init__(self):
        self.particles = []

    def clear(self):
        self.particles.clear()

    def _burst(self, x, y, n, colors, spd, life, size, grav, spread=(-1, 1), yb=(-1, 1)):
        for _ in range(n):
            ang_x = random.uniform(*spread)
            ang_y = random.uniform(*yb)
            self.particles.append(Particle(
                x, y, ang_x * spd, ang_y * spd,
                random.randint(int(life * 0.6), life),
                random.choice(colors),
                random.randint(max(1, size - 1), size + 1),
                grav,
            ))

    # --- named effects ---
    def jump(self, x, y):
        self._burst(x, y, 6, [(220, 220, 235), (180, 190, 210)], 2.5, 18, 3, 0.15, (-1.4, 1.4), (-0.2, 0.6))

    def land(self, x, y):
        self._burst(x, y, 8, [(210, 200, 180), (170, 160, 140)], 3.0, 20, 3, 0.2, (-2, 2), (-0.4, 0.2))

    def collect_heart(self, x, y):
        self._burst(x, y, 12, [(255, 90, 120), (255, 150, 170), (255, 210, 220)], 3.2, 26, 4, -0.05, (-1.5, 1.5), (-1.6, -0.3))

    def collect_star(self, x, y):
        self._burst(x, y, 18, [(255, 230, 90), (255, 200, 40), (255, 250, 200)], 4.0, 34, 4, -0.04, (-2, 2), (-2, -0.2))

    def damage(self, x, y):
        self._burst(x, y, 12, [(230, 60, 70), (255, 120, 120)], 4.2, 24, 4, 0.25, (-2.5, 2.5), (-2, 0.5))

    def enemy_defeat(self, x, y, color=(120, 90, 160)):
        self._burst(x, y, 16, [color, (60, 40, 90), (200, 180, 220)], 4.0, 28, 4, 0.22, (-2.5, 2.5), (-2, 0.5))

    def boss_attack(self, x, y):
        self._burst(x, y, 20, [(150, 60, 200), (90, 40, 140), (210, 150, 240)], 5.5, 32, 5, 0.05, (-3, 3), (-3, 3))

    def boss_defeat(self, x, y):
        self._burst(x, y, 60, [(180, 90, 230), (120, 50, 180), (240, 210, 255), (255, 255, 255)], 7.0, 55, 6, 0.05, (-4, 4), (-4, 4))

    def checkpoint(self, x, y):
        self._burst(x, y, 20, [(120, 230, 160), (200, 255, 210), (255, 255, 255)], 3.5, 34, 4, -0.08, (-1.6, 1.6), (-3, -0.4))

    def door(self, x, y):
        self._burst(x, y, 24, [(255, 230, 150), (255, 200, 90), (255, 255, 220)], 3.0, 40, 4, -0.03, (-1.6, 1.6), (-2, 0.4))

    def sparkle(self, x, y):
        self._burst(x, y, 3, [(255, 245, 220), (255, 220, 160)], 1.6, 30, 3, -0.02, (-0.8, 0.8), (-1.2, 0.2))

    def update(self):
        self.particles = [p for p in self.particles if p.update()]

    def draw(self, surface, camera):
        for p in self.particles:
            alpha = max(0, min(255, int(255 * (p.life / p.max_life))))
            sx, sy = camera.apply_pos(p.x, p.y)
            if -20 < sx < settings.SCREEN_W + 20 and -20 < sy < settings.SCREEN_H + 20:
                surf = pygame.Surface((p.size, p.size), pygame.SRCALPHA)
                surf.fill((*p.color, alpha))
                surface.blit(surf, (sx, sy))


import settings  # noqa: E402 (kept at end to avoid circular clutter)
