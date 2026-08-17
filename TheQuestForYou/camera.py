"""Smooth side-scrolling camera that follows the player and clamps to level bounds."""
import settings


class Camera:
    def __init__(self, level_w, level_h):
        self.level_w = level_w
        self.level_h = level_h
        self.x = 0.0
        self.y = 0.0

    def resize(self, level_w, level_h):
        self.level_w = level_w
        self.level_h = level_h

    def _clamp(self):
        max_x = max(0, self.level_w - settings.SCREEN_W)
        max_y = max(0, self.level_h - settings.SCREEN_H)
        self.x = min(max(self.x, 0), max_x)
        self.y = min(max(self.y, 0), max_y)

    def snap_to(self, target_rect):
        self.x = target_rect.centerx - settings.SCREEN_W / 2
        self.y = target_rect.centery - settings.SCREEN_H / 2
        self._clamp()

    def update(self, target_rect):
        desired_x = target_rect.centerx - settings.SCREEN_W / 2
        # keep player a bit above vertical center so ground is visible
        desired_y = target_rect.centery - settings.SCREEN_H * 0.60
        self.x += (desired_x - self.x) * settings.CAMERA_LERP
        self.y += (desired_y - self.y) * settings.CAMERA_LERP
        self._clamp()

    def apply(self, rect):
        return rect.move(-int(self.x), -int(self.y))

    def apply_pos(self, x, y):
        return int(x - self.x), int(y - self.y)
