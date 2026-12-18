"""``formats.feuassets``: the dependency list of a movie, and what it refuses with the module's own error."""

import pytest

from annotoolbox.formats import feuassets
from annotoolbox.formats.feuread import CFeuError


def test_the_textures_and_the_fonts_of_each_language_are_read():
    raw = (
        b'<Dependencies><Texture FileId="a.dds"/><Language Name="english">'
        b'<FontDescriptor FileId="f.fnt"><Texture FileId="f0.dds"/></FontDescriptor></Language></Dependencies>'
    )
    found = feuassets.read_dependencies(raw)
    assert found.textures == ("a.dds",) and found.fonts == {"english": (("f.fnt", ("f0.dds",)),)}


@pytest.mark.parametrize("raw", [b"", b"<open>", b"not xml", b"\xff\xfe\x00"])
def test_a_list_that_is_empty_or_no_xml_is_the_readers_error(raw):
    with pytest.raises(CFeuError, match="no XML"):
        feuassets.read_dependencies(raw)
