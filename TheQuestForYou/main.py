"""Entry point for THE QUEST FOR YOU.

Run the game:        python main.py
Packaging self-test: python main.py --selftest   (used by the build pipeline)
"""
import os
import sys

import pygame

import settings


def _init_display(headless=False):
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
    screen = _init_display(headless=selftest)

    if selftest:
        from selftest import run_selftest
        ok = run_selftest(screen)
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
