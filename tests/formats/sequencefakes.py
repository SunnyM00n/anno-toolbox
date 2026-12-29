"""A camera sequence file as 2070 writes it, for the tests of ``formats.sequence2070`` and the compiler's cutscene parts."""

from __future__ import annotations

import struct


def position(x: float, y: float, z: float, header: bytes = b"\x00\x00\x00\x00") -> bytes:
    """The binary position value of a key: a header and three little-endian floats, inside the XML."""
    return b"<Position><Position>CDATA[" + header + struct.pack("<3f", x, y, z) + b"]</Position></Position>"


def camera_key(time_ms: int, x: float, y: float, z: float, ease_in: int = 0, fov: float = 0.4) -> bytes:
    return (
        b"<i><hasValue>1</hasValue><Type>0</Type><Time>%d</Time>" % time_ms
        + position(x, y, z)
        + b"<Roll><Value>0.000000</Value></Roll><Fov><Value>%f</Value></Fov>" % fov
        + b"<EaseIn>%d</EaseIn><EaseOut>0</EaseOut></i>" % ease_in
    )


def sequence(
    name: str, camera: list[bytes], variables: list[tuple[int, str, int]] | None = None, actors: bool = False
) -> bytes:
    """One ``<k>name</k><v>...</v>`` entry; ``variables``: (time, name, value) of the variable track."""
    variable_keys = b"".join(
        b"<i><hasValue>1</hasValue><Type>2</Type><Time>%d</Time><Variable>%s</Variable><Value>%d</Value></i>"
        % (time_ms, variable.encode(), value)
        for time_ms, variable, value in variables or []
    )
    objects = (
        b"<m_ObjectKeys><i><i><Type>3</Type><Time>100</Time>"
        + position(1.0, 0.0, 2.0)
        + b"<m_pcCFG>data\\graphics\\vehicles\\ship.cfg</m_pcCFG><m_iAnimation>1000</m_iAnimation></i></i></m_ObjectKeys>"
        if actors
        else b"<m_ObjectKeys><i></i></m_ObjectKeys>"
    )
    return (
        b"<k>" + name.encode() + b"</k><v><hasValue>1</hasValue><Name>" + name.encode() + b"</Name>"
        b"<Camera>" + b"".join(camera) + b"</Camera><Target></Target><Variable>" + variable_keys + b"</Variable>"
        b"<m_strTrackNames></m_strTrackNames>" + objects + b"</v>"
    )


def file(*entries: bytes) -> bytes:
    return b"<CameraControl><Sequences>" + b"".join(entries) + b"</Sequences></CameraControl>"
