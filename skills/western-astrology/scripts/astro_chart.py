# -*- coding: utf-8 -*-
"""西方占星本命盘排盘脚本（配合 western-astrology Skill 使用）。

计算项:
  - 十颗行星地心视黄经（太阳、月亮、水星至海王星用 astropy 内置星历；
    冥王星采用 Jean Meeus《Astronomical Algorithms》第 37 章 1885–2099 年级数；
    南北交采用平交点公式）
  - 顺行/逆行与每日速度
  - 四轴（上升、天顶、下降、天底）与普拉西德（Placidus）十二宫
  - 主要相位（合/冲/刑 <= 8°, 三合 <= 6°, 六合 <= 4°）及入/出相位
  - 四元素、三种模式与半球点数（《内在的天空》规则: 日月各 3 点，其余 1 点，>= 9 侧重）

用法:
  python skills/western-astrology/scripts/astro_chart.py \
    --date 2000-01-01 --time 12:00 --tz 8 --lat 39.9042 --lon 116.4074 --location "北京"

缺少 --lat / --lon 时，按 SKILL.md 规则不排四轴与宫位，仅输出行星星座与相位。
"""

from __future__ import annotations

import argparse
import datetime
import math
import sys

try:
    from astropy.coordinates import GeocentricTrueEcliptic, get_body
    from astropy.time import Time
except ImportError as exc:  # pragma: no cover
    raise SystemExit("缺少依赖 astropy，请先运行: pip install astropy") from exc


SIGNS = (
    "白羊", "金牛", "双子", "巨蟹", "狮子", "处女",
    "天秤", "天蝎", "射手", "摩羯", "水瓶", "双鱼",
)

SIGN_ELEMENT = {
    "白羊": "火", "狮子": "火", "射手": "火",
    "金牛": "土", "处女": "土", "摩羯": "土",
    "双子": "风", "天秤": "风", "水瓶": "风",
    "巨蟹": "水", "天蝎": "水", "双鱼": "水",
}

SIGN_MODE = {
    "白羊": "创始", "巨蟹": "创始", "天秤": "创始", "摩羯": "创始",
    "金牛": "固定", "狮子": "固定", "天蝎": "固定", "水瓶": "固定",
    "双子": "变动", "处女": "变动", "射手": "变动", "双鱼": "变动",
}

# 含传统与现代双守护
SIGN_RULERS = {
    "白羊": ("火星",),
    "金牛": ("金星",),
    "双子": ("水星",),
    "巨蟹": ("月亮",),
    "狮子": ("太阳",),
    "处女": ("水星",),
    "天秤": ("金星",),
    "天蝎": ("冥王星", "火星"),
    "射手": ("木星",),
    "摩羯": ("土星",),
    "水瓶": ("天王星", "土星"),
    "双鱼": ("海王星", "木星"),
}

PLANET_SPECS = (
    ("太阳", "sun"),
    ("月亮", "moon"),
    ("水星", "mercury"),
    ("金星", "venus"),
    ("火星", "mars"),
    ("木星", "jupiter"),
    ("土星", "saturn"),
    ("天王星", "uranus"),
    ("海王星", "neptune"),
    ("冥王星", "pluto"),
)

# 汤普金斯工作容许度上限: (名称, 角度, 最大容许度)
MAJOR_ASPECTS = (
    ("合", 0.0, 8.0),
    ("冲", 180.0, 8.0),
    ("刑", 90.0, 8.0),
    ("拱", 120.0, 6.0),
    ("六合", 60.0, 4.0),
)

