"""Global game settings and constants for THE QUEST FOR YOU."""

# ---- Window ----
SCREEN_W = 1280
SCREEN_H = 720
FPS = 60
TITLE = "THE QUEST FOR YOU"

# ---- World ----
TILE = 48
GRAVITY = 0.78
MAX_FALL = 17.0

# ---- Player physics (tuned for tight, responsive control) ----
MOVE_ACCEL = 1.1
WALK_SPEED = 4.4
RUN_SPEED = 7.2
GROUND_FRICTION = 0.80
AIR_FRICTION = 0.90
JUMP_VELOCITY = -15.2
JUMP_CUT = 0.45          # velocity multiplier when jump released early (variable height)
COYOTE_FRAMES = 7        # frames after leaving ledge you can still jump
JUMP_BUFFER_FRAMES = 7   # frames a jump press is remembered
MAX_HEALTH = 3
INVULN_FRAMES = 90       # i-frames after taking damage
KNOCKBACK_X = 7.0
KNOCKBACK_Y = -8.5

# ---- Camera ----
CAMERA_LERP = 0.12

# ---- Audio ----
DEFAULT_MUSIC_VOLUME = 0.65
DEFAULT_SFX_VOLUME = 0.85
MUSIC_FADE_MS = 900

# ---- Colors (pixel palette) ----
BLACK = (14, 12, 20)
WHITE = (245, 245, 250)
GOLD = (255, 210, 70)
GOLD_DARK = (205, 155, 30)
RED = (210, 60, 70)
UI_SHADOW = (0, 0, 0)

# ---- Score values ----
HEART_SCORE = 100
STAR_SCORE = 500
LEVEL_CLEAR_SCORE = 1000
BOSS_SCORE = 2500

# ---- Level order ----
# stages: level1 -> level2 -> boss -> level3 -> final
STAGES = ["level1", "level2", "boss", "level3", "final"]

SAVE_PATH = "save/save.json"
MUSIC_DIR = "assets/music"
LEVELS_DIR = "levels"

MUSIC_MAP = {
    "level1": "level1.mp3",
    "level2": "level2.mp3",
    "boss": "boss.mp3",
    "level3": "level3.mp3",
    "final": "final_scene.mp3",
}
