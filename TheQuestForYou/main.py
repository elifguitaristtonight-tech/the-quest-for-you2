"""Entry point for THE QUEST FOR YOU."""
import os
import sys

# audio buffer must be configured before pygame init
import pygame

import settings


def main():
    # ensure we run from the project directory so relative asset paths work
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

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

    import game
    g = game.Game(screen)

    # verify the five provided music tracks load
    results = g.audio.verify_tracks()
    for stage, ok in results.items():
        print(f"[music] {settings.MUSIC_MAP[stage]:<16} -> {'OK' if ok else 'MISSING'}")

    g.run()
    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