# Meeus Ch. 37 冥王星日心位置周期项 (1885–2099)
_PLUTO_ARGS = (
    (0, 0, 1), (0, 0, 2), (0, 0, 3), (0, 0, 4), (0, 0, 5), (0, 0, 6),
    (0, 1, -1), (0, 1, 0), (0, 1, 1), (0, 1, 2), (0, 1, 3), (0, 2, -2),
    (0, 2, -1), (0, 2, 0), (1, -1, 0), (1, -1, 1), (1, 0, -3), (1, 0, -2),
    (1, 0, -1), (1, 0, 0), (1, 0, 1), (1, 0, 2), (1, 0, 3), (1, 0, 4),
    (1, 1, -3), (1, 1, -2), (1, 1, -1), (1, 1, 0), (1, 1, 1), (1, 1, 3),
    (2, 0, -6), (2, 0, -5), (2, 0, -4), (2, 0, -3), (2, 0, -2), (2, 0, -1),
    (2, 0, 0), (2, 0, 1), (2, 0, 2), (2, 0, 3), (3, 0, -2), (3, 0, -1),
    (3, 0, 0),
)

_PLUTO_LON = (
    (-19799805, 19850055), (897144, -4954829), (611149, 1211027), (-341243, -189585),
    (129287, -34992), (-38164, 30893), (20442, -9987), (-4063, -5071),
    (-6016, -3336), (-3956, 3039), (-667, 3572), (1276, 501),
    (1152, -917), (630, -1277), (2571, -459), (899, -1449),
    (-1016, 1043), (-2343, -1012), (7042, 788), (1199, -338),
    (418, -67), (120, -274), (-60, -159), (-82, -29),
    (-36, -20), (-40, 7), (-14, 22), (4, 13),
    (5, 2), (-1, 0), (2, 0), (-4, 5),
    (4, -7), (14, 24), (-49, -34), (163, -48),
    (9, -24), (-4, 1), (-3, 1), (1, 3),
    (-3, -1), (5, -3), (0, 0),
)

_PLUTO_LAT = (
    (-5452852, -14974862), (3527812, 1672790), (-1050748, 327647), (178690, -292153),
    (18650, 100340), (-30697, -25823), (4878, 11248), (226, -64),
    (2030, -836), (69, -604), (-247, -567), (-57, 1),
    (-122, 175), (-49, -164), (-197, 199), (-25, 217),
    (589, -248), (-269, 711), (185, 193), (315, 807),
    (-130, -43), (5, 3), (2, 17), (2, 5),
    (2, 3), (3, 1), (2, -1), (1, -1),
    (0, -1), (0, 0), (0, -2), (2, 2),
    (-7, 0), (10, -8), (-3, 20), (6, 5),
    (14, 17), (-2, 0), (0, 0), (0, 0),
    (0, 1), (0, 0), (1, 0),
)

_PLUTO_RAD = (
    (66865439, 68951812), (-11827535, -332538), (1593179, -1438890), (-18444, 483220),
    (-65977, -85431), (31174, -6032), (-5794, 22161), (4601, 4032),
    (-1729, 234), (-415, 702), (239, 723), (67, -67),
    (1034, -451), (-129, 504), (480, -231), (2, -441),
    (-3359, 265), (7856, -7832), (36, 45763), (8663, 8547),
    (-809, -769), (263, -144), (-126, 32), (-35, -16),
    (-19, -4), (-15, 8), (-4, 12), (5, 6),
    (3, 1), (6, -2), (2, 2), (-2, -2),
    (14, 13), (-63, 13), (136, -236), (273, 1065),
    (251, 149), (-25, -9), (9, -2), (-8, 7),
    (2, -10), (19, 35), (10, 2),
)


def julian_day(utc_dt: datetime.datetime) -> float:
    y, m = utc_dt.year, utc_dt.month
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + a // 4
    day_frac = (
        utc_dt.day
        + (utc_dt.hour + (utc_dt.minute + utc_dt.second / 60.0) / 60.0) / 24.0
    )
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + day_frac + b - 1524.5


def obliquity_deg(jd: float) -> float:
    t = (jd - 2451545.0) / 36525.0
    return 23.4392911 - 0.013004167 * t - 1.6389e-7 * t * t + 5.036e-7 * t * t * t


