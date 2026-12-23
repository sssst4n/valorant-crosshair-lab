"""Semantic diff between two parsed VALORANT crosshair profiles."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .parser import _get_reticle_field, _values_equal
from .schema import (
    GLOBAL_SPECS,
    INNER_LINE_SPECS,
    OUTER_LINE_SPECS,
    RETICLE_SPECS,
    SNIPER_SPECS,
    CrosshairProfile,
    ReticleConfig,
)


@dataclass(frozen=True)
class DiffEntry:
    section: str
    key: str
    label: str
    old: Any
    new: Any


def _effective_reticle_value(reticle: ReticleConfig, spec_key: str, spec: Any) -> Any:
    val = _get_reticle_field(reticle, spec_key, spec)
    if spec_key == "0v" and val is None:
        return reticle.inner.length
    if spec_key == "1v" and val is None:
        return reticle.outer.length
    return val


def _diff_extras(
    section: str,
    old_extras: list[tuple[str, str]],
    new_extras: list[tuple[str, str]],
) -> list[DiffEntry]:
    old_map: dict[str, str] = dict(old_extras)
    new_map: dict[str, str] = dict(new_extras)
    entries: list[DiffEntry] = []
    for key in sorted(set(old_map) | set(new_map)):
        ov = old_map.get(key)
        nv = new_map.get(key)
        if ov != nv:
            entries.append(
                DiffEntry(
                    section=section,
                    key=key,
                    label=f"未定义/保留字段 ({key})",
                    old=ov,
                    new=nv,
                )
            )
    return entries


def diff_profiles(a: CrosshairProfile, b: CrosshairProfile) -> list[DiffEntry]:
    """Compute effective semantic differences between profile a and profile b."""
    diffs: list[DiffEntry] = []

    if a.version != b.version:
        diffs.append(DiffEntry("global", "version", "版本号", a.version, b.version))

    for spec in GLOBAL_SPECS:
        av = getattr(a.global_cfg, spec.attr)
        bv = getattr(b.global_cfg, spec.attr)
        if not _values_equal(av, bv):
            diffs.append(DiffEntry("global", spec.key, spec.label, av, bv))
    diffs.extend(_diff_extras("global", a.global_cfg.extras, b.global_cfg.extras))

    for sec_name, ra, rb in (("P", a.primary, b.primary), ("A", a.ads, b.ads)):
        for spec in (*RETICLE_SPECS, *INNER_LINE_SPECS, *OUTER_LINE_SPECS):
            av = _effective_reticle_value(ra, spec.key, spec)
            bv = _effective_reticle_value(rb, spec.key, spec)
            if not _values_equal(av, bv):
                diffs.append(DiffEntry(sec_name, spec.key, spec.label, av, bv))
        diffs.extend(_diff_extras(sec_name, ra.extras, rb.extras))

    for spec in SNIPER_SPECS:
        av = getattr(a.sniper, spec.attr)
        bv = getattr(b.sniper, spec.attr)
        if not _values_equal(av, bv):
            diffs.append(DiffEntry("S", spec.key, spec.label, av, bv))
    diffs.extend(_diff_extras("S", a.sniper.extras, b.sniper.extras))

    return diffs
