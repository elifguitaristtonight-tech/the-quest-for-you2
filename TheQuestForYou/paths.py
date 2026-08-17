"""Path resolution that works both when running from source and when frozen
into a single-file executable by PyInstaller.

- Bundled read-only assets (music, levels) are extracted to sys._MEIPASS.
- The writable save file lives next to the executable (or the project dir in dev)
  so progress persists between runs of a portable build.
"""
import os
import sys

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))


def _frozen():
    return getattr(sys, "frozen", False)


def resource_path(rel):
    """Absolute path to a bundled read-only resource."""
    if _frozen():
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    else:
        base = _THIS_DIR
    return os.path.join(base, rel)


def writable_path(rel):
    """Absolute path to a writable file that should persist beside the app."""
    if _frozen():
        base = os.path.dirname(sys.executable)
    else:
        base = _THIS_DIR
    return os.path.join(base, rel)
