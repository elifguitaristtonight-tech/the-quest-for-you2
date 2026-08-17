"""UI helpers: pixel-styled text, HUD, menus, banners, fades."""
import pygame

import settings
import sprites

_FONTS = {}


def get_font(size, bold=True):
    key = (size, bold)
    if key not in _FONTS:
        f = None
        for name in ("consolas", "couriernew", "dejavusansmono", "monospace"):
            try:
                f = pygame.font.SysFont(name, size, bold=bold)
                break
            except Exception:
                continue
        if f is None:
            f = pygame.font.Font(None, size)
        _FONTS[key] = f
    return _FONTS[key]


def text(surface, s, size, color, pos, center=False, shadow=True, shadow_col=(0, 0, 0)):
    font = get_font(size)
    if shadow:
        sh = font.render(s, False, shadow_col)
        r = sh.get_rect()
        if center:
            r.center = (pos[0] + 3, pos[1] + 3)
        else:
            r.topleft = (pos[0] + 3, pos[1] + 3)
        surface.blit(sh, r)
    img = font.render(s, False, color)
    r = img.get_rect()
    if center:
        r.center = pos
    else:
        r.topleft = pos
    surface.blit(img, r)
    return r


def draw_hud(surface, player, score, level_name):
    for i in range(settings.MAX_HEALTH):
        icon = sprites.SPR["ui_heart_full"] if i < player.health else sprites.SPR["ui_heart_empty"]
        surface.blit(icon, (24 + i * 44, 22))
    font = get_font(30)
    score_str = f"SCORE {score:06d}"
    img = font.render(score_str, False, settings.WHITE)
    sh = font.render(score_str, False, (0, 0, 0))
    sx = settings.SCREEN_W - img.get_width() - 28
    surface.blit(sh, (sx + 3, 31))
    surface.blit(img, (sx, 28))
    text(surface, level_name, 26, (230, 230, 245), (settings.SCREEN_W // 2, 34), center=True)


def draw_banner(surface, msg, alpha=255, color=(255, 230, 120), y=None):
    if y is None:
        y = settings.SCREEN_H // 2 - 120
    font = get_font(64)
    img = font.render(msg, False, color)
    img.set_alpha(alpha)
    sh = font.render(msg, False, (0, 0, 0))
    sh.set_alpha(alpha)
    r = img.get_rect(center=(settings.SCREEN_W // 2, y))
    surface.blit(sh, (r.x + 4, r.y + 4))
    surface.blit(img, r)


def draw_menu(surface, title, options, selected, subtitle=None, tick=0,
              title_color=(255, 216, 90)):
    # title with subtle bob
    bob = int(6 * pygame.math.Vector2(1, 0).rotate(tick * 2).x)
    text(surface, title, 96, title_color, (settings.SCREEN_W // 2, 170 + bob), center=True)
    text(surface, title, 96, (255, 244, 200), (settings.SCREEN_W // 2, 168 + bob),
         center=True, shadow=False)
    if subtitle:
        text(surface, subtitle, 30, (220, 220, 235), (settings.SCREEN_W // 2, 250), center=True)
    start_y = 350
    for i, opt in enumerate(options):
        sel = i == selected
        col = (255, 230, 120) if sel else (200, 200, 215)
        size = 52 if sel else 42
        prefix = "> " if sel else "  "
        suffix = " <" if sel else ""
        text(surface, f"{prefix}{opt}{suffix}", size, col,
             (settings.SCREEN_W // 2, start_y + i * 64), center=True)


def fade_overlay(surface, alpha, color=(0, 0, 0)):
    if alpha <= 0:
        return
    s = pygame.Surface((settings.SCREEN_W, settings.SCREEN_H))
    s.fill(color)
    s.set_alpha(min(255, int(alpha)))
    surface.blit(s, (0, 0))


def draw_collectible(surface, camera, item, tick):
    import math
    sprite = sprites.SPR[item["type"]]
    yoff = math.sin(tick * 0.08 + item["phase"]) * 6
    x = item["rect"].centerx - sprite.get_width() // 2
    y = item["base_y"] + yoff
    surface.blit(sprite, camera.apply_pos(x, y))
