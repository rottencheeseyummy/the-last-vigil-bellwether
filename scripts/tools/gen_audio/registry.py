"""Registry of every sound: name -> generator, channel count, loop flag and level target."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass
class Sound:
    path: str            # e.g. "interactions/door_wood_open"
    fn: Callable         # fn(rng) or fn(rng, i) -> array
    module: str
    method: str          # short description for the credits
    loop: bool = False
    ch: int = 1
    level: float = -23.0  # LUFS target (integrated for loops, music and voice; loudest 400 ms for one-shots)
    peak: float = -1.5    # sample-peak ceiling, dBFS
    q: float = 5.0        # Vorbis quality
    index: int | None = None
    turn: bool = True     # loops only: may be rotated so the join falls on a quiet, smooth spot
    keep: bool = False    # keep the exact start and length (timed to animation)
    hp: float = 22.0      # DC / subsonic filter


MODULES = ("gen_ambience", "gen_footsteps", "gen_interactions", "gen_relics", "gen_ghost", "gen_scares", "gen_voice", "gen_music")
SOUNDS: dict[str, Sound] = {}


def snd(path, method, count=None, **kw):
    """Register a generator. count=k registers path_1..k and passes i = 0..k-1."""
    def deco(fn):
        mod = fn.__module__
        if count is None:
            SOUNDS[path] = Sound(path, fn, mod, method, **kw)
        else:
            for i in range(count):
                p = f"{path}_{i + 1}"
                SOUNDS[p] = Sound(p, fn, mod, method, index=i, **kw)
        return fn
    return deco


def load_all():
    import importlib
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    for m in MODULES:
        if os.path.exists(os.path.join(here, m + ".py")):
            importlib.import_module(m)
    return SOUNDS
