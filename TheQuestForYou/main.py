"""Entry point for THE QUEST FOR YOU.

Run the game:        python main.py
Packaging self-test: python main.py --selftest   (used by the build pipeline)
"""
import os
import sys

# Hide pygame's import banner. In a windowed (console=False) frozen build,
# sys.stdout is None, and pygame printing its banner to None would crash on
# import. This must be set BEFORE pygame is imported.
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")


class _NullStream:
    """Swallows writes so print() never crashes when there is no console."""

    def write(self, *_a, **_k):
        return 0

    def flush(self):
        pass


def _ensure_std_streams(selftest):
    """Windowed frozen builds set sys.stdout/err to None -> any print() raises.
    Make the streams safe. For the self-test, redirect to a report file so the
    build pipeline can read the actual results/tracebacks."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    if selftest:
        try:
            import paths
            f = open(paths.writable_path("selftest_report.txt"), "w",
                     encoding="utf-8", buffering=1)
            sys.stdout = f
            sys.stderr = f
            return
        except OSError:
            pass
    sys.stdout = _NullStream()
    sys.stderr = _NullStream()


def _init_display(headless=False):
    import pygame
    import settings
    if headless:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    try:
        pygame.mixer.pre_init(44100, -16, 1, 512)
    except pygame.error:
        pass
    pygame.init()
    try:
        pygame.mixer.init(44100, -16, 1, 512)
    except pygame.error:
        print("[audio] mixer unavailable - running without sound")
    screen = pygame.display.set_mode((settings.SCREEN_W, settings.SCREEN_H))
    pygame.display.set_caption(settings.TITLE)
    import sprites
    sprites.build_all()
    return screen


def main():
    selftest = "--selftest" in sys.argv[1:]
    _ensure_std_streams(selftest)

    import pygame
    import settings
    screen = _init_display(headless=selftest)

    if selftest:
        ok = False
        try:
            from selftest import run_selftest
            ok = run_selftest(screen)
        except Exception:
            import traceback
            traceback.print_exc()
            ok = False
        try:
            sys.stdout.flush()
        except Exception:
            pass
        pygame.quit()
        sys.exit(0 if ok else 1)

    import game
    g = game.Game(screen)
    for stage, ok in g.audio.verify_tracks().items():
        print(f"[music] {settings.MUSIC_MAP[stage]:<16} -> {'OK' if ok else 'MISSING'}")
    g.run()
    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
