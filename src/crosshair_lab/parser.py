"""Parser, validator, color resolver, and serializer for VALORANT crosshair codes."""

from __future__ import annotations

import re
from typing import Any

from .schema import (
    COLOR_HEX,
    COLOR_NAMES,
    GLOBAL_SPEC_MAP,
    GLOBAL_SPECS,
    INNER_LINE_SPECS,
    OUTER_LINE_SPECS,
    RETICLE_SPEC_MAP,
    RETICLE_SPECS,
    SNIPER_SPEC_MAP,
    SNIPER_SPECS,
    CrosshairProfile,
    FieldSpec,
    ReticleConfig,
    SniperConfig,
)

_HEX_RE = re.compile(r"^[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?$")
_SECTION_MARKERS = {"P", "A", "S"}


def format_number(value: int | float) -> str:
    """Format int/float concisely without floating-point noise."""
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, int):
        return str(value)
    if abs(value - round(value)) < 1e-9:
        return str(int(round(value)))
    text = f"{value:.6f}".rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def parse_hex_color(raw: str) -> tuple[str, float] | None:
    """Parse RRGGBB or RRGGBBAA into ('#RRGGBB', alpha)."""
    cleaned = raw.strip().lstrip("#")
    if not _HEX_RE.fullmatch(cleaned):
        return None
    cleaned = cleaned.upper()
    rgb = f"#{cleaned[:6]}"
    alpha = 1.0 if len(cleaned) == 6 else int(cleaned[6:8], 16) / 255.0
    return rgb, round(alpha, 4)


def resolve_color(section: ReticleConfig | SniperConfig) -> dict[str, Any]:
    """Resolve effective RGB hex, alpha, label, and source for a section."""
    use_custom = section.color == 8 or section.use_custom_color == 1
    if use_custom and section.custom_color:
        parsed = parse_hex_color(section.custom_color)
        if parsed is not None:
            rgb, alpha = parsed
            return {
                "rgb": rgb,
                "alpha": alpha,
                "label": f"自定义 ({section.custom_color.upper()})",
                "is_custom": True,
            }
    idx = section.color
    default_idx = 7 if isinstance(section, SniperConfig) else 0
    if idx not in COLOR_HEX:
        idx = default_idx
    return {
        "rgb": COLOR_HEX[idx],
        "alpha": 1.0,
        "label": COLOR_NAMES.get(idx, f"未知颜色索引 ({idx})"),
        "is_custom": False,
    }


def _coerce_value(
    spec: FieldSpec,
    raw_val: str,
    section_name: str,
    warnings: list[str],
    strict: bool,
) -> tuple[bool, Any]:
    """Validate and convert one raw string value according to its FieldSpec."""
    label = f"{section_name}.{spec.key}"
    if spec.kind == "hex":
        cleaned = raw_val.strip()
        if cleaned.startswith("#"):
            msg = f"{label}: 自定义颜色值 '{raw_val}' 含前导 '#'，游戏原生码通常不带 '#'。"
            warnings.append(msg)
            cleaned = cleaned[1:]
        if not _HEX_RE.fullmatch(cleaned):
            msg = f"{label}: 非法 HEX 颜色值 '{raw_val}'（应为 6 位或 8 位十六进制）。"
            if strict:
                raise ValueError(msg)
            warnings.append(msg)
            return False, None
        return True, cleaned.upper()

    try:
        num = float(raw_val)
    except ValueError:
        msg = f"{label}: 无法解析数值 '{raw_val}'。"
        if strict:
            raise ValueError(msg) from None
        warnings.append(msg)
        return False, None

    if spec.kind == "bool":
        if num not in (0.0, 1.0):
            msg = f"{label}: 开关字段期望 0 或 1，收到 '{raw_val}'。"
            if strict:
                raise ValueError(msg)
            warnings.append(msg)
            return False, None
        return True, int(num)

    if spec.min_val is not None and num < spec.min_val:
        msg = f"{label}: 数值 {format_number(num)} 小于常见下限 {format_number(spec.min_val)}。"
        if strict:
            raise ValueError(msg)
        warnings.append(msg)
    if spec.max_val is not None and num > spec.max_val:
        msg = f"{label}: 数值 {format_number(num)} 大于常见上限 {format_number(spec.max_val)}。"
        if strict:
            raise ValueError(msg)
        warnings.append(msg)

    if spec.kind == "int":
        if abs(num - round(num)) > 1e-9:
            msg = f"{label}: 期望整数，收到 '{raw_val}'，已按四舍五入或原样校验。"
            if strict:
                raise ValueError(msg)
            warnings.append(msg)
        return True, int(round(num))

    return True, num


