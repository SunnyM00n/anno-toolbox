from annotoolbox.gamedata.patterns.game117 import patternsystem117

ITEM_SYSTEMS = ("items", "item-sockets", "crafting")
QUEST_SYSTEMS = ("story-lines", "quest-objectives", "quest-sequences", "notifications")
AI_SYSTEMS = ("participants", "construction-ai", "military-ai", "diplomacy-ai")
MINE = ITEM_SYSTEMS + QUEST_SYSTEMS + AI_SYSTEMS


def _stored(name):
    stored = patternsystem117.read(name)
    assert stored is not None, f"{name}: no stored file (run contract117.py update --system)"
    return stored


def _templates(stored):
    return {row["template"] for row in stored["features"]}


def _tags(stored):
    return {row["tag"] for row in stored["participants"] if row["assets"]}


def test_every_system_is_in_its_area_module_and_has_a_file():
    named = {system.name: system.area for system in patternsystem117.discover()}
    for name in ITEM_SYSTEMS:
        assert named[name] == "items"
    for name in QUEST_SYSTEMS:
        assert named[name] == "quests"
    for name in AI_SYSTEMS:
        assert named[name] == "ai"
    for name in MINE:
        assert _stored(name)["system"] == name


def test_the_item_systems_find_the_items_the_sockets_and_the_crafting():
    items = _stored("items")
    assert _templates(items) >= {"Item", "ItemWithBoost", "ItemWithUI", "ItemQuest", "ItemBalancing", "RewardPool"}
    assert _tags(items) >= {"Rarity", "ItemActions", "ItemRewards", "ItemTrader"}
    sockets = _stored("item-sockets")
    assert "ItemStorage" in _templates(sockets)
    assert _tags(sockets) >= {"ItemContainer", "SocketCount", "ItemContainerUpgrade"}
    assert {row["template"] for row in sockets["ui_features"]} == {
        "ObjectmenuGovernorVillaScene",
        "ObjectmenuGuesthouseScene",
    }
    crafting = _stored("crafting")
    assert _templates(crafting) == {"ShipModule", "NavalUnit", "LandUnit"}
    assert _tags(crafting) >= {"Craftable", "CraftingTime", "ItemCrafted"}


def test_the_quest_systems_find_the_story_graph_its_objectives_its_sequences_and_its_notifications():
    lines = _stored("story-lines")
    assert _templates(lines) >= {"StoryLine", "QuestLine", "QuestEntry", "QuestPool", "Trigger", "TriggerQuest"}
    assert _tags(lines) >= {"QuestComponentConnector", "ActionStartStoryline", "StorylineVariables"}
    objectives = _stored("quest-objectives")
    assert _templates(objectives) >= {"Objective", "Starter", "QuestInteractionWindow", "DeliveryObjectiveComponent"}
    assert _tags(objectives) >= {"Reward", "RewardAssets", "ConditionQuestDelivery", "StarterObjectConfig"}
    sequences = _stored("quest-sequences")
    assert _templates(sequences) >= {"Sequence", "SequenceCharNotif", "SequenceSpeechBubble"}
    assert {row["template"] for row in sequences["ui_features"]} == {"NarrativeSequenceScene"}
    notifications = _stored("notifications")
    assert _templates(notifications) >= {"Notification", "NotificationConfiguration"}
    assert _tags(notifications) >= {"NotificationType", "BaseNotification", "ActionNotification"}


def test_the_ai_systems_find_the_participants_and_the_rival_blocks():
    participants = _stored("participants")
    assert _templates(participants) >= {"Participant 2ndParty (Rival)", "Participant Human", "ParticipantColor"}
    assert _tags(participants) >= {"IslandOwner", "TechHandler", "ParticipantMessageObject"}
    construction = _stored("construction-ai")
    assert _templates(construction) >= {"GlobalConstructionAIBalancing", "ConstructionCategory"}
    assert _tags(construction) >= {"ConstructionAI", "LookAndFeel", "PlacementScoreTypes"}
    military = _stored("military-ai")
    assert _tags(military) >= {"MilitaryAI", "NavalMilitaryAI", "LandMilitaryAI", "StrengthLevels"}
    assert _tags(_stored("diplomacy-ai")) >= {"Diplomacy", "RivalBehaviours"}


def test_a_mine_system_names_the_templates_it_reads_once_per_selector():
    for system in patternsystem117.discover():
        if system.name not in MINE:
            continue
        selectors = [(s.template, s.names) for s in system.features + system.ui_features]
        assert len(selectors) == len(set(selectors)), system.name
