"""The Toolbox's migration flow: every file a person has on disk is opened through ``carry.open(kind, path)`` and saved
through ``carry.save``, so an older file is carried over (a backup first), a newer or damaged one is never taken for an
empty one and saved over. Start with ``flow`` (the states and the two calls), ``formats`` (the kinds) and ``steps/``
(what each step does). A change to what a user's file holds, or to its name, needs a step here.
"""

from . import formats
from .flow import (
    CARRIED,
    CURRENT,
    DAMAGED,
    MISSING,
    NEWER,
    CProjectFileChanged,
    CProjectFileError,
    SDoc,
    back_up,
    carried,
    misshapen,
    of_text,
    open,
    save,
    set_aside,
    stamp_of,
)
from .formats import current_of

__all__ = [
    "CARRIED",
    "CURRENT",
    "DAMAGED",
    "MISSING",
    "NEWER",
    "CProjectFileChanged",
    "CProjectFileError",
    "SDoc",
    "back_up",
    "carried",
    "current_of",
    "formats",
    "misshapen",
    "of_text",
    "open",
    "save",
    "set_aside",
    "stamp_of",
]
