"""Robust JSON save system. Never crashes the game, even with a corrupted file.
Works when frozen: the save file lives beside the executable so it persists."""
import json
import os

import paths
import settings

_DEFAULT = {
    "highest_unlocked": 0,   # index into settings.STAGES that player may continue from
    "completed": [],         # list of completed stage names
    "total_score": 0,
}


def _path():
    return paths.writable_path(settings.SAVE_PATH)


def _ensure_dir():
    d = os.path.dirname(_path())
    if d and not os.path.exists(d):
        os.makedirs(d, exist_ok=True)


def load():
    """Load save data. If missing or corrupted, safely reset."""
    _ensure_dir()
    p = _path()
    if not os.path.exists(p):
        save(_DEFAULT.copy())
        return _DEFAULT.copy()
    try:
        with open(p, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("bad root")
        merged = _DEFAULT.copy()
        merged.update({k: data[k] for k in _DEFAULT if k in data})
        if not isinstance(merged["highest_unlocked"], int):
            merged["highest_unlocked"] = 0
        if not isinstance(merged["completed"], list):
            merged["completed"] = []
        if not isinstance(merged["total_score"], int):
            merged["total_score"] = 0
        return merged
    except (json.JSONDecodeError, ValueError, OSError, TypeError):
        save(_DEFAULT.copy())
        return _DEFAULT.copy()


def save(data):
    _ensure_dir()
    try:
        with open(_path(), "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except OSError:
        pass  # never crash on save failure


def has_continue(data):
    return data.get("highest_unlocked", 0) > 0 and len(data.get("completed", [])) > 0
