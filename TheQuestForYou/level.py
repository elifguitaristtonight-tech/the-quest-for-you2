"""Level loading from JSON tilemaps + themed parallax rendering."""
import json
import math
import os
import random

import pygame

import paths
import settings

SOLID_CHARS = set("XGBPD")


class MovingPlatform:
    def __init__(self, x, y, w, axis, dist, speed):
        self.rect = pygame.Rect(int(x), int(y), int(w), 22)
        self.axis = axis
        self.dist = dist
        self.speed = speed
        self.ox = float(x)
        self.oy = float(y)
        self.pos = 0.0
        self.dir = 1
        self.dx = 0
        self.dy = 0

    def update(self):
        prev_x, prev_y = self.rect.x, self.rect.y
        self.pos += self.speed * self.dir
        if self.pos > self.dist:
            self.pos = self.dist
            self.dir = -1
        elif self.pos < 0:
            self.pos = 0
            self.dir = 1
        if self.axis == "x":
            self.rect.x = int(self.ox + self.pos)
        else:
            self.rect.y = int(self.oy + self.pos)
        self.dx = self.rect.x - prev_x
        self.dy = self.rect.y - prev_y

    def draw(self, surface, camera, theme):
        r = camera.apply(self.rect)
        base = (150, 108, 66) if theme != "forest" else (96, 78, 96)
        pygame.draw.rect(surface, (70, 50, 32), r)
        pygame.draw.rect(surface, base, (r.x, r.y, r.w, r.h - 4))
        pygame.draw.rect(surface, (200, 170, 120) if theme != "forest" else (140, 120, 150),
                         (r.x, r.y, r.w, 4))
        for bx in range(r.x + 6, r.x + r.w, 16):
            pygame.draw.rect(surface, (60, 44, 30), (bx, r.y + 6, 2, r.h - 8))


