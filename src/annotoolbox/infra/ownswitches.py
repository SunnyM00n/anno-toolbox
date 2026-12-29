"""The own-content switches in one table: the environment variable, the module that reads it, and its default.

All converted content is written from 2070's data, so the switches are on unless set to ``0`` (an explicit opt-out for
a comparison build; the off branches go in the cleanup, docs/content-from-scratch.md). The ambients switch is on only
in a ``--core new`` build (``CORE_ENV``): only the core hands a whole new document to the archive. ``buildcache`` keys a
step on the switches its code reads, so a switch missing here would let a cached build of the other setting answer.
Start at ``is_on``; a module reads its own variable with it.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

OFF = "0"


@dataclass(frozen=True)
class SSwitch:
    env: str
    module: str  # the module that reads it (dotted, relative to the package), for the cache key


SWITCHES = (
    SSwitch("ANNO_OWN_CONTENT", "mod.owncontent"),
    SSwitch("ANNO_OWN_MAP_FRAME", "world.maptemplate.framebuild"),
    SSwitch("ANNO_OWN_NODE_BASES", "sound.ownbases"),
    SSwitch("ANNO_OWN_VANILLA", "mod.ownvanilla"),
    SSwitch("ANNO_OWN_WIDGETS", "ui.ownwidgets"),
    SSwitch("ANNO_OWN_AMBIENTS", "systems.incident.stormlook2070"),  # and only in a ``--core new`` build
)
ENVS = tuple(switch.env for switch in SWITCHES)  # the round switches
ON_UNLESS_ZERO = frozenset(ENVS)
AMBIENTS_ENV = "ANNO_OWN_AMBIENTS"
CORE_ENV = "ANNO_BUILD_CORE"  # "1": a ``--core new`` build (``cli/modbranch`` sets it)


def is_on(env: str) -> bool:
    """Whether the switch ``env`` is on, by its row in ``SWITCHES``: on unless it is ``0``; the ambients switch also
    needs the core (``CORE_ENV``) and is off without it. A name that is no row raises ``KeyError`` (a new switch gets
    its row first)."""
    if env not in ENVS:
        raise KeyError(env)
    if env == AMBIENTS_ENV and os.environ.get(CORE_ENV) != "1":  # only the core archives a whole new document
        return False
    value = os.environ.get(env, "")
    return value != OFF


def enable(env: str) -> None:
    """Switch ``env`` on for this process and the parts it starts (the tests' way; no command option does)."""
    os.environ[env] = "1"
