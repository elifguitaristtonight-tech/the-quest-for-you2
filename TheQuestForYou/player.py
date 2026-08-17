"""Player character: the Prince. Tight, responsive platforming physics with
coyote time, jump buffering, variable jump height, knockback and animation."""
import pygame

import settings
import sprites

ANIM_SPEED = {"idle": 10, "walk": 6, "run": 4, "jump": 6,
              "fall": 6, "hurt": 6, "death": 8, "victory": 10}


class Player:
    def __init__(self, x, y):
        self.rect = pygame.Rect(int(x), int(y), 30, 52)
        self.vx = 0.0
        self.vy = 0.0
        self.facing = 1
        self.on_ground = False
        self.prev_on_ground = False
        self.coyote = 0
        self.jump_buffer = 0
        self._jump_active = False
        self.health = settings.MAX_HEALTH
        self.invuln = 0
        self.alive = True
        self.dying = False
        self.death_timer = 0
        self.state = "idle"
        self.anim_i = 0
        self.anim_t = 0
        self.attack_timer = 0
        self.attack_cooldown = 0
        self.control_locked = False   # used in cinematics
        self.knock_timer = 0

    # ---------------- physics ----------------
    def _apply_input(self, inp):
        if self.control_locked or self.dying:
            return
        max_speed = settings.RUN_SPEED if inp.get("run") else settings.WALK_SPEED
        move = 0
        if inp.get("left"):
            move -= 1
        if inp.get("right"):
            move += 1
        if self.knock_timer <= 0:
            if move != 0:
                self.facing = move
                target = move * max_speed
                self.vx += (target - self.vx) * 0.28
                if abs(self.vx) < settings.MOVE_ACCEL:
                    self.vx += move * settings.MOVE_ACCEL
            else:
                self.vx *= settings.GROUND_FRICTION if self.on_ground else settings.AIR_FRICTION
                if abs(self.vx) < 0.15:
                    self.vx = 0.0
        # jump buffering / coyote
        if inp.get("jump"):
            self.jump_buffer = settings.JUMP_BUFFER_FRAMES
        if self.jump_buffer > 0 and self.coyote > 0 and self.knock_timer <= 0:
            self.vy = settings.JUMP_VELOCITY
            self.on_ground = False
            self.coyote = 0
            self.jump_buffer = 0
            self._jump_active = True
            self._did_jump = True
        # variable jump height
        if not inp.get("jump_held") and self._jump_active and self.vy < 0:
            self.vy *= settings.JUMP_CUT
            self._jump_active = False
        # attack
        if inp.get("attack") and self.attack_cooldown <= 0 and self.on_ground:
            self.attack_timer = 16
            self.attack_cooldown = 30

    def _collide_axis(self, solids, axis):
        for s in solids:
            if self.rect.colliderect(s):
                if axis == "x":
                    if self.vx > 0:
                        self.rect.right = s.left
                    elif self.vx < 0:
                        self.rect.left = s.right
                    self.vx = 0
                else:
                    if self.vy > 0:
                        self.rect.bottom = s.top
                        self.on_ground = True
                        self.vy = 0
                    elif self.vy < 0:
                        self.rect.top = s.bottom
                        self.vy = 0

    def update(self, inp, solids, moving_platforms, particles, audio):
        self._did_jump = False
        self.prev_on_ground = self.on_ground
        if self.attack_timer > 0:
            self.attack_timer -= 1
        if self.attack_cooldown > 0:
            self.attack_cooldown -= 1
        if self.knock_timer > 0:
            self.knock_timer -= 1
        if self.invuln > 0:
            self.invuln -= 1

        self._apply_input(inp)

        # gravity
        self.vy += settings.GRAVITY
        if self.vy > settings.MAX_FALL:
            self.vy = settings.MAX_FALL

        all_solids = solids + [mp.rect for mp in moving_platforms]

        # horizontal
        self.rect.x += int(round(self.vx))
        self._collide_axis(all_solids, "x")
        # vertical
        self.on_ground = False
        self.rect.y += int(round(self.vy))
        landing_speed = self.vy
        self._collide_axis(all_solids, "y")

        # ride moving platforms
        if self.on_ground:
            feet = pygame.Rect(self.rect.x + 2, self.rect.bottom, self.rect.w - 4, 3)
            for mp in moving_platforms:
                if feet.colliderect(mp.rect):
                    self.rect.x += mp.dx
                    self.rect.y += mp.dy

        # coyote
        if self.on_ground:
            self.coyote = settings.COYOTE_FRAMES
        elif self.coyote > 0:
            self.coyote -= 1
        if self.jump_buffer > 0:
            self.jump_buffer -= 1

        # effects
        if getattr(self, "_did_jump", False):
            audio.play_sfx("jump")
            particles.jump(self.rect.centerx, self.rect.bottom)
        if self.on_ground and not self.prev_on_ground and landing_speed > 6:
            audio.play_sfx("land")
            particles.land(self.rect.centerx, self.rect.bottom)

        self._update_state()

    # ---------------- combat ----------------
    def get_attack_rect(self):
        if self.attack_timer > 4:
            w = 34
            if self.facing > 0:
                return pygame.Rect(self.rect.right, self.rect.y + 6, w, self.rect.h - 12)
            return pygame.Rect(self.rect.left - w, self.rect.y + 6, w, self.rect.h - 12)
        return None

    def take_damage(self, source_x, particles, audio):
        if self.invuln > 0 or not self.alive or self.dying:
            return False
        self.health -= 1
        self.invuln = settings.INVULN_FRAMES
        d = 1 if self.rect.centerx >= source_x else -1
        self.vx = settings.KNOCKBACK_X * d
        self.vy = settings.KNOCKBACK_Y
        self.knock_timer = 12
        audio.play_sfx("damage")
        particles.damage(self.rect.centerx, self.rect.centery)
        if self.health <= 0:
            self.start_death(audio)
        else:
            self.state = "hurt"
            self.anim_i = 0
        return True

    def start_death(self, audio):
        if not self.dying:
            self.dying = True
            self.death_timer = 90
            self.state = "death"
            self.anim_i = 0
            self.vy = -8

    def bounce(self):
        self.vy = -11.0
        self._jump_active = False

    # ---------------- animation ----------------
    def _update_state(self):
        if self.dying:
            self.state = "death"
            self.death_timer -= 1
            if self.death_timer <= 0:
                self.alive = False
        elif self.control_locked:
            pass  # state set externally (victory/idle in cinematics)
        elif self.state == "hurt" and self.knock_timer > 0:
            pass
        elif not self.on_ground:
            self.state = "jump" if self.vy < 0 else "fall"
        elif abs(self.vx) > settings.WALK_SPEED + 0.5:
            self.state = "run"
        elif abs(self.vx) > 0.4:
            self.state = "walk"
        else:
            self.state = "idle"

        self.anim_t += 1
        spd = ANIM_SPEED.get(self.state, 6)
        if self.anim_t >= spd:
            self.anim_t = 0
            self.anim_i += 1

    def current_frame(self):
        anim = sprites.SPR["prince"].get(self.state, sprites.SPR["prince"]["idle"])
        side = "right" if self.facing > 0 else "left"
        frames = anim[side]
        idx = self.anim_i % len(frames)
        return frames[idx]

    def draw(self, surface, camera):
        # flicker during invulnerability
        if self.invuln > 0 and (self.invuln // 4) % 2 == 0 and not self.dying:
            return
        frame = self.current_frame()
        fw, fh = frame.get_size()
        x = self.rect.centerx - fw // 2
        y = self.rect.bottom - fh + 2
        surface.blit(frame, camera.apply_pos(x, y))
