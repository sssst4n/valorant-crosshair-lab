"""Schema, defaults, ranges, and color definitions for VALORANT crosshair codes."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

COLOR_NAMES: dict[int, str] = {
    0: "白色 (White)",
    1: "绿色 (Green)",
    2: "黄绿色 (Yellow Green)",
    3: "青黄色 (Green Yellow)",
    4: "黄色 (Yellow)",
    5: "青色 (Cyan)",
    6: "粉色 (Pink)",
    7: "红色 (Red)",
    8: "自定义 (Custom)",
}

COLOR_HEX: dict[int, str] = {
    0: "#FFFFFF",
    1: "#00FF00",
    2: "#7FFF00",
    3: "#DFFF00",
    4: "#FFFF00",
    5: "#00FFFF",
    6: "#FF00FF",
    7: "#FF0000",
}


@dataclass(frozen=True)
class FieldSpec:
    """Metadata for a single known crosshair code key."""

    key: str
    attr: str
    kind: str  # "int" | "float" | "bool" | "hex"
    default: Any
    label: str
    min_val: float | None = None
    max_val: float | None = None


GLOBAL_SPECS: tuple[FieldSpec, ...] = (
    FieldSpec("p", "use_primary_for_ads", "bool", 1, "开镜沿用主准星", 0, 1),
    FieldSpec("s", "use_advanced_options", "bool", 0, "启用高级选项", 0, 1),
)

RETICLE_SPECS: tuple[FieldSpec, ...] = (
    FieldSpec("c", "color", "int", 0, "预设颜色索引", 0, 8),
    FieldSpec("u", "custom_color", "hex", None, "自定义颜色 HEX"),
    FieldSpec("b", "use_custom_color", "bool", 0, "启用自定义颜色", 0, 1),
    FieldSpec("h", "outlines", "bool", 1, "显示描边", 0, 1),
    FieldSpec("t", "outline_thickness", "int", 1, "描边粗细", 1, 6),
    FieldSpec("o", "outline_opacity", "float", 0.5, "描边透明度", 0, 1),
    FieldSpec("d", "center_dot", "bool", 0, "显示中心点", 0, 1),
    FieldSpec("z", "center_dot_thickness", "int", 2, "中心点粗细", 1, 6),
    FieldSpec("a", "center_dot_opacity", "float", 1.0, "中心点透明度", 0, 1),
    FieldSpec("f", "fade_with_firing", "bool", 1, "随射击误差淡出", 0, 1),
    FieldSpec("s", "show_spectated", "bool", 1, "显示观战者准星", 0, 1),
    FieldSpec("m", "override_firing_offset", "bool", 0, "以准星偏移覆盖射击误差", 0, 1),
)

INNER_LINE_SPECS: tuple[FieldSpec, ...] = (
    FieldSpec("0b", "show", "bool", 1, "内线-显示", 0, 1),
    FieldSpec("0t", "thickness", "int", 2, "内线-粗细", 0, 10),
    FieldSpec("0l", "length", "int", 6, "内线-水平长度", 0, 20),
    FieldSpec("0v", "vertical_length", "int", None, "内线-垂直长度", 0, 20),
    FieldSpec("0g", "allow_vertical_diff", "bool", 0, "内线-独立横纵长度", 0, 1),
    FieldSpec("0o", "offset", "int", 3, "内线-偏移", 0, 20),
    FieldSpec("0a", "opacity", "float", 0.8, "内线-透明度", 0, 1),
    FieldSpec("0m", "movement_error", "bool", 0, "内线-移动误差", 0, 1),
    FieldSpec("0s", "movement_error_scale", "float", 1.0, "内线-移动误差倍率", 0, 3),
    FieldSpec("0f", "firing_error", "bool", 1, "内线-射击误差", 0, 1),
    FieldSpec("0e", "firing_error_scale", "float", 1.0, "内线-射击误差倍率", 0, 3),
)

OUTER_LINE_SPECS: tuple[FieldSpec, ...] = (
    FieldSpec("1b", "show", "bool", 1, "外线-显示", 0, 1),
    FieldSpec("1t", "thickness", "int", 2, "外线-粗细", 0, 10),
    FieldSpec("1l", "length", "int", 2, "外线-水平长度", 0, 10),
    FieldSpec("1v", "vertical_length", "int", None, "外线-垂直长度", 0, 10),
    FieldSpec("1g", "allow_vertical_diff", "bool", 0, "外线-独立横纵长度", 0, 1),
    FieldSpec("1o", "offset", "int", 10, "外线-偏移", 0, 40),
    FieldSpec("1a", "opacity", "float", 0.35, "外线-透明度", 0, 1),
    FieldSpec("1m", "movement_error", "bool", 1, "外线-移动误差", 0, 1),
    FieldSpec("1s", "movement_error_scale", "float", 1.0, "外线-移动误差倍率", 0, 3),
    FieldSpec("1f", "firing_error", "bool", 1, "外线-射击误差", 0, 1),
    FieldSpec("1e", "firing_error_scale", "float", 1.0, "外线-射击误差倍率", 0, 3),
)

SNIPER_SPECS: tuple[FieldSpec, ...] = (
    FieldSpec("d", "center_dot", "bool", 1, "狙击镜-显示中心点", 0, 1),
    FieldSpec("c", "color", "int", 7, "狙击镜-预设颜色索引", 0, 8),
    FieldSpec("t", "custom_color", "hex", None, "狙击镜-自定义颜色 HEX"),
    FieldSpec("b", "use_custom_color", "bool", 0, "狙击镜-启用自定义颜色", 0, 1),
    FieldSpec("s", "thickness", "float", 1.0, "狙击镜-中心点粗细", 0, 4),
    FieldSpec("o", "opacity", "float", 0.75, "狙击镜-中心点透明度", 0, 1),
)

GLOBAL_SPEC_MAP: dict[str, FieldSpec] = {s.key: s for s in GLOBAL_SPECS}
RETICLE_SPEC_MAP: dict[str, FieldSpec] = {
    s.key: s for s in (*RETICLE_SPECS, *INNER_LINE_SPECS, *OUTER_LINE_SPECS)
}
SNIPER_SPEC_MAP: dict[str, FieldSpec] = {s.key: s for s in SNIPER_SPECS}


@dataclass
class GlobalConfig:
    use_primary_for_ads: int = 1
    use_advanced_options: int = 0
    extras: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class LineConfig:
    show: int = 1
    thickness: int = 2
    length: int = 6
    vertical_length: int | None = None
    allow_vertical_diff: int = 0
    offset: int = 3
    opacity: float = 0.8
    movement_error: int = 0
    movement_error_scale: float = 1.0
    firing_error: int = 1
    firing_error_scale: float = 1.0

    def effective_vertical_length(self, vertical_diff_explicit: bool = False) -> int:
        """Return rendered vertical length for this line group."""
        if self.vertical_length is None:
            return self.length
        if self.allow_vertical_diff == 1 or not vertical_diff_explicit:
            return self.vertical_length
        return self.length


def default_inner_lines() -> LineConfig:
    return LineConfig(
        show=1,
        thickness=2,
        length=6,
        vertical_length=None,
        allow_vertical_diff=0,
        offset=3,
        opacity=0.8,
        movement_error=0,
        movement_error_scale=1.0,
        firing_error=1,
        firing_error_scale=1.0,
    )


def default_outer_lines() -> LineConfig:
    return LineConfig(
        show=1,
        thickness=2,
        length=2,
        vertical_length=None,
        allow_vertical_diff=0,
        offset=10,
        opacity=0.35,
        movement_error=1,
        movement_error_scale=1.0,
        firing_error=1,
        firing_error_scale=1.0,
    )


@dataclass
class ReticleConfig:
    color: int = 0
    custom_color: str | None = None
    use_custom_color: int = 0
    outlines: int = 1
    outline_thickness: int = 1
    outline_opacity: float = 0.5
    center_dot: int = 0
    center_dot_thickness: int = 2
    center_dot_opacity: float = 1.0
    fade_with_firing: int = 1
    show_spectated: int = 1
    override_firing_offset: int = 0
    inner: LineConfig = field(default_factory=default_inner_lines)
    outer: LineConfig = field(default_factory=default_outer_lines)
    extras: list[tuple[str, str]] = field(default_factory=list)
    explicit_keys: set[str] = field(default_factory=set)


@dataclass
class SniperConfig:
    center_dot: int = 1
    color: int = 7
    custom_color: str | None = None
    use_custom_color: int = 0
    thickness: float = 1.0
    opacity: float = 0.75
    extras: list[tuple[str, str]] = field(default_factory=list)
    explicit_keys: set[str] = field(default_factory=set)


@dataclass
class CrosshairProfile:
    version: str = "0"
    global_cfg: GlobalConfig = field(default_factory=GlobalConfig)
    primary: ReticleConfig = field(default_factory=ReticleConfig)
    ads: ReticleConfig = field(default_factory=ReticleConfig)
    sniper: SniperConfig = field(default_factory=SniperConfig)
    present_sections: list[str] = field(default_factory=list)
    raw_code: str = ""
    warnings: list[str] = field(default_factory=list)
