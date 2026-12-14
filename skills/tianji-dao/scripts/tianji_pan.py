# -*- coding: utf-8 -*-
"""排《天机道》里写明、且能用书中算例复核的盘。

用法:
  python scripts/tianji_pan.py --year 己酉 --month 戊辰 --day 戊寅 --hour 甲寅 --gender 男 --birth-year 1969

四柱须已按书中分界排好: 年立春, 月取节不取气, 日以子时为界。
本脚本不排四柱, 不算紫微星曜, 不查铁版条文。
"""

from __future__ import annotations

import argparse
import sys

STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
YANG_BRANCHES = set("子寅辰午申戌")
YANG_HOURS = list("子丑寅卯辰巳")
YIN_HOURS = list("午未申酉戌亥")

# 天干配洛书. 壬甲从乾数, 乙癸向坤求, 庚来震上住, 辛在巽方面,
# 丙以艮门立, 己于离家头, 戊须坎处出, 丁向兑中收.
STEM_NUM = {
    "甲": 6, "乙": 2, "丙": 8, "丁": 7, "戊": 1,
    "己": 9, "庚": 3, "辛": 4, "壬": 6, "癸": 2,
}
# 地支配河图, 生数与成数都入算.
BRANCH_NUMS = {
    "亥": (1, 6), "子": (1, 6),
    "寅": (3, 8), "卯": (3, 8),
    "巳": (2, 7), "午": (2, 7),
    "申": (4, 9), "酉": (4, 9),
    "辰": (5, 10), "戌": (5, 10), "丑": (5, 10), "未": (5, 10),
}
# 1坎 2坤 3震 4巽 6乾 7兑 8艮 9离. 5 不在此列, 走寄宫.
NUM_GUA = {
    1: "坎", 2: "坤", 3: "震", 4: "巽",
    6: "乾", 7: "兑", 8: "艮", 9: "离",
}

# 三爻自下而上: 1 为阳, 0 为阴.
TRIGRAM_LINES = {
    "乾": (1, 1, 1),
    "坤": (0, 0, 0),
    "震": (1, 0, 0),
    "艮": (0, 0, 1),
    "离": (1, 0, 1),
    "坎": (0, 1, 0),
    "兑": (1, 1, 0),
    "巽": (0, 1, 1),
}
HEX_NAME = {
    ("乾", "乾"): "乾为天", ("坤", "坤"): "坤为地",
    ("坎", "震"): "水雷屯", ("艮", "坎"): "山水蒙",
    ("坎", "乾"): "水天需", ("乾", "坎"): "天水讼",
    ("坤", "坎"): "地水师", ("坎", "坤"): "水地比",
    ("巽", "乾"): "风天小畜", ("乾", "兑"): "天泽履",
    ("坤", "乾"): "地天泰", ("乾", "坤"): "天地否",
    ("乾", "离"): "天火同人", ("离", "乾"): "火天大有",
    ("坤", "艮"): "地山谦", ("震", "坤"): "雷地豫",
    ("兑", "震"): "泽雷随", ("艮", "巽"): "山风蛊",
    ("坤", "兑"): "地泽临", ("巽", "坤"): "风地观",
    ("离", "震"): "火雷噬嗑", ("艮", "离"): "山火贲",
    ("艮", "坤"): "山地剥", ("坤", "震"): "地雷复",
    ("乾", "震"): "天雷无妄", ("艮", "乾"): "山天大畜",
    ("艮", "震"): "山雷颐", ("兑", "巽"): "泽风大过",
    ("坎", "坎"): "坎为水", ("离", "离"): "离为火",
    ("兑", "艮"): "泽山咸", ("震", "巽"): "雷风恒",
    ("乾", "艮"): "天山遯", ("震", "乾"): "雷天大壮",
    ("离", "坤"): "火地晋", ("坤", "离"): "地火明夷",
    ("巽", "离"): "风火家人", ("离", "兑"): "火泽睽",
    ("坎", "艮"): "水山蹇", ("震", "坎"): "雷水解",
    ("艮", "兑"): "山泽损", ("巽", "震"): "风雷益",
    ("兑", "乾"): "泽天夬", ("乾", "巽"): "天风姤",
    ("兑", "坤"): "泽地萃", ("坤", "巽"): "地风升",
    ("兑", "坎"): "泽水困", ("坎", "巽"): "水风井",
    ("兑", "离"): "泽火革", ("离", "巽"): "火风鼎",
    ("震", "震"): "震为雷", ("艮", "艮"): "艮为山",
    ("巽", "艮"): "风山渐", ("震", "兑"): "雷泽归妹",
    ("震", "离"): "雷火丰", ("离", "艮"): "火山旅",
    ("巽", "巽"): "巽为风", ("兑", "兑"): "兑为泽",
    ("巽", "坎"): "风水涣", ("坎", "兑"): "水泽节",
    ("巽", "兑"): "风泽中孚", ("震", "艮"): "雷山小过",
    ("坎", "离"): "水火既济", ("离", "坎"): "火水未济",
}

