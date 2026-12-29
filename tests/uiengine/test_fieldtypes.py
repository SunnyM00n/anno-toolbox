"""What a field of a scene's data is (uiengine/fieldtypes), from the class tables of the Lua interface: a field's kind by
walking the names, the elements of a list, the class the first names lead to, and fields the tables do not know."""

import re

from annotoolbox.uiengine import fieldtypes as T

ROOT = ["rdgs.CNotificationsSceneData"]


def test_a_fields_kind_is_what_the_class_tables_say():
    assert T.kind_of(ROOT, ("IsMetaMenu",)) == "bool"
    assert T.kind_of(ROOT, ("MajorNotificationData", "NotificationPopup", "Headline", "TextData", "Text")) == "string"
    assert T.kind_of(ROOT, ("ActiveNotificationData", "NotificationPopUp", "BtnMute", "InfoTip", "RefGUID")) == "number"
    assert T.kind_of(ROOT, ("Type",)) == "number"  # an enum of the game is a number in the data


def test_an_object_a_missing_field_or_a_missing_class_has_no_kind():
    assert T.kind_of(ROOT, ("MajorNotificationData",)) is None  # an object, not a value
    assert T.kind_of(ROOT, ("MajorNotificationData", "NoSuchField")) is None
    assert T.kind_of(["rdgs.CNoSuchClass"], ("IsMetaMenu",)) is None
    assert T.kind_of([], ("IsMetaMenu",)) is None


def test_the_class_is_the_one_that_has_every_first_name():
    assert T.roots_with({"MajorNotificationData", "IsMetaMenu"}) == ROOT
    assert T.roots_with({"NoSuchFieldAnywhere"}) == [] and T.roots_with(set()) == []


def test_a_scene_with_fields_the_lua_interface_lacks_takes_the_class_that_holds_most_of_the_names():
    assert T.roots_most_of({"MajorNotificationData", "IsMetaMenu", "NotInTheInterface"}) == ROOT
    assert T.roots_most_of({"IsMetaMenu", "NotInTheInterface"}) == []  # one name is no evidence
    assert T.roots_most_of({"NoSuchFieldAnywhere", "NorThis"}) == [] and T.roots_most_of(set()) == []
    portrait = T.roots_most_of({"LeftPortraitData", "RightPortraitData", "ChromaKeyColor", "SkipMovie"})
    assert portrait == ["rdgs.CPortraitSceneData"]
    assert T.kind_of(portrait, ("RightPortraitData", "Portrait3D", "PortraitGUID")) == "number"  # an asset's GUID


def test_a_sample_follows_the_games_type_of_its_field_over_the_guess_from_its_name():
    from annotoolbox.uiengine import placeholders

    text_path = ["MajorNotificationData", "NotificationPopup", "Headline", "TextData", "Text"]
    assert placeholders.by_game_type(0.0, ["IsMetaMenu"]) is True  # a bool field gets a flag, not a number
    assert placeholders.by_game_type(True, text_path) == placeholders.text_for("Text")  # a text, not a flag
    assert placeholders.by_game_type("a text", ["SceneData", "IsMetaMenu"]) is True  # the scene's own name first
    assert placeholders.by_game_type(None, ["Type"]) == placeholders.number_for("Type")
    assert placeholders.by_game_type("12", ["Type"]) == "12"  # a number written as a text stays
    assert placeholders.by_game_type("a text", ["NoSuchField"]) == "a text"  # the tables say nothing: the guess stays
    picture = placeholders.PICTURE + "icon"
    assert placeholders.by_game_type(picture, ["IsMetaMenu"]) == picture and placeholders.by_game_type(1, []) == 1


def test_the_elements_of_a_list_are_the_classes_its_array_type_names():
    owner, field, type_name = next(
        (cls, name, kind) for cls, fields in T.types().items() for name, kind in fields.items()
        if re.fullmatch(r"rdgs\.\w+\[\]", kind)
    )  # fmt: skip
    assert T.element_roots([owner], (field,)) == [type_name.removesuffix("[]")]
    assert T.element_roots([owner], (field + "Base",)) == [type_name.removesuffix("[]")]  # the scene's suffix
    assert T.element_roots(ROOT, ("IsMetaMenu",)) == [] and T.element_roots(ROOT, ("NoSuchList",)) == []
    # an array the Lua interface types as ``any`` names no class: its items are typed by their names
    assert T.element_roots(ROOT, ("MajorNotificationData", "NotificationPopup", "GamePadBtnListBase")) == []
