"""Turns skinID raw map means (0-1) into GlowScan scores (0-100, higher = healthier).

The skinID maps are min-max normalised *inside each face*, so values are RELATIVE
(where on this face is it worst?) rather than absolute clinical measurements.
CALIB_REF is the raw value treated as "worst"; raise it to be more forgiving,
lower it to be stricter. Tune it against a few real photos.
"""

CALIB_REF = 0.60

# metric -> (GlowScan label, higher_raw_is_better)
METRICS = {
    "blemishes": ("Acne", False),
    "hydration": ("Hydration", True),
    "oiliness": ("Oil balance", False),
    "redness": ("Redness", False),
    "pores": ("Pores", False),
    "texture": ("Texture", False),
    "pigment": ("Pigmentation", False),
}


def to_glowscan(raw: dict[str, float]) -> tuple[dict[str, int], dict[str, str]]:
    """Returns (scores by label, overlay key by label)."""
    scores, keys = {}, {}
    for key, (label, good_when_high) in METRICS.items():
        if key not in raw:
            continue
        frac = max(0.0, min(1.0, raw[key] / CALIB_REF))
        scores[label] = round(100 * (frac if good_when_high else 1 - frac))
        keys[label] = key
    return scores, keys
