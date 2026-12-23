"""SVG preview renderer for VALORANT crosshair profiles."""

from __future__ import annotations

from html import escape

from .parser import resolve_color
from .schema import CrosshairProfile, LineConfig, ReticleConfig

BACKGROUNDS: dict[str, str] = {
    "dark": "#1f2328",
    "light": "#e6e9ef",
    "sky": "#7baad4",
    "grid": "#262b33",
}


def _rect_with_optional_outline(
    x: float,
    y: float,
    w: float,
    h: float,
    color: str,
    opacity: float,
    outlines: bool,
    outline_thickness: float,
    outline_opacity: float,
) -> list[str]:
    if w <= 0 or h <= 0 or opacity <= 0:
        return []
    nodes: list[str] = []
    if outlines and outline_thickness > 0 and outline_opacity > 0:
        t = outline_thickness
        nodes.append(
            f'<rect x="{x - t:.2f}" y="{y - t:.2f}" width="{w + 2 * t:.2f}" '
            f'height="{h + 2 * t:.2f}" fill="#000000" fill-opacity="{outline_opacity:.3f}"/>'
        )
    nodes.append(
        f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" '
        f'fill="{escape(color, quote=True)}" fill-opacity="{opacity:.3f}"/>'
    )
    return nodes


def _render_lines(
    lines: LineConfig,
    vertical_diff_explicit: bool,
    cx: float,
    cy: float,
    zoom: float,
    color: str,
    alpha: float,
    outlines: bool,
    outline_thickness: float,
    outline_opacity: float,
) -> list[str]:
    if lines.show != 1:
        return []
    opacity = max(0.0, min(1.0, lines.opacity * alpha))
    t = lines.thickness * zoom
    hlen = lines.length * zoom
    vlen = lines.effective_vertical_length(vertical_diff_explicit) * zoom
    off = lines.offset * zoom
    ot = outline_thickness * zoom
    nodes: list[str] = []

    if t <= 0 or opacity <= 0:
        return nodes

    # Left & Right (horizontal length)
    if hlen > 0:
        nodes.extend(
            _rect_with_optional_outline(
                cx - off - hlen, cy - t / 2, hlen, t, color, opacity, outlines, ot, outline_opacity
            )
        )
        nodes.extend(
            _rect_with_optional_outline(
                cx + off, cy - t / 2, hlen, t, color, opacity, outlines, ot, outline_opacity
            )
        )

    # Up & Down (vertical length)
    if vlen > 0:
        nodes.extend(
            _rect_with_optional_outline(
                cx - t / 2, cy - off - vlen, t, vlen, color, opacity, outlines, ot, outline_opacity
            )
        )
        nodes.extend(
            _rect_with_optional_outline(
                cx - t / 2, cy + off, t, vlen, color, opacity, outlines, ot, outline_opacity
            )
        )
    return nodes


def _render_reticle_nodes(reticle: ReticleConfig, cx: float, cy: float, zoom: float) -> list[str]:
    color_info = resolve_color(reticle)
    color = color_info["rgb"]
    alpha = float(color_info["alpha"])
    outlines = reticle.outlines == 1
    ot = float(reticle.outline_thickness)
    oo = max(0.0, min(1.0, float(reticle.outline_opacity)))

    nodes: list[str] = []
    nodes.extend(
        _render_lines(
            reticle.outer,
            "1g" in reticle.explicit_keys,
            cx,
            cy,
            zoom,
            color,
            alpha,
            outlines,
            ot,
            oo,
        )
    )
    nodes.extend(
        _render_lines(
            reticle.inner,
            "0g" in reticle.explicit_keys,
            cx,
            cy,
            zoom,
            color,
            alpha,
            outlines,
            ot,
            oo,
        )
    )
    if reticle.center_dot == 1:
        dot_size = reticle.center_dot_thickness * zoom
        dot_opacity = max(0.0, min(1.0, reticle.center_dot_opacity * alpha))
        nodes.extend(
            _rect_with_optional_outline(
                cx - dot_size / 2,
                cy - dot_size / 2,
                dot_size,
                dot_size,
                color,
                dot_opacity,
                outlines,
                ot * zoom,
                oo,
            )
        )
    return nodes


def render_svg(
    profile: CrosshairProfile,
    section: str = "primary",
    size: int = 240,
    zoom: float = 6.0,
    background: str = "dark",
) -> str:
    """Render a standalone SVG preview for primary, ads, or sniper section."""
    if section not in ("primary", "ads", "sniper"):
        raise ValueError(f"不支持的渲染分段 '{section}'，可选值：primary / ads / sniper。")
    if background not in BACKGROUNDS:
        raise ValueError(f"不支持的背景 '{background}'，可选值：{' / '.join(BACKGROUNDS)}。")
    if size < 40 or size > 2048:
        raise ValueError("size 应在 40–2048 之间。")
    if zoom <= 0 or zoom > 32:
        raise ValueError("zoom 应在 0–32 之间。")

    cx = size / 2
    cy = size / 2
    bg = BACKGROUNDS[background]
    title = escape(f"VALORANT crosshair ({section})")

    body: list[str] = [f'<rect width="{size}" height="{size}" fill="{bg}"/>']
    if background == "grid":
        step = max(12, int(round(size / 12)))
        grid_lines = []
        for pos in range(step, size, step):
            grid_lines.append(
                f'<line x1="{pos}" y1="0" x2="{pos}" y2="{size}" stroke="#3b4252" stroke-width="1"/>'
            )
            grid_lines.append(
                f'<line x1="0" y1="{pos}" x2="{size}" y2="{pos}" stroke="#3b4252" stroke-width="1"/>'
            )
        body.extend(grid_lines)

    if section == "sniper":
        # Faint scope crosshair lines for spatial reference
        body.append(
            f'<line x1="0" y1="{cy:.2f}" x2="{size}" y2="{cy:.2f}" stroke="#0b0d10" stroke-width="1.5"/>'
        )
        body.append(
            f'<line x1="{cx:.2f}" y1="0" x2="{cx:.2f}" y2="{size}" stroke="#0b0d10" stroke-width="1.5"/>'
        )
        if profile.sniper.center_dot == 1:
            info = resolve_color(profile.sniper)
            radius = max(1.0, profile.sniper.thickness * zoom * 0.5)
            opacity = max(0.0, min(1.0, profile.sniper.opacity * float(info["alpha"])))
            body.append(
                f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{radius:.2f}" '
                f'fill="{escape(info["rgb"], quote=True)}" fill-opacity="{opacity:.3f}"/>'
            )
    else:
        reticle = profile.primary
        if section == "ads" and profile.global_cfg.use_primary_for_ads == 0:
            reticle = profile.ads
        body.extend(_render_reticle_nodes(reticle, cx, cy, zoom))

    inner = "\n  ".join(body)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 {size} {size}" role="img" aria-label="{title}">\n'
        f"  <title>{title}</title>\n"
        f"  {inner}\n"
        f"</svg>\n"
    )
