import pytest
from tests.fakes import FakeTree
from tests.mod.sheet2070fakes import config_files, sheet_files

from annotoolbox.gamedata.patterns import patterndata
from annotoolbox.gamedata.patterns.game117.patternkind117 import SSelector
from annotoolbox.gamedata.patterns.game117.patternsystem117 import SSystem
from annotoolbox.gamedata.patterns.game2070 import pattern2070, patternsystem2070

BALANCE = SSystem(
    "balance",
    "things",
    "a system spread over assets, the balancing and a dataset",
    features=(
        SSelector("DefaultValues", "^game:Balancing/Energy$"),
        SSelector("DataSetItem", "^EnergyState/"),
        SSelector("Thing", "Thing A"),
    ),
    tags=("WarningLevel", "NeedsGUID", "Nothing"),
)
OTHER = SSystem("other", "things", "a second system", features=(SSelector("Other"),))
DEFAULTS_FILE = "data/config/game/properties.xml"


@pytest.fixture
def tree():
    return FakeTree(config_files())


@pytest.fixture
def wide(tree):
    return patternsystem2070.with_config(pattern2070.load(tree, "patch9"), tree)


def test_a_section_of_the_defaults_is_an_asset_named_by_its_family_block_and_section(tree):
    sections = {a.name: a for a in patternsystem2070.default_sections(tree, DEFAULTS_FILE)}
    assert set(sections) == {
        "game:Balancing/Energy",
        "game:Balancing/EcoBalance",
        "game:Balancing/MinIslandLength",
        "game:Cost/NeedsGUID",
    }
    energy = sections["game:Balancing/Energy"]
    assert energy.template == "DefaultValues" and energy.guid is None
    assert energy.values == {"Balancing": {"Energy": {"WarningLevel": "110", "CooldownLevel": "100"}}}
    assert sections["game:Balancing/MinIslandLength"].values == {"Balancing": {"MinIslandLength": "12"}}


def test_a_properties_file_without_defaults_gives_no_section_and_a_damaged_one_raises():
    assert patternsystem2070.default_sections(FakeTree(sheet_files()), DEFAULTS_FILE) == []
    broken = FakeTree(sheet_files(**{"data/config/ai/properties.xml": "<Properties><DefaultValues>"}))
    with pytest.raises(patterndata.CPatternError, match="ai/properties.xml"):
        patternsystem2070.default_sections(broken, "data/config/ai/properties.xml")


def test_a_dataset_item_is_an_asset_so_that_every_item_is_counted_and_no_file_gives_none(tree):
    found = {a.name: a for a in patternsystem2070.datasets(tree)}
    assert set(found) == {"EnergyState/Shortage", "EnergyState/Normal", "Fertility/Wood"}
    assert found["EnergyState/Shortage"].template == "DataSetItem"
    assert found["EnergyState/Shortage"].values == {"DataSetItem": {"DataSet": "EnergyState", "Name": "Shortage"}}
    assert patternsystem2070.datasets(FakeTree(sheet_files())) == []


def test_the_config_is_added_to_the_system_sheet_and_the_asset_sheet_is_left_alone(tree):
    sheet = pattern2070.load(tree, "patch9")
    wide = patternsystem2070.with_config(sheet, tree)
    assert len(sheet.assets) == 3 and len(wide.assets) == 3 + 3 + 4
    assert {a.template for a in wide.assets} >= {"DefaultValues", "DataSetItem", "Thing"}
    assert wide.index == sheet.index  # a section has no GUID: the links of the assets stay as they were


def test_update_writes_a_system_over_assets_defaults_and_datasets_and_check_is_clean(wide, tmp_path):
    lines = patternsystem2070.update(wide, [BALANCE], tmp_path)
    assert lines == ["system balance: 4 own assets in 3 groups, 2 of 3 tags found"]
    stored = patternsystem2070.read("balance", tmp_path)
    assert stored is not None and stored["game_build"] == "patch9"
    rows = {row["template"]: row for row in stored["features"]}
    assert rows["DefaultValues"]["examples"] == [{"guid": 0, "name": "game:Balancing/Energy"}]
    assert rows["DataSetItem"]["enums"]["DataSetItem/Name"] == {"Shortage": 1, "Normal": 1}  # both items, in file order
    tags = {row["tag"]: row for row in stored["participants"]}
    assert tags["WarningLevel"]["paths"] == {"Balancing/Energy/WarningLevel": 1}
    assert tags["NeedsGUID"]["templates"] == {"Thing": 2, "Other": 1, "DefaultValues": 1}  # assets and a default
    assert tags["Nothing"]["assets"] == 0
    assert patternsystem2070.check(wide, [BALANCE], tmp_path) == []


def test_check_names_a_system_without_a_file_and_a_file_without_a_system(wide, tmp_path, monkeypatch):
    patternsystem2070.update(wide, [BALANCE], tmp_path)
    lines = patternsystem2070.check(wide, [OTHER], tmp_path)
    assert "system other: no file (run update)" in lines
    monkeypatch.setattr(patternsystem2070, "discover", lambda: [])  # no module names the stored file
    assert "system file balance.json: no system names it" in patternsystem2070.check(wide, [OTHER], tmp_path)


def test_a_stored_file_of_another_system_of_the_package_is_not_a_stray(wide, tmp_path, monkeypatch):
    patternsystem2070.update(wide, [BALANCE, OTHER], tmp_path)
    monkeypatch.setattr(patternsystem2070, "discover", lambda: [BALANCE, OTHER])
    assert patternsystem2070.check(wide, [BALANCE], tmp_path) == []


def test_a_section_that_is_gone_shows_as_drift(wide, tmp_path, tree):
    patternsystem2070.update(wide, [BALANCE], tmp_path)
    changed = patternsystem2070.with_config(pattern2070.load(tree, "patch9"), tree)
    changed.assets = [a for a in changed.assets if a.name != "game:Balancing/Energy"]
    lines = patternsystem2070.check(changed, [BALANCE], tmp_path)
    assert lines[0] == "system balance:" and any("DefaultValues" in line for line in lines)


def test_a_damaged_stored_file_raises_the_contract_error(tmp_path):
    (tmp_path / "balance.json").write_text("[1, 2]", encoding="utf-8", newline="\n")
    with pytest.raises(patterndata.CPatternError, match="not a system"):
        patternsystem2070.read("balance", tmp_path)
    assert patternsystem2070.read("missing", tmp_path) is None


def test_discover_finds_the_systems_of_the_2070_package_only():
    names = {system.name for system in patternsystem2070.discover()}
    assert {"energy", "eco-balance", "disasters"} <= names
