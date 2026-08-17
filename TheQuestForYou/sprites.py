"""Procedural 16-bit-style pixel art. Everything is drawn in code (no image files),
then scaled with nearest-neighbor for crisp pixels."""
import pygame

# ---------------- palettes ----------------
PRINCE = {
    "skin": (245, 205, 165), "skin2": (220, 175, 140),
    "hair": (122, 76, 40), "hair2": (92, 54, 26),
    "crown": (255, 212, 74), "crown2": (208, 158, 32),
    "cloth": (60, 120, 205), "cloth2": (40, 90, 165),
    "cape": (206, 62, 74), "cape2": (150, 40, 52),
    "boot": (96, 64, 42), "belt": (232, 192, 86),
    "eye": (30, 26, 42),
}
PRINCESS = {
    "skin": (248, 212, 178), "skin2": (224, 182, 150),
    "hair": (42, 36, 52), "hair2": (24, 20, 32),
    "crown": (255, 212, 74), "crown2": (208, 158, 32),
    "cloth": (236, 122, 174), "cloth2": (200, 92, 142),
    "cape": (255, 184, 208), "cape2": (232, 150, 186),
    "boot": (200, 92, 142), "belt": (255, 236, 152),
    "eye": (42, 32, 48), "dress": True,
}

SPR = {}


def _R(s, x, y, w, h, c):
    pygame.draw.rect(s, c, (int(x), int(y), int(w), int(h)))


def _scale(s, f):
    return pygame.transform.scale(s, (s.get_width() * f, s.get_height() * f))


# ---------------- humanoid (prince & princess) ----------------
def _humanoid(pal, lfoot=0, rfoot=0, llift=0, rlift=0, body_dy=0, lean=0,
              arm_f=0, arm_b=0, cape=0, arms_up=False):
    W, H = 24, 30
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    # cape (behind)
    cx = 5 + cape
    _R(s, cx, 15 + body_dy, 4, 12, pal["cape2"])
    _R(s, cx + 1, 15 + body_dy, 3, 11, pal["cape"])
    # legs / dress
    if pal.get("dress"):
        for i, row in enumerate(range(21 + body_dy, 29 + body_dy)):
            w = 6 + i
            x = 12 - w // 2
            _R(s, x, row, w, 1, pal["cloth2"] if i % 2 else pal["cloth"])
        _R(s, 9, 28 + body_dy, 3, 2, pal["boot"])
        _R(s, 13, 28 + body_dy, 3, 2, pal["boot"])
    else:
        lx = 9 + lfoot
        _R(s, lx, 24 - llift + body_dy, 3, 4, pal["cloth2"])
        _R(s, lx, 27 - llift + body_dy, 4, 2, pal["boot"])
        rx = 13 + rfoot
        _R(s, rx, 24 - rlift + body_dy, 3, 4, pal["cloth"])
        _R(s, rx, 27 - rlift + body_dy, 4, 2, pal["boot"])
    # torso
    _R(s, 8 + lean, 16 + body_dy, 8, 7, pal["cloth"])
    _R(s, 8 + lean, 22 + body_dy, 8, 1, pal["belt"])
    # arms
    if arms_up:
        _R(s, 6 + lean, 11 + body_dy, 3, 6, pal["cloth2"])
        _R(s, 15 + lean, 11 + body_dy, 3, 6, pal["cloth"])
        _R(s, 6 + lean, 10 + body_dy, 3, 2, pal["skin"])
        _R(s, 15 + lean, 10 + body_dy, 3, 2, pal["skin"])
    else:
        _R(s, 6 + lean, 16 + body_dy + arm_b, 3, 6, pal["cloth2"])
        _R(s, 6 + lean, 21 + body_dy + arm_b, 3, 2, pal["skin"])
        _R(s, 16 + lean, 16 + body_dy + arm_f, 3, 6, pal["cloth"])
        _R(s, 16 + lean, 21 + body_dy + arm_f, 3, 2, pal["skin"])
    # head
    hx = 8 + lean
    _R(s, hx, 7 + body_dy, 8, 9, pal["skin"])
    _R(s, hx, 14 + body_dy, 8, 1, pal["skin2"])
    # hair
    _R(s, hx - 1, 5 + body_dy, 10, 3, pal["hair"])
    _R(s, hx - 1, 5 + body_dy, 10, 1, pal["hair2"])
    _R(s, hx - 1, 7 + body_dy, 2, 7, pal["hair"])   # back/left longer (past ears)
    _R(s, hx + 8, 7 + body_dy, 1, 5, pal["hair"])   # right shorter (face visible)
    _R(s, hx + 1, 7 + body_dy, 6, 1, pal["hair2"])  # bangs
    if pal.get("dress"):
        _R(s, hx - 1, 12 + body_dy, 2, 3, pal["hair"])  # shoulder-length
        _R(s, hx + 8, 11 + body_dy, 1, 3, pal["hair"])
    # eyes (facing right)
    _R(s, hx + 4, 10 + body_dy, 1, 2, pal["eye"])
    _R(s, hx + 6, 10 + body_dy, 1, 2, pal["eye"])
    # crown
    _R(s, hx, 3 + body_dy, 8, 2, pal["crown"])
    _R(s, hx, 4 + body_dy, 8, 1, pal["crown2"])
    _R(s, hx + 1, 2 + body_dy, 1, 1, pal["crown"])
    _R(s, hx + 4, 1 + body_dy, 1, 2, pal["crown"])
    _R(s, hx + 7, 2 + body_dy, 1, 1, pal["crown"])
    return s


