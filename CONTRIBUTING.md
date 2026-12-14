# 贡献指南

欢迎通过 Issue 或 Pull Request 完善已有 Skill、补充新的典籍 Skill 或修正算法与算例。

## 核心红线

1. **严禁上传受版权保护的书籍或扫描件**：不得提交任何原书 PDF、EPUB、图片扫描件或大段原文摘录；本仓库只收录自编的规则索引、提示词指令与排盘脚本。
2. **严守原书边界**：所有规则、表项与解盘顺序必须注明所依据的典籍与版本；原书未写明或明确指出不在正文中的断语、条文、口诀，一律不自行补造。
3. **单一数据源**：`skills/` 目录是仓库内唯一维护源，不要提交 `.agents/`、`.cursor/`、`.claude/` 等本地客户端同步目录。

## 提交代码与新增 Skill 要求

- **目录规范**：每个 Skill 置于 `skills/<skill-name>/` 下，至少包含符合 Agent Skills 规范的 `SKILL.md`（带 `name` 与 `description` frontmatter）。
- **可复核测试**：修改或新增排盘脚本时，请在 `tests/` 中补充可复核的单元测试算例，并确保本地通过：
  ```bash
  python -m unittest discover -s tests -v
  ```
- **编码与换行**：统一使用 UTF-8 编码与 `LF` 换行符。
