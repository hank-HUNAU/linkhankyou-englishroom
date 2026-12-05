# -*- coding: utf-8 -*-
"""给 Think F / Think 1 主站加左上角设置区：统计、课本数据下载、姓名输入。

设计：左侧抽屉，不打断书架；Think F 用绿色强调，Think 1 用紫色强调。
只改两站 index.html 的页头、CSS 与主脚本；不动课程数据与篇章页。
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent
FILES = [
    {"path": ROOT / "index.html", "accent": "#10B981", "accent2": "#34D399",
     "soft": "rgba(16,185,129,.10)", "course": "Think F", "guest": False},
    {"path": ROOT / "tk1/index.html", "accent": "#7C3AED", "accent2": "#A78BFA",
     "soft": "rgba(124,58,237,.10)", "course": "Think 1", "guest": True},
]
MARK_CSS = "/* ==SETTINGS-CSS== */"
MARK_JS = "/* ==SETTINGS-JS== */"
MARK_PANEL = "<!-- ==SETTINGS-PANEL== -->"

CSS = r"""
/* ==SETTINGS-CSS== */
#shelfRoot{--set-accent:__ACCENT__;--set-accent-2:__ACCENT2__;--set-accent-soft:__SOFT__}
#shelfRoot .hd-left{display:flex;align-items:center;gap:18px;min-width:0;flex-wrap:wrap}
#shelfRoot .settings-trigger{appearance:none;display:inline-flex;align-items:center;gap:7px;
  border:1.5px solid color-mix(in srgb,var(--set-accent) 28%,transparent);
  background:rgba(255,255,255,.82);color:var(--set-accent);font-family:inherit;font-size:13px;font-weight:900;
  padding:9px 14px;border-radius:999px;cursor:pointer;backdrop-filter:blur(10px);
  box-shadow:0 8px 20px -16px rgba(30,27,75,.45);transition:transform .22s,box-shadow .22s,border-color .22s,background .22s}
#shelfRoot .settings-trigger:hover{transform:translateY(-1px);background:#fff;border-color:var(--set-accent);
  box-shadow:0 14px 28px -16px color-mix(in srgb,var(--set-accent) 70%,transparent)}
#shelfRoot .settings-trigger svg{width:17px;height:17px;display:block}
#shelfRoot .settings-scrim{position:fixed;inset:0;z-index:1500;background:rgba(15,23,42,.24);
  backdrop-filter:blur(2px);opacity:0;pointer-events:none;transition:opacity .24s ease}
#shelfRoot .settings-scrim.on{opacity:1;pointer-events:auto}
#shelfRoot .settings-panel{position:fixed;top:0;left:0;bottom:0;z-index:1600;width:min(430px,94vw);
  display:flex;flex-direction:column;background:rgba(255,255,255,.965);backdrop-filter:blur(28px);
  border-right:1px solid rgba(255,255,255,.8);box-shadow:22px 0 70px -34px rgba(15,23,42,.5);
  transform:translateX(-104%);transition:transform .32s cubic-bezier(.22,1,.36,1);color:#1e293b}
#shelfRoot .settings-panel.on{transform:none}
#shelfRoot .set-head{display:flex;align-items:flex-start;justify-content:space-between;gap:14px;
  padding:24px 22px 17px;border-bottom:1px solid rgba(60,60,67,.08)}
#shelfRoot .set-kicker{font-size:10px;font-weight:900;letter-spacing:.18em;color:var(--set-accent);text-transform:uppercase}
#shelfRoot .set-title{margin-top:3px;font-size:27px;font-weight:900;letter-spacing:-.045em;color:#111827}
#shelfRoot .set-close{appearance:none;border:none;width:34px;height:34px;border-radius:50%;background:#f1f5f9;
  color:#64748b;font-size:22px;line-height:1;cursor:pointer;display:grid;place-items:center;transition:.18s}
#shelfRoot .set-close:hover{background:#e2e8f0;color:#0f172a}
#shelfRoot .set-body{flex:1;overflow-y:auto;padding:16px 18px 8px}
#shelfRoot .set-sec{background:#fff;border:1px solid rgba(60,60,67,.09);border-radius:18px;padding:16px;margin-bottom:13px;
  box-shadow:0 10px 26px -24px rgba(15,23,42,.4)}
