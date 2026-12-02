"""
Signet classifier — template-based icon recognition.
=====================================================
Classifies embedded menu icons by comparing them with one reference image per
signet (signet_templates/, see TEMPLATE_FILES). An icon is cropped to its
content, reduced to a small grey-value thumbnail and assigned to the nearest
reference if the distance stays below TEMPLATE_MAX_DISTANCE; otherwise it is
reported as UNKNOWN(...).

The two PDF encodings seen so far (plain JPEG icons up to KW46/2026 and
re-compressed Flate+JPEG icons from KW47/2026) both land within ~0.006 of
their reference, while the closest pair of different signets is 0.03 apart.
Adding a signet means adding a reference image and an entry in TEMPLATE_FILES.
"""
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

# --- Reference templates ------------------------------------------------------
TEMPLATE_DIR = Path(__file__).parent / 'signet_templates'
TEMPLATE_FILES = {
    'VEGAN': 'vegan.png',
    'VEGETARISCH': 'vegetarisch.png',
    'SCHWEIN': 'schwein.png',
    'RIND': 'rind.png',
    'SCHWEIN+RIND': 'schwein_rind.png',
    'WILDFLEISCH': 'wildfleisch.png',
    'LAMM': 'lamm.png',
    'GEFLÜGEL': 'gefluegel.png',
    'SCHWEIN+GEFLÜGEL': 'schwein_gefluegel.png',
    'RIND+GEFLÜGEL': 'rind_gefluegel.png',
    'FISCH': 'fisch.png',
    'KREBSTIERE': 'krebstiere.png',
    'FISCH+KREBSTIERE': 'fisch_krebstiere.png',
    'NACHHALTIG': 'nachhaltig.png',
}
TEMPLATE_SIZE = (20, 20)
TEMPLATE_MAX_DISTANCE = 0.02   # mean squared grey-value difference, 0..1

_template_cache = {}

# --- Cropping -----------------------------------------------------------------
# A pixel counts as "content" (non-white) if any channel is below this value.
# Kept well below 255 so JPEG compression halos around the icon are ignored.
WHITE_THRESHOLD = 200
# Minimum content bounding box (px) to treat an image as a real icon, not noise.
MIN_CONTENT_SIZE = 3

# --- Oversized images ---------------------------------------------------------
# Images larger than this in either dimension are page logos, not signets.
LOGO_MAX_SIZE = 500


def crop_to_content(pixels, threshold=WHITE_THRESHOLD):
    """Crop a HxWx3 pixel array to its non-white bounding box.

    Returns (cropped_pixels, content_width, content_height).
    """
    non_white = np.any(pixels < threshold, axis=2)
    if not non_white.any():
        return pixels, 0, 0
    rows = np.where(non_white.any(axis=1))[0]
    cols = np.where(non_white.any(axis=0))[0]
    if len(rows) == 0 or len(cols) == 0:
        return pixels, 0, 0
    cropped = pixels[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
    return cropped, cols[-1] - cols[0] + 1, rows[-1] - rows[0] + 1


def _signature(pixels):
    """Small grey-value thumbnail of the icon's content area, values 0..1."""
    cropped, width, height = crop_to_content(pixels)
    if width < MIN_CONTENT_SIZE or height < MIN_CONTENT_SIZE:
        return None
    thumb = Image.fromarray(cropped).convert('L').resize(TEMPLATE_SIZE)
    return np.asarray(thumb, dtype=np.float32) / 255.0


def _templates():
    if not _template_cache:
        for name, filename in TEMPLATE_FILES.items():
            path = TEMPLATE_DIR / filename
            if path.exists():
                _template_cache[name] = _signature(np.array(Image.open(path).convert('RGB')))
    return _template_cache


def _nearest_template(signature):
    """Return (name, distance) of the closest reference template."""
    best_name, best_distance = None, float('inf')
    for name, reference in _templates().items():
        distance = float(((signature - reference) ** 2).mean())
        if distance < best_distance:
            best_name, best_distance = name, distance
    return best_name, best_distance


def classify_signet(image):
    """Classify a signet image by its nearest reference template.

    Accepts encoded image bytes or a PIL image. Returns the signet name,
    'SPACER' (blank), 'LOGO' (oversized) or 'UNKNOWN(...)'.
    """
    try:
        if not isinstance(image, Image.Image):
            image = Image.open(BytesIO(image))
        image = image.convert('RGB')
    except Exception:
        return 'UNKNOWN'

    pixels = np.array(image)
    if pixels.shape[1] > LOGO_MAX_SIZE or pixels.shape[0] > LOGO_MAX_SIZE:
        return 'LOGO'

    signature = _signature(pixels)
    if signature is None:
        return 'SPACER'

    name, distance = _nearest_template(signature)
    if name is not None and distance < TEMPLATE_MAX_DISTANCE:
        return name
    return f'UNKNOWN(d={distance:.3f})'
