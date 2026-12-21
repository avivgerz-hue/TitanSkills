"""Skip tests cleanly where the platform will not create symbolic links.

On Windows, creating a symlink needs a privilege that ordinary accounts lack (WinError 1314).
Those tests check that GrokTitan refuses or ignores links, so they cannot run there; they run on
Linux and macOS and on Windows with developer mode or an elevated shell.
"""

from __future__ import annotations

import functools
import tempfile
import unittest
from pathlib import Path


def symlinks_available() -> bool:
    with tempfile.TemporaryDirectory() as d:
        try:
            (Path(d) / "link").symlink_to(Path(d))
        except (OSError, NotImplementedError):
            return False
    return True


def skip_without_symlinks(fn):
    """Decorator: report the test as skipped, not failed, when symlinks cannot be created."""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        if not symlinks_available():
            raise unittest.SkipTest("this platform cannot create symlinks (needs a privilege on Windows)")
        return fn(*args, **kwargs)
    return wrapper
