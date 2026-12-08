#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给词汇诊断页加「返回单元页」入口，并让主站按 hash 滚到对应模块。

- 单元词汇诊断页 → ../index.html?unit=N#vwEntry（Think 1 带 course=think1）
- 篇章词汇诊断页 → ../index.html?unit=N#pgGrid
- 同步修 Think 1 主题词汇页原有 history.back 返回逻辑
- SW V 升 2026-12-08.2；离线清单 v 保持 .2
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CSS_ANCHOR = "/* ── 顶栏 ─────────────── */\n"
CSS_ADD = """/* 返回单元页（诊断页统一入口） */
.back-row{display:flex;align-items:center;margin:0 0 -2px}
.back-home{appearance:none;display:inline-flex;align-items:center;gap:6px;padding:6px 11px;
  border:1px solid rgba(124,58,237,.22);border-radius:999px;background:rgba(124,58,237,.08);
  color:#7C3AED;font-family:inherit;font-size:11.5px;font-weight:800;line-height:1.2;cursor:pointer;
  transition:all .18s ease}
.back-home:hover{background:rgba(124,58,237,.14);border-color:rgba(124,58,237,.42);transform:translateY(-1px)}
.back-home svg{flex:none}
"""
HTML_ANCHOR = '  <div class="top-row">\n'
HTML_ADD = """  <div class="back-row" data-vocab-back="1">
    <button class="back-home" id="backBtn" type="button" title="返回单元词汇 / 篇章学习">
      <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 12H5"/><path d="M12 19l-7-7 7-7"/></svg><span>返回单元页</span>
    </button>
  </div>
"""
JS_ADD = r"""<script data-vocab-back-js>
(function(){
  var b=document.getElementById('backBtn');
  if(!b) return;
  var p=location.pathname||'';
  var tm=p.match(/theme_u(\d+)\.html$/);
  var pm=p.match(/_u(\d+)_p0*(\d+)_/);
  var u=tm?tm[1]:(pm?pm[1]:'1');
  var hash=tm?'#vwEntry':'#pgGrid';
  var base=p.indexOf('tk1/')>=0?'../index.html?course=think1&unit=':'../index.html?course=thinkf&unit=';
  b.addEventListener('click',function(){ location.href=base+u+hash; });
})();
</script>
"""
HASH_JS = """      /* data-hash-scroll: 从诊断页返回时滚到对应模块 */
      var h=location.hash;
      if(h && h.length>1){
        try{
          var el=document.querySelector(h);
          if(el) setTimeout(function(){ el.scrollIntoView({block:'start'}); },80);
        }catch(e){}
      }
"""
HASH_ANCHOR = "      openUnit(um[1]);\n"


def patch_page(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    if "data-vocab-back" in text:
        print(f"[skip] {path.relative_to(ROOT)}")
        return
    assert text.count(CSS_ANCHOR) == 1, f"{path}: CSS 锚点异常"
    assert text.count(HTML_ANCHOR) >= 1, f"{path}: top-row 锚点异常"
    text = text.replace(CSS_ANCHOR, CSS_ANCHOR + CSS_ADD, 1)
    text = text.replace(HTML_ANCHOR, HTML_ADD + HTML_ANCHOR, 1)
    pos = text.rfind("</body>")
    assert pos > 0, f"{path}: </body> 锚点异常"
    text = text[:pos] + JS_ADD + text[pos:]
    path.write_text(text, encoding="utf-8")
    print(f"[done] {path.relative_to(ROOT)}")


def patch_tk1_theme(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    if "data-vocab-back" in text:
        print(f"[skip] {path.relative_to(ROOT)}")
        return
    text = text.replace('<button class="back" id="backBtn" type="button">← 返回</button>',
                        '<button class="back" id="backBtn" type="button" data-vocab-back="1">← 返回单元页</button>', 1)
    old = """/* 返回：能回退就回退（保留原书架/单元视图），否则回 Think 1 书架 */
document.getElementById('backBtn').addEventListener('click', function(){
  if(history.length > 1){ history.back(); }
  else { location.href = 'index.html?course=think1'; }
});
"""
    new = """/* 返回单元页：直接定位到「单元词汇」模块，避免新标签页 history.back 回空白 */
document.getElementById('backBtn').addEventListener('click', function(){
  location.href = 'index.html?course=think1&unit=' + encodeURIComponent(u.n) + '#vwEntry';
});
"""
    assert text.count(old) == 1, f"{path}: Think 1 主题页返回逻辑锚点异常"
    text = text.replace(old, new, 1)
    path.write_text(text, encoding="utf-8")
    print(f"[done] {path.relative_to(ROOT)}")


def patch_site(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    if "data-hash-scroll" in text:
        print(f"[skip] {path.relative_to(ROOT)}")
        return
    assert text.count(HASH_ANCHOR) == 1, f"{path}: openUnit 锚点异常"
    text = text.replace(HASH_ANCHOR, HASH_ANCHOR + HASH_JS, 1)
    path.write_text(text, encoding="utf-8")
    print(f"[done] {path.relative_to(ROOT)}")


def patch_sw(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    if "const V = '2026-12-08.2';" in text:
        print(f"[skip] {path.relative_to(ROOT)}")
        return
    assert text.count("const V = '2026-12-08.1';") == 1, f"{path}: SW 版本锚点异常"
    text = text.replace("const V = '2026-12-08.1';", "const V = '2026-12-08.2';", 1)
    path.write_text(text, encoding="utf-8")
    print(f"[done] {path.relative_to(ROOT)}")


if __name__ == "__main__":
    targets = [ROOT / "词汇诊断" / "_模板_词汇诊断页.html"]
    targets += sorted((ROOT / "词汇诊断").glob("词汇诊断_u*_p*.html"))
    targets += sorted((ROOT / "00_主题词汇").glob("词汇诊断_theme_u*.html"))
    targets += sorted((ROOT / "tk1" / "词汇诊断").glob("词汇诊断_u*_p*.html"))
    archive_tpl = ROOT / "课程资产" / "课程资源汇总" / "词汇" / "_模板_词汇诊断页.html"
    if archive_tpl.exists():
        targets.append(archive_tpl)
    for p in targets:
        patch_page(p)
    patch_tk1_theme(ROOT / "tk1" / "主题词汇.html")
    for p in [ROOT / "index.html", ROOT / "tk1" / "index.html"]:
        patch_site(p)
    for p in [ROOT / "sw.js", ROOT / "tk1" / "sw.js"]:
        patch_sw(p)