def gmst_deg(jd: float) -> float:
    t = (jd - 2451545.0) / 36525.0
    return (
        280.46061837
        + 360.98564736629 * (jd - 2451545.0)
        + 0.000387933 * t * t
        - (t * t * t) / 38710000.0
    ) % 360.0


def fmt_deg(lon: float) -> str:
    lon = lon % 360.0
    sign_idx = int(lon // 30)
    rem = lon % 30.0
    d = int(rem)
    m = int(round((rem - d) * 60.0))
    if m == 60:
        d += 1
        m = 0
        if d == 30:
            d = 0
            sign_idx = (sign_idx + 1) % 12
    return f"{SIGNS[sign_idx]} {d}°{m:02d}′"


def sign_of(lon: float) -> str:
    return SIGNS[int((lon % 360.0) // 30)]


def pluto_geocentric_lon(utc_dt: datetime.datetime) -> float:
    """用 Meeus Ch.37 计算冥王星日心球坐标，叠加 astropy 太阳地心坐标得地心视黄经。"""
    jd = julian_day(utc_dt)
    t = (jd - 2451545.0) / 36525.0
    j = math.radians(34.35 + 3034.9057 * t)
    s = math.radians(50.08 + 1222.1138 * t)
    p = math.radians(238.96 + 144.9600 * t)

    dl = db = dr = 0.0
    for (ci, cj, ck), (la, lb), (ba, bb), (ra, rb) in zip(
        _PLUTO_ARGS, _PLUTO_LON, _PLUTO_LAT, _PLUTO_RAD
    ):
        alpha = ci * j + cj * s + ck * p
        sa, ca = math.sin(alpha), math.cos(alpha)
        dl += la * sa + lb * ca
        db += ba * sa + bb * ca
        dr += ra * sa + rb * ca

    # 岁差从 J2000 换到当历元黄道，再与当历元太阳地心坐标合成冥王星地心位置
    precession = 1.396971278 * t + 0.0003086 * t * t
    lon_h = math.radians(238.958116 + 144.96 * t + dl / 1e6 + precession)
    lat_h = math.radians(-3.908239 + db / 1e6)
    rad_h = 40.7241346 + dr / 1e7

    x_p = rad_h * math.cos(lat_h) * math.cos(lon_h)
    y_p = rad_h * math.cos(lat_h) * math.sin(lon_h)

    ast_t = Time(utc_dt, scale="utc")
    sun_ecl = get_body("sun", ast_t).transform_to(GeocentricTrueEcliptic(equinox=ast_t))
    s_lon = sun_ecl.lon.rad
    s_lat = sun_ecl.lat.rad
    s_r = sun_ecl.distance.to("au").value
    x_s = s_r * math.cos(s_lat) * math.cos(s_lon)
    y_s = s_r * math.cos(s_lat) * math.sin(s_lon)

    return math.degrees(math.atan2(y_p + y_s, x_p + x_s)) % 360.0


def mean_north_node_lon(utc_dt: datetime.datetime) -> float:
    jd = julian_day(utc_dt)
    t = (jd - 2451545.0) / 36525.0
    return (125.04452 - 1934.136261 * t + 0.0020708 * t * t + (t ** 3) / 450000.0) % 360.0


def body_lon(key: str, utc_dt: datetime.datetime) -> float:
    if key == "pluto":
        return pluto_geocentric_lon(utc_dt)
    ast_t = Time(utc_dt, scale="utc")
    ecl = get_body(key, ast_t).transform_to(GeocentricTrueEcliptic(equinox=ast_t))
    return float(ecl.lon.deg) % 360.0


def calc_angles(utc_dt: datetime.datetime, lat_deg: float, lon_deg: float) -> tuple[float, float]:
    jd = julian_day(utc_dt)
    ramc = math.radians((gmst_deg(jd) + lon_deg) % 360.0)
    eps = math.radians(obliquity_deg(jd))
    lat = math.radians(lat_deg)
    mc = math.degrees(math.atan2(math.sin(ramc), math.cos(ramc) * math.cos(eps))) % 360.0
    asc = math.degrees(
        math.atan2(math.cos(ramc), -(math.sin(ramc) * math.cos(eps) + math.tan(lat) * math.sin(eps)))
    ) % 360.0
    return asc, mc


def _placidus_cusp(ramc_rad: float, eps_rad: float, lat_rad: float, f: float, nocturnal: bool) -> float:
    """普拉西德宫头迭代求解。"""
    sign_f = -1.0 if nocturnal else 1.0
    base = ramc_rad + (math.pi if nocturnal else 0.0)
    # 初值用赤经平分
    ra = base + sign_f * f * (math.pi / 2.0)
    for _ in range(40):
        # 由赤经反推黄道赤纬: tan(dec) = sin(ra) * tan(eps)
        dec = math.atan(math.sin(ra) * math.tan(eps_rad))
        arg = max(-0.999999, min(0.999999, -math.tan(lat_rad) * math.tan(dec)))
        if nocturnal:
            semi_arc = math.acos(-arg)
            new_ra = base - f * semi_arc
        else:
            semi_arc = math.acos(arg)
            new_ra = base + f * semi_arc
        if abs(new_ra - ra) < 1e-10:
            ra = new_ra
            break
        ra = new_ra
    lon = math.degrees(math.atan2(math.sin(ra), math.cos(ra) * math.cos(eps_rad))) % 360.0
    return lon


def calc_placidus_houses(utc_dt: datetime.datetime, lat_deg: float, lon_deg: float) -> list[float]:
    """返回 1–12 宫宫头黄经（索引 0 为第 1 宫）。"""
    asc, mc = calc_angles(utc_dt, lat_deg, lon_deg)
    if abs(lat_deg) >= 66.0:
        raise ValueError("纬度超过 ±66° 时普拉西德分宫法不适用")
    jd = julian_day(utc_dt)
    ramc = math.radians((gmst_deg(jd) + lon_deg) % 360.0)
    eps = math.radians(obliquity_deg(jd))
    lat = math.radians(lat_deg)

    h11 = _placidus_cusp(ramc, eps, lat, 1.0 / 3.0, nocturnal=False)
    h12 = _placidus_cusp(ramc, eps, lat, 2.0 / 3.0, nocturnal=False)
    h2 = _placidus_cusp(ramc, eps, lat, 2.0 / 3.0, nocturnal=True)
    h3 = _placidus_cusp(ramc, eps, lat, 1.0 / 3.0, nocturnal=True)

    cusps = [
        asc,
        h2,
        h3,
        (mc + 180.0) % 360.0,
        (h11 + 180.0) % 360.0,
        (h12 + 180.0) % 360.0,
        (asc + 180.0) % 360.0,
        (h2 + 180.0) % 360.0,
        (h3 + 180.0) % 360.0,
        mc,
        h11,
        h12,
    ]
    return cusps


def house_of(lon: float, cusps: list[float]) -> int:
    lon = lon % 360.0
    for i in range(12):
        start = cusps[i]
        end = cusps[(i + 1) % 12]
        span = (end - start) % 360.0
        offset = (lon - start) % 360.0
        if offset < span:
            return i + 1
    return 12


def angular_diff(a: float, b: float) -> float:
    d = abs((a - b) % 360.0)
    return 360.0 - d if d > 180.0 else d


def calc_aspects(points: list[dict]) -> list[dict]:
    out: list[dict] = []
    for i in range(len(points)):
        for j in range(i + 1, len(points)):
            p1, p2 = points[i], points[j]
            sep = angular_diff(p1["lon"], p2["lon"])
            for asp_name, target, max_orb in MAJOR_ASPECTS:
                orb = abs(sep - target)
                if orb <= max_orb:
                    # 1 小时后夹角变小则为入相位（靠近），变大为出相位（松开）
                    sep_next = angular_diff(p1["lon"] + p1["speed"] / 24.0, p2["lon"] + p2["speed"] / 24.0)
                    orb_next = abs(sep_next - target)
                    motion = "入相位（靠近）" if orb_next < orb else "出相位（松开）"
                    out.append(
                        {
                            "p1": p1["name"],
                            "p2": p2["name"],
                            "aspect": asp_name,
                            "orb": orb,
                            "motion": motion,
                        }
                    )
                    break
    out.sort(key=lambda x: x["orb"])
    return out


def compute_chart(
    date_str: str,
    time_str: str,
    tz_hours: float,
    lat: float | None = None,
    lon: float | None = None,
) -> dict:
    local_dt = datetime.datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
    utc_dt = local_dt - datetime.timedelta(hours=tz_hours)
    utc_next = utc_dt + datetime.timedelta(days=1)

    cusps = calc_placidus_houses(utc_dt, lat, lon) if (lat is not None and lon is not None) else None

    planets: list[dict] = []
    for name, key in PLANET_SPECS:
        l0 = body_lon(key, utc_dt)
        l1 = body_lon(key, utc_next)
        spd = ((l1 - l0 + 180.0) % 360.0) - 180.0
        sign = sign_of(l0)
        item = {
            "name": name,
            "lon": l0,
            "speed": spd,
            "retrograde": spd < 0,
            "sign": sign,
            "dignity": name in SIGN_RULERS[sign],
            "house": house_of(l0, cusps) if cusps else None,
        }
        planets.append(item)

    nn0 = mean_north_node_lon(utc_dt)
    nn1 = mean_north_node_lon(utc_next)
    nn_spd = ((nn1 - nn0 + 180.0) % 360.0) - 180.0
    sn0 = (nn0 + 180.0) % 360.0
    nodes = [
        {
            "name": "北交",
            "lon": nn0,
            "speed": nn_spd,
            "retrograde": nn_spd < 0,
            "sign": sign_of(nn0),
            "dignity": False,
            "house": house_of(nn0, cusps) if cusps else None,
        },
        {
            "name": "南交",
            "lon": sn0,
            "speed": nn_spd,
            "retrograde": nn_spd < 0,
            "sign": sign_of(sn0),
            "dignity": False,
            "house": house_of(sn0, cusps) if cusps else None,
        },
    ]

    aspects = calc_aspects(planets + [nodes[0]])

    elements = {"火": 0, "土": 0, "风": 0, "水": 0}
    modes = {"创始": 0, "固定": 0, "变动": 0}
    for p in planets:
        elements[SIGN_ELEMENT[p["sign"]]] += 1
        modes[SIGN_MODE[p["sign"]]] += 1

    hemispheres = None
    if cusps:
        # 《内在的天空》规则: 日月各 3 点，其余行星各 1 点，>= 9 算侧重
        above = below = east = west = 0
        for p in planets:
            w = 3 if p["name"] in ("太阳", "月亮") else 1
            h = p["house"]
            if h in (7, 8, 9, 10, 11, 12):
                above += w
            else:
                below += w
            if h in (10, 11, 12, 1, 2, 3):
                east += w
            else:
                west += w
        hemispheres = {"上": above, "下": below, "东": east, "西": west}

    return {
        "local_dt": local_dt,
        "utc_dt": utc_dt,
        "tz_hours": tz_hours,
        "lat": lat,
        "lon": lon,
        "cusps": cusps,
        "planets": planets,
        "nodes": nodes,
        "aspects": aspects,
        "elements": elements,
        "modes": modes,
        "hemispheres": hemispheres,
    }


def format_chart(chart: dict, location: str | None = None) -> str:
    lines: list[str] = []
    tz_sign = "+" if chart["tz_hours"] >= 0 else ""
    loc_text = f"  地点: {location}" if location else ""
    coord_text = (
        f" ({chart['lat']:.4f}°N, {chart['lon']:.4f}°E)"
        if chart["lat"] is not None and chart["lon"] is not None
        else " (未提供经纬度，略去四轴与宫位)"
    )
    lines.append(
        f"时间: {chart['local_dt'].strftime('%Y-%m-%d %H:%M')} (UTC{tz_sign}{chart['tz_hours']:g}){loc_text}{coord_text}"
    )

    if chart["cusps"]:
        c = chart["cusps"]
        asc_sign = sign_of(c[0])
        mc_sign = sign_of(c[9])
        lines.append("\n## 四轴")
        lines.append(f"- 上升 (ASC): {fmt_deg(c[0])}（守护: {'、'.join(SIGN_RULERS[asc_sign])}）")
        lines.append(f"- 天顶 (MC) : {fmt_deg(c[9])}（守护: {'、'.join(SIGN_RULERS[mc_sign])}）")
        lines.append(f"- 下降 (DSC): {fmt_deg(c[6])}")
        lines.append(f"- 天底 (IC) : {fmt_deg(c[3])}")

        lines.append("\n## 普拉西德十二宫")
        for i in range(6):
            lines.append(f"  第{i+1:2d}宫 {fmt_deg(c[i]):<12s} | 第{i+7:2d}宫 {fmt_deg(c[i+6])}")

    lines.append("\n## 行星与南北交")
    for p in chart["planets"] + chart["nodes"]:
        h_str = f"第{p['house']:2d}宫" if p["house"] else "宫位未定"
        r_str = " 逆" if p["retrograde"] else " 顺"
        d_str = " [入庙/本守护]" if p["dignity"] else ""
        lines.append(
            f"- {p['name']:<3s}: {fmt_deg(p['lon']):<11s} {h_str}  ({p['speed']:+.3f}°/日{r_str}){d_str}"
        )

    lines.append("\n## 主要相位（合/冲/刑<=8°, 拱<=6°, 六合<=4°）")
    for a in chart["aspects"]:
        lines.append(f"- {a['p1']}{a['aspect']}{a['p2']}  容许度 {a['orb']:.2f}°  {a['motion']}")

    el = chart["elements"]
    md = chart["modes"]
    lines.append("\n## 结构统计（十颗行星）")
    lines.append(f"- 元素: 火 {el['火']}、土 {el['土']}、风 {el['风']}、水 {el['水']}")
    lines.append(f"- 模式: 创始 {md['创始']}、固定 {md['固定']}、变动 {md['变动']}")
    if chart["hemispheres"]:
        hm = chart["hemispheres"]
        lines.append(
            f"- 半球点数（日月各3，余1，>=9侧重）: 上 {hm['上']} / 下 {hm['下']}，东 {hm['东']} / 西 {hm['西']}"
        )

    return "\n".join(lines)


def run(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="西方占星本命盘排盘")
    parser.add_argument("--date", required=True, help="公历日期 YYYY-MM-DD")
    parser.add_argument("--time", required=True, help="当地时间 HH:MM")
    parser.add_argument("--tz", type=float, default=8.0, help="时区偏移小时，默认 8 (北京时间)")
    parser.add_argument("--lat", type=float, help="出生地纬度（北纬正，南纬负）")
    parser.add_argument("--lon", type=float, help="出生地经度（东经正，西经负）")
    parser.add_argument("--location", help="出生地名称，仅用于显示")
    args = parser.parse_args(argv)

    if (args.lat is None) ^ (args.lon is None):
        print("错误: --lat 与 --lon 必须同时提供，或同时省略。", file=sys.stderr)
        return 2

    chart = compute_chart(args.date, args.time, args.tz, args.lat, args.lon)
    print(format_chart(chart, args.location))
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