#shelfRoot .set-sec-h{font-size:14px;font-weight:900;letter-spacing:-.01em;color:#111827}
#shelfRoot .set-sec-p{margin-top:4px;font-size:11.5px;font-weight:600;color:#64748b;line-height:1.65}
#shelfRoot .set-name-row{display:flex;gap:8px;margin-top:11px}
#shelfRoot .set-name-row input{flex:1;min-width:0;height:42px;border:1.5px solid #e2e8f0;border-radius:12px;
  padding:0 12px;font:800 15px/1.2 var(--font);color:#0f172a;background:#f8fafc;outline:none;transition:.18s}
#shelfRoot .set-name-row input:focus{background:#fff;border-color:var(--set-accent);
  box-shadow:0 0 0 4px var(--set-accent-soft)}
#shelfRoot .set-name-row button{appearance:none;border:none;border-radius:12px;padding:0 17px;min-height:42px;
  background:linear-gradient(135deg,var(--set-accent),var(--set-accent-2));color:#fff;font:900 13px var(--font);
  cursor:pointer;box-shadow:0 8px 16px -12px var(--set-accent);transition:.18s}
#shelfRoot .set-name-row button:hover{transform:translateY(-1px);filter:saturate(1.08)}
#shelfRoot .set-hint{min-height:15px;margin-top:6px;font-size:11px;font-weight:700;color:#64748b}
#shelfRoot .set-hint.ok{color:#15803d}
#shelfRoot .set-stats{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:11px}
#shelfRoot .set-stat{padding:11px 12px;border-radius:13px;background:linear-gradient(150deg,var(--set-accent-soft),rgba(255,255,255,.8));
  border:1px solid color-mix(in srgb,var(--set-accent) 13%,transparent)}
#shelfRoot .set-stat b{display:block;font-size:23px;line-height:1.1;font-weight:900;letter-spacing:-.04em;color:var(--set-accent)}
#shelfRoot .set-stat span{display:block;margin-top:3px;font-size:10.5px;font-weight:800;color:#475569}
#shelfRoot .set-stat em{display:block;margin-top:2px;font-size:10px;font-weight:700;font-style:normal;color:#94a3b8}
#shelfRoot .set-progress{height:8px;border-radius:999px;background:#eef2f7;overflow:hidden;margin-top:12px}
#shelfRoot .set-progress i{display:block;height:100%;width:0;border-radius:999px;
  background:linear-gradient(90deg,var(--set-accent-2),var(--set-accent));transition:width .55s ease}
#shelfRoot .set-progress-label{display:flex;justify-content:space-between;margin-top:6px;font-size:10.5px;font-weight:800;color:#64748b}
#shelfRoot .set-progress-label b{color:var(--set-accent)}
#shelfRoot .set-select-label{display:block;margin-top:11px;font-size:11px;font-weight:800;color:#64748b}
#shelfRoot .set-select-label select{display:block;width:100%;height:40px;margin-top:5px;border:1.5px solid #e2e8f0;
  border-radius:11px;background:#f8fafc;padding:0 10px;font:800 12.5px var(--font);color:#0f172a;outline:none}
#shelfRoot .set-select-label select:focus{border-color:var(--set-accent);box-shadow:0 0 0 4px var(--set-accent-soft);background:#fff}
#shelfRoot .set-dl-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:10px}
#shelfRoot .set-dl{appearance:none;border:1.5px solid color-mix(in srgb,var(--set-accent) 22%,transparent);
  background:#fff;color:#334155;border-radius:12px;padding:10px 11px;text-align:left;cursor:pointer;
  font:800 12px/1.35 var(--font);transition:.18s}
#shelfRoot .set-dl:hover{border-color:var(--set-accent);background:var(--set-accent-soft);transform:translateY(-1px)}
#shelfRoot .set-dl.primary{background:linear-gradient(135deg,var(--set-accent),var(--set-accent-2));color:#fff;border-color:transparent;
  box-shadow:0 10px 20px -14px var(--set-accent)}