# 世爻. 应爻与世爻隔三位.
SHI = {}
for name in ("乾为天", "坎为水", "艮为山", "震为雷", "巽为风", "兑为泽", "离为火", "坤为地"):
    SHI[name] = 6
for name in ("天风姤", "水泽节", "雷地豫", "山火贲", "风天小畜", "火山旅", "地雷复", "泽水困"):
    SHI[name] = 1
for name in ("天山遯", "水雷屯", "山天大畜", "雷水解", "风火家人", "火风鼎", "地泽临", "泽地萃"):
    SHI[name] = 2
for name in ("天地否", "水火既济", "山泽损", "火水未济", "雷风恒", "风雷益", "地天泰", "泽山咸"):
    SHI[name] = 3
for name in ("风地观", "泽火革", "火泽睽", "地风升", "天雷无妄", "山水蒙", "雷天大壮", "水山蹇"):
    SHI[name] = 4
for name in ("山地剥", "雷火丰", "天泽履", "水风井", "火雷噬嗑", "风水涣", "泽天夬", "地山谦"):
    SHI[name] = 5
for name in ("火地晋", "泽风大过", "风泽中孚", "地火明夷", "水天需", "雷山小过", "天水讼", "山雷颐"):
    SHI[name] = 4  # 游魂
for name in ("地水师", "火天大有", "泽雷随", "山风蛊", "风山渐", "水地比", "天火同人", "雷泽归妹"):
    SHI[name] = 3  # 归魂


def reduce_tian(total: int) -> int:
    """天数以 25 为界. 书中: 17→7, 23→3, 25→5, 29→4, 31→6, 38→3."""
    if total <= 0:
        raise ValueError(f"天数合计无效: {total}")
    if total <= 25:
        digit = total % 10
    else:
        digit = (total - 25) % 10
    if digit == 0:
        raise ValueError(f"天数 {total} 个位为 0, 书中无此例, 不能自定卦数")
    return digit


def reduce_di(total: int) -> int:
    """地数以 30 为界. 书中: 15→5, 26→6, 30→3, 38→8, 45→5."""
    if total <= 0:
        raise ValueError(f"地数合计无效: {total}")
    if total == 30:
        return 3
    if total < 30:
        digit = total % 10
    else:
        digit = (total - 30) % 10
    if digit == 0:
        raise ValueError(f"地数 {total} 个位为 0, 书中无此例, 不能自定卦数")
    return digit


def pillar_numbers(pillar: str) -> list[int]:
    if len(pillar) != 2 or pillar[0] not in STEM_NUM or pillar[1] not in BRANCH_NUMS:
        raise ValueError(f"干支不正: {pillar}")
    stem_n = STEM_NUM[pillar[0]]
    branch_a, branch_b = BRANCH_NUMS[pillar[1]]
    return [stem_n, branch_a, branch_b]


def sum_tian_di(pillars: list[str]) -> tuple[int, int, int, int]:
    nums: list[int] = []
    for pillar in pillars:
        nums.extend(pillar_numbers(pillar))
    tian = sum(n for n in nums if n % 2 == 1)
    di = sum(n for n in nums if n % 2 == 0)
    return tian, di, reduce_tian(tian), reduce_di(di)


def minguo_year(birth_year: int) -> int:
    return birth_year - 1911


def yuan_name(birth_year: int) -> str:
    m = minguo_year(birth_year)
    if 13 <= m <= 72:
        return "中元"
    if 73 <= m <= 132:
        return "下元"
    # 民国十二年以前六十年: 西元 1864–1923
    if 1864 <= birth_year <= 1923:
        return "上元"
    raise ValueError(f"出生年 {birth_year} 不在书中上中下元范围内")


def is_yang_ming(year_branch: str, gender: str) -> bool:
    """阳男、阴女为一类; 阴男、阳女为另一类. 以年支阴阳定, 书说天干法亦可但未列出."""
    yang_year = year_branch in YANG_BRANCHES
    if gender == "男":
        return yang_year
    if gender == "女":
        return not yang_year
    raise ValueError("gender 只能是 男 或 女")


def lodge_gua(number: int, birth_year: int, gender: str, year_branch: str) -> str:
    if number != 5:
        return NUM_GUA[number]
    yuan = yuan_name(birth_year)
    if yuan == "上元":
        return "艮" if gender == "男" else "坤"
    if yuan == "下元":
        return "离" if gender == "男" else "兑"
    # 中元: 阳男阴女寄艮, 阴男阳女寄坤
    return "艮" if is_yang_ming(year_branch, gender) else "坤"


