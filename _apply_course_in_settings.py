#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把教材切换从顶部胶囊迁到设置抽屉，并让离线包跨教材保留新外壳。

一次性补丁：可重复运行（已应用时自动跳过）。
涉及：index.html / tk1/index.html / sw.js / tk1/sw.js
离线清单版本保持不变（内容文件未变），只升级 SW 版本让外壳刷新。
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
HTMLS = [ROOT / "index.html", ROOT / "tk1" / "index.html"]
SWS = [ROOT / "sw.js", ROOT / "tk1" / "sw.js"]

HEAD_NEW = """(function(){
  var COURSES={thinkf:{label:'Think F',color:'#10B981'},think1:{label:'Think 1',color:'#7C3AED'}};
  var CKEY='think_current_course';
  var path=(location.pathname||'').toLowerCase();
  var here=path.indexOf('/tk1/')>=0?'think1':'thinkf';
  function getSaved(){ try{ var v=localStorage.getItem(CKEY); return v==='thinkf'||v==='think1'?v:null; }catch(e){ return null; } }
  function setSaved(c){ try{ localStorage.setItem(CKEY,c); }catch(e){} }
  var q=(location.search||'').match(/[?&]course=(thinkf|think1)(?:[&#]|$)/);
  var want=q?q[1]:null;
  if(!want){
    want=getSaved()||'thinkf';
    try{ history.replaceState(null,'',location.pathname+'?course='+want+location.hash); }catch(e){}
  }
  setSaved(want);
  if(want!==here){
    var target=want==='think1'?'tk1/index.html':'index.html';
    if(here==='think1'&&want==='thinkf') target='../index.html';
    location.replace(target+'?course='+want);
    return;
  }
  function go(c){
    if(c===here) return;
    setSaved(c);
    var base;
    if(c==='think1') base=(here==='think1'?'index.html':'tk1/index.html');
    else base=(here==='think1'?'../index.html':'index.html');
    location.href=base+'?course='+c;
  }
  window.thinkGoCourse=go;
})();"""

COURSE_CSS = """#shelfRoot .set-course-row{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:11px}
#shelfRoot .set-course-row button{appearance:none;border:1.5px solid #e2e8f0;background:#fff;border-radius:12px;
  min-height:46px;cursor:pointer;font:900 13px var(--font);color:#475569;transition:.18s}
#shelfRoot .set-course-row button:hover{border-color:var(--set-accent);background:var(--set-accent-soft)}
#shelfRoot .set-course-row button.on{border-color:transparent;color:#fff;background:linear-gradient(135deg,var(--set-accent),var(--set-accent-2));
  box-shadow:0 10px 20px -14px var(--set-accent)}
"""

COURSE_HTML = """      <section class="set-sec">
        <div class="set-sec-h">教材</div>
        <div class="set-course-row" role="group" aria-label="切换教材">
          <button type="button" data-course="thinkf" aria-pressed="false">TH!NK F</button>
          <button type="button" data-course="think1" aria-pressed="false">TH!NK 1</button>
        </div>
      </section>
"""

COURSE_JS = """function settingsPaintCourse(){
  var c=(settingsCourse()==='Think 1')?'think1':'thinkf';
  var bs=document.querySelectorAll('.set-course-row [data-course]');
  for(var i=0;i<bs.length;i++){
    var on=bs[i].getAttribute('data-course')===c;
    bs[i].classList.toggle('on',on);
    bs[i].setAttribute('aria-pressed',on?'true':'false');
  }
}
function settingsBindCourse(){
  var bs=document.querySelectorAll('.set-course-row [data-course]');
  for(var i=0;i<bs.length;i++){
    bs[i].addEventListener('click',function(){
      var c=this.getAttribute('data-course');
      var now=(settingsCourse()==='Think 1')?'think1':'thinkf';
      if(c===now) return;
      if(window.thinkGoCourse) window.thinkGoCourse(c);
    });
  }
  settingsPaintCourse();
}
"""

CROSS_JS = """async function olCacheCrossShell(cache){
  /* 离线包只列本书文件；这里额外缓存另一本书的外壳，保证断网也能从设置切教材 */
  var cross=(OL_MANIFEST && OL_MANIFEST.course==='Think 1')
    ? ['../index.html','../manifest.webmanifest','../ui.css','../ui.js','../sw.js']
    : ['tk1/index.html','tk1/manifest.webmanifest','tk1/ui.css','tk1/ui.js','tk1/sw.js'];
  for(var i=0;i<cross.length;i++){
    try{
      if(await cache.match(cross[i],{ignoreSearch:true})) continue;
      var r=await fetch(cross[i],{cache:'no-store',headers:{'x-offline-pack':'1'}});
      if(r && r.ok) await cache.put(cross[i],r);
    }catch(e){}
  }
}
"""