#shelfRoot .set-dl small{display:block;margin-top:3px;font-size:9.5px;font-weight:800;opacity:.68}
#shelfRoot .set-foot{padding:11px 20px 17px;font-size:10px;font-weight:700;color:#94a3b8;text-align:center;border-top:1px solid rgba(60,60,67,.06)}
@media (max-width:560px){
  #shelfRoot .settings-trigger span{display:none}
  #shelfRoot .settings-trigger{padding:9px 10px}
  #shelfRoot .hd-left{gap:12px}
  #shelfRoot .settings-panel{width:100vw}
}
"""

BUTTON = """<button class="settings-trigger" id="setBtn" type="button" aria-haspopup="dialog" aria-expanded="false" aria-controls="settingsPanel" title="设置">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="3.2"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06A1.65 1.65 0 0 0 15 19.4a1.65 1.65 0 0 0-1 .6 1.65 1.65 0 0 0-.4 1.1V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.6 15a1.65 1.65 0 0 0-.6-1 1.65 1.65 0 0 0-1.1-.4H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.6c.38-.1.73-.36 1-.6.3-.3.4-.7.4-1.1V3a2 2 0 1 1 4 0v.09c0 .4.1.8.4 1.1.27.24.62.5 1 .6a1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9c.1.38.36.73.6 1 .3.3.7.4 1.1.4H21a2 2 0 1 1 0 4h-.09c-.4 0-.8.1-1.1.4-.24.27-.5.62-.6 1z"/></svg>
            <span>设置</span>
          </button>
          """

PANEL = r"""  <!-- ==SETTINGS-PANEL== -->
  <div class="settings-scrim" id="settingsScrim"></div>
  <aside class="settings-panel" id="settingsPanel" role="dialog" aria-modal="true" aria-hidden="true" aria-labelledby="setTitle">
    <div class="set-head">
      <div><div class="set-kicker">__COURSE__ · LEARNING CENTER</div><div class="set-title" id="setTitle">设置</div></div>
      <button class="set-close" id="setClose" type="button" aria-label="关闭设置">×</button>
    </div>
    <div class="set-body">
      <section class="set-sec">
        <div class="set-sec-h">学习者</div>
        <p class="set-sec-p">姓名只保存在本机浏览器，用于记录预习 / 复习进度。</p>
        <div class="set-name-row"><input id="setName" type="text" maxlength="12" placeholder="输入姓名" autocomplete="off"><button id="setNameSave" type="button">保存</button></div>
        <div class="set-hint" id="setNameMsg"></div>
      </section>
      <section class="set-sec">
        <div class="set-sec-h">学习统计</div>
        <p class="set-sec-p">按本机已完成的篇章听读与词汇掌握情况统计。</p>
        <div class="set-stats">
          <div class="set-stat"><b id="stDone">0</b><span>已完成篇章</span><em id="stDoneSub">/ 0</em></div>
          <div class="set-stat"><b id="stUnits">0</b><span>已完成单元</span><em id="stUnitsSub">/ 0</em></div>
          <div class="set-stat"><b id="stVocab">0</b><span>词汇掌握</span><em id="stVocabSub">/ 0</em></div>
          <div class="set-stat"><b id="stPct">0%</b><span>总进度</span><em>篇章听读</em></div>
        </div>
        <div class="set-progress"><i id="stBar"></i></div>
        <div class="set-progress-label"><span>学习进度</span><b id="stPct2">0%</b></div>
      </section>
      <section class="set-sec">
        <div class="set-sec-h">课本数据下载</div>
        <p class="set-sec-p">导出 JSON：课程目录、时间轴、课文分段与可用译文；音频不包含在内。</p>
        <label class="set-select-label">选择单元<select id="setUnit"></select></label>
        <div class="set-dl-grid">
          <button class="set-dl primary" id="dlUnit" type="button">本单元数据<small>目录 + 时间轴 + 译文</small></button>
          <button class="set-dl" id="dlBook" type="button">全书目录<small>12 单元结构 + 时间轴</small></button>
          <button class="set-dl" id="dlQuiz" type="button">题库 JSON<small>Think 1 全量题库</small></button>
          <button class="set-dl" id="dlCatalog" type="button">课程目录<small>catalog.json（Think 1）</small></button>
        </div>
        <div class="set-hint" id="dlMsg"></div>
      </section>
    </div>
    <div class="set-foot">进度保存在本机浏览器 · 换设备不自动同步</div>
  </aside>
