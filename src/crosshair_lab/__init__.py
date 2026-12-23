"""Zero-dependency VALORANT crosshair profile code toolkit."""

from .diff import DiffEntry, diff_profiles
from .parser import encode_code, parse_code, resolve_color
from .schema import (
    COLOR_HEX,
    COLOR_NAMES,
    CrosshairProfile,
    GlobalConfig,
    LineConfig,
    ReticleConfig,
    SniperConfig,
)
from .svg import BACKGROUNDS, render_svg

__all__ = [
    "BACKGROUNDS",
    "COLOR_HEX",
    "COLOR_NAMES",
    "CrosshairProfile",
    "DiffEntry",
    "GlobalConfig",
    "LineConfig",
    "ReticleConfig",
    "SniperConfig",
    "diff_profiles",
    "encode_code",
    "parse_code",
    "render_svg",
    "resolve_color",
]

__version__ = "0.1.0"
