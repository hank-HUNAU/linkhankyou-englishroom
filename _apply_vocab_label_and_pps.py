#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""学生端术语统一 + 篇章卡瘦身。

1) 用户可见文案「单元主题词汇」→「单元词汇」（两站首页、Think F 12 个主题词汇页、Think 1 主题词汇页、生成器）。
2) 删除篇章卡说明行 `.pps`（页码 · 中文提示）及其 CSS。
3) SW V 升 2026-12-08.1；离线清单 v 保持不变，不强制重下。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HTMLS = [ROOT / "index.html", ROOT / "tk1" / "index.html"]
THEME_PAGES = sorted((ROOT / "00_主题词汇").glob("词汇诊断_theme_u*.html"))
OTHER_TEXT = [ROOT / "tk1" / "主题词汇.html", ROOT / "_gen_theme.py", ROOT / "_smoke.js"]
SWS = [ROOT / "sw.js", ROOT / "tk1" / "sw.js"]

OLD = "单元主题词汇"
NEW = "单元词汇"
PPS_CSS = "#shelfRoot .pg .pps{margin-top:3px;font-size:11.5px;font-weight:700;color:#94a3b8}\n"
PPS_JS = "      + '<div class=\"pps\">'+p.p+' · '+esc(p.intro)+'</div>'\n"


def patch_text(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    n = text.count(OLD)
    if n:
        text = text.replace(OLD, NEW)
    path.write_text(text, encoding="utf-8")
    print(f"[text] {path.relative_to(ROOT)}: {n} 处")


def patch_main(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    n = text.count(OLD)
    text = text.replace(OLD, NEW)
    assert text.count(PPS_CSS) == 1, f"{path}: .pps CSS 锚点异常"
    text = text.replace(PPS_CSS, "", 1)
    assert text.count(PPS_JS) == 1, f"{path}: .pps JS 锚点异常"
    text = text.replace(PPS_JS, "", 1)
    path.write_text(text, encoding="utf-8")
    print(f"[main] {path.relative_to(ROOT)}: 术语 {n} 处，删 .pps 渲染+CSS")


def patch_sw(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    if "const V = '2026-12-08.1';" in text:
        print(f"[skip] {path.relative_to(ROOT)} 已升级")
        return
    assert text.count("const V = '2026-12-05.4';") == 1, f"{path}: SW 版本锚点异常"
    text = text.replace("const V = '2026-12-05.4';", "const V = '2026-12-08.1';", 1)
    path.write_text(text, encoding="utf-8")
    print(f"[sw] {path.relative_to(ROOT)} → 2026-12-08.1")


if __name__ == "__main__":
    for p in HTMLS:
        patch_main(p)
    for p in THEME_PAGES:
        patch_text(p)
    for p in OTHER_TEXT:
        patch_text(p)
    for p in SWS:
        patch_sw(p)