def _set_reticle_field(target: ReticleConfig, key: str, spec: FieldSpec, value: Any) -> None:
    if key.startswith("0"):
        setattr(target.inner, spec.attr, value)
    elif key.startswith("1"):
        setattr(target.outer, spec.attr, value)
    else:
        setattr(target, spec.attr, value)


def _get_reticle_field(target: ReticleConfig, key: str, spec: FieldSpec) -> Any:
    if key.startswith("0"):
        return getattr(target.inner, spec.attr)
    if key.startswith("1"):
        return getattr(target.outer, spec.attr)
    return getattr(target, spec.attr)


def parse_code(code: str, strict: bool = False) -> CrosshairProfile:
    """Parse a VALORANT crosshair profile code into a CrosshairProfile."""
    raw = code.strip()
    if not raw:
        raise ValueError("准星代码不能为空。")

    tokens = [tok.strip() for tok in raw.split(";")]
    while tokens and tokens[-1] == "":
        tokens.pop()
    if not tokens:
        raise ValueError("准星代码不能为空。")

    profile = CrosshairProfile(raw_code=raw)
    idx = 0
    if tokens[0] not in _SECTION_MARKERS:
        profile.version = tokens[0]
        if profile.version != "0":
            msg = f"版本号为 '{profile.version}'（常见导出码为 '0'），已按通用格式继续解析。"
            if strict:
                raise ValueError(msg)
            profile.warnings.append(msg)
        idx = 1

    current = "global"
    while idx < len(tokens):
        tok = tokens[idx]
        if tok in _SECTION_MARKERS:
            current = tok
            if tok not in profile.present_sections:
                profile.present_sections.append(tok)
            idx += 1
            continue

        if tok == "":
            profile.warnings.append(f"位置 {idx} 存在多余分号空项。")
            idx += 1
            continue

        if idx + 1 >= len(tokens):
            msg = f"{current}.{tok}: 缺少对应取值（末尾字段不成对）。"
            if strict:
                raise ValueError(msg)
            profile.warnings.append(msg)
            break

        val_raw = tokens[idx + 1]
        idx += 2

        if current == "global":
            spec = GLOBAL_SPEC_MAP.get(tok)
            if spec is None:
                profile.global_cfg.extras.append((tok, val_raw))
                continue
            ok, val = _coerce_value(spec, val_raw, "global", profile.warnings, strict)
            if ok:
                setattr(profile.global_cfg, spec.attr, val)
            else:
                profile.global_cfg.extras.append((tok, val_raw))
        elif current in ("P", "A"):
            target = profile.primary if current == "P" else profile.ads
            spec = RETICLE_SPEC_MAP.get(tok)
            if spec is None:
                target.extras.append((tok, val_raw))
                continue
            ok, val = _coerce_value(spec, val_raw, current, profile.warnings, strict)
            if ok:
                _set_reticle_field(target, tok, spec, val)
                target.explicit_keys.add(tok)
            else:
                target.extras.append((tok, val_raw))
        elif current == "S":
            target_s = profile.sniper
            spec = SNIPER_SPEC_MAP.get(tok)
            if spec is None:
                target_s.extras.append((tok, val_raw))
                continue
            ok, val = _coerce_value(spec, val_raw, "S", profile.warnings, strict)
            if ok:
                setattr(target_s, spec.attr, val)
                target_s.explicit_keys.add(tok)
            else:
                target_s.extras.append((tok, val_raw))

    return profile


