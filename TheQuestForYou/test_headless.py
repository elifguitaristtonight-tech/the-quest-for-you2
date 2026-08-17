"""Headless smoke + logic test for THE QUEST FOR YOU.
Runs with dummy SDL drivers so it works on a server with no display/audio.
Exercises every stage, physics, collisions, boss, final scene and save safety.
"""
import json
import os
import sys
import traceback

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import settings  # noqa: E402

FAILS = []


def check(name, cond):
    status = "PASS" if cond else "FAIL"
    print(f"  [{status}] {name}")
    if not cond:
        FAILS.append(name)


def frame(g, actions=None, jump=False, attack=False):
    g.test_actions = actions if actions is not None else set()
    g.e_jump = jump
    g.e_attack = attack
    g.update()
    g.draw()
    g.e_jump = False
    g.e_attack = False


def run():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    try:
        pygame.mixer.pre_init(44100, -16, 1, 512)
    except pygame.error:
        pass
    pygame.init()
    try:
        pygame.mixer.init(44100, -16, 1, 512)
    except pygame.error:
        print("  (mixer unavailable in test env - continuing without sound)")
    pygame.display.set_mode((settings.SCREEN_W, settings.SCREEN_H))

    import sprites
    sprites.build_all()
    import game
    g = game.Game(pygame.display.get_surface())

    print("\n== MUSIC TRACKS ==")
    results = g.audio.verify_tracks()
    for stage, ok in results.items():
        check(f"{settings.MUSIC_MAP[stage]} loads", ok)

    print("\n== MENU ==")
    for _ in range(5):
        frame(g)
    check("starts on MENU", g.state == game.MENU)
    check("main menu has no music", g.audio.current_stage is None)

    print("\n== LEVEL 1: load + physics ==")
    g.start_new_game()
    check("stage is level1", g.current_stage == "level1")
    check("music = level1", g.audio.current_stage == "level1")
    for _ in range(90):          # let player settle on ground
        frame(g)
    check("player lands on ground", g.player.on_ground)
    check("player did not fall through", g.player.rect.bottom <= g.level.height)
    start_x = g.player.rect.x
    for i in range(240):         # walk & jump to the right
        frame(g, {"right", "run"}, jump=(i % 40 == 0))
    check("player moved right", g.player.rect.x > start_x + 200)
    check("player alive after run", g.player.alive)

    print("\n== COLLECTIBLES / ENEMIES (fresh load) ==")
    g.load_stage("level1")
    for _ in range(5):
        frame(g)
    # teleport onto a collectible to confirm pickup scoring
    item = g.level.collectibles[0]
    g.player.rect.center = item["rect"].center
    before = g.score
    frame(g)
    check("collecting a pickup raises score", g.score > before)
    # drop the player onto an enemy from above -> stomp
    e = g.enemies[0]
    g.player.rect.centerx = e.rect.centerx
    g.player.rect.bottom = e.rect.top - 2
    g.player.vy = 6
    frame(g)
    check("stomping an enemy registers", e.dying > 0 or not e.alive)

    print("\n== LEVEL 2 (moving platforms, spikes, checkpoint) ==")
    g.score = 0
    g.load_stage("level2")
    check("music = level2", g.audio.current_stage == "level2")
    check("has moving platforms", len(g.level.moving_platforms) > 0)
    check("has a checkpoint", len(g.level.checkpoints) > 0)
    for i in range(300):
        frame(g, {"right"}, jump=(i % 35 == 0), attack=(i % 50 == 0))
    check("survived level2 run without crashing", g.state in (game.PLAYING, game.GAMEOVER))
    # trigger checkpoint on a fresh load (blind run may have hurt the player)
    g.load_stage("level2")
    for _ in range(3):
        frame(g)
    cp = g.level.checkpoints[0]
    g.player.rect.center = cp["rect"].center
    frame(g)
    check("checkpoint activates", cp["active"])

    print("\n== BOSS ==")
    g.load_stage("boss")
    check("music = boss", g.audio.current_stage == "boss")
    check("boss exists", g.boss is not None)
    for _ in range(120):         # intro then active
        frame(g)
    check("boss became active", g.boss.active)
    # simulate hitting the boss during vulnerable windows
    hits = 0
    for _ in range(1200):
        frame(g, {"right"})
        if g.boss and g.boss.vulnerable and g.boss.hit_invuln == 0 and not g.boss.dying:
            g.boss.take_damage(g.particles, g.audio)
            hits += 1
        if g.boss is None or g.boss.defeated or g.current_stage != "boss":
            break
    check("boss took damage", hits > 0)
    # force clean defeat and let transition finish -> level3
    if g.current_stage == "boss":
        if g.boss and not g.boss.defeated:
            g.boss.vulnerable = True
            g.boss.hit_invuln = 0
            g.boss.hp = 1
            g.boss.take_damage(g.particles, g.audio)
        for _ in range(400):
            frame(g)
            if g.current_stage == "level3":
                break
    check("boss -> level3 transition", g.current_stage == "level3")

    print("\n== LEVEL 3 (castle) ==")
    check("music = level3", g.audio.current_stage == "level3")
    check("castle theme", g.level.theme == "castle")
    for i in range(300):
        frame(g, {"right"}, jump=(i % 35 == 0))
    check("survived level3 run", g.state in (game.PLAYING, game.GAMEOVER))
    # reach the final door
    g.state = game.PLAYING
    g.player.dying = False
    g.player.alive = True
    g.player.rect.center = g.level.exit_rect.center
    for _ in range(400):
        frame(g)
        if g.state == game.FINAL:
            break
    check("reached FINAL scene", g.state == game.FINAL)
    check("music = final_scene", g.audio.current_stage == "final")

    print("\n== FINAL SCENE ==")
    reached = False
    for _ in range(2000):
        frame(g)
        if getattr(g, "final_phase", "") == "options":
            reached = True
            break
    check("final cinematic reaches options", reached)
    # confirm ending lines were shown
    check("prince walked to princess", abs(g.prince_x - g.meet_x) < 40)

    print("\n== GAME OVER FLOW ==")
    g.load_stage("level1")
    g.player.health = 1
    g.player.invuln = 0
    g.player.start_death(g.audio)
    for _ in range(120):
        frame(g)
    check("death -> GAME OVER", g.state == game.GAMEOVER)
    g._menu_select("RETRY")
    check("retry reloads a stage", g.state == game.PLAYING)

    print("\n== SAVE SYSTEM ==")
    import save_system
    with open(settings.SAVE_PATH, "w", encoding="utf-8") as f:
        f.write("{{{ this is not valid json !!!")
    data = save_system.load()
    check("corrupted save resets safely", isinstance(data, dict) and "total_score" in data)
    # confirm a well-formed save round-trips
    data["total_score"] = 4242
    save_system.save(data)
    with open(settings.SAVE_PATH) as f:
        check("save persists to disk", json.load(f)["total_score"] == 4242)

    pygame.quit()


if __name__ == "__main__":
    try:
        run()
    except Exception:
        traceback.print_exc()
        FAILS.append("UNCAUGHT EXCEPTION")
    print("\n" + "=" * 40)
    if FAILS:
        print(f"RESULT: {len(FAILS)} FAILURE(S): {FAILS}")
        sys.exit(1)
    print("RESULT: ALL CHECKS PASSED")
    sys.exit(0)
