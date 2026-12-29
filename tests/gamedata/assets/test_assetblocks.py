"""The asset-block scanner (gamedata/assets/assetblocks): the assets of a template and their fields, found in the text."""

from annotoolbox.gamedata.assets import assetblocks

TEXT = (
    "<Assets><Asset><Template>AudioText</Template><Values><Standard><GUID> 11 </GUID></Standard></Values></Asset>"
    "<Asset><Template>Other</Template><Values><Standard><GUID>22</GUID></Standard></Values></Asset>"
    "<Asset><Template>AudioText</Template><Values><Standard><GUID>33</GUID><Name>Tom</Name></Standard></Values></Asset>"
    "</Assets>"
)


def test_the_blocks_are_the_assets_of_the_template_only_in_file_order():
    found = list(assetblocks.blocks(TEXT, "AudioText"))
    assert [assetblocks.field(block, "GUID") for block in found] == ["11", "33"]
    assert assetblocks.field(found[1], "Name") == "Tom" and assetblocks.field(found[0], "Name") == ""


def test_an_asset_cut_off_before_its_end_is_read_to_the_end_of_the_text_and_ends_the_scan():
    cut = "<Asset><Template>Audio</Template><GUID>5</GUID>"
    assert [assetblocks.field(block, "GUID") for block in assetblocks.blocks(cut + cut, "Audio")] == ["5"]
    assert list(assetblocks.blocks("", "Audio")) == []


def test_the_blocks_of_several_templates_come_with_their_template_in_file_order():
    found = [
        (template, assetblocks.field(block, "GUID"))
        for template, block in assetblocks.blocks_matching(TEXT, "AudioText|Other")
    ]
    assert found == [("AudioText", "11"), ("Other", "22"), ("AudioText", "33")]
    assert list(assetblocks.blocks_matching(TEXT, "Audio")) == []  # a whole template name, not its start


def test_a_block_that_is_not_closed_is_not_matched():
    assert list(assetblocks.blocks_matching("<Asset><Template>Slot</Template><GUID>5</GUID>", "Slot")) == []
    assert list(assetblocks.blocks_matching("", "Slot")) == []
