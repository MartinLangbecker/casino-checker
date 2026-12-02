"""Tests for the template-based signet classifier."""
import os
import sys
from io import BytesIO

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from signet_classifier import TEMPLATE_DIR, TEMPLATE_FILES, classify_signet  # noqa: E402


def template_image(name):
    return Image.open(TEMPLATE_DIR / TEMPLATE_FILES[name]).convert('RGB')


@pytest.mark.parametrize('name', sorted(TEMPLATE_FILES))
def test_every_template_file_exists(name):
    assert (TEMPLATE_DIR / TEMPLATE_FILES[name]).exists()


@pytest.mark.parametrize('name', sorted(TEMPLATE_FILES))
def test_template_is_recognized(name):
    assert classify_signet(template_image(name)) == name


@pytest.mark.parametrize('name', sorted(TEMPLATE_FILES))
def test_template_survives_jpeg_recompression(name):
    buffer = BytesIO()
    template_image(name).save(buffer, 'JPEG', quality=40)
    assert classify_signet(buffer.getvalue()) == name


def test_red_filled_icon_is_unknown():
    pixels = np.full((60, 70, 3), 255, dtype=np.uint8)
    pixels[10:50, 5:65] = (200, 40, 40)
    assert classify_signet(Image.fromarray(pixels)).startswith('UNKNOWN')


def test_blank_image_is_spacer():
    assert classify_signet(Image.fromarray(np.full((20, 20, 3), 255, dtype=np.uint8))) == 'SPACER'


def test_oversized_image_is_logo():
    assert classify_signet(Image.fromarray(np.full((600, 700, 3), 128, dtype=np.uint8))) == 'LOGO'


def test_undecodable_bytes_are_unknown():
    assert classify_signet(b'not an image') == 'UNKNOWN'
