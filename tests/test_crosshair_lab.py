"""Unit tests for valorant-crosshair-lab."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from crosshair_lab import (
    BACKGROUNDS,
    diff_profiles,
    encode_code,
    parse_code,
    render_svg,
    resolve_color,
)
from crosshair_lab.cli import main as cli_main
from crosshair_lab.parser import format_number, parse_hex_color


class ParserTests(unittest.TestCase):
    def test_default_code_zero(self) -> None:
        p = parse_code("0")
        self.assertEqual(p.version, "0")
        self.assertEqual(p.warnings, [])
        self.assertEqual(p.global_cfg.use_primary_for_ads, 1)
        self.assertEqual(p.primary.color, 0)
        self.assertEqual(p.primary.outlines, 1)
        self.assertAlmostEqual(p.primary.outline_opacity, 0.5)
        self.assertEqual(p.primary.outline_thickness, 1)
        self.assertEqual(p.primary.center_dot, 0)
        self.assertEqual(p.primary.inner.show, 1)
        self.assertEqual(p.primary.inner.length, 6)
        self.assertEqual(p.primary.inner.thickness, 2)
        self.assertEqual(p.primary.inner.offset, 3)
        self.assertAlmostEqual(p.primary.inner.opacity, 0.8)
        self.assertEqual(p.primary.outer.show, 1)
        self.assertEqual(p.primary.outer.length, 2)
        self.assertEqual(p.primary.outer.thickness, 2)
        self.assertEqual(p.primary.outer.offset, 10)
        self.assertAlmostEqual(p.primary.outer.opacity, 0.35)
        self.assertEqual(p.sniper.center_dot, 1)
        self.assertEqual(p.sniper.color, 7)
        self.assertAlmostEqual(p.sniper.opacity, 0.75)
        self.assertAlmostEqual(p.sniper.thickness, 1.0)
        self.assertEqual(encode_code(p, compact=True), "0")

    def test_full_three_section_and_custom_hex(self) -> None:
        code = (
            "0;p;0;s;1;P;c;8;u;FC5A8D80;b;1;h;0;f;0;0t;1;0l;3;0v;2;0g;1;0o;1;0a;1;0f;0;1b;0;"
            "A;c;5;o;1;d;1;z;2;0b;0;1b;0;S;c;4;s;1.2;o;0.9"
        )
        p = parse_code(code)
        self.assertEqual(p.warnings, [])
        self.assertEqual(p.present_sections, ["P", "A", "S"])
        self.assertEqual(p.global_cfg.use_primary_for_ads, 0)
        pc = resolve_color(p.primary)
        self.assertTrue(pc["is_custom"])
        self.assertEqual(pc["rgb"], "#FC5A8D")
        self.assertAlmostEqual(pc["alpha"], round(0x80 / 255.0, 4))
        self.assertEqual(p.primary.inner.effective_vertical_length(True), 2)
        self.assertEqual(resolve_color(p.ads)["rgb"], "#00FFFF")
        self.assertEqual(resolve_color(p.sniper)["rgb"], "#FFFF00")

        encoded = encode_code(p, compact=True)
        reparsed = parse_code(encoded)
        self.assertEqual(diff_profiles(p, reparsed), [])

    def test_unused_custom_color_ignored_when_preset_selected(self) -> None:
        p = parse_code("0;s;1;P;c;5;u;000000FF;o;1;d;1;z;3;f;0;0b;0;1b;0")
        c = resolve_color(p.primary)
        self.assertFalse(c["is_custom"])
        self.assertEqual(c["rgb"], "#00FFFF")

    def test_six_digit_hex_and_trailing_semicolon(self) -> None:
        rgb, alpha = parse_hex_color("fc5a8d")
        self.assertEqual(rgb, "#FC5A8D")
        self.assertEqual(alpha, 1.0)
        p = parse_code("0;P;c;8;u;fc5a8d;1b;0;")
        self.assertEqual(p.warnings, [])
        self.assertEqual(resolve_color(p.primary)["rgb"], "#FC5A8D")
        self.assertEqual(resolve_color(p.primary)["alpha"], 1.0)

    def test_vertical_length_rules(self) -> None:
        # 0g explicitly 0 -> vertical falls back to horizontal length
        p_locked = parse_code("0;P;0g;0;0l;5;0v;2")
        self.assertEqual(p_locked.primary.inner.effective_vertical_length("0g" in p_locked.primary.explicit_keys), 5)

        # 0g omitted but 0v present (seen in exported codes) -> respect 0v
        p_implicit = parse_code("0;P;0l;2;0v;3")
        self.assertEqual(p_implicit.primary.inner.effective_vertical_length("0g" in p_implicit.primary.explicit_keys), 3)

        # 0g explicitly 1 -> respect 0v
        p_split = parse_code("0;P;0g;1;0l;5;0v;2")
        self.assertEqual(p_split.primary.inner.effective_vertical_length("0g" in p_split.primary.explicit_keys), 2)

    def test_unknown_keys_round_trip_losslessly(self) -> None:
        code = "0;c;1;s;1;P;c;5;qq;42;1b;0;S;zz;hello"
        p = parse_code(code)
        self.assertEqual(p.global_cfg.extras, [("c", "1")])
        self.assertEqual(p.primary.extras, [("qq", "42")])
        self.assertEqual(p.sniper.extras, [("zz", "hello")])

        encoded = encode_code(p, compact=True)
        p2 = parse_code(encoded)
        self.assertEqual(p2.global_cfg.extras, [("c", "1")])
        self.assertEqual(p2.primary.extras, [("qq", "42")])
        self.assertEqual(p2.sniper.extras, [("zz", "hello")])
        self.assertEqual(diff_profiles(p, p2), [])

    def test_empty_and_invalid_inputs(self) -> None:
        with self.assertRaises(ValueError):
            parse_code("   ")
        with self.assertRaises(ValueError):
            parse_code(";;;")
        with self.assertRaises(ValueError):
            parse_code("0;P;0l;abc", strict=True)
        with self.assertRaises(ValueError):
            parse_code("0;P;c;99", strict=True)
        with self.assertRaises(ValueError):
            parse_code("0;P;u;ZZZZZZ", strict=True)

        p_lenient = parse_code("0;P;u;#00FF00;0l;abc;0o")
        self.assertGreaterEqual(len(p_lenient.warnings), 3)
        self.assertIn(("0l", "abc"), p_lenient.primary.extras)

    def test_float_formatting(self) -> None:
        self.assertEqual(format_number(0.1 + 0.2), "0.3")
        self.assertEqual(format_number(1.0), "1")
        self.assertEqual(format_number(0.389), "0.389")


class DiffTests(unittest.TestCase):
    def test_equivalent_codes_have_zero_diff(self) -> None:
        a = parse_code("0")
        b = parse_code(encode_code(a, compact=False))
        self.assertEqual(diff_profiles(a, b), [])

    def test_detects_real_and_extra_diffs(self) -> None:
        a = parse_code("0;P;c;5;h;0;0l;4;1b;0")
        b = parse_code("0;P;c;7;h;0;0l;2;1b;0;xx;1")
        diffs = diff_profiles(a, b)
        keys = {(d.section, d.key) for d in diffs}
        self.assertEqual(keys, {("P", "c"), ("P", "0l"), ("P", "0v"), ("P", "xx")})


class SvgTests(unittest.TestCase):
    def test_svg_valid_xml_across_sections_and_backgrounds(self) -> None:
        p = parse_code("0;p;0;P;c;5;d;1;z;2;0l;4;0o;2;0a;1;1b;0;A;c;7;d;1;0b;0;1b;0;S;c;4;s;1.5;o;0.9")
        for section in ("primary", "ads", "sniper"):
            for bg in BACKGROUNDS:
                svg = render_svg(p, section=section, size=240, zoom=6, background=bg)
                root = ET.fromstring(svg)
                self.assertEqual(root.attrib["width"], "240")
                if section == "primary":
                    self.assertIn("#00FFFF", svg)
                elif section == "ads":
                    self.assertIn("#FF0000", svg)
                else:
                    self.assertIn("#FFFF00", svg)

    def test_svg_ads_falls_back_to_primary_when_p_is_1(self) -> None:
        p = parse_code("0;p;1;P;c;1;0l;3;1b;0;A;c;7;0b;0;1b;0")
        svg = render_svg(p, section="ads")
        self.assertIn("#00FF00", svg)
        self.assertNotIn("#FF0000", svg)

    def test_presets_all_parse_and_render(self) -> None:
        presets_path = Path(__file__).resolve().parent.parent / "examples" / "presets.json"
        presets = json.loads(presets_path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(presets), 4)
        for item in presets:
            profile = parse_code(item["code"])
            self.assertEqual(profile.warnings, [], msg=f"unexpected warning in {item['id']}")
            ET.fromstring(render_svg(profile))


class CliTests(unittest.TestCase):
    def test_cli_subcommands(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(["inspect", "0;P;c;5;h;0;0l;4;1b;0", "--json"])
        self.assertEqual(rc, 0)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["primary"]["resolved_color"]["rgb"], "#00FFFF")

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(["format", "0;P;c;0;0l;6;h;1"])
        self.assertEqual(rc, 0)
        self.assertEqual(buf.getvalue().strip(), "0")

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(["diff", "0", "0;P;c;5"])
        self.assertEqual(rc, 0)
        self.assertIn("预设颜色索引", buf.getvalue())

        with tempfile.TemporaryDirectory() as tmp:
            out_svg = Path(tmp) / "out.svg"
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = cli_main(["render", "0;P;c;5;1b;0", "-o", str(out_svg), "--bg", "grid"])
            self.assertEqual(rc, 0)
            self.assertTrue(out_svg.exists())
            ET.fromstring(out_svg.read_text(encoding="utf-8"))

        err = io.StringIO()
        with redirect_stderr(err):
            rc = cli_main(["inspect", "   "])
        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
