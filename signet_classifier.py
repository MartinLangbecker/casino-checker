"""
Signet classifier — pixel-based icon recognition.
==================================================
Classifies embedded menu icons (Vegan/Vegetarisch/Schwein/Rind/Wildfleisch/
Geflügel/Fisch/Krebstiere/Nachhaltig) from their pixel data via aspect ratio
and color distribution. The combined Fisch+Krebstiere icon is recognized by
template instead (see TEMPLATE_FILES).

All thresholds were calibrated empirically against the DB casino menu PDFs
(icons are ~17x61 px primary signets and ~12.8 px secondary badges). They are
grouped as named constants below so a layout change only needs recalibration
in one place — if classification silently degrades to UNKNOWN(...), start here.

Calibration covers two PDF encodings: plain JPEG icons (combit List & Label,
up to KW46/2026) and re-compressed Flate+JPEG icons (from KW47/2026). The
re-compressed icons carry a faint light-grey halo, so content cropping uses a
lower white threshold; with it, both encodings yield the same feature ranges.
"""
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

# --- Reference templates for combined signets ---------------------------------
# Combined icons (fish + shellfish, pig + chicken, cow + chicken) and the lamb
# cannot be told apart from SCHWEIN+RIND / RIND by color statistics, but they
# match their reference image almost exactly in both PDF encodings (distance
# ~0.001, all other icons >= 0.1).
TEMPLATE_DIR = Path(__file__).parent / 'signet_templates'
TEMPLATE_FILES = {
    'FISCH+KREBSTIERE': 'fisch_krebstiere.png',
    'SCHWEIN+GEFLÜGEL': 'schwein_gefluegel.png',
    'RIND+GEFLÜGEL': 'rind_gefluegel.png',
    'LAMM': 'lamm.png',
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

# --- Color detection (per-pixel channel rules, results as % of content area) --
RED_MIN = 120            # red channel value for a "red" pixel
RED_DOMINANCE = 60       # red must exceed green/blue by this much
GREEN_MIN = 60           # green channel value for a "green" pixel
GREEN_DOMINANCE = 20     # green must exceed red/blue by this much
BLACK_MAX = 80           # all channels below this = "black" (outline detail)

# --- Classification thresholds (aspect = width / height) ----------------------
# Measured ranges (KW46 + KW47/2026) are noted per signet.
NACHHALTIG_GREEN_PCT = 30        # large green+black badge
NACHHALTIG_MIN_WIDTH = 200
NACHHALTIG_SMALL_GREEN_PCT = 20  # fallback for the small 12.8 px badge

SCHWEIN_RIND_MIN_ASPECT = 1.0    # two animals, lots of red: aspect 1.05-1.58, red 11.9-17.1
SCHWEIN_RIND_MIN_RED_PCT = 8

WIDE_MIN_ASPECT = 1.45           # leaf and pig icons: aspect 1.58-1.64
PLANT_MAX_RED_PCT = 0.5          # leaves carry no red
VEGETARISCH_MIN_GREEN_PCT = 5    # broad sweeping leaf: green 7.8-9.6
VEGAN_MIN_GREEN_PCT = 1          # two small leaves: green 1.9-2.3
SCHWEIN_MIN_RED_PCT = 2          # pig: red 2.8-3.3

RIND_MIN_ASPECT = 1.15           # cow: aspect 1.26-1.30, red 1.5-2.4
RIND_MAX_ASPECT = 1.45
RIND_MIN_RED_PCT = 1

WILDFLEISCH_MIN_ASPECT = 1.0     # deer: aspect 1.03-1.06, red 2.2-2.4, black 11.3-12.2
WILDFLEISCH_MAX_ASPECT = 1.15
WILDFLEISCH_MIN_RED_PCT = 1.5
WILDFLEISCH_MIN_BLACK_PCT = 9
WILDFLEISCH_MAX_BLACK_PCT = 15

KREBSTIERE_MIN_ASPECT = 0.81     # shrimp (Krebs-/Weichtiere): aspect 0.83, red 6.2-6.6, black 24.6-25.2
KREBSTIERE_MAX_ASPECT = 0.87
KREBSTIERE_MIN_BLACK_PCT = 17
KREBSTIERE_MIN_RED_PCT = 4.5

FISCH_MIN_ASPECT = 0.87          # fish: aspect 0.90-0.93, red 2.9-3.2, black 20.0-21.0
FISCH_MAX_ASPECT = 1.0
FISCH_MIN_BLACK_PCT = 17
FISCH_MIN_RED_PCT = 2

GEFLÜGEL_MIN_ASPECT = 0.7        # chicken: aspect 0.77-0.80, red 1.2-1.5, black 14.4-15.3
GEFLÜGEL_MAX_ASPECT = 0.81
GEFLÜGEL_MIN_BLACK_PCT = 10
GEFLÜGEL_MAX_RED_PCT = 2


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


def _match_template(pixels):
    """Name of the reference template the icon matches, else None."""
    signature = _signature(pixels)
    if signature is None:
        return None
    for name, reference in _templates().items():
        if float(((signature - reference) ** 2).mean()) < TEMPLATE_MAX_DISTANCE:
            return name
    return None


def classify_signet(image):
    """Classify a signet image based on aspect ratio and color distribution.

    Accepts encoded image bytes or a PIL image.
    """
    try:
        if not isinstance(image, Image.Image):
            image = Image.open(BytesIO(image))
        image = image.convert('RGB')
    except Exception:
        return 'UNKNOWN'

    pixels = np.array(image)
    full_width, full_height = pixels.shape[1], pixels.shape[0]

    if full_width > LOGO_MAX_SIZE or full_height > LOGO_MAX_SIZE:
        return 'LOGO'

    cropped, content_width, content_height = crop_to_content(pixels)
    if content_width < MIN_CONTENT_SIZE or content_height < MIN_CONTENT_SIZE:
        return 'SPACER'

    # Combined signets are recognized by template, before the color rules
    # (their red share would otherwise read as SCHWEIN+RIND).
    template_match = _match_template(pixels)
    if template_match:
        return template_match

    pixel_count = content_height * content_width
    red = cropped[:, :, 0].astype(float)
    green = cropped[:, :, 1].astype(float)
    blue = cropped[:, :, 2].astype(float)

    red_pct = ((red > RED_MIN) & (red - green > RED_DOMINANCE)
               & (red - blue > RED_DOMINANCE)).sum() / pixel_count * 100
    green_pct = ((green > GREEN_MIN) & (green - red > GREEN_DOMINANCE)
                 & (green - blue > GREEN_DOMINANCE)).sum() / pixel_count * 100
    black_pct = ((red < BLACK_MAX) & (green < BLACK_MAX)
                 & (blue < BLACK_MAX)).sum() / pixel_count * 100
    aspect = content_width / content_height

    # Classification rules (ordered by specificity):
    # Large green+black = Nachhaltig badge
    if green_pct > NACHHALTIG_GREEN_PCT and full_width > NACHHALTIG_MIN_WIDTH:
        return 'NACHHALTIG'

    # SCHWEIN+RIND: two animals, by far the most red
    if aspect > SCHWEIN_RIND_MIN_ASPECT and red_pct > SCHWEIN_RIND_MIN_RED_PCT:
        return 'SCHWEIN+RIND'

    # Wide icons: leaves (no red, green amount separates the two) or pig (red)
    if aspect >= WIDE_MIN_ASPECT:
        if red_pct < PLANT_MAX_RED_PCT and green_pct > VEGETARISCH_MIN_GREEN_PCT:
            return 'VEGETARISCH'
        if red_pct < PLANT_MAX_RED_PCT and green_pct > VEGAN_MIN_GREEN_PCT:
            return 'VEGAN'
        if red_pct > SCHWEIN_MIN_RED_PCT:
            return 'SCHWEIN'

    # RIND: medium aspect, moderate red
    if RIND_MIN_ASPECT <= aspect < RIND_MAX_ASPECT and red_pct > RIND_MIN_RED_PCT:
        return 'RIND'

    # WILDFLEISCH: near-square deer, moderate red and outline
    if (WILDFLEISCH_MIN_ASPECT <= aspect < WILDFLEISCH_MAX_ASPECT
            and red_pct > WILDFLEISCH_MIN_RED_PCT
            and WILDFLEISCH_MIN_BLACK_PCT < black_pct < WILDFLEISCH_MAX_BLACK_PCT):
        return 'WILDFLEISCH'

    # KREBSTIERE: narrower than the fish, about twice its red
    if (KREBSTIERE_MIN_ASPECT <= aspect < KREBSTIERE_MAX_ASPECT
            and black_pct > KREBSTIERE_MIN_BLACK_PCT and red_pct > KREBSTIERE_MIN_RED_PCT):
        return 'KREBSTIERE'

    # FISCH: roughly square, detailed outline (high black), clear red
    if (FISCH_MIN_ASPECT <= aspect <= FISCH_MAX_ASPECT
            and black_pct > FISCH_MIN_BLACK_PCT and red_pct > FISCH_MIN_RED_PCT):
        return 'FISCH'

    # GEFLÜGEL: taller than wide, moderate outline, low red
    if (GEFLÜGEL_MIN_ASPECT <= aspect < GEFLÜGEL_MAX_ASPECT
            and black_pct > GEFLÜGEL_MIN_BLACK_PCT and red_pct < GEFLÜGEL_MAX_RED_PCT):
        return 'GEFLÜGEL'

    # Fallback: small Nachhaltig badge (12.8x12.8)
    if green_pct > NACHHALTIG_SMALL_GREEN_PCT:
        return 'NACHHALTIG'

    return f'UNKNOWN(a={aspect:.2f},r={red_pct:.1f},g={green_pct:.1f},b={black_pct:.1f})'
