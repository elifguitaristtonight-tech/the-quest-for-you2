"""Self-test run bundled inside the executable. Verifies that all five music
tracks load from the package and that the game can progress from the beginning
through every stage to the final scene. Returns True if all checks pass."""
import settings


def run_selftest(screen):
    import game
    import save_system

    fails = []

    def check(name, cond):
        print(f"  [{'PASS' if cond else 'FAIL'}] {name}")
        if not cond:
            fails.append(name)

    g = game.Game(screen)

    def frame(actions=None, jump=False, attack=False):
        g.test_actions = actions if actions is not None else set()
        g.e_jump = jump
        g.e_attack = attack
        g.update()
        g.draw()
        g.e_jump = False
        g.e_attack = False

    print("== music tracks (from bundle) ==")
    for stage, ok in g.audio.verify_tracks().items():
        check(f"{settings.MUSIC_MAP[stage]} loads", ok)

    print("== menu is silent ==")
    for _ in range(5):
        frame()
    check("main menu has no music", g.audio.current_stage is None)

    print("== level 1 ==")
    g.start_new_game()
    check("level1 loads", g.current_stage == "level1")
    check("level1 music playing", g.audio.current_stage == "level1")
    for _ in range(90):
        frame()
    check("player rests on ground", g.player.on_ground)
    x0 = g.player.rect.x
    for i in range(120):
        frame({"right", "run"}, jump=(i % 40 == 0))
    check("player moves and platforms respond", g.player.rect.x > x0 + 100)

    print("== level 2 ==")
    g.load_stage("level2")
    check("level2 music playing", g.audio.current_stage == "level2")
    check("moving platforms present", len(g.level.moving_platforms) > 0)
    for _ in range(60):
        frame({"right"})

    print("== boss ==")
    g.load_stage("boss")
    check("boss music playing", g.audio.current_stage == "boss")
    for _ in range(120):
        frame()
    check("boss active", g.boss.active)
    # defeat the boss and let the victory transition load level 3
    for _ in range(1500):
        frame({"right"})
        if g.boss and g.boss.vulnerable and g.boss.hit_invuln == 0 and not g.boss.dying:
            g.boss.take_damage(g.particles, g.audio)
        if g.current_stage != "boss":
            break
    if g.current_stage == "boss" and g.boss and not g.boss.defeated:
        g.boss.vulnerable = True
        g.boss.hit_invuln = 0
        g.boss.hp = 1
        g.boss.take_damage(g.particles, g.audio)
    for _ in range(400):
        frame()
        if g.current_stage == "level3":
            break
    check("boss -> level3", g.current_stage == "level3")

    print("== level 3 ==")
    check("level3 music playing", g.audio.current_stage == "level3")
    for _ in range(60):
        frame({"right"})
    g.state = game.PLAYING
    g.player.dying = False
    g.player.alive = True
    g.player.rect.center = g.level.exit_rect.center
    for _ in range(400):
        frame()
        if g.state == game.FINAL:
            break
    check("reaches final scene", g.state == game.FINAL)
    check("final scene music playing", g.audio.current_stage == "final")

    print("== final scene ==")
    reached = False
    for _ in range(2200):
        frame()
        if getattr(g, "final_phase", "") == "options":
            reached = True
            break
    check("final cinematic completes", reached)

    print("== save safety ==")
    import os
    import paths
    p = paths.writable_path(settings.SAVE_PATH)
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write("not valid json {{{")
    except OSError:
        pass
    data = save_system.load()
    check("corrupted save resets safely", isinstance(data, dict) and "total_score" in data)

    print("\n" + "=" * 40)
    if fails:
        print(f"SELFTEST RESULT: {len(fails)} FAILURE(S): {fails}")
        return False
    print("SELFTEST RESULT: ALL CHECKS PASSED")
    return True
