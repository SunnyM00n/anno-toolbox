"""A map's data as every app reads it, stateless: what the map editor and the island data share.

``pool``: the island pool, the size classes of the map generator, the ``MapTemplate`` and ``Slot`` assets, the islands'
grids, pictures and slot objects (``CGameMaps.read``). ``levelfile``: a template's editor level header, the ``.a7te``.
No Qt, no app state (``docs/toolbox-separation-design.md``, section 2.1).
"""
