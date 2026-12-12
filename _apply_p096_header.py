# -*- coding: utf-8 -*-
"""p096 页头改成「Unit 10 · P96　　Sports achievers」同行布局。

用户 2026-12-12 令：把 Sports achievers / Unit 10 · p96 · 24 句 · 5 段
改为 Unit 10 · P96（左） + Sports achievers（右），删除句/段统计。
只改这一页，不改数据、音频与其他页面。
"""
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(ROOT, "篇章页", "读写_096_sportsachievers.html")

OLD_CSS = """.titles{min-width:0;flex:1}
.titles h1{font-size:16.5px;font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.titles .sub{font-size:11.5px;color:var(--ink3);font-family:var(--fnum)}"""

NEW_CSS = """.titles{min-width:0;flex:1;display:flex;align-items:baseline;justify-content:space-between;gap:12px}
.titles h1{font-size:16.5px;font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;flex:1;text-align:right}
.titles .sub{font-size:11.5px;color:var(--ink3);font-family:var(--fnum);flex:none;white-space:nowrap}"""

OLD_HTML = """    <div class="titles">
      <h1 id="tTitle">Sports achievers</h1>
      <div class="sub" id="tSub"></div>
    </div>"""

NEW_HTML = """    <div class="titles">
      <div class="sub" id="tSub"></div>
      <h1 id="tTitle">Sports achievers</h1>
    </div>"""

OLD_JS = """    $('tSub').textContent = B.u + ' · p' + PG + ' · ' + SEGS.length + ' 句 · ' + PARA.length + ' 段';"""
NEW_JS = """    $('tSub').textContent = B.u + ' · P' + PG;"""

with open(PAGE, encoding="utf-8") as f:
    s = f.read()

for old, new, label in ((OLD_CSS, NEW_CSS, "css"),
                        (OLD_HTML, NEW_HTML, "html"),
                        (OLD_JS, NEW_JS, "js")):
    if old not in s:
        raise SystemExit("未找到 %s 原文，终止（可能已打过补丁）" % label)
    s = s.replace(old, new, 1)

with open(PAGE, "w", encoding="utf-8", newline="\r\n") as f:
    f.write(s)

print("OK", os.path.relpath(PAGE, ROOT))
