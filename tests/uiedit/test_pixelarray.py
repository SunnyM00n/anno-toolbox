"""``canvas.pixel_array``: a picture's pixels as an array that keeps the image it reads alive."""

from __future__ import annotations

from PySide6.QtGui import QColor, QImage

from annotoolbox.uiedit.canvas import pixel_array


def test_the_pixels_of_an_image_keep_the_image_alive_in_every_slice_of_them():
    image = QImage(4, 2, QImage.Format.Format_RGBA8888)
    image.fill(QColor(1, 2, 3, 4))
    texels = pixel_array(image)
    assert texels.shape == (2, 4, 4) and tuple(texels[1, 3]) == (1, 2, 3, 4)
    assert not texels.flags.owndata and texels.m_image is image  # a view of the image's bytes, holding the image
    assert texels[:, 1:3].m_image is image and texels[0].m_image is image
