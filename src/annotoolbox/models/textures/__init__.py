"""Textures: DDS files read, encoded and written.

``texturelayer`` is the layer that converts maps between the games' formats; ``texbackend`` picks the tools. The codecs:
``ddsdecode`` (with ``bc6hdecode``, ``bc7decode``), ``bc1encode``, ``bc4encode``, ``bc7encode``, ``bc7gpu``,
``bc7simple`` and ``blockencode``; ``mipchain`` builds the mips; ``imagehead`` reads a picture file's head (size,
format, alpha) without its pixels.
"""
