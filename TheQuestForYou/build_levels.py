"""Generates the level tilemaps as JSON. Levels are hand-designed (not random):
each has an intro, rising challenge, a climax, and a clear exit.
Run:  python build_levels.py
"""
import json
import os

ROWS = 15


def blank(cols):
    return [["." for _ in range(cols)] for _ in range(ROWS)]


def ground(grid, x0, x1, top, char="G"):
    cols = len(grid[0])
    for c in range(max(0, x0), min(cols, x1 + 1)):
        for r in range(top, ROWS):
            grid[r][c] = char if r == top else ("X" if char in "GX" else char)


def solid_ground(grid, x0, x1, top, fill):
    cols = len(grid[0])
    for c in range(max(0, x0), min(cols, x1 + 1)):
        for r in range(top, ROWS):
            grid[r][c] = fill


def plat(grid, x0, x1, row, char="P"):
    for c in range(x0, x1 + 1):
        grid[row][c] = char


def put(grid, row, col, ch):
    if 0 <= row < ROWS and 0 <= col < len(grid[0]):
        grid[row][col] = ch


def to_rows(grid):
    return ["".join(r) for r in grid]


def save_level(name, data):
    os.makedirs("levels", exist_ok=True)
    with open(os.path.join("levels", f"{name}.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    print(f"wrote levels/{name}.json  ({len(data['tiles'][0])}x{len(data['tiles'])})")


# ============================================================ LEVEL 1
def level1():
    cols = 74
    top = 12
    g = blank(cols)
    ground(g, 0, cols - 1, top)
    # gentle gaps (jumpable)
    for c in (20, 21):
        for r in range(top, ROWS):
            g[r][c] = "."
    for c in (37, 38, 39):          # water pond
        for r in range(top, ROWS):
            g[r][c] = "."
        put(g, top, c, "~")
        put(g, top + 1, c, "~")
        put(g, top + 2, c, "~")
    for c in (55, 56):
        for r in range(top, ROWS):
            g[r][c] = "."
    # floating wooden platforms
    plat(g, 24, 27, 9)
    plat(g, 41, 44, 8)
    plat(g, 47, 49, 10)
    plat(g, 58, 60, 10)
    plat(g, 30, 32, 6)              # high reward platform
    # player spawn
    put(g, top - 1, 2, "p")
    # hearts (a friendly trail)
    for c in (5, 8, 12, 25, 26, 42, 48, 59, 64):
        put(g, top - 1, c, "H")
    put(g, 8, 25, "H")
    put(g, 7, 42, "H")
    # a star up high (reachable via 24->30 platforms)
    put(g, 5, 31, "S")
    # walkers (easy)
    put(g, top - 1, 14, "w")
    put(g, top - 1, 33, "w")
    put(g, top - 1, 62, "w")
    # one slow flyer near the end
    put(g, 8, 66, "y")
    # exit door
    put(g, top - 1, 70, "e")
    return {"name": "1 - The Enchanted Meadow", "theme": "meadow",
            "tiles": to_rows(g), "moving_platforms": []}


# ============================================================ LEVEL 2
def level2():
    cols = 92
    top = 12
    g = blank(cols)
    ground(g, 0, 18, top)
    ground(g, 26, 40, top)
    ground(g, 50, 66, top)
    ground(g, 74, cols - 1, top)
    # spikes along a couple stretches
    for c in (30, 31, 58, 59, 60):
        put(g, top - 1, c, "^")
    # ancient stone blocks / ruins as platforms
    plat(g, 20, 23, 9, "B")
    plat(g, 43, 46, 8, "B")
    plat(g, 68, 71, 9, "B")
    plat(g, 35, 37, 6, "P")        # hidden-ish high ledge
    plat(g, 12, 14, 7, "P")
    # player spawn
    put(g, top - 1, 2, "p")
    # checkpoint mid-level
    put(g, top - 1, 41, "c")
    # collectibles
    for c in (6, 15, 28, 52, 64, 80, 85):
        put(g, top - 1, c, "H")
    put(g, 8, 44, "H")
    put(g, 5, 36, "S")             # star on high ledge (harder)
    put(g, 8, 20, "H")
    # flyers (predictable)
    put(g, 7, 24, "y")
    put(g, 6, 48, "y")
    put(g, 7, 72, "y")
    # a ground walker
    put(g, top - 1, 55, "w")
    put(g, top - 1, 80, "w")
    # exit
    put(g, top - 1, 89, "e")
    # moving platforms bridging the gaps (x,y in TILES; w,dist in px; speed px/frame)
    mps = [
        {"x": 19, "y": 11, "w": 96, "axis": "x", "dist": 190, "speed": 1.6},
        {"x": 42, "y": 11, "w": 96, "axis": "y", "dist": 150, "speed": 1.3},
        {"x": 67, "y": 11, "w": 96, "axis": "x", "dist": 200, "speed": 1.7},
    ]
    return {"name": "2 - The Dark Forest", "theme": "forest",
            "tiles": to_rows(g), "moving_platforms": mps}


# ============================================================ BOSS ARENA
def boss():
    cols = 26
    top = 12
    g = blank(cols)
    ground(g, 0, cols - 1, top, "B")
    # walls
    for r in range(0, ROWS):
        g[r][0] = "B"
        g[r][cols - 1] = "B"
    # side ledges to maneuver
    plat(g, 3, 6, 8, "P")
    plat(g, 19, 22, 8, "P")
    # spawn + guardian
    put(g, top - 1, 3, "p")
    put(g, top - 1, 13, "g")
    return {"name": "The Shadow Guardian", "theme": "forest",
            "tiles": to_rows(g), "moving_platforms": []}


# ============================================================ LEVEL 3
def level3():
    cols = 88
    top = 12
    g = blank(cols)
    ground(g, 0, 22, top, "D")
    ground(g, 30, 46, top, "D")
    ground(g, 54, 70, top, "D")
    ground(g, 76, cols - 1, top, "D")
    # fire hazards + spikes (fair, telegraphed)
    for c in (10, 11, 38, 62, 63):
        put(g, top - 1, c, "F")
    for c in (18, 19, 66):
        put(g, top - 1, c, "^")
    # castle stone platforms
    plat(g, 24, 27, 9, "D")
    plat(g, 48, 51, 8, "D")
    plat(g, 33, 35, 6, "P")
    plat(g, 71, 74, 9, "D")
    # spawn + checkpoint
    put(g, top - 1, 2, "p")
    put(g, top - 1, 47, "c")
    # collectibles
    for c in (5, 14, 25, 42, 56, 72, 82):
        put(g, top - 1, c, "H")
    put(g, 8, 49, "H")
    put(g, 5, 34, "S")
    # enemies (mix)
    put(g, top - 1, 15, "w")
    put(g, top - 1, 58, "w")
    put(g, 7, 40, "y")
    put(g, 6, 68, "y")
    # final door
    put(g, top - 1, 85, "e")
    mps = [
        {"x": 23, "y": 11, "w": 96, "axis": "x", "dist": 180, "speed": 1.7},
        {"x": 47, "y": 11, "w": 110, "axis": "y", "dist": 140, "speed": 1.4},
        {"x": 71, "y": 11, "w": 96, "axis": "x", "dist": 170, "speed": 1.8},
    ]
    return {"name": "3 - The Royal Castle", "theme": "castle",
            "tiles": to_rows(g), "moving_platforms": mps}


if __name__ == "__main__":
    save_level("level1", level1())
    save_level("level2", level2())
    save_level("boss", boss())
    save_level("level3", level3())
    print("All levels generated.")