def patch_html(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    if "set-course-row" in text:
        print(f"[skip] {path.relative_to(ROOT)} 已应用")
        return

    # 1) 顶部课程切换器 → 仅保留课程路由与持久化
    pat = re.compile(r"\(function\(\)\{\s*\n\s*var COURSES=.*?\n\}\)\(\);\n</script></head><body>", re.S)
    text, n = pat.subn(HEAD_NEW + "\n</script></head><body>", text, count=1)
    assert n == 1, f"{path}: 顶部课程切换脚本锚点异常"

    # 2) 设置抽屉样式
    anchor = "#shelfRoot .set-sec-h{font-size:14px;font-weight:900;letter-spacing:-.01em;color:#111827}\n"
    assert text.count(anchor) == 1, f"{path}: set-sec-h 样式锚点异常"
    text = text.replace(anchor, anchor + COURSE_CSS, 1)

    # 3) 设置抽屉 DOM：教材分组放在学习者之前
    anchor = '    <div class="set-body">\n      <section class="set-sec">\n        <div class="set-sec-h">学习者</div>'
    assert text.count(anchor) == 1, f"{path}: set-body 锚点异常"
    text = text.replace(anchor, '    <div class="set-body">\n' + COURSE_HTML +
                        '      <section class="set-sec">\n        <div class="set-sec-h">学习者</div>', 1)

    # 4) 撤掉打开设置时隐藏顶部切换器的补丁
    for line in [
        "  var cb=document.querySelector('[aria-label=\"课程切换\"]'); if(cb) cb.style.visibility='hidden';\n",
        "  var cb2=document.querySelector('[aria-label=\"课程切换\"]'); if(cb2) cb2.style.visibility='';\n",
    ]:
        assert text.count(line) == 1, f"{path}: 课程切换隐藏行锚点异常: {line!r}"
        text = text.replace(line, "", 1)

    # 5) 设置 JS：教材按钮状态与点击
    anchor = """function settingsSaveName(){
  var v=setName?setName.value.trim():'';
  if(!v){ settingsToast('请输入姓名', false); if(setName) setName.focus(); return; }
  setStudent(v); refreshWho();
  settingsToast('已保存：'+v, true); toast('姓名已保存');
}
"""
    assert text.count(anchor) == 1, f"{path}: settingsSaveName 锚点异常"
    text = text.replace(anchor, anchor + COURSE_JS, 1)

    anchor = "if($('setNameSave')) $('setNameSave').addEventListener('click', settingsSaveName);\n"
    assert text.count(anchor) == 1, f"{path}: 事件绑定锚点异常"
    text = text.replace(anchor, anchor + "settingsBindCourse();\n", 1)

    # 6) 离线包顺带缓存另一本书的外壳（不改动清单计数）
    anchor = "async function olRemove(){\n"
    assert text.count(anchor) == 1, f"{path}: olRemove 锚点异常"
    text = text.replace(anchor, CROSS_JS + anchor, 1)

    anchor = """  if(!missing.length){
    OL_RUNNING=false;
"""
    assert text.count(anchor) == 1, f"{path}: missing 早退锚点异常"
    text = text.replace(anchor, """  if(!missing.length){
    await olCacheCrossShell(cache);
    OL_RUNNING=false;
""", 1)

    anchor = """  await Promise.all([worker(),worker(),worker(),worker()]);
  OL_RUNNING=false;
"""
    assert text.count(anchor) == 1, f"{path}: worker 完成锚点异常"
    text = text.replace(anchor, """  await Promise.all([worker(),worker(),worker(),worker()]);
  await olCacheCrossShell(cache);
  OL_RUNNING=false;
""", 1)

    path.write_text(text, encoding="utf-8")
    print(f"[done] {path.relative_to(ROOT)}")


def patch_sw(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    if "const V = '2026-12-05.3';" in text:
        print(f"[skip] {path.relative_to(ROOT)} 已升级")
        return
    assert text.count("const V = '2026-12-05.2';") == 1, f"{path}: SW 版本锚点异常"
    text = text.replace("const V = '2026-12-05.2';", "const V = '2026-12-05.3';", 1)

    anchor = """  } catch (_) {
    const hit = await caches.match(req, { ignoreSearch: true });
    if (hit) return hit;
    const shell = await caches.match('./index.html', { ignoreSearch: true });
    if (shell) return shell;
"""
    assert text.count(anchor) == 1, f"{path}: netFirst 回退锚点异常"
    text = text.replace(anchor, """  } catch (_) {
    // 先查外壳/运行时缓存，最后才查整本书离线包，避免旧版首页盖住新版 UI
    let hit = null;
    for (const name of [RUNTIME, SHELL, CONTENT]) {
      const c = await caches.open(name);
      hit = await c.match(req, { ignoreSearch: true });
      if (hit) return hit;
    }
    const shell = await caches.match('./index.html', { ignoreSearch: true });
    if (shell) return shell;
""", 1)
    path.write_text(text, encoding="utf-8")
    print(f"[done] {path.relative_to(ROOT)}")


if __name__ == "__main__":
    for p in HTMLS:
        patch_html(p)
    for p in SWS:
        patch_sw(p)
