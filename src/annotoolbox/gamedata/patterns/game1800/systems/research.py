"""The research centre and item crafting of 1800's reference sheet: the research feature, the fields and subcategories
of recipes, the Godlike tiers, the crafting of items, the buildings that craft and the scenes.

(docs/reference/asset-patterns.md, "Anno 1800".)
"""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "research-centre",
        "research",
        "Research centre and item crafting: the research feature, its subcategories and Godlike tiers, the centre and the "
        "crafters, the craftable items and their costs, the research and the crafting scenes",
        features=(
            SSelector("ResearchFeature"),
            SSelector("ResearchSubcategory"),
            SSelector("Godlike"),
            SSelector("ResearchCenter"),
            SSelector("ItemCrafterBuilding"),
            SSelector("ItemCrafterHarbor"),
            SSelector("ItemWithUICrafting"),
        ),
        ui_features=(
            SSelector("ResearchCentreScene"),
            SSelector("ObjectmenuResearchCentreScene"),
            SSelector("CraftingPopup"),
        ),
        tags=(
            "CraftableItem",
            "CraftingCosts",
            "ResearchingGUID",
            "ItemCraftingWorkforce",
            "ItemCraftingConfig",
            "ItemDonationConfig",
            "ChanceForGodlikePercent",
            "ResearchFields",
            "ResearchPopulation",
            "ResearchLimitBalancing",
            "RecipeResearchCostBalancing",
            "ResearchCostConfig",
            "DiscoverCommonRecipesAutomatically",
            "MaxQueueEntries",
            "QueueBlockedInfolayer",
            "RecipePool",
            "CraftingConfig",
            "CraftingCostBalancing",
            "CraftingAmount",
            "ResearchValue",
            "AdditionalResearch",
            "ItemCrafter",
            "CraftableItems",
            "CraftableItemsInRegion",
            "ItemCrafted",
            "ItemsResearched",
            "MajorDiscoveryResearched",
            "ConditionQuestRecipeResearchCompleted",
            "ConditionResearchPointLimitReached",
            "ConditionIsCraftingInProgress",
            "QuestCompletedResearchField",
            "BlockResearchCenter",
            "ResearchOutputIcon",
            "MoveRequiredGodlike",
        ),
        kinds=("feature-research", "building-institution", "item-active", "item-guildhouse", "good-product"),
        facts=(
            "The centre is a building (ResearchCenter, 3, a monument that is built in phases) and the research is a feature"
            " (ResearchFeature, 1): the population whose size raises the research limit, the limit balancing, the research"
            " fields, the research cost of a new recipe, whether the common recipes are found at the start, a crafting queue"
            " (its length, the info layer when it is blocked) and the notifications.",
            "Recipes: a field has ResearchSubcategory assets (9) with a RecipePool list; researching a subcategory yields one item"
            " recipe per pool. Researching unlocks an item, crafting makes it: CraftableItem (1,076 assets: guild house,"
            " town hall, harbor office and vehicle items, special actions) holds the CraftingCosts and the research it needs"
            " (ResearchingGUID), and a craft takes time that depends on the workforce (ItemCraftingWorkforce) and a rarity table.",
            "Godlike items (Godlike, 11) are the second currency: a tier has a crafting config (a minimum and a maximum amount of"
            " workforce and the time of each), a cost balancing, a mood picture and a description; crafting an item has a chance"
            " to drop one (ChanceForGodlikePercent); a slot can require one to be moved.",
            "Donation: the feature's ItemDonationConfig turns items into research points by rarity; research points show in the"
            " resource bar and the maintenance bar (ResearchValue on the population levels).",
            "Crafters: ItemCrafterBuilding and the harbor variant are the shops of the item crafter participants (a profile lists"
            " CraftableItems per region); ItemWithUICrafting (8) are items that unlock research or craft with a window.",
            "The interface is two scenes and a popup (research centre, object menu, crafting popup) with their own texts and infotips;"
            " the player counters count crafted items, researched items and major discoveries, and quests ask for them.",
        ),
    ),
)
