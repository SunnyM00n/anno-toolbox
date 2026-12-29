"""The recipes every game's editor offers, as data (``data/basic-recipes.json``): the label, the list item and the text field.

The label and the list item are plain widget files with a custom property for the text; every step is tagged inferred, since
no game file states their minimum. The text field is built from the shipped fields (docs/ui/117/input.md, "A text field, as
the shipped ones are built"): its tags are read where the engine reads it, carried by N of 6 where only the files agree.
A start of the game has to show each one.
"""

from __future__ import annotations

from functools import cache
from importlib import resources

from . import recipes

NAMES = ("label", "listitem", "textfield")


@cache
def catalogue() -> dict[str, recipes.SRecipe]:
    """The recipes by name."""
    text = resources.files(__package__).joinpath("data/basic-recipes.json").read_text(encoding="utf-8")
    return recipes.load_all(text)