def hex_lines(lower: str, upper: str) -> tuple[int, ...]:
    return TRIGRAM_LINES[lower] + TRIGRAM_LINES[upper]


def hex_name(lines: tuple[int, ...]) -> str:
    lower = lines[:3]
    upper = lines[3:]
    lower_name = next(k for k, v in TRIGRAM_LINES.items() if v == lower)
    upper_name = next(k for k, v in TRIGRAM_LINES.items() if v == upper)
    return HEX_NAME[(upper_name, lower_name)]


def split_guas(lines: tuple[int, ...]) -> tuple[str, str]:
    lower = lines[:3]
    upper = lines[3:]
    lower_name = next(k for k, v in TRIGRAM_LINES.items() if v == lower)
    upper_name = next(k for k, v in TRIGRAM_LINES.items() if v == upper)
    return lower_name, upper_name


def yuan_tang_normal(lines: tuple[int, ...], hour_branch: str) -> int:
    """阳时只数阳爻, 从最下一阳爻起, 子丑寅卯辰巳循环. 阴时只数阴爻, 从午起."""
    if hour_branch in YANG_HOURS:
        polarity = 1
        hours = YANG_HOURS
    elif hour_branch in YIN_HOURS:
        polarity = 0
        hours = YIN_HOURS
    else:
        raise ValueError(f"时支不正: {hour_branch}")
    positions = [i + 1 for i, bit in enumerate(lines) if bit == polarity]
    if not positions:
        raise ValueError("纯阳或纯阴卦不能用普通元堂, 改走乾坤表")
    slot = hours.index(hour_branch) % len(positions)
    return positions[slot]


def yuan_tang_qian_kun(name: str, gender: str, hour_branch: str, ling: str) -> int:
    """乾坤无对应爻可数. 书中把六时布在上卦或下卦三爻上, 每爻两时.

    未在书中分令图里出现的组合会直接报错, 不自行补。
    男命阳时、以及坤卦女命阳时, 书只给了一张不分令的图, 两令都用该图。
    """
    if hour_branch in YANG_HOURS:
        hours = YANG_HOURS
        kind = "阳"
    else:
        hours = YIN_HOURS
        kind = "阴"
    key = (name, gender, kind, ling)
    # (起爻, 方向) 方向 1 为自该爻向右上, -1 为向下. 爻位 1–6.
    table = {
        ("乾为天", "男", "阳", "阳"): (1, 1),
        ("乾为天", "男", "阳", "阴"): (1, 1),
        ("乾为天", "男", "阴", "阳"): (4, 1),
        ("乾为天", "女", "阳", "阳"): (6, -1),
        ("乾为天", "女", "阳", "阴"): (1, 1),
        ("乾为天", "女", "阴", "阳"): (3, -1),
        ("乾为天", "女", "阴", "阴"): (4, 1),
        ("坤为地", "男", "阳", "阳"): (1, 1),
        ("坤为地", "男", "阳", "阴"): (6, -1),
        ("坤为地", "男", "阴", "阳"): (4, 1),
        ("坤为地", "男", "阴", "阴"): (3, -1),
        ("坤为地", "女", "阳", "阳"): (1, 1),
        ("坤为地", "女", "阳", "阴"): (1, 1),
        ("坤为地", "女", "阴", "阳"): (4, 1),
    }
    if key not in table:
        raise ValueError(f"书中乾坤元堂图没有这一格: {name} {gender}命{kind}时 {ling}令")
    start, step = table[key]
    slot = hours.index(hour_branch)
    return ((start - 1 + step * slot) % 3) + (1 if start <= 3 else 4)


def yuan_tang(lines: tuple[int, ...], hour_branch: str, gender: str, ling: str) -> int:
    name = hex_name(lines)
    if name in ("乾为天", "坤为地"):
        return yuan_tang_qian_kun(name, gender, hour_branch, ling)
    return yuan_tang_normal(lines, hour_branch)


def hou_tian(lines: tuple[int, ...], yuan: int) -> tuple[tuple[int, ...], int]:
    """先变元堂爻, 再内外卦对调. 元堂随所在之卦移到对面三爻."""
    flipped = list(lines)
    flipped[yuan - 1] = 1 - flipped[yuan - 1]
    swapped = tuple(flipped[3:] + flipped[:3])
    new_yuan = yuan + 3 if yuan <= 3 else yuan - 3
    return swapped, new_yuan


def da_yun(lines: tuple[int, ...], yuan: int, start_age: int) -> list[tuple[int, int, int]]:
    """自元堂起一岁, 阳爻九年, 阴爻六年, 向上数, 上爻之后回到初爻."""
    out = []
    age = start_age
    idx = yuan
    for _ in range(6):
        years = 9 if lines[idx - 1] == 1 else 6
        out.append((idx, age, age + years - 1))
        age += years
        idx = 1 if idx == 6 else idx + 1
    return out