def _tint_red(surf):
    t = surf.copy()
    t.fill((120, 0, 0), special_flags=pygame.BLEND_RGB_ADD)
    return t


def _build_char(pal, scale=2):
    frames = {}
    # idle (2)
    frames["idle"] = [_humanoid(pal, body_dy=0, arm_f=0, arm_b=0),
                      _humanoid(pal, body_dy=-1, arm_f=-1, arm_b=1)]
    # walk (4)
    walk_cfg = [(2, -2, 0, 1, 0, 1, -1), (0, 0, 1, 0, -1, 0, 0),
                (-2, 2, 1, 0, 0, -1, 1), (0, 0, 0, 1, -1, 0, 0)]
    frames["walk"] = [_humanoid(pal, lfoot=a, rfoot=b, llift=c, rlift=d,
                                body_dy=e, arm_f=f, arm_b=g)
                      for (a, b, c, d, e, f, g) in walk_cfg]
    # run (4) - leaning
    run_cfg = [(3, -3, 0, 2, 0, 2, -2, 1), (1, 1, 2, 0, -1, 0, 0, -1),
               (-3, 3, 2, 0, 0, -2, 2, 1), (1, 1, 0, 2, -1, 0, 0, -1)]
    frames["run"] = [_humanoid(pal, lfoot=a, rfoot=b, llift=c, rlift=d,
                               body_dy=e, arm_f=f, arm_b=g, lean=1, cape=h)
                     for (a, b, c, d, e, f, g, h) in run_cfg]
    # jump / fall
    frames["jump"] = [_humanoid(pal, lfoot=1, rfoot=1, llift=2, rlift=1,
                                arm_f=-3, arm_b=-3, lean=1, cape=1)]
    frames["fall"] = [_humanoid(pal, lfoot=-2, rfoot=2, arm_f=-2, arm_b=-2,
                                body_dy=1, cape=-1)]
    # hurt
    hurt = _humanoid(pal, lfoot=-2, rfoot=2, arm_f=-3, arm_b=-3, body_dy=1, lean=-2)
    frames["hurt"] = [_tint_red(hurt)]
    # death (rotate)
    dead = _humanoid(pal, lfoot=-3, rfoot=3, arm_f=-4, arm_b=-4, body_dy=2)
    frames["death"] = [pygame.transform.rotate(dead, 90)]
    # victory (arms up, 2)
    frames["victory"] = [_humanoid(pal, arms_up=True, body_dy=0),
                         _humanoid(pal, arms_up=True, body_dy=-1)]
    # scale + build left-facing
    out = {}
    for state, surfs in frames.items():
        r = [_scale(s, scale) for s in surfs]
        left = [pygame.transform.flip(s, True, False) for s in r]
        out[state] = {"right": r, "left": left}
    return out


