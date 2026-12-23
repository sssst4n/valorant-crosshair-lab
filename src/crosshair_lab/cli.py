"""Command-line interface for valorant-crosshair-lab."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from .diff import diff_profiles
from .parser import encode_code, parse_code, profile_to_dict, resolve_color
from .schema import CrosshairProfile, ReticleConfig
from .svg import BACKGROUNDS, render_svg


def _format_reticle_summary(title: str, reticle: ReticleConfig) -> list[str]:
    color_info = resolve_color(reticle)
    lines = [
        f"[{title}]",
        f"  颜色: {color_info['label']} -> {color_info['rgb']} (alpha={color_info['alpha']})",
        f"  描边: {'开' if reticle.outlines else '关'} (粗细={reticle.outline_thickness}, 透明度={reticle.outline_opacity})",
        f"  中心点: {'开' if reticle.center_dot else '关'} (粗细={reticle.center_dot_thickness}, 透明度={reticle.center_dot_opacity})",
        f"  射击淡出: {'开' if reticle.fade_with_firing else '关'} | 观战显示: {'开' if reticle.show_spectated else '关'} | 覆盖射击偏移: {'开' if reticle.override_firing_offset else '关'}",
        f"  内线: {'开' if reticle.inner.show else '关'} (长={reticle.inner.length}, 纵={reticle.inner.effective_vertical_length('0g' in reticle.explicit_keys)}, 粗={reticle.inner.thickness}, 偏={reticle.inner.offset}, 透明={reticle.inner.opacity})",
        f"  外线: {'开' if reticle.outer.show else '关'} (长={reticle.outer.length}, 纵={reticle.outer.effective_vertical_length('1g' in reticle.explicit_keys)}, 粗={reticle.outer.thickness}, 偏={reticle.outer.offset}, 透明={reticle.outer.opacity})",
    ]
    if reticle.extras:
        extra_str = ", ".join(f"{k}={v}" for k, v in reticle.extras)
        lines.append(f"  未定义/保留字段: {extra_str}")
    return lines


def _print_inspect(profile: CrosshairProfile) -> None:
    print(f"原始代码: {profile.raw_code}")
    print(f"规范精简: {encode_code(profile, compact=True)}")
    print(
        f"全局设置: version={profile.version} | 开镜沿用主准星={'是' if profile.global_cfg.use_primary_for_ads else '否'} | 高级选项={'开' if profile.global_cfg.use_advanced_options else '关'}"
    )
    if profile.global_cfg.extras:
        print(
            "  全局未定义/保留字段: "
            + ", ".join(f"{k}={v}" for k, v in profile.global_cfg.extras)
        )
    print()
    for line in _format_reticle_summary("主准星 P", profile.primary):
        print(line)
    if profile.global_cfg.use_primary_for_ads == 0 or "A" in profile.present_sections:
        print()
        for line in _format_reticle_summary("开镜准星 A", profile.ads):
            print(line)
    print()
    sc = resolve_color(profile.sniper)
    print("[狙击镜 S]")
    print(
        f"  中心点: {'开' if profile.sniper.center_dot else '关'} | 颜色: {sc['label']} -> {sc['rgb']} (alpha={sc['alpha']}) | 粗细={profile.sniper.thickness} | 透明度={profile.sniper.opacity}"
    )
    if profile.sniper.extras:
        print(
            "  未定义/保留字段: "
            + ", ".join(f"{k}={v}" for k, v in profile.sniper.extras)
        )
    if profile.warnings:
        print("\n[校验提醒]")
        for w in profile.warnings:
            print(f"  - {w}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="crosshair-lab",
        description="无畏契约准星代码解析、格式化、对比与 SVG 预览工具（零第三方依赖）",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_inspect = sub.add_parser("inspect", help="解析准星代码并显示参数详情")
    p_inspect.add_argument("code", help="无畏契约准星代码")
    p_inspect.add_argument("--json", action="store_true", help="输出 JSON 格式")
    p_inspect.add_argument("--strict", action="store_true", help="遇到非法或越界值直接报错")

    p_format = sub.add_parser("format", help="标准化输出准星代码")
    p_format.add_argument("code", help="无畏契约准星代码")
    p_format.add_argument("--full", action="store_true", help="输出全部字段（含默认值）")
    p_format.add_argument("--strict", action="store_true", help="严格校验模式")

    p_diff = sub.add_parser("diff", help="对比两条准星代码的差异")
    p_diff.add_argument("code_a", help="基准准星代码 A")
    p_diff.add_argument("code_b", help="对比准星代码 B")
    p_diff.add_argument("--json", action="store_true", help="输出 JSON 格式")

    p_render = sub.add_parser("render", help="导出 SVG 预览图")
    p_render.add_argument("code", help="无畏契约准星代码")
    p_render.add_argument("-o", "--output", required=True, help="输出 SVG 文件路径")
    p_render.add_argument(
        "--section",
        choices=("primary", "ads", "sniper"),
        default="primary",
        help="渲染分段（默认 primary）",
    )
    p_render.add_argument(
        "--bg",
        choices=tuple(BACKGROUNDS),
        default="dark",
        help="背景风格（默认 dark）",
    )
    p_render.add_argument("--size", type=int, default=240, help="画布尺寸 px（默认 240）")
    p_render.add_argument("--zoom", type=float, default=6.0, help="缩放倍数（默认 6）")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "inspect":
            profile = parse_code(args.code, strict=args.strict)
            if args.json:
                print(json.dumps(profile_to_dict(profile), ensure_ascii=False, indent=2))
            else:
                _print_inspect(profile)
            return 0

        if args.command == "format":
            profile = parse_code(args.code, strict=args.strict)
            print(encode_code(profile, compact=not args.full))
            return 0

        if args.command == "diff":
            pa = parse_code(args.code_a)
            pb = parse_code(args.code_b)
            diffs = diff_profiles(pa, pb)
            if args.json:
                print(
                    json.dumps(
                        [
                            {
                                "section": d.section,
                                "key": d.key,
                                "label": d.label,
                                "old": d.old,
                                "new": d.new,
                            }
                            for d in diffs
                        ],
                        ensure_ascii=False,
                        indent=2,
                    )
                )
            elif not diffs:
                print("两条准星代码语义完全一致（无差异）。")
            else:
                print(f"共发现 {len(diffs)} 处差异：")
                for d in diffs:
                    print(f"  [{d.section}] {d.label} ({d.key}): {d.old} -> {d.new}")
            return 0

        if args.command == "render":
            profile = parse_code(args.code)
            svg_text = render_svg(
                profile,
                section=args.section,
                size=args.size,
                zoom=args.zoom,
                background=args.bg,
            )
            out_path = Path(args.output)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(svg_text, encoding="utf-8")
            print(f"已导出 SVG: {out_path}")
            return 0
    except ValueError as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 2

    return 1
