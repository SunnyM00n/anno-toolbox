"""Loader for Anno 2070 localisation text files.

Texts live under ``data/loca/<lang>/txt/*.txt`` (plus ``txt/addon/`` for the
Deep Ocean addon). Each file is UTF-16 with BOM and holds ``GUID=text`` lines,
``#`` comments and blank lines. Text GUIDs share the number space with asset
GUIDs, so an asset's display name is simply ``texts[asset.guid]``.
"""

from __future__ import annotations

import re
import weakref
from collections.abc import Mapping

from ..infra import buildcache
from .overlay import CSourceTree, archive_files

# 117 text file -> 2070 language pack; 117's other languages get the English text
LANGUAGES_2070 = {
    "english": "eng",
    "german": "ger",
    "french": "fra",
    "italian": "ita",
    "spanish": "esp",
    "polish": "pol",
    "russian": "rus",
}


def decode_text_file(data: bytes) -> str:
    if data.startswith(b"\xff\xfe") or data.startswith(b"\xfe\xff"):
        return data.decode("utf-16")
    if data.startswith(b"\xef\xbb\xbf"):
        return data.decode("utf-8-sig")
    # Heuristic: UTF-16LE without BOM shows NUL bytes in odd positions.
    if len(data) >= 2 and data[1] == 0:
        return data.decode("utf-16-le", "replace")
    return data.decode("utf-8", "replace")


def parse_guid_text(text: str) -> dict[int, str]:
    out: dict[int, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if not sep:
            continue
        key = key.strip()
        if not key.lstrip("-").isdigit():
            continue
        out[int(key)] = value.strip()
    return out


GUIDNAME_RE = re.compile(r"\[GUIDNAME (\d+)\]")


def resolve_references(texts: dict[int, str], depth: int = 5) -> dict[int, str]:
    """Expand ``[GUIDNAME n]`` tokens (a text quoting another text, e.g. a building
    variation named after its base and a company) in place; unknown references vanish."""
    for _ in range(depth):
        changed = False
        for guid, text in texts.items():
            if "[GUIDNAME" not in text:
                continue
            new = GUIDNAME_RE.sub(
                lambda match, group=guid: texts.get(int(match.group(1)), "") if int(match.group(1)) != group else "",
                text,
            )
            if new != text:
                texts[guid] = re.sub(r"\s{2,}", " ", new).strip()
                changed = True
        if not changed:
            break
    return texts


DEVELOPER_TEXT_FILES = ("test.txt",)  # 2070's developer strings: they fill gaps, they never replace a shipped text


_TEXTS: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()  # tree -> language -> its merged texts


def load_texts(tree: CSourceTree, language: str | None = None) -> dict[int, str]:
    """Merge every text file of a language (later files override earlier ones, developer files give way to
    all of them) and expand text references. Read once per tree and language (a build asks for them in many places);
    every call gets its own copy."""
    language_key = (language or tree.m_language).lower()
    try:
        kept = _TEXTS.setdefault(tree, {})
    except TypeError:  # a tree that cannot be weakly referenced is read each time
        return _read_texts(tree, language_key)
    if language_key not in kept:
        kept[language_key] = _read_texts(tree, language_key)
    return dict(kept[language_key])


def _read_texts(tree: CSourceTree, language_key: str) -> dict[int, str]:
    paths = list(tree.iter_paths(f"data/loca/{language_key}/txt/", suffix=".txt"))
    paths.sort(key=lambda rel: rel.rsplit("/", 1)[-1] not in DEVELOPER_TEXT_FILES)  # stable: developer files first
    merged: dict[int, str] = {}
    for rel in paths:
        merged.update(parse_guid_text(decode_text_file(tree.read_bytes(rel))))
    return resolve_references(merged)


def load_texts_or_empty(tree: CSourceTree) -> dict[int, str]:
    """``load_texts`` in the tree's language; empty where the install has none (a panel then keeps its fallback)."""
    try:
        return load_texts(tree)
    except (OSError, KeyError, ValueError):
        return {}


def pick_text(by_language: Mapping[str, str | None], language: str, main: str | None = None) -> str:
    """The text a 117 ``language`` shows from ``by_language`` (the 2070 packs' texts of one line): its own pack's, else
    where the pack has none (or the install has no such pack) the install's own language's (``main``, the 117 language
    of the tree's pack), else English, else the first pack that has the line; "" when none does. Per line, never per
    pack, and never English only: a one-pack install of another language falls back to its own words."""
    for key in (language, main, "english"):
        if key and (text := by_language.get(key)):
            return text
    return next((text for text in by_language.values() if text), "")


def pick_line(
    texts: Mapping[str, Mapping[int, str]], guid: int, language: str = "english", main: str | None = None
) -> str:
    """``pick_text`` over one GUID's line in every pack of ``texts`` (117 language -> 2070 texts)."""
    return pick_text({lang: pack.get(guid) for lang, pack in texts.items()}, language, main)


def reference_pack(texts: Mapping[str, Mapping[int, str]], main: str | None = None) -> dict[int, str]:
    """Every line the packs hold, once, in the reference language (English, else ``main``'s, else any pack's): what a
    planning reads where it used to read the English pack, so an install without English plans the same."""
    return {guid: pick_line(texts, guid, "english", main) for guid in {g for pack in texts.values() for g in pack}}


def install_language(tree: CSourceTree) -> str:
    """The 117 language of the pack the install is read in (``--lang``, or its only pack): a line another language's pack
    lacks is taken from it before English. It comes from the install alone, never from a file of the player's machine,
    so two machines convert one install the same; English for a pack no 117 language maps to."""
    return next((lang for lang, pack in LANGUAGES_2070.items() if pack == tree.m_language), "english")


_LANGUAGES: dict[tuple, dict[str, dict[int, str]]] = {}
_LANGUAGES_KEPT = 4  # installs kept: a session holds one or two


def load_languages(tree: CSourceTree) -> dict[str, dict[int, str]]:
    """2070's texts for each 117 language the install holds a pack for, made once per install and kept while its
    archives (every language pack, the shared ones and the patches) stay as they are: a build asks for them six
    times. A language the install lacks is left out, never filled with another pack's lines. Every call gets its own
    copy of the packs' maps."""
    stamp = buildcache.stat_stamp(archive_files(tree.m_root), *tree.cache_stamps(), sorted(tree.m_skip))  # every pack
    key = (str(tree.m_root), str(tree.m_cache_dir), stamp)
    if key not in _LANGUAGES:
        if len(_LANGUAGES) >= _LANGUAGES_KEPT:
            _LANGUAGES.pop(next(iter(_LANGUAGES)))
        _LANGUAGES[key] = _read_languages(tree)
    return {language: dict(texts) for language, texts in _LANGUAGES[key].items()}


def _read_languages(tree: CSourceTree) -> dict[str, dict[int, str]]:
    out: dict[str, dict[int, str]] = {}
    for lang117, lang2070 in LANGUAGES_2070.items():
        pack = CSourceTree(tree.m_root, language=lang2070, cache_dir=tree.m_cache_dir, skip=tuple(sorted(tree.m_skip)))
        if pack.m_language != lang2070 or not any(archive.language == lang2070 for archive in pack.m_archives):
            continue  # the install has no such pack: no German text out of an English install
        try:
            texts = load_texts(pack)
        except (OSError, KeyError, ValueError):
            continue
        if texts:
            out[lang117] = texts
    return out
