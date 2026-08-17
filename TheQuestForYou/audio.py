"""Audio manager: handles the 5 provided music tracks (with smooth fades) and
procedural sound effects. No external SFX files required, no numpy dependency."""
import array
import math
import os

import pygame

import paths
import settings


def _make_tone(freq, dur, vol=0.5, wave="square", sweep=0.0, decay=True, sample_rate=44100):
    """Synthesize a mono 16-bit pygame Sound procedurally."""
    n = int(sample_rate * dur)
    buf = array.array("h")
    amp = int(32767 * vol)
    for i in range(n):
        t = i / sample_rate
        f = freq + sweep * (i / n)
        phase = 2 * math.pi * f * t
        if wave == "sine":
            s = math.sin(phase)
        elif wave == "saw":
            s = 2.0 * ((f * t) % 1.0) - 1.0
        elif wave == "noise":
            s = (hash((i, int(freq))) % 1000) / 500.0 - 1.0
        else:  # square
            s = 1.0 if math.sin(phase) >= 0 else -1.0
        env = 1.0
        if decay:
            env = max(0.0, 1.0 - (i / n))
        else:
            # short attack/release
            a = min(1.0, i / (n * 0.1 + 1))
            r = min(1.0, (n - i) / (n * 0.2 + 1))
            env = min(a, r)
        buf.append(int(max(-1.0, min(1.0, s * env)) * amp))
    try:
        return pygame.mixer.Sound(buffer=buf.tobytes())
    except pygame.error:
        return None


def _mix(*sounds_specs):
    """Combine several tone specs into one Sound by summing sample arrays."""
    sample_rate = 44100
    layers = []
    max_len = 0
    for spec in sounds_specs:
        freq, dur, vol, wave, sweep = spec
        n = int(sample_rate * dur)
        arr = array.array("h")
        amp = int(32767 * vol)
        for i in range(n):
            t = i / sample_rate
            f = freq + sweep * (i / n)
            phase = 2 * math.pi * f * t
            if wave == "sine":
                s = math.sin(phase)
            elif wave == "saw":
                s = 2.0 * ((f * t) % 1.0) - 1.0
            elif wave == "noise":
                s = ((i * 1103515245 + 12345) % 2000) / 1000.0 - 1.0
            else:
                s = 1.0 if math.sin(phase) >= 0 else -1.0
            env = max(0.0, 1.0 - (i / n))
            arr.append(int(max(-1.0, min(1.0, s * env)) * amp))
        layers.append(arr)
        max_len = max(max_len, n)
    out = array.array("h", [0] * max_len)
    for arr in layers:
        for i in range(len(arr)):
            v = out[i] + arr[i]
            out[i] = max(-32768, min(32767, v))
    try:
        return pygame.mixer.Sound(buffer=out.tobytes())
    except pygame.error:
        return None


class AudioManager:
    def __init__(self):
        self.enabled = pygame.mixer.get_init() is not None
        self.music_volume = settings.DEFAULT_MUSIC_VOLUME
        self.sfx_volume = settings.DEFAULT_SFX_VOLUME
        self.current_stage = None
        self.sfx = {}
        self._pending = None      # (stage, frames_until_start)
        self._paused = False
        if self.enabled:
            self._build_sfx()

    # ---------- SFX ----------
    def _build_sfx(self):
        self.sfx = {
            "jump": _make_tone(420, 0.16, 0.4, "square", sweep=520),
            "land": _make_tone(180, 0.10, 0.35, "square", sweep=-120),
            "heart": _mix((660, 0.10, 0.3, "square", 0), (880, 0.14, 0.3, "square", 0)),
            "star": _mix((784, 0.10, 0.3, "square", 0), (988, 0.10, 0.3, "square", 0), (1319, 0.18, 0.3, "square", 0)),
            "damage": _make_tone(220, 0.22, 0.45, "saw", sweep=-160),
            "enemy_defeat": _make_tone(500, 0.16, 0.4, "square", sweep=-360),
            "boss_attack": _make_tone(140, 0.28, 0.5, "saw", sweep=90),
            "boss_damage": _make_tone(300, 0.2, 0.45, "square", sweep=-200),
            "boss_defeat": _mix((300, 0.5, 0.4, "square", -180), (200, 0.5, 0.4, "saw", -120)),
            "checkpoint": _mix((523, 0.12, 0.3, "square", 0), (784, 0.18, 0.3, "square", 0)),
            "menu": _make_tone(600, 0.07, 0.3, "square", sweep=120),
            "select": _mix((523, 0.09, 0.3, "square", 0), (659, 0.12, 0.3, "square", 0)),
            "door": _make_tone(120, 0.5, 0.4, "saw", sweep=60, decay=True),
            "transition": _mix((392, 0.4, 0.35, "square", 0), (523, 0.4, 0.35, "square", 0), (659, 0.5, 0.35, "square", 0)),
        }

    def play_sfx(self, name):
        if not self.enabled:
            return
        s = self.sfx.get(name)
        if s:
            s.set_volume(self.sfx_volume)
            try:
                s.play()
            except pygame.error:
                pass

    # ---------- Music ----------
    def _track_path(self, stage):
        fn = settings.MUSIC_MAP.get(stage)
        if not fn:
            return None
        return paths.resource_path(os.path.join(settings.MUSIC_DIR, fn))

    def play_music(self, stage, fade_ms=settings.MUSIC_FADE_MS):
        """Smoothly transition to the music for `stage`. `None` = silence (menu)."""
        if not self.enabled:
            self.current_stage = stage
            return
        if stage == self.current_stage and pygame.mixer.music.get_busy():
            return
        self.current_stage = stage
        if stage is None:
            pygame.mixer.music.fadeout(fade_ms)
            self._pending = None
            return
        path = self._track_path(stage)
        if not path or not os.path.exists(path):
            return
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.fadeout(fade_ms)
            self._pending = (stage, int(fade_ms / (1000 / settings.FPS)) + 2)
        else:
            self._start(stage, fade_ms)

    def _start(self, stage, fade_ms):
        path = self._track_path(stage)
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(self.music_volume)
            pygame.mixer.music.play(loops=-1, fade_ms=fade_ms)
        except pygame.error:
            pass

    def stop_music(self, fade_ms=settings.MUSIC_FADE_MS):
        self.current_stage = None
        self._pending = None
        if self.enabled:
            pygame.mixer.music.fadeout(fade_ms)

    def pause(self):
        if self.enabled and not self._paused:
            pygame.mixer.music.pause()
            self._paused = True

    def resume(self):
        if self.enabled and self._paused:
            pygame.mixer.music.unpause()
            self._paused = False

    def set_music_volume(self, v):
        self.music_volume = max(0.0, min(1.0, v))
        if self.enabled:
            pygame.mixer.music.set_volume(self.music_volume)

    def set_sfx_volume(self, v):
        self.sfx_volume = max(0.0, min(1.0, v))

    def update(self):
        if not self.enabled or self._pending is None:
            return
        stage, frames = self._pending
        frames -= 1
        if frames <= 0:
            self._start(stage, settings.MUSIC_FADE_MS)
            self._pending = None
        else:
            self._pending = (stage, frames)

    def verify_tracks(self):
        """Return dict stage->bool confirming each provided track exists and loads."""
        results = {}
        for stage, fn in settings.MUSIC_MAP.items():
            path = paths.resource_path(os.path.join(settings.MUSIC_DIR, fn))
            ok = os.path.exists(path)
            if ok and self.enabled:
                try:
                    pygame.mixer.music.load(path)
                except pygame.error:
                    ok = False
            results[stage] = ok
        return results