class Level:
    def __init__(self, stage):
        path = paths.resource_path(os.path.join(settings.LEVELS_DIR, f"{stage}.json"))
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.name = data.get("name", stage)
        self.theme = data.get("theme", "meadow")
        self.music = stage
        rows = data["tiles"]
        self.rows = len(rows)
        self.cols = max(len(r) for r in rows)
        self.width = self.cols * settings.TILE
        self.height = self.rows * settings.TILE

        self.solids = []
        self.tile_map = {}          # (col,row) -> char (solid tiles for drawing)
        self.hazards = []           # (rect, type)
        self.collectibles = []      # {rect, type, base_y, phase, alive}
        self.enemy_spawns = []      # (x, y, kind)
        self.checkpoints = []       # {rect, active, x, y}
        self.spawn = (100, 100)
        self.exit_rect = None
        self.door_pos = None
        self.boss_spawn = None
        self.moving_platforms = [
            MovingPlatform(mp["x"] * settings.TILE, mp["y"] * settings.TILE,
                           mp.get("w", 96), mp.get("axis", "x"),
                           mp.get("dist", 160), mp.get("speed", 1.6))
            for mp in data.get("moving_platforms", [])
        ]
        self._parse(rows)
        self._build_bg()

    def _parse(self, rows):
        T = settings.TILE
        for r, line in enumerate(rows):
            for c, ch in enumerate(line):
                x, y = c * T, r * T
                if ch in SOLID_CHARS:
                    self.solids.append(pygame.Rect(x, y, T, T))
                    self.tile_map[(c, r)] = ch
                elif ch == "^":
                    self.hazards.append((pygame.Rect(x + 4, y + T - 20, T - 8, 20), "spike"))
                elif ch == "F":
                    self.hazards.append((pygame.Rect(x + 6, y + 10, T - 12, T - 10), "fire"))
                elif ch == "~":
                    self.hazards.append((pygame.Rect(x, y + 12, T, T - 12), "water"))
                elif ch == "H":
                    self.collectibles.append({"rect": pygame.Rect(x + 12, y + 12, 24, 24),
                                              "type": "heart", "base_y": y + 12,
                                              "phase": random.random() * 6, "alive": True})
                elif ch == "S":
                    self.collectibles.append({"rect": pygame.Rect(x + 10, y + 10, 28, 28),
                                              "type": "star", "base_y": y + 10,
                                              "phase": random.random() * 6, "alive": True})
                elif ch == "w":
                    self.enemy_spawns.append((x + 4, y + 16, "walker"))
                elif ch == "y":
                    self.enemy_spawns.append((x, y, "flyer"))
                elif ch == "c":
                    self.checkpoints.append({"rect": pygame.Rect(x + 8, y - 32, 40, 80),
                                             "active": False, "x": x, "y": y})
                elif ch == "e":
                    self.door_pos = (x - 6, y + T - 96)
                    self.exit_rect = pygame.Rect(x - 6, y + T - 96, 60, 96)
                elif ch == "p":
                    self.spawn = (x, y - 4)
                elif ch == "g":
                    self.boss_spawn = (x, y)

    def solids_near(self, rect, margin=180):
        lo, hi = rect.left - margin, rect.right + margin
        return [s for s in self.solids if s.right >= lo and s.left <= hi]

    # ---------------- background ----------------
    def _grad(self, top, bottom):
        s = pygame.Surface((settings.SCREEN_W, settings.SCREEN_H))
        for y in range(settings.SCREEN_H):
            t = y / settings.SCREEN_H
            col = (int(top[0] + (bottom[0] - top[0]) * t),
                   int(top[1] + (bottom[1] - top[1]) * t),
                   int(top[2] + (bottom[2] - top[2]) * t))
            pygame.draw.line(s, col, (0, y), (settings.SCREEN_W, y))
        return s

    def _build_bg(self):
        if self.theme == "meadow":
            self.sky = self._grad((120, 196, 236), (206, 240, 250))
        elif self.theme == "forest":
            self.sky = self._grad((18, 20, 44), (44, 36, 74))
        else:
            self.sky = self._grad((30, 24, 40), (54, 44, 66))
        random.seed(hash(self.name) & 0xffff)
        self.stars = [(random.randint(0, settings.SCREEN_W), random.randint(0, 400),
                       random.randint(1, 2)) for _ in range(70)]
        self.clouds = [(random.randint(0, self.width), random.randint(40, 240),
                        random.uniform(0.6, 1.2)) for _ in range(8)]
        self.hills = [(random.randint(0, self.width), random.randint(120, 200))
                      for _ in range(10)]

    def draw_background(self, surface, camera, tick):
        surface.blit(self.sky, (0, 0))
        cx = camera.x
        if self.theme == "meadow":
            pygame.draw.circle(surface, (255, 244, 180), (1080 - int(cx * 0.05) % 2000, 130), 60)
            pygame.draw.circle(surface, (255, 250, 210), (1080 - int(cx * 0.05) % 2000, 130), 44)
            for hx, hh in self.hills:
                sx = int(hx - cx * 0.3)
                pygame.draw.ellipse(surface, (120, 190, 120),
                                    (sx, settings.SCREEN_H - hh, 420, hh * 2))
            for (clx, cly, cs) in self.clouds:
                sx = int(clx - cx * 0.5) % (self.width + 400) - 200
                self._cloud(surface, sx, cly, cs)
        elif self.theme == "forest":
            mx = 1000 - int(cx * 0.05)
            pygame.draw.circle(surface, (232, 232, 250), (mx, 120), 52)
            pygame.draw.circle(surface, self.sky.get_at((0, 0))[:3], (mx + 20, 108), 46)
            for (stx, sty, ss) in self.stars:
                tw = 200 + int(55 * math.sin(tick * 0.05 + stx))
                pygame.draw.rect(surface, (tw, tw, 255), (stx, sty, ss, ss))
            for i, (hx, hh) in enumerate(self.hills):
                sx = int(hx - cx * 0.35)
                self._tree_silhouette(surface, sx, settings.SCREEN_H - 40, hh + 120)
            fog = pygame.Surface((settings.SCREEN_W, settings.SCREEN_H), pygame.SRCALPHA)
            fog.fill((80, 70, 130, 26))
            surface.blit(fog, (0, 0))
        else:  # castle
            for (clx, cly, cs) in self.clouds:
                sx = int(clx - cx * 0.25) % (self.width) 
                sx = sx % (settings.SCREEN_W + 300) - 150
                pygame.draw.rect(surface, (44, 36, 54), (sx, cly, 200, 260))
                pygame.draw.rect(surface, (60, 50, 72), (sx + 20, cly + 20, 160, 220))
            for i in range(0, settings.SCREEN_W, 220):
                wx = i - int(cx * 0.4) % 220
                pygame.draw.rect(surface, (70, 100, 150), (wx, 120, 90, 200))
                pygame.draw.rect(surface, (120, 160, 210), (wx + 8, 128, 74, 184))

    def _cloud(self, surface, x, y, s):
        c = (255, 255, 255)
        pygame.draw.ellipse(surface, c, (x, y, int(120 * s), int(50 * s)))
        pygame.draw.ellipse(surface, c, (x + 40, y - 20, int(90 * s), int(60 * s)))
        pygame.draw.ellipse(surface, c, (x + 80, y, int(100 * s), int(46 * s)))

    def _tree_silhouette(self, surface, x, base, h):
        col = (16, 22, 30)
        pygame.draw.rect(surface, col, (x + 30, base - h + 60, 20, h))
        pygame.draw.polygon(surface, col, [(x, base - h + 90), (x + 40, base - h),
                                           (x + 80, base - h + 90)])
        pygame.draw.polygon(surface, col, [(x + 4, base - h + 150), (x + 40, base - h + 50),
                                           (x + 76, base - h + 150)])

    # ---------------- tiles + hazards ----------------
    def draw_tiles(self, surface, camera, tick):
        T = settings.TILE
        c0 = max(0, int(camera.x // T) - 1)
        c1 = min(self.cols, int((camera.x + settings.SCREEN_W) // T) + 2)
        r0 = max(0, int(camera.y // T) - 1)
        r1 = min(self.rows, int((camera.y + settings.SCREEN_H) // T) + 2)
        for r in range(r0, r1):
            for c in range(c0, c1):
                ch = self.tile_map.get((c, r))
                if ch:
                    self._draw_tile(surface, camera, c, r, ch)
        for rect, kind in self.hazards:
            if rect.right < camera.x or rect.left > camera.x + settings.SCREEN_W:
                continue
            self._draw_hazard(surface, camera, rect, kind, tick)

    def _draw_tile(self, surface, camera, c, r, ch):
        T = settings.TILE
        rct = camera.apply(pygame.Rect(c * T, r * T, T, T))
        top_open = (c, r - 1) not in self.tile_map
        if self.theme == "meadow":
            dirt, grass = (150, 104, 66), (108, 196, 92)
        elif self.theme == "forest":
            dirt, grass = (54, 46, 68), (66, 118, 86)
        else:
            dirt, grass = (110, 110, 130), (140, 140, 160)
        if ch == "P":
            pygame.draw.rect(surface, (70, 50, 32), rct)
            base = (168, 118, 74) if self.theme != "forest" else (96, 78, 96)
            pygame.draw.rect(surface, base, (rct.x, rct.y, rct.w, rct.h - 6))
            pygame.draw.rect(surface, (200, 160, 110) if self.theme != "forest" else (140, 120, 150),
                             (rct.x, rct.y, rct.w, 5))
            return
        if ch == "B":
            pygame.draw.rect(surface, (98, 98, 116), rct)
            pygame.draw.rect(surface, (140, 140, 160), (rct.x + 2, rct.y + 2, rct.w - 4, rct.h - 4))
            pygame.draw.rect(surface, (80, 80, 96), (rct.x, rct.centery, rct.w, 2))
            return
        if ch == "D":
            pygame.draw.rect(surface, (86, 86, 104), rct)
            pygame.draw.rect(surface, (120, 120, 140), (rct.x + 2, rct.y + 2, rct.w - 4, rct.h - 4))
            pygame.draw.line(surface, (70, 70, 88), (rct.x, rct.centery), (rct.right, rct.centery), 2)
            pygame.draw.line(surface, (70, 70, 88), (rct.centerx, rct.y), (rct.centerx, rct.centery), 2)
            return
        # X or G
        pygame.draw.rect(surface, dirt, rct)
        pygame.draw.rect(surface, tuple(max(0, v - 24) for v in dirt),
                         (rct.x + 6, rct.y + 10, 6, 6))
        pygame.draw.rect(surface, tuple(max(0, v - 24) for v in dirt),
                         (rct.x + 28, rct.y + 26, 6, 6))
        if ch == "G" and top_open:
            pygame.draw.rect(surface, grass, (rct.x, rct.y, rct.w, 12))
            pygame.draw.rect(surface, tuple(min(255, v + 24) for v in grass),
                             (rct.x, rct.y, rct.w, 4))

    def _draw_hazard(self, surface, camera, rect, kind, tick):
        r = camera.apply(rect)
        if kind == "spike":
            n = max(1, r.w // 12)
            for i in range(n):
                x = r.x + i * (r.w / n)
                pygame.draw.polygon(surface, (170, 175, 190),
                                    [(x, r.bottom), (x + r.w / n / 2, r.y), (x + r.w / n, r.bottom)])
                pygame.draw.polygon(surface, (110, 115, 130),
                                    [(x + r.w / n / 2, r.y), (x + r.w / n, r.bottom),
                                     (x + r.w / n * 0.75, r.bottom)])
        elif kind == "fire":
            for i in range(3):
                fx = r.x + 4 + i * (r.w / 3)
                h = 10 + int(12 * abs(math.sin(tick * 0.2 + i)))
                pygame.draw.polygon(surface, (255, 140, 40),
                                    [(fx, r.bottom), (fx + 8, r.bottom - h), (fx + 16, r.bottom)])
                pygame.draw.polygon(surface, (255, 220, 90),
                                    [(fx + 4, r.bottom), (fx + 8, r.bottom - h * 0.6), (fx + 12, r.bottom)])
        elif kind == "water":
            pygame.draw.rect(surface, (46, 110, 200), r)
            top = r.y + int(3 * math.sin(tick * 0.1))
            pygame.draw.rect(surface, (90, 160, 235), (r.x, top, r.w, 5))
