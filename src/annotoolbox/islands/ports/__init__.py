"""Islands ported between engine generations and regions (docs/island-regions.md).

``regions`` holds the regions of a port as data (``regions117`` and ``regions1800`` register theirs), ``regiontables``
the tables a port follows between them. An older game's islands built as a mod of Anno 117 are this package's other
half: ``portbuild`` over a source record (``port2070``, ``port1404``).
"""

from . import regions117, regions1800  # noqa: F401  (each registers its game's regions)