def odd_months(lines: tuple[int, ...], yuan: int) -> list[tuple[str, tuple[int, ...], int]]:
    """阳月: 从元堂的下一爻开始, 逐月在上一卦上进一爻而变. 一月、三月…十一月."""
    labels = ("正月", "三月", "五月", "七月", "九月", "十一月")
    current = lines
    line = 1 if yuan == 6 else yuan + 1
    result = []
    for label in labels:
        nxt = list(current)
        nxt[line - 1] = 1 - nxt[line - 1]
        current = tuple(nxt)
        result.append((label, current, line))
        line = 1 if line == 6 else line + 1
    return result


def even_month(odd_lines: tuple[int, ...], changed_line: int) -> tuple[int, ...]:
    """双月取该阳月所变之爻的应爻, 在阳月卦上再变."""
    ying = ((changed_line - 1 + 3) % 6) + 1
    nxt = list(odd_lines)
    nxt[ying - 1] = 1 - nxt[ying - 1]
    return tuple(nxt)


def shi_ying(name: str) -> tuple[int, int]:
    shi = SHI[name]
    ying = ((shi - 1 + 3) % 6) + 1
    return shi, ying


def format_lines(lines: tuple[int, ...]) -> str:
    marks = "".join("阳" if bit else "阴" for bit in lines)
    return "初至上 " + marks


def run(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="天机道易经推命排盘")
    parser.add_argument("--year", required=True, help="年柱, 如 己酉")
    parser.add_argument("--month", required=True, help="月柱")
    parser.add_argument("--day", required=True, help="日柱")
    parser.add_argument("--hour", required=True, help="时柱")
    parser.add_argument("--gender", required=True, choices=("男", "女"))
    parser.add_argument("--birth-year", required=True, type=int, help="西元出生年, 用来定上中下元")
    parser.add_argument("--ling", choices=("阳", "阴"), help="乾坤元堂要用. 阳令=冬至后夏至前, 阴令=夏至后冬至前")
    args = parser.parse_args(argv)

    pillars = [args.year, args.month, args.day, args.hour]
    year_branch = args.year[1]
    hour_branch = args.hour[1]
    tian_sum, di_sum, tian_n, di_n = sum_tian_di(pillars)
    tian_gua = lodge_gua(tian_n, args.birth_year, args.gender, year_branch)
    di_gua = lodge_gua(di_n, args.birth_year, args.gender, year_branch)
    yang_ming = is_yang_ming(year_branch, args.gender)
    upper, lower = (tian_gua, di_gua) if yang_ming else (di_gua, tian_gua)
    lines = hex_lines(lower, upper)
    name = hex_name(lines)
    ling = args.ling or "阳"
    if name in ("乾为天", "坤为地") and args.ling is None:
        print("乾坤元堂须用 --ling 阳 或 阴 (阳令冬至后至夏至前, 阴令夏至后至冬至前)", file=sys.stderr)
        return 2
    yuan = yuan_tang(lines, hour_branch, args.gender, ling)
    hou_lines, hou_yuan = hou_tian(lines, yuan)
    hou_name = hex_name(hou_lines)

    print(f"四柱 {args.year} {args.month} {args.day} {args.hour}  {args.gender}命")
    print(f"天数合计 {tian_sum} → {tian_n} → {tian_gua}")
    print(f"地数合计 {di_sum} → {di_n} → {di_gua}")
    print(f"元 {yuan_name(args.birth_year)}  {'阳男/阴女, 天数在上' if yang_ming else '阴男/阳女, 地数在上'}")
    print(f"先天卦 {name}  {format_lines(lines)}  元堂第{yuan}爻")
    print(f"后天卦 {hou_name}  {format_lines(hou_lines)}  元堂第{hou_yuan}爻")
    shi, ying = shi_ying(name)
    print(f"先天世爻第{shi}爻 应爻第{ying}爻")
    if name in ("坎为水", "水雷屯", "水山蹇") and yuan in (5, 6):
        print("注意: 这是三至尊卦, 且元堂在九五或上六。书中的后天卦不按普通「先变爻再换内外卦」。上面的后天卦仅供对照, 须改看 reference.md 的至尊卦, 不能直接采用。")
    print("先天大运")
    xian_slots = da_yun(lines, yuan, 1)
    for line_no, a, b in xian_slots:
        print(f"  第{line_no}爻 {'阳九' if lines[line_no - 1] else '阴六'} {a}–{b}岁")
    next_age = xian_slots[-1][2] + 1
    print("后天大运")
    for line_no, a, b in da_yun(hou_lines, hou_yuan, next_age):
        print(f"  第{line_no}爻 {'阳九' if hou_lines[line_no - 1] else '阴六'} {a}–{b}岁")
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
