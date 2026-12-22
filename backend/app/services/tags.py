"""Tag and category naming, and the default color of a new tag."""
from zlib import crc32

from ..seed_data import SEED_TAG_COLORS


def normalize_category(category: str | None) -> str:
    return " ".join((category or "").split()).upper() or "OTHER"


def normalize_tag(tag: str | None) -> str:
    return " ".join((tag or "").split()).upper()


_COLORS = {normalize_tag(name): colors for name, colors in SEED_TAG_COLORS.items()}


def tag_color_defaults(tag: str) -> dict[str, str]:
    """The color set for well-known tags; other tags always get the same one of those."""
    name = normalize_tag(tag)
    if name in _COLORS:
        return _COLORS[name]
    choices = [colors for known, colors in _COLORS.items() if known != "OTHER"]
    return choices[crc32(name.encode()) % len(choices)]
