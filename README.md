# Divination & Astrology Agent Skills

[![Tests](https://github.com/runikolianmabu/divination-astrology-skills/actions/workflows/test.yml/badge.svg)](https://github.com/runikolianmabu/divination-astrology-skills/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

一组面向 AI 编程/对话代理（Cursor、Antigravity、Claude Code、Codex 等）的开放 Agent Skills，严格依照指定典籍与著作的程序和边界来排盘与读盘，**不编造原书未写明的断语，不把命盘或星盘当作事实判决**。

## 包含的 Skills

| Skill | 目录 | 依据书目 | 说明 |
| :--- | :--- | :--- | :--- |
| **`tianji-dao`** | [`skills/tianji-dao/`](skills/tianji-dao/SKILL.md) | 《天机道》（天纪系列，20100907 非打印第一版） | 易经推命排盘（含 Python 脚本 `tianji_pan.py`）、铁版神数、皇极经世、紫微斗数排盘步骤与五宫五星占验索引。 |
| **`western-astrology`** | [`skills/western-astrology/`](skills/western-astrology/SKILL.md) | 《内在的天空》（斯蒂芬·弗里斯特）、《当代占星研究》（苏·汤普金斯） | 本命盘标准读法与排盘脚本 `astro_chart.py`：十颗行星黄经、普拉西德十二宫、四轴、主要相位（含入/出相位）、元素/模式/半球点数及南北交。 |

## 目录结构

```text
.
├── .github/
│   └── workflows/
│       └── test.yml
├── skills/
│   ├── tianji-dao/
│   │   ├── SKILL.md
│   │   ├── reference.md
│   │   └── scripts/
│   │       └── tianji_pan.py
│   └── western-astrology/
│       ├── SKILL.md
│       ├── reference.md
│       └── scripts/
│           └── astro_chart.py
├── tests/
│   ├── test_tianji_pan.py
│   └── test_astro_chart.py
├── requirements.txt
├── CONTRIBUTING.md
├── LICENSE
├── .gitattributes
├── .gitignore
└── README.md
```

## 安装使用

### 方式一：通过 Skills CLI 安装（推荐）

```bash
npx skills add runikolianmabu/divination-astrology-skills
```

### 方式二：手动复制到本地 Agent 目录

根据你使用的客户端，将 `skills/` 下的对应文件夹复制到工作区或全局技能目录：

- **Cursor**：`.cursor/skills/`（项目级）或 `~/.cursor/skills/`（全局）
- **Antigravity / Codex / 通用 Agent**：`.agents/skills/`（项目级）或 `~/.agents/skills/`（全局）
- **Claude Code**：`.claude/skills/`（项目级）或 `~/.claude/skills/`（全局）

## `tianji-dao` 排盘脚本用法

脚本无第三方依赖，只需 Python 3.9+。四柱须按书中分界预先排好（立春换年、取节不取气、子时换日）。

```bash
python skills/tianji-dao/scripts/tianji_pan.py \
  --year 己酉 --month 戊辰 --day 戊寅 --hour 甲寅 \
  --gender 男 --birth-year 1969 --ling 阳
```

参数说明：
- `--year` `--month` `--day` `--hour`：四柱干支
- `--gender`：`男` 或 `女`
- `--birth-year`：西元出生年（用于定上/中/下元）
- `--ling`：`阳`（冬至后至夏至前）或 `阴`（夏至后至冬至前），遇乾为天、坤为地时必填

<details>
<summary>查看上述命令的示例输出</summary>

```text
四柱 己酉 戊辰 戊寅 甲寅  男命
天数合计 31 → 6 → 乾
地数合计 36 → 6 → 乾
元 中元  阴男/阳女, 地数在上
先天卦 乾为天  初至上 阳阳阳阳阳阳  元堂第3爻
后天卦 泽天夬  初至上 阳阳阳阳阳阴  元堂第6爻
先天世爻第6爻 应爻第3爻
先天大运
  第3爻 阳九 1–9岁
  第4爻 阳九 10–18岁
  第5爻 阳九 19–27岁
  第6爻 阳九 28–36岁
  第1爻 阳九 37–45岁
  第2爻 阳九 46–54岁
后天大运
  第6爻 阴六 55–60岁
  第1爻 阳九 61–69岁
  第2爻 阳九 70–78岁
  第3爻 阳九 79–87岁
  第4爻 阳九 88–96岁
  第5爻 阳九 97–105岁
```

</details>

## `western-astrology` 排盘脚本用法

需先安装 `astropy`（`pip install -r requirements.txt`），随后离线运行：

```bash
python skills/western-astrology/scripts/astro_chart.py \
  --date 2000-01-01 --time 12:00 --tz 8 \
  --lat 39.9042 --lon 116.4074 --location "北京"
```

缺少 `--lat` / `--lon` 时，脚本会按 `SKILL.md` 边界自动略去四轴与宫位。

## 对话触发示例

安装完成后，在 Cursor / Antigravity / Claude Code 等客户端中直接提问即可自动触发对应 Skill：

- **易经推命（`tianji-dao`）**：
  > “帮我按《天机道》排一下盘：四柱己酉、戊辰、戊寅、甲寅，男命，1969 年生，阳令。”
  > Agent 会调用 `tianji_pan.py` 计算先天卦、元堂、后天卦、世应与大运，按「盘 → 按书能说的 → 书里没有写死的 → 限度」输出，不编造录像带断语或铁版条文。
- **西方占星（`western-astrology`）**：
  > “帮我看看本命盘：2000-01-01 12:00，北京（东八区）。”
  > Agent 会调用 `astro_chart.py` 精确计算行星黄经、四轴、普拉西德宫位、主要相位与元素/模式/半球点数，按「盘 → 一句 → 现在能说的 → 还不能说的 → 限度」输出，不把星盘写成宿命论判决。

## 运行测试

单元测试覆盖《天机道》书中可复核算例，以及西方占星脚本以 JPL DE421 视位置为基准的精度校验与普拉西德宫头检验：

```bash
python -m unittest discover -s tests -v
```

## 参与贡献

欢迎提交 Issue 或 PR，请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md)（特别是版权与原书边界红线）。

## 版权与免责声明

1. **版权说明**：本仓库仅收录自编的规则索引、提示词指令与排盘计算代码，**不包含**任何受版权保护的原书 PDF 或扫描件。
2. **使用边界**：排盘与解盘属于传统术数及占星符号体系的文本推演，**不构成对现实事件的预测、投资建议或医疗诊断**。健康与医疗问题请咨询专业医生。