def _values_equal(a: Any, b: Any) -> bool:
    if isinstance(a, float) or isinstance(b, float):
        if a is None or b is None:
            return a is b
        return abs(float(a) - float(b)) < 1e-9
    return a == b


def _encode_reticle_pairs(reticle: ReticleConfig, compact: bool) -> list[str]:
    parts: list[str] = []
    for spec in (*RETICLE_SPECS, *INNER_LINE_SPECS, *OUTER_LINE_SPECS):
        val = _get_reticle_field(reticle, spec.key, spec)
        if val is None:
            continue
        if compact and _values_equal(val, spec.default):
            continue
        parts.extend([spec.key, val if spec.kind == "hex" else format_number(val)])
    for key, raw_val in reticle.extras:
        parts.extend([key, raw_val])
    return parts


def _encode_sniper_pairs(sniper: SniperConfig, compact: bool) -> list[str]:
    parts: list[str] = []
    for spec in SNIPER_SPECS:
        val = getattr(sniper, spec.attr)
        if val is None:
            continue
        if compact and _values_equal(val, spec.default):
            continue
        parts.extend([spec.key, val if spec.kind == "hex" else format_number(val)])
    for key, raw_val in sniper.extras:
        parts.extend([key, raw_val])
    return parts


def encode_code(profile: CrosshairProfile, compact: bool = True) -> str:
    """Serialize a CrosshairProfile back into a VALORANT crosshair code."""
    parts: list[str] = [profile.version]

    for spec in GLOBAL_SPECS:
        val = getattr(profile.global_cfg, spec.attr)
        if compact and _values_equal(val, spec.default):
            continue
        parts.extend([spec.key, format_number(val)])
    for key, raw_val in profile.global_cfg.extras:
        parts.extend([key, raw_val])

    p_parts = _encode_reticle_pairs(profile.primary, compact)
    if p_parts or not compact:
        parts.append("P")
        parts.extend(p_parts)

    a_parts = _encode_reticle_pairs(profile.ads, compact)
    if a_parts or not compact:
        parts.append("A")
        parts.extend(a_parts)

    s_parts = _encode_sniper_pairs(profile.sniper, compact)
    if s_parts or not compact:
        parts.append("S")
        parts.extend(s_parts)

    return ";".join(parts)


def profile_to_dict(profile: CrosshairProfile) -> dict[str, Any]:
    """Return a clean JSON-serializable summary of a parsed profile."""

    def _reticle_dict(reticle: ReticleConfig) -> dict[str, Any]:
        data: dict[str, Any] = {
            "resolved_color": resolve_color(reticle),
            "fields": {},
            "extras": [{"key": k, "value": v} for k, v in reticle.extras],
        }
        for spec in (*RETICLE_SPECS, *INNER_LINE_SPECS, *OUTER_LINE_SPECS):
            val = _get_reticle_field(reticle, spec.key, spec)
            if spec.key == "0v" and val is None:
                val = reticle.inner.length
            elif spec.key == "1v" and val is None:
                val = reticle.outer.length
            data["fields"][spec.key] = {"label": spec.label, "value": val}
        return data

    sniper_fields: dict[str, Any] = {}
    for spec in SNIPER_SPECS:
        sniper_fields[spec.key] = {"label": spec.label, "value": getattr(profile.sniper, spec.attr)}

    return {
        "version": profile.version,
        "raw_code": profile.raw_code,
        "canonical_code": encode_code(profile, compact=True),
        "present_sections": profile.present_sections,
        "warnings": profile.warnings,
        "global": {
            "use_primary_for_ads": profile.global_cfg.use_primary_for_ads,
            "use_advanced_options": profile.global_cfg.use_advanced_options,
            "extras": [{"key": k, "value": v} for k, v in profile.global_cfg.extras],
        },
        "primary": _reticle_dict(profile.primary),
        "ads": _reticle_dict(profile.ads),
        "sniper": {
            "resolved_color": resolve_color(profile.sniper),
            "fields": sniper_fields,
            "extras": [{"key": k, "value": v} for k, v in profile.sniper.extras],
        },
    }
