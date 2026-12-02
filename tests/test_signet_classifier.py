"""Tests for the pixel-based signet classifier."""
import os
import sys

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from signet_classifier import TEMPLATE_DIR, TEMPLATE_FILES, classify_signet  # noqa: E402


def template_image(name):
    return Image.open(TEMPLATE_DIR / TEMPLATE_FILES[name]).convert('RGB')


def test_fisch_krebstiere_template_is_recognized():
    assert classify_signet(template_image('FISCH+KREBSTIERE')) == 'FISCH+KREBSTIERE'


def test_fisch_krebstiere_survives_jpeg_recompression():
    from io import BytesIO
    buffer = BytesIO()
    template_image('FISCH+KREBSTIERE').save(buffer, 'JPEG', quality=40)
    assert classify_signet(buffer.getvalue()) == 'FISCH+KREBSTIERE'


def test_red_filled_icon_is_not_fisch_krebstiere():
    pixels = np.full((60, 70, 3), 255, dtype=np.uint8)
    pixels[10:50, 5:65] = (200, 40, 40)
    assert classify_signet(Image.fromarray(pixels)) == 'SCHWEIN+RIND'


def test_blank_image_is_spacer():
    assert classify_signet(Image.fromarray(np.full((20, 20, 3), 255, dtype=np.uint8))) == 'SPACER'


def test_oversized_image_is_logo():
    assert classify_signet(Image.fromarray(np.full((600, 700, 3), 128, dtype=np.uint8))) == 'LOGO'


def test_undecodable_bytes_are_unknown():
    assert classify_signet(b'not an image') == 'UNKNOWN'


@pytest.mark.parametrize('name', ['SCHWEIN+GEFLÜGEL', 'RIND+GEFLÜGEL', 'LAMM'])
def test_other_templates_are_recognized(name):
    assert classify_signet(template_image(name)) == name
