# -*- coding: utf-8 -*-
"""《天机道》排盘脚本单元测试，算例全部取自 reference.md 中可复核的条目。"""

from __future__ import annotations

import io
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent.parent / "skills" / "tianji-dao" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import tianji_pan  # noqa: E402


class TestTianjiPan(unittest.TestCase):
    def test_reduce_tian(self) -> None:
        cases = [(17, 7), (23, 3), (25, 5), (29, 4), (31, 6), (38, 3)]
        for total, expected in cases:
            self.assertEqual(tianji_pan.reduce_tian(total), expected)

    def test_reduce_di(self) -> None:
        cases = [(15, 5), (26, 6), (30, 3), (38, 8), (45, 5)]
        for total, expected in cases:
            self.assertEqual(tianji_pan.reduce_di(total), expected)

    def test_book_example_qian_wei_tian(self) -> None:
        # 书例: 己酉、戊辰、戊寅、甲寅 -> 天数 31->6 乾, 地数 36->6 乾
        tian_sum, di_sum, tian_n, di_n = tianji_pan.sum_tian_di(["己酉", "戊辰", "戊寅", "甲寅"])
        self.assertEqual((tian_sum, tian_n), (31, 6))
        self.assertEqual((di_sum, di_n), (36, 6))

    def test_book_example_feng_shui_huan(self) -> None:
        # 书例: 风水涣, 卯时生元堂九二, 后天地风升元堂六五
        huan = tianji_pan.hex_lines("坎", "巽")
        self.assertEqual(tianji_pan.hex_name(huan), "风水涣")
        yuan = tianji_pan.yuan_tang(huan, "卯", "男", "阳")
        self.assertEqual(yuan, 2)

        hou_lines, hou_yuan = tianji_pan.hou_tian(huan, yuan)
        self.assertEqual(tianji_pan.hex_name(hou_lines), "地风升")
        self.assertEqual(hou_yuan, 5)

        xian_yun = tianji_pan.da_yun(huan, yuan, 1)
        self.assertEqual(
            xian_yun,
            [(2, 1, 9), (3, 10, 15), (4, 16, 21), (5, 22, 30), (6, 31, 39), (1, 40, 45)],
        )
        hou_yun = tianji_pan.da_yun(hou_lines, hou_yuan, 46)
        self.assertEqual(
            hou_yun,
            [(5, 46, 51), (6, 52, 57), (1, 58, 63), (2, 64, 72), (3, 73, 81), (4, 82, 87)],
        )

    def test_book_example_feng_lei_yi_months(self) -> None:
        # 书例: 风雷益, 元堂在九五的十二个月流月卦
        yi = tianji_pan.hex_lines("震", "巽")
        self.assertEqual(tianji_pan.hex_name(yi), "风雷益")
        odds = tianji_pan.odd_months(yi, 5)
        months: list[str] = []
        for _, odd_lines, changed_line in odds:
            months.append(tianji_pan.hex_name(odd_lines))
            even_lines = tianji_pan.even_month(odd_lines, changed_line)
            months.append(tianji_pan.hex_name(even_lines))
        self.assertEqual(
            months,
            [
                "水雷屯",
                "水火既济",
                "水地比",
                "泽地萃",
                "坎为水",
                "地水师",
                "水风井",
                "巽为风",
                "泽风大过",
                "泽天夬",
                "雷风恒",
                "雷山小过",
            ],
        )

    def test_cli_run_and_qian_kun_requires_ling(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = tianji_pan.run(
                [
                    "--year", "己酉",
                    "--month", "戊辰",
                    "--day", "戊寅",
                    "--hour", "甲寅",
                    "--gender", "男",
                    "--birth-year", "1969",
                    "--ling", "阳",
                ]
            )
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertIn("先天卦 乾为天", out)
        self.assertIn("先天世爻第6爻 应爻第3爻", out)

        err = io.StringIO()
        with redirect_stderr(err):
            rc2 = tianji_pan.run(
                [
                    "--year", "己酉",
                    "--month", "戊辰",
                    "--day", "戊寅",
                    "--hour", "甲寅",
                    "--gender", "男",
                    "--birth-year", "1969",
                ]
            )
        self.assertEqual(rc2, 2)


if __name__ == "__main__":
    unittest.main()