"""

JS = r"""/* ==SETTINGS-JS== */
var setBtn=$('setBtn'), setPanel=$('settingsPanel'), setScrim=$('settingsScrim'), setClose=$('setClose');
var setUnit=$('setUnit'), setName=$('setName');
function setPad3(n){ n=String(n); return n.length>=3?n:('000'+n).slice(-3); }
function settingsCourse(){ return '__COURSE__'; }
function settingsToast(msg, ok){
  var el=$('setNameMsg'); if(el){ el.textContent=msg||''; el.className='set-hint'+(ok?' ok':''); }
}
function settingsFlash(msg, ok){
  var el=$('dlMsg'); if(el){ el.textContent=msg||''; el.className='set-hint'+(ok?' ok':''); }
}
function settingsUnits(){
  if(!setUnit) return;
  setUnit.innerHTML=UNITS.map(function(u){ return '<option value="'+esc(u.key)+'">U'+u.n+' · '+esc(u.title)+'</option>'; }).join('');
}
function settingsStats(){
  var all=[], done=0, unitsDone=0, vt=0, vd=0;
  UNITS.forEach(function(u){
    var list=PASSAGES[u.key]||[], ok=!!list.length;
    list.forEach(function(p){
      all.push(p);
      var sp=stageProg(pgOfKey(p.key));
      if(sp.listen) done++; else ok=false;
      var vp=vocabProgress(p.key);
      if(vp.has){ vt+=vp.total; vd+=vp.done; }
    });
    if(ok) unitsDone++;
  });
  var total=all.length, pct=total?Math.round(done/total*100):0;
  var map={'stDone':done,'stDoneSub':'/ '+total,'stUnits':unitsDone,'stUnitsSub':'/ '+UNITS.length,
           'stVocab':vd,'stVocabSub':'/ '+vt,'stPct':pct+'%','stPct2':pct+'%'};
  Object.keys(map).forEach(function(id){ var el=$(id); if(el) el.textContent=map[id]; });
  var bar=$('stBar'); if(bar) bar.style.width=pct+'%';
}
function settingsOpen(){
  if(!setPanel) return;
  setPanel.classList.add('on'); setScrim.classList.add('on');
  setPanel.setAttribute('aria-hidden','false'); if(setBtn) setBtn.setAttribute('aria-expanded','true');
  var n=getStudent(); if(setName) setName.value=(n && n!=='访客')?n:'';
  settingsToast('', false);
  if(setUnit && currentUnit) setUnit.value=String(currentUnit);
  settingsStats();
  setTimeout(function(){ if(setName) setName.focus(); }, 180);
}
function settingsClose(){
  if(!setPanel) return;
  setPanel.classList.remove('on'); setScrim.classList.remove('on');
  setPanel.setAttribute('aria-hidden','true'); if(setBtn) setBtn.setAttribute('aria-expanded','false');
}
function settingsSaveName(){
  var v=setName?setName.value.trim():'';
  if(!v){ settingsToast('请输入姓名', false); if(setName) setName.focus(); return; }
  setStudent(v); refreshWho();
  settingsToast('已保存：'+v, true); toast('姓名已保存');
}
function settingsDownload(name, obj){
  var blob=new Blob([JSON.stringify(obj,null,1)],{type:'application/json;charset=utf-8'});
  var a=document.createElement('a'), url=URL.createObjectURL(blob);
  a.href=url; a.download=name; document.body.appendChild(a); a.click();
  setTimeout(function(){ URL.revokeObjectURL(url); a.remove(); }, 800);
}
function settingsFetchJSON(path){
  return fetch(path,{cache:'no-store'}).then(function(r){ return r.ok?r.json():null; }).catch(function(){ return null; });
}
function settingsUnitPayload(u){
  var list=PASSAGES[u]||[];
  return Promise.all([settingsFetchJSON('_book_extra.json'), Promise.all(list.map(function(p){
    var pg=pgOfKey(p.key), p3=setPad3(pg), tl=(DB.TL&&(DB.TL[pg]||DB.TL[String(pg)]))||[];
    return settingsFetchJSON('data/zh/译文_tk1_p'+p3+'.json').then(function(z){
      return {key:p.key,p:p.p,kind:p.kind,title:p.title,intro:p.intro,timeline:tl,
              translation:(z&&z.entries)||[]};
    });
  }))]).then(function(res){
    var be=res[0], rows=res[1];
    rows.forEach(function(r){
      var p3=setPad3(pgOfKey(r.key));
      var b=be&&be.book&&be.book[p3];
      r.arts=b&&b.arts||[];
    });
    return {course:settingsCourse(),unit:u,unitTitle:(UNITS.find(function(x){return x.key===u;})||{}).title||'',
            generatedAt:new Date().toISOString(),passages:rows};
  });
}
function settingsBookPayload(){
  return Promise.all([settingsFetchJSON('_book_extra.json')]).then(function(res){
    var be=res[0]||{};
    return {course:settingsCourse(),generatedAt:new Date().toISOString(),units:UNITS.map(function(u){
      return {key:u.key,n:u.n,title:u.title,sub:u.sub,passages:(PASSAGES[u.key]||[]).map(function(p){
        var pg=pgOfKey(p.key), p3=setPad3(pg), b=be.book&&be.book[p3];
        return {key:p.key,p:p.p,kind:p.kind,title:p.title,intro:p.intro,
                timeline:(DB.TL&&(DB.TL[pg]||DB.TL[String(pg)]))||[],arts:b&&b.arts||[]};
      })};
    })};
  });
}
if(setBtn) setBtn.addEventListener('click', settingsOpen);
if(setClose) setClose.addEventListener('click', settingsClose);
if(setScrim) setScrim.addEventListener('click', settingsClose);
document.addEventListener('keydown', function(e){ if(e.key==='Escape') settingsClose(); });
if($('setNameSave')) $('setNameSave').addEventListener('click', settingsSaveName);
if(setName) setName.addEventListener('keydown', function(e){ if(e.key==='Enter') settingsSaveName(); });
if($('dlUnit')) $('dlUnit').addEventListener('click', function(){
  var u=setUnit?setUnit.value:'1'; settingsFlash('正在整理本单元数据…', false);
  settingsUnitPayload(u).then(function(d){
    settingsDownload(settingsCourse().replace(/\s+/g,'')+'_Unit_'+u+'_课本数据.json', d);
    settingsFlash('已导出本单元数据', true);
  }).catch(function(e){ settingsFlash('导出失败：'+e.message, false); });
});
if($('dlBook')) $('dlBook').addEventListener('click', function(){
  settingsFlash('正在整理全书目录…', false);
  settingsBookPayload().then(function(d){
    settingsDownload(settingsCourse().replace(/\s+/g,'')+'_全书目录与时间轴.json', d);
    settingsFlash('已导出全书目录', true);
  }).catch(function(e){ settingsFlash('导出失败：'+e.message, false); });
});
if($('dlQuiz')) $('dlQuiz').addEventListener('click', function(){
  settingsFlash('正在读取题库…', false);
  settingsFetchJSON('_quiz_bank.json').then(function(d){
    if(!d){ settingsFlash('本课程暂无题库文件', false); return; }
    settingsDownload(settingsCourse().replace(/\s+/g,'')+'_题库.json', d);
    settingsFlash('已导出题库', true);
  });
});
if($('dlCatalog')) $('dlCatalog').addEventListener('click', function(){
  settingsFlash('正在读取课程目录…', false);
  settingsFetchJSON('catalog.json').then(function(d){
    if(!d){ settingsFlash('本课程暂无 catalog.json', false); return; }
    settingsDownload(settingsCourse().replace(/\s+/g,'')+'_catalog.json', d);
    settingsFlash('已导出课程目录', true);
  });
});
settingsUnits();
"""


def patch(f, cfg):
    p = f["path"]
    t = p.read_text(encoding="utf-8")
    assert MARK_CSS not in t and MARK_JS not in t and MARK_PANEL not in t, "已应用过设置区：" + str(p)
    css = CSS.replace("__ACCENT2__", cfg["accent2"]).replace("__ACCENT__", cfg["accent"]).replace("__SOFT__", cfg["soft"])
    panel = PANEL.replace("__COURSE__", cfg["course"])
    js = JS.replace("__COURSE__", cfg["course"])

    # 1 CSS
    assert t.count("</style>") == 1, "style 锚点异常"
    t = t.replace("</style>", css + "\n</style>", 1)

    # 2 页头：设置按钮置于 logo 左侧
    hstart = t.find("<header>")
    nstart = t.find('<div class="nav-right">', hstart)
    assert hstart >= 0 and nstart > hstart, "页头锚点异常"
    block = t[hstart:nstart]
    assert '<div class="logo"' in block, "logo 锚点异常"
    block = block.replace('<div class="logo"', '<div class="hd-left">\n          ' + BUTTON + '<div class="logo"', 1)
    block = block.rstrip() + "\n        </div>\n"
    t = t[:hstart] + block + t[nstart:]

    # 3 移除右上角姓名按钮（姓名输入改到设置抽屉）
    t, n = re.subn(r'\s*<button class="who" id="whoBtn".*?</button>', '', t, count=1, flags=re.S)
    assert n == 1, "whoBtn 移除失败"

    # 4 设置面板 DOM
    marker = "  </div>\n</div>\n\n<!-- ==FOLLOW-FILES=="
    assert t.count(marker) == 1, "面板插入锚点异常"
    t = t.replace(marker, "  </div>\n" + panel + "</div>\n\n<!-- ==FOLLOW-FILES==", 1)

    # 5 设置 JS：插到入口事件之前，确保能访问 IIFE 内身份/统计函数
    jm = "/* ═══════════ 返回 / 入口 ═══════════ */"
    assert t.count(jm) == 1, "JS 插入锚点异常"
    t = t.replace(jm, js + "\n" + jm, 1)

    # 6 refreshWho：无 whoBtn 时仍可用，并同步设置里的姓名框
    old = """function refreshWho(){
  var n = getStudent();
  if(n){ whoName.textContent = n; whoBtn.classList.remove('req'); whoBtn.title='当前学生，点击切换'; }
  else { whoName.textContent = '填写姓名'; whoBtn.classList.add('req'); whoBtn.title='请先填写姓名'; }
}"""
    new = """function refreshWho(){
  var n = getStudent(), sn=$('setName');
  if(sn) sn.value = (n && n!=='访客') ? n : '';
  if(!whoName || !whoBtn) return;
  if(n){ whoName.textContent = n; whoBtn.classList.remove('req'); whoBtn.title='当前学生，点击切换'; }
  else { whoName.textContent = '填写姓名'; whoBtn.classList.add('req'); whoBtn.title='请先填写姓名'; }
}"""
    assert old in t, "refreshWho 锚点异常"
    t = t.replace(old, new, 1)

    # 7 姓名为空时改为打开设置，不再弹中间姓名弹窗
    new = """function showNameGate(){
  settingsOpen();
  setTimeout(function(){ if(setName) setName.focus(); }, 220);
}"""
    t, n = re.subn(r"function showNameGate\(\)\{.*?\n\}", new, t, count=1, flags=re.S)
    assert n == 1, "showNameGate 锚点异常"

    # 8 whoBtn 事件加空守卫
    old = "whoBtn.addEventListener('click', function(){ showNameGate(); });"
    new = "if(whoBtn) whoBtn.addEventListener('click', function(){ showNameGate(); });"
    assert old in t, "whoBtn 事件锚点异常"
    t = t.replace(old, new, 1)

    # 9 首访默认访客；提示改到左上角设置
    if cfg["guest"]:
        old = "if(!getStudent()){ setStudent('访客'); refreshWho(); toast('已以访客身份进入，点击右上角可改姓名'); }"
        new = "if(!getStudent()){ setStudent('访客'); refreshWho(); toast('已以访客身份进入，可在左上角设置中改姓名'); }"
        assert old in t, "Think 1 访客初始化锚点异常"
        t = t.replace(old, new, 1)
    else:
        old = "if(!getStudent()) setTimeout(showNameGate, 300);"
        new = "if(!getStudent()){ setStudent('访客'); refreshWho(); toast('已以访客身份进入，可在左上角设置中改姓名'); }"
        assert old in t, "Think F 访客初始化锚点异常"
        t = t.replace(old, new, 1)

    p.write_text(t, encoding="utf-8")
    print("OK", p.name, "settings panel")


if __name__ == "__main__":
    for cfg in FILES:
        patch(cfg, cfg)