# ---------------- enemies ----------------
def _walker(step):
    s = pygame.Surface((22, 18), pygame.SRCALPHA)
    body = (96, 156, 84)
    dark = (64, 120, 60)
    _R(s, 3, 4, 16, 11, body)
    _R(s, 4, 3, 14, 1, body)
    _R(s, 2, 7, 1, 6, body)
    _R(s, 19, 7, 1, 6, body)
    _R(s, 3, 14, 16, 1, dark)
    _R(s, 6, 7, 2, 2, dark)
    _R(s, 13, 9, 2, 2, dark)
    _R(s, 7, 6, 3, 4, (255, 255, 255))
    _R(s, 12, 6, 3, 4, (255, 255, 255))
    _R(s, 8, 7, 2, 2, (20, 20, 20))
    _R(s, 13, 7, 2, 2, (20, 20, 20))
    _R(s, 7, 5, 3, 1, dark)
    _R(s, 12, 5, 3, 1, dark)
    if step:
        _R(s, 5, 15, 4, 2, (58, 92, 50))
        _R(s, 13, 15, 4, 2, (58, 92, 50))
    else:
        _R(s, 7, 15, 4, 2, (58, 92, 50))
        _R(s, 11, 15, 4, 2, (58, 92, 50))
    return s


def _flyer(up):
    s = pygame.Surface((26, 18), pygame.SRCALPHA)
    body = (152, 92, 202)
    dark = (100, 56, 150)
    wing = (202, 152, 236)
    _R(s, 10, 6, 6, 8, body)
    _R(s, 11, 5, 4, 1, body)
    _R(s, 10, 13, 6, 1, dark)
    _R(s, 11, 8, 2, 2, (255, 240, 120))
    _R(s, 14, 8, 2, 2, (255, 240, 120))
    _R(s, 12, 14, 2, 2, dark)
    if up:
        _R(s, 2, 2, 8, 5, wing)
        _R(s, 16, 2, 8, 5, wing)
        _R(s, 3, 1, 6, 1, dark)
        _R(s, 17, 1, 6, 1, dark)
    else:
        _R(s, 2, 9, 8, 5, wing)
        _R(s, 16, 9, 8, 5, wing)
        _R(s, 3, 13, 6, 1, dark)
        _R(s, 17, 13, 6, 1, dark)
    return s


def _boss(state="idle", blink=False):
    s = pygame.Surface((44, 54), pygame.SRCALPHA)
    for i, row in enumerate(range(20, 52)):
        w = 14 + i // 2
        x = 22 - w // 2
        col = (52, 32, 78) if i % 2 else (40, 24, 64)
        _R(s, x, row, w, 1, col)
    _R(s, 14, 16, 16, 18, (64, 40, 96))
    _R(s, 15, 4, 14, 14, (34, 22, 54))
    _R(s, 17, 2, 10, 3, (48, 30, 74))
    _R(s, 18, 8, 8, 7, (16, 10, 28))
    eyec = (200, 150, 255) if not blink else (120, 80, 170)
    if state == "attack":
        eyec = (255, 180, 255)
    _R(s, 19, 10, 3, 3, eyec)
    _R(s, 25, 10, 3, 3, eyec)
    if state == "attack":
        _R(s, 19, 14, 8, 3, (255, 120, 200))
        _R(s, 6, 12, 6, 12, (56, 34, 84))
        _R(s, 32, 12, 6, 12, (56, 34, 84))
        _R(s, 5, 22, 8, 3, (190, 120, 240))
        _R(s, 31, 22, 8, 3, (190, 120, 240))
    else:
        _R(s, 8, 18, 6, 12, (52, 32, 78))
        _R(s, 30, 18, 6, 12, (52, 32, 78))
        _R(s, 7, 29, 7, 3, (150, 90, 210))
        _R(s, 30, 29, 7, 3, (150, 90, 210))
    return s


