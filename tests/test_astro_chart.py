# -*- coding: utf-8 -*-
"""西方占星排盘脚本单元测试，使用 J2000 历元公开日期（2000-01-01 北京）校验。"""

from __future__ import annotations

import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent.parent / "skills" / "western-astrology" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import astro_chart  # noqa: E402


class TestAstroChart(unittest.TestCase):
    def test_j2000_beijing_chart(self) -> None:
        chart = astro_chart.compute_chart(
            "2000-01-01", "12:00", tz_hours=8.0, lat=39.9042, lon=116.4074
        )
        cusps = chart["cusps"]
        self.assertIsNotNone(cusps)
        # 四轴与关键普拉西德宫头
        self.assertAlmostEqual(cusps[0], 11 + 8 / 60.0, delta=0.05)         # ASC 白羊 11°08'
        self.assertAlmostEqual(cusps[9], 270 + 6 + 0 / 60.0, delta=0.05)    # MC 摩羯 6°00'
        self.assertAlmostEqual(cusps[1], 30 + 19 + 12 / 60.0, delta=0.05)   # 2宫 金牛 19°12'
        self.assertAlmostEqual(cusps[2], 60 + 14 + 37 / 60.0, delta=0.05)   # 3宫 双子 14°37'

        by_name = {p["name"]: p for p in chart["planets"]}
        expected_lons = {
            "太阳": 270 + 10 + 2 / 60.0,
            "月亮": 210 + 9 + 18 / 60.0,
            "水星": 270 + 1 + 22 / 60.0,
            "金星": 240 + 1 + 10 / 60.0,
            "火星": 300 + 27 + 43 / 60.0,
            "木星": 25 + 14 / 60.0,
            "土星": 30 + 10 + 25 / 60.0,
            "天王星": 300 + 14 + 48 / 60.0,
            "海王星": 300 + 3 + 11 / 60.0,
            "冥王星": 240 + 11 + 27 / 60.0,
        }
        for name, exp in expected_lons.items():
            self.assertAlmostEqual(by_name[name]["lon"], exp, delta=0.05, msg=name)

        self.assertTrue(by_name["土星"]["retrograde"])
        self.assertTrue(by_name["天王星"]["dignity"])
        self.assertEqual(chart["elements"], {"火": 3, "土": 3, "风": 3, "水": 1})
        self.assertEqual(chart["modes"], {"创始": 3, "固定": 5, "变动": 2})
        self.assertEqual(chart["hemispheres"], {"上": 12, "下": 2, "东": 8, "西": 6})

    def test_without_location_omits_houses(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = astro_chart.run(["--date", "2000-01-01", "--time", "12:00", "--tz", "8"])
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertIn("未提供经纬度", out)
        self.assertNotIn("## 四轴", out)
        self.assertIn("太阳", out)


if __name__ == "__main__":
    unittest.main()
