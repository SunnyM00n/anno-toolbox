"""The building modules system in 2205's reference sheet: the modules that grow a production building and the limits of
their slots. Nothing here was run in the game (docs/reference/asset-patterns.md, "Anno 2205")."""

from __future__ import annotations

from ...game117.patternkind117 import SSelector
from ...game117.patternsystem117 import SSystem

SYSTEMS = (
    SSystem(
        "building-modules",
        "modules",
        "Building modules and their limits: the modules a factory grows by, the pools they are offered from, the slots and "
        "the levels that open them",
        features=(
            SSelector("BuildingModule"),
            SSelector("BuildingModuleArctic"),
            SSelector("BuildingModuleMining"),
            SSelector("ModulePool"),
            SSelector("BuildingModuleConnectionSlot"),
        ),
        ui_features=(SSelector("InfoTip", "Module"),),
        tags=(
            "BuildingModules",
            "Modules",
            "PrimaryModulesLimit",
            "SecondaryModulesLimit",
            "IsPrimaryModule",
            "ModuleMenuLayout",
            "FactoryUpgrade",
            "ModuleLimitUpgrade",
            "LogisticUpgrade",
            "AffectsWholeComplex",
            "OutputProductivityFactor",
            "InputDemandFactor",
            "CreditsPercent",
            "WorkforcePercent",
            "EnergyPercent",
            "OptionalBoost",
            "FactoryOptionalInput",
            "ModulePool",
            "=FactoryHasEnergyModule",
            "=FactoryHasWorkforceModule",
        ),
        movies=(r"ObjectMenuModule",),
        kinds=("building-module", "economy-module-pool", "building-factory", "building-slot-factory"),
        facts=(
            "2205's production buildings grow by modules: a factory lists in Factory/BuildingModules the modules (or pools of"
            " modules) it offers (Modules), how many primary and secondary slots it has and, per slot, the intermediate"
            " level that opens it (PrimaryModulesLimit, SecondaryModulesLimit: a list with one entry per slot).",
            "A module is a building asset (BuildingModule 162, BuildingModuleArctic 9, BuildingModuleMining 24) with a"
            " cost, a Locked block and two upgrade blocks: FactoryUpgrade (the output and input factors in percent, the"
            " shares of the upkeep: CreditsPercent, WorkforcePercent, EnergyPercent, and AffectsWholeComplex) and"
            " LogisticUpgrade; IsPrimaryModule tells the kind of slot it takes.",
            "A pool (ModulePool, 36) is a list of modules a slot may take, so one slot offers several.",
            "Effects raise the limits (ModuleLimitUpgrade on the research and dominance effects), and a boost is optional"
            " input (FactoryOptionalInput, OptionalBoost).",
        ),
    ),
)
