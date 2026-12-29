"""The economy kinds of 1800's asset sheet: goods, recipes, the population and what it needs, progress and the
unlocks, the culture's monument events (docs/reference/asset-patterns.md, "Anno 1800")."""

from __future__ import annotations

from ..patternkind1800 import kind

AREA = "economy"

KINDS = (
    kind(
        "good-product",
        AREA,
        "a good (a product, a workforce, an abstract product) and the lists of them",
        "Product",
        "Product_Ammunition",
        "ProductFilter",
        "ProductList",
        "ProductStorageList",
        "ProductionChain",
        "Resource",
        "ResourcePool",
        "GoodValueBalancing",
    ),
    kind("recipe", AREA, "a recipe a building works by", "Recipe", "RecipeFarm", "RecipeList"),
    kind("population-group", AREA, "a population group and its levels", "PopulationGroup7", "PopulationLevel7"),
    kind(
        "fertility",
        AREA,
        "a fertility, the sets an island holds and the region's ground",
        "Fertility",
        "FertilitySet",
        "Region",
        "PlacementScore",
    ),
    kind(
        "progress-unlock",
        AREA,
        "a progress level, what it unlocks and the features a campaign unlocks",
        "ProgressBalancing",
        "ProgressLevel",
        "FeatureUnlock",
        "UnlockableAsset",
        "CampaignFeatureUnlock",
        "CampaignSetupUnlocks",
    ),
    kind(
        "monument-event",
        AREA,
        "a monument's event, its category and its reward",
        "MonumentEvent",
        "MonumentEventCategory",
        "MonumentEventReward",
    ),
)
