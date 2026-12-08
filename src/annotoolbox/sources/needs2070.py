"""2070's needs per population level, as the balancing states them: what each level weighs in each category, the
colour of each good, the quotas, and the public buildings behind a public category (docs/ui/2070/object-menus-2.md,
"Residence").

``read(tree)`` is the entry (the add-on's balancing over the base game's); ``residence_level`` gives a house's level.
``categories_of`` and ``quotas_of`` read those two tables from one balancing file's text.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import balancingfiles, balancingtext
from .assetdb import SAsset

LEVEL_BLOCK = r"<((?:Ecos|Tycoons|Techs)\d)>(.*?)</\1>"
NOT_NEEDED = "NotNeeded"


@dataclass
class SNeeds:
    weights: dict[str, dict[str, int]] = field(default_factory=dict)  # level -> good -> weight, in the file's order
    colors: dict[str, int] = field(default_factory=dict)  # good -> signed ARGB
    categories: dict[str, str] = field(default_factory=dict)  # good -> category ("Food")
    quotas: dict[str, dict[str, tuple[str, int]]] = field(default_factory=dict)  # level -> category -> (Needed, quote)
    buildings: dict[str, list[int]] = field(default_factory=dict)  # category -> the public buildings that serve it

    def needed(self, level: str) -> list[str]:
        """The categories the level asks for."""
        return [name for name, (needed, _) in self.quotas.get(level, {}).items() if needed != NOT_NEEDED]

    def goods(self, level: str, category: str) -> list[tuple[str, int]]:
        """(good, weight) of a category for a level, the heaviest first, equals in the file's order."""
        found = [
            (good, weight)
            for good, weight in self.weights.get(level, {}).items()
            if self.categories.get(good) == category
        ]
        return sorted(found, key=lambda item: -item[1])


def categories_of(text: str) -> dict[str, str]:
    """Good -> category, from every ``ProductCategory`` block."""
    out = {}
    for block in balancingtext.blocks(text, "ProductCategory"):
        body = block.removeprefix("<ProductCategory>").removesuffix("</ProductCategory>")  # else it reads itself
        out.update(re.findall(r"<(\w+)>\s*<Category>(\w+)</Category>\s*</\1>", body))
    return out


def quotas_of(text: str) -> dict[str, dict[str, tuple[str, int]]]:
    """Level -> category -> (``Needed``, the small city's ``UpgradeQuote``, 100 without one).

    [I] the small city's for every city: the size is a live value of the game that no reader or state field gives.
    """
    out: dict[str, dict[str, tuple[str, int]]] = {}
    row = r"<(\w+)>\s*(<Citysize(?:\s*/>|>.*?</Citysize>)\s*(?:<Efficiency>\d+</Efficiency>\s*)?<Needed>\w+</Needed>)\s*</\1>"
    for block in balancingtext.blocks(text, "CategoryQuotes"):
        for level, body in re.findall(
            r"<((?:Ecos|Tycoons|Techs)\d)>\s*<Category>(.*?)</Category>\s*</\1>", block, re.S
        ):
            found: dict[str, tuple[str, int]] = {}
            for category, inner in re.findall(row, body, re.S):
                needed = balancingtext.tag_text(inner, "Needed")
                quote = re.search(r"<Small>.*?<UpgradeQuote>(\d+)</UpgradeQuote>", inner, re.S) or re.search(
                    r"<UpgradeQuote>(\d+)</UpgradeQuote>", inner
                )
                found[category] = (needed, int(quote.group(1)) if quote else 100)
            out[level] = found
    return out


def _parse(text: str) -> SNeeds:
    needs = SNeeds(categories=categories_of(text), quotas=quotas_of(text))
    for level, body in re.findall(LEVEL_BLOCK, balancingtext.longest_block(text, "DemandEfficiency"), re.S):
        if found := balancingtext.tag_ints(body):
            needs.weights[level] = found
    colors = balancingtext.longest_block(text, "DemandColor")
    needs.colors = {good: int(v) for good, v in re.findall(r"<(\w+)>\s*<Color>(-?\d+)</Color>\s*</\1>", colors)}
    served = re.search(r"<Categories>\s*<Food>.*?</Categories>", text, re.S)
    for category, body in re.findall(r"<(\w+)>\s*<Demands>(.*?)</Demands>\s*</\1>", served[0] if served else "", re.S):
        needs.buildings[category] = [int(v) for v in re.findall(r"<Building>(\d+)</Building>", body)]
    return needs


def read(tree) -> SNeeds:
    """The tables of an install, a later file's entries over the earlier one's."""
    out = SNeeds()
    for _, needs in balancingfiles.load(tree, _parse):
        for name in ("weights", "colors", "categories", "quotas", "buildings"):
            getattr(out, name).update({key: value for key, value in getattr(needs, name).items() if value})
    return out


def residence_level(asset: SAsset) -> str:
    """A house's population level (``Ecos1`` ...), "" where the asset names none."""
    return str(asset.get("Building/BuildingLevel") or "")
