# THE QUEST FOR YOU

A small, complete, polished 2D pixel-art platformer made with Python + Pygame.

A young prince travels through an enchanted meadow, a dark forest, and a royal
castle — defeating the Shadow Guardian along the way — to reach the princess
waiting inside the final castle.

*A little tale of finding your way home.*

---

## How to run

Requires **Python 3.9+**.

```bash
pip install -r requirements.txt
python main.py
```

The game opens in a 1280×720 window at 60 FPS.

## Controls

| Action        | Keys                    |
|---------------|-------------------------|
| Move          | `A` / `D` or `←` / `→`  |
| Jump          | `Space`                 |
| Run           | `Shift`                 |
| Attack / Interact | `E`                 |
| Pause         | `Esc`                   |
| Menu navigate | Arrows / `W` `S`, `Enter` to select |

## Gameplay

- **3 hearts** of health. Get hit → lose one, with knockback + i-frames.
- Defeat **Walkers** and **Flyers** by jumping on them or attacking with `E`.
- Collect **hearts** (small score) and **stars** (rare, big score).
- Reach **checkpoints** in Levels 2 & 3 so death sends you back nearby.
- Beat the **Shadow Guardian**: dodge its shadow orbs and slam, then strike
  while it is stunned on the ground (3 hits).
- Reach the glowing door at the end of each level to advance.

## The five music tracks

Your provided tracks live in `assets/music/` and are wired in exactly as asked:

| Track              | Where it plays                          |
|--------------------|------------------------------------------|
| `level1.mp3`       | Level 1 — The Enchanted Meadow           |
| `level2.mp3`       | Level 2 — The Dark Forest                |
| `boss.mp3`         | Shadow Guardian boss battle              |
| `level3.mp3`       | Level 3 — The Royal Castle               |
| `final_scene.mp3`  | The final scene (smooth fade-in)         |

The **main menu is intentionally silent** (menu SFX only). Transitions between
tracks use smooth fades.

## Project structure

```
TheQuestForYou/
├── main.py            # entry point
├── settings.py        # constants & tuning
├── game.py            # state machine + gameplay loop
├── player.py          # prince physics & animation
├── enemy.py           # walker & flyer
├── boss.py            # shadow guardian
├── level.py           # tilemap loading + themed rendering
├── camera.py          # smooth follow camera
├── particles.py       # pixel particle effects
├── audio.py           # music (5 tracks) + procedural SFX
├── ui.py              # HUD, menus, text
├── sprites.py         # all procedural pixel-art
├── save_system.py     # crash-safe JSON saves
├── build_levels.py    # regenerates the level JSON data
├── assets/music/      # the five provided tracks
├── levels/            # level1/2/3 + boss tilemaps (JSON)
└── save/              # save.json (auto-created)
```

All art and sound effects are generated procedurally in code — there are no
external image files, so the whole project is fully portable. Save data is
crash-safe: a missing or corrupted `save/save.json` is reset automatically.