# ---------------- collectibles & props ----------------
def _heart(full=True):
    s = pygame.Surface((9, 9), pygame.SRCALPHA)
    red = (232, 62, 82) if full else (70, 60, 70)
    shine = (255, 182, 192) if full else (110, 100, 110)
    _R(s, 1, 1, 3, 2, red)
    _R(s, 5, 1, 3, 2, red)
    _R(s, 0, 2, 9, 3, red)
    _R(s, 1, 5, 7, 1, red)
    _R(s, 2, 6, 5, 1, red)
    _R(s, 3, 7, 3, 1, red)
    _R(s, 4, 8, 1, 1, red)
    _R(s, 2, 2, 1, 1, shine)
    return s


def _star():
    s = pygame.Surface((9, 9), pygame.SRCALPHA)
    gold = (255, 216, 72)
    _R(s, 4, 0, 1, 9, gold)
    _R(s, 0, 4, 9, 1, gold)
    _R(s, 3, 3, 3, 3, gold)
    _R(s, 2, 2, 1, 1, gold)
    _R(s, 6, 2, 1, 1, gold)
    _R(s, 2, 6, 1, 1, gold)
    _R(s, 6, 6, 1, 1, gold)
    _R(s, 4, 3, 1, 1, (255, 250, 205))
    return s


def _door(open_=False):
    s = pygame.Surface((30, 48), pygame.SRCALPHA)
    _R(s, 0, 0, 30, 48, (108, 108, 128))
    _R(s, 2, 4, 26, 44, (86, 58, 38))
    _R(s, 4, 2, 22, 4, (120, 82, 52))
    if open_:
        _R(s, 5, 6, 20, 42, (18, 14, 28))
        _R(s, 11, 14, 8, 30, (255, 240, 180))
        _R(s, 13, 18, 4, 24, (255, 255, 220))
    else:
        for yy in range(8, 46, 6):
            _R(s, 4, yy, 22, 1, (64, 42, 28))
        _R(s, 14, 6, 1, 40, (64, 42, 28))
        _R(s, 21, 23, 3, 3, (232, 192, 86))
        _R(s, 6, 8, 2, 2, (232, 192, 86))
        _R(s, 22, 8, 2, 2, (232, 192, 86))
    return s


def _checkpoint(active=False):
    s = pygame.Surface((18, 40), pygame.SRCALPHA)
    _R(s, 8, 2, 2, 36, (150, 150, 162))
    _R(s, 4, 36, 10, 3, (92, 92, 104))
    flag = (94, 224, 146) if active else (120, 120, 132)
    _R(s, 10, 4, 8, 6, flag)
    _R(s, 10, 4, 8, 1, (255, 255, 255) if active else (150, 150, 160))
    if active:
        _R(s, 11, 6, 2, 2, (230, 255, 240))
    return s


def build_all():
    """Build every sprite once. Call after pygame.display is initialized."""
    SPR["prince"] = _build_char(PRINCE, scale=2)
    SPR["princess"] = _build_char(PRINCESS, scale=2)
    SPR["walker"] = [_scale(_walker(False), 2), _scale(_walker(True), 2)]
    SPR["flyer"] = [_scale(_flyer(True), 2), _scale(_flyer(False), 2)]
    SPR["boss"] = {
        "idle": [_scale(_boss("idle"), 2), _scale(_boss("idle", blink=True), 2)],
        "attack": [_scale(_boss("attack"), 2)],
        "hurt": [_tint_red(_scale(_boss("idle"), 2))],
    }
    SPR["heart"] = _scale(_heart(True), 3)
    SPR["star"] = _scale(_star(), 3)
    SPR["ui_heart_full"] = _scale(_heart(True), 4)
    SPR["ui_heart_empty"] = _scale(_heart(False), 4)
    SPR["door_closed"] = _scale(_door(False), 2)
    SPR["door_open"] = _scale(_door(True), 2)
    SPR["checkpoint_off"] = _scale(_checkpoint(False), 2)
    SPR["checkpoint_on"] = _scale(_checkpoint(True), 2)
    return SPR
