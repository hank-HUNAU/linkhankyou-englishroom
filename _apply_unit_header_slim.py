#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""单元页瘦身：返回书架改书架图标；删除大字号 Unit 标题栏，主题移入面包屑。

一次性补丁：可重复运行（已应用时自动跳过）。
涉及 index.html / tk1/index.html / sw.js / tk1/sw.js
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HTMLS = [ROOT / "index.html", ROOT / "tk1" / "index.html"]
SWS = [ROOT / "sw.js", ROOT / "tk1" / "sw.js"]

SHELF_SVG = ('<svg class="ico sm" viewBox="0 0 24 24" aria-hidden="true">'
             '<path d="M4 5h5v14H4z"/><path d="M12 8h8v11h-8z"/><path d="M3 21h18"/>'
             '</svg>')

OLD_CRUMB = ('      <div class="crumb"><button id="unitBack">'
             '<svg class="ico sm"><use href="#i-left"/></svg> 书架</button>'
             '<span>/</span><span id="unitCrumb"></span></div>\n'
             '      <div class="unit-head">\n'
             '        <div class="unit-title">\n'
             '          <span class="unit-num" id="unitNum"></span>\n'
             '          <span class="unit-name" id="unitName"></span>\n'
             '        </div>\n'
             '        <span class="unit-sub" id="unitSub"></span>\n'
             '      </div>\n')

NEW_CRUMB = ('      <div class="crumb"><button id="unitBack">'
             + SHELF_SVG + ' 书架</button>'
             '<span>/</span><span id="unitCrumb"></span>'
             '<span class="crumb-sub" id="unitSub"></span></div>\n')

OLD_CSS = """#shelfRoot .unit-head{display:flex;align-items:flex-end;justify-content:space-between;gap:18px;flex-wrap:wrap;padding:6px 0 18px}
#shelfRoot .unit-title{display:flex;align-items:baseline;gap:16px;flex-wrap:wrap}
#shelfRoot .unit-num{font-weight:900;font-size:30px;line-height:1;letter-spacing:-.04em;background:linear-gradient(135deg,#312e81,#7C3AED);-webkit-background-clip:text;background-clip:text;color:transparent}
#shelfRoot .unit-name{font-weight:900;font-size:clamp(22px,3vw,30px);letter-spacing:-.02em;color:#1d1d1f}
#shelfRoot .unit-sub{font-size:13px;font-weight:700;color:#64748b}
"""
NEW_CSS = """#shelfRoot .crumb-sub{margin-left:9px;padding-left:9px;border-left:1px solid rgba(100,116,139,.3);font-size:11.5px;font-weight:700;color:#94a3b8}
"""

OLD_JS = """  $('unitNum').textContent = 'Unit ' + u.n;
  $('unitName').textContent = u.title;
  $('unitSub').textContent = u.sub;
"""
NEW_JS = """  $('unitSub').textContent = u.sub;
"""


def patch_html(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    if "crumb-sub" in text:
        print(f"[skip] {path.relative_to(ROOT)} 已应用")
        return

    assert text.count(OLD_CRUMB) == 1, f"{path}: 面包屑/标题栏锚点异常"
    text = text.replace(OLD_CRUMB, NEW_CRUMB, 1)

    assert text.count(OLD_CSS) == 1, f"{path}: 单元标题 CSS 锚点异常"
    text = text.replace(OLD_CSS, NEW_CSS, 1)

    assert text.count(OLD_JS) == 1, f"{path}: openUnit 赋值锚点异常"
    text = text.replace(OLD_JS, NEW_JS, 1)

    path.write_text(text, encoding="utf-8")
    print(f"[done] {path.relative_to(ROOT)}")


def patch_sw(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    if "const V = '2026-12-05.4';" in text:
        print(f"[skip] {path.relative_to(ROOT)} 已升级")
        return
    assert text.count("const V = '2026-12-05.3';") == 1, f"{path}: SW 版本锚点异常"
    text = text.replace("const V = '2026-12-05.3';", "const V = '2026-12-05.4';", 1)
    path.write_text(text, encoding="utf-8")
    print(f"[done] {path.relative_to(ROOT)}")


if __name__ == "__main__":
    for p in HTMLS:
        patch_html(p)
    for p in SWS:
        patch_sw(p)
