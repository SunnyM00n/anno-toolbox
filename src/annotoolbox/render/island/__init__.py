"""The island view's GPU draw and bake: what the island editor shows of an island, below its window.

``desktopgame`` draws a 117 island as the game does (``desktopgame1800``, ``desktopgame2205`` the other engines;
``desktopgamebake``, ``desktopgameground``, ``desktopgameobjects``, ``desktopgameclusters``, ``desktopgamedecals``,
``desktopgameshadow``, ``desktopgamestill`` its parts), ``desktopsea*`` the water, ``desktopobjects*`` and
``desktopfinish1800`` the objects and the finish of the 1800 view, ``desktopgeometry`` and ``desktopranges`` the
geometry they share. QRhi is the GPU library; no QtWidgets here: the view's draw orchestration is in
``islandkit/view`` and its widgets and windows are in ``editor/desktop``.
"""
