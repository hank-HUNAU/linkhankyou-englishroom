# -*- coding: utf-8 -*-
"""把两站离线包从整本书改为按单元下载。

改动：
- 单元卡「可学习」→ 状态文案（未下载/下载中/已暂停/已下载/待补全）
- 单元卡右上角圆环显示进度，点击下载/暂停/继续
- 离线缓存 think-content 按单元文件清单写入，断点续传（缓存扫描 + 缺失补齐）
- 设置区离线模式改为汇总「已下载 N / 12 单元」+ 移除全部
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
TARGETS = [os.path.join(ROOT, "index.html"), os.path.join(ROOT, "tk1", "index.html")]

OLD_CSS = r'''#shelfRoot .tag{position:absolute;top:10px;left:10px;z-index:2;font-size:10.5px;font-weight:800;letter-spacing:.03em;
  padding:3px 8px;border-radius:var(--r-pill);background:rgba(15,23,42,.06);color:rgba(15,23,42,.55)}
#shelfRoot .book.live .tag{background:linear-gradient(135deg,#22c55e,#16a34a);color:#fff}
#shelfRoot .done-mark{position:absolute;top:12px;right:12px;z-index:3;width:24px;height:24px;border-radius:50%;
  display:flex;align-items:center;justify-content:center;background:rgba(255,255,255,.55);
  border:1.5px solid rgba(15,23,42,.1);color:transparent;font-size:12px;font-weight:900;transition:all .4s cubic-bezier(.34,1.56,.64,1)}
#shelfRoot .book.live .done-mark{background:linear-gradient(135deg,#22c55e,#16a34a);border-color:#16a34a;color:#fff;
  box-shadow:0 4px 14px -3px rgba(34,197,94,.7)}'''

NEW_CSS = r'''#shelfRoot .tag{position:absolute;top:10px;left:10px;z-index:2;font-size:10.5px;font-weight:800;letter-spacing:.03em;
  padding:3px 8px;border-radius:var(--r-pill);background:rgba(15,23,42,.06);color:rgba(15,23,42,.55)}
#shelfRoot .tag[data-ol="done"]{background:linear-gradient(135deg,#22c55e,#16a34a);color:#fff}
#shelfRoot .tag[data-ol="run"]{background:linear-gradient(135deg,#8b5cf6,#7c3aed);color:#fff}
#shelfRoot .tag[data-ol="pause"],#shelfRoot .tag[data-ol="fail"]{background:#fef3c7;color:#b45309}
#shelfRoot .done-mark{position:absolute;bottom:10px;right:10px;z-index:3;width:24px;height:24px;border-radius:50%;
  display:flex;align-items:center;justify-content:center;background:rgba(255,255,255,.55);
  border:1.5px solid rgba(15,23,42,.1);color:transparent;font-size:12px;font-weight:900;transition:all .4s cubic-bezier(.34,1.56,.64,1)}
#shelfRoot .book.live .done-mark{background:linear-gradient(135deg,#22c55e,#16a34a);border-color:#16a34a;color:#fff;
  box-shadow:0 4px 14px -3px rgba(34,197,94,.7)}
#shelfRoot .ol-ring{position:absolute;top:8px;right:8px;z-index:4;width:42px;height:42px;padding:0;border:0;border-radius:50%;
  cursor:pointer;display:grid;place-items:center;isolation:isolate;
  background:conic-gradient(var(--ol-arc,#7c3aed) var(--p,0%),rgba(255,255,255,.78) 0);
  box-shadow:0 6px 14px -8px rgba(31,41,55,.45);transition:transform .2s,box-shadow .2s}
#shelfRoot .ol-ring::before{content:'';position:absolute;inset:4px;z-index:0;border-radius:50%;
  background:rgba(255,255,255,.95);box-shadow:inset 0 0 0 1px rgba(15,23,42,.06)}
#shelfRoot .ol-ring .ol-in{position:relative;z-index:1;font-size:10px;font-weight:900;color:#475569;line-height:1;font-variant-numeric:tabular-nums}
#shelfRoot .ol-ring:hover{transform:scale(1.06)}
#shelfRoot .ol-ring[data-state="done"]{--ol-arc:#10B981}
#shelfRoot .ol-ring[data-state="done"] .ol-in{color:#059669;font-size:14px}
#shelfRoot .ol-ring[data-state="run"]{--ol-arc:#7C3AED}
#shelfRoot .ol-ring[data-state="pause"],#shelfRoot .ol-ring[data-state="fail"]{--ol-arc:#f59e0b}
#shelfRoot .ol-ring[data-state="idle"] .ol-in{font-size:15px}
#shelfRoot .book:focus-visible{outline:3px solid rgba(124,58,237,.4);outline-offset:2px}'''

OLD_HTML = '''      <section class="set-sec">
        <div class="set-sec-h">离线模式</div>
        <div class="set-offline">
          <div class="ol-bd"><b id="olStatus">未下载</b><span id="olSize">正在读取离线清单…</span></div>
          <button id="olBtn" type="button">下载离线包</button>
        </div>
        <div class="set-progress"><i id="olBar"></i></div>
        <div class="set-progress-label"><span id="olMsg">0 / 0 文件</span><b id="olPct">0%</b></div>
        <div class="set-hint" id="olHint"></div>
        <button class="set-remove" id="olRemove" type="button" style="display:none">移除离线包</button>
      </section>'''

NEW_HTML = '''      <section class="set-sec">
        <div class="set-sec-h">离线模式</div>
        <div class="set-offline">
          <div class="ol-bd"><b id="olStatus">未下载</b><span id="olSize">点击单元卡片右上角圆环下载 · 支持断点续传</span></div>
        </div>
        <div class="set-progress"><i id="olBar"></i></div>
        <div class="set-progress-label"><span id="olMsg">已下载 0 / 12 单元</span><b id="olPct">0%</b></div>
        <div class="set-hint" id="olHint"></div>
        <button class="set-remove" id="olRemove" type="button" style="display:none">移除全部离线内容</button>
      </section>'''

NEW_SHELF = r'''function renderShelf(){
  var s = loadState();
  shelfEl.innerHTML = UNITS.map(function(u){
    var cls = 'book' + (u.live?' live':'');
    var tag = u.live ? '未下载' : '筹备中';
    var mark = (s.done.indexOf(u.key)!==-1 && u.live) ? '<span class="done-mark">'+ICON('check','sm')+'</span>' : '';
    return '<div class="'+cls+'" role="button" tabindex="0" data-k="'+u.key+'" style="--h:'+u.h+'">'
      + '<span class="tag" data-ol="'+(u.live?'idle':'')+'">'+tag+'</span>' + mark
      + (u.live ? '<button class="ol-ring" type="button" data-ol-ring="'+u.key+'" aria-label="下载 Unit '+u.n+' 离线内容" title="下载本单元"><span class="ol-in">↓</span></button>' : '')
      + '<div class="cover"><span class="num">'+u.n+'</span><h3>'+esc(u.title)+'</h3></div>'
      + '</div>';
  }).join('');
  shelfEl.querySelectorAll('.book').forEach(function(card){
    card.addEventListener('click', function(e){
      if(e.target && e.target.closest && e.target.closest('.ol-ring')) return;
      openUnit(card.dataset.k);
    });
    card.addEventListener('keydown', function(e){
      if(e.target !== card) return;
      if(e.key==='Enter' || e.key===' '){ e.preventDefault(); openUnit(card.dataset.k); }
    });
  });
  shelfEl.querySelectorAll('.ol-ring').forEach(function(btn){
    btn.addEventListener('click', function(e){
      e.preventDefault(); e.stopPropagation();
      olToggleUnit(btn.dataset.olRing);
    });
  });
  olPaintUnits();
}'''

NEW_JS = r'''var OL_CACHE='think-content';
var OL_KEY='think_offline_'+(settingsCourse()==='Think 1'?'tk1':'tf');
var OL_MANIFEST=null, OL_FILEMAP={}, OL_RUNNING=false, OL_STOP=0, OL_ACTIVE='';
var OL_PROG={done:0,total:0,doneBytes:0,totalBytes:0};

function olGet(){
  try{ var s=JSON.parse(localStorage.getItem(OL_KEY)||'null'); return s&&typeof s==='object'?s:null; }catch(e){ return null; }
}
function olSet(s){
  try{ if(s) localStorage.setItem(OL_KEY,JSON.stringify(s)); else localStorage.removeItem(OL_KEY); }catch(e){}
}
function olFmt(b){
  b=Number(b)||0;
  if(b>=1024*1024) return (b/1024/1024).toFixed(1)+'MB';
  if(b>=1024) return (b/1024).toFixed(0)+'KB';
  return b+'B';
}
function olUnitKeys(){
  return OL_MANIFEST && OL_MANIFEST.units ? Object.keys(OL_MANIFEST.units).sort(function(a,b){ return (+a)-(+b); }) : [];
}
function olUnitInfo(uk){ return OL_MANIFEST && OL_MANIFEST.units ? OL_MANIFEST.units[uk] : null; }
function olUnitFiles(uk){
  var info=olUnitInfo(uk); if(!info) return [];
  return (info.files||[]).map(function(p){ var f=OL_FILEMAP[p]; return {path:p,bytes:(f&&f.bytes)||0}; });
}
function olState(){
  var m=OL_MANIFEST, v=(m&&m.v)||'', s=olGet();
  if(!s || typeof s!=='object' || !s.units || s.v!==v) s={v:v,units:{}};
  return s;
}
function olSaveUnit(uk,state,done,bytes,total,totalBytes){
  var st=olState();
  st.units[uk]={state:state,done:done||0,total:total||0,doneBytes:bytes||0,totalBytes:totalBytes||0};
  olSet(st);
}
function olInfoOf(uk){
  var info=olUnitInfo(uk); if(!info) return null;
  var st=olState(), us=st.units[uk]||null;
  var state=us?us.state:'idle', done=us?(us.done||0):0, bytes=us?(us.doneBytes||0):0;
  if(OL_RUNNING && OL_ACTIVE===uk){ state='run'; done=OL_PROG.done; bytes=OL_PROG.doneBytes; }
  var total=(info.files||[]).length, totalB=info.bytes||0;
  if(state==='done'){ done=total; bytes=totalB; }
  var pct= totalB ? Math.min(100,Math.round(bytes*100/totalB)) : (total?Math.round(done*100/total):0);
  if(state==='done') pct=100;
  return {state:state,done:done,total:total,bytes:bytes,totalBytes:totalB,pct:pct};
}
function olPaintUnits(){
  if(!OL_MANIFEST) return;
  shelfEl.querySelectorAll('.book').forEach(function(card){
    var k=card.dataset.k, tag=card.querySelector('.tag'), ring=card.querySelector('.ol-ring');
    var u=UNITS.find(function(x){ return x.key===k; });
    if(!u || !u.live){ if(tag){ tag.textContent='筹备中'; tag.removeAttribute('data-ol'); } if(ring) ring.style.display='none'; return; }
    var x=olInfoOf(k); if(!x || !tag) return;
    var state=x.state;
    tag.textContent = state==='done' ? '已下载' : state==='run' ? ('下载中 '+x.pct+'%') : state==='pause' ? ('已暂停 '+x.pct+'%') : state==='fail' ? '待补全' : '未下载';
    tag.setAttribute('data-ol',state);
    if(ring){
      ring.style.setProperty('--p', x.pct+'%');
      ring.setAttribute('data-state',state);
      ring.setAttribute('aria-label', state==='done' ? ('Unit '+u.n+' 已下载') : state==='run' ? ('暂停 Unit '+u.n+' 下载') : ('下载 Unit '+u.n+' 离线内容'));
      ring.title = state==='done' ? '已下载' : state==='run' ? '暂停下载' : state==='pause' ? '继续下载' : state==='fail' ? '继续补齐' : '下载本单元';
      var inEl=ring.querySelector('.ol-in');
      if(inEl) inEl.textContent = state==='done' ? '✓' : state==='run' ? (x.pct+'%') : (state==='pause'||state==='fail') ? '▶' : '↓';
    }
  });
}
function olPaintSettings(){
  if(!OL_MANIFEST || !$('olStatus')) return;
  var keys=olUnitKeys(), total=keys.length, doneCount=0, paused=false, sum=0;
  keys.forEach(function(k){ var x=olInfoOf(k); if(!x) return; if(x.state==='done') doneCount++; if(x.state==='pause'||x.state==='fail') paused=true; sum+=x.pct||0; });
  var pct= total ? Math.round(sum/total) : 0;
  var status='未下载';
  if(OL_RUNNING){
    var au=UNITS.find(function(x){ return x.key===OL_ACTIVE; });
    var ax=olInfoOf(OL_ACTIVE);
    status='下载中 · Unit '+(au?au.n:OL_ACTIVE)+(ax?(' '+ax.pct+'%'):'');
  } else if(total && doneCount===total){ status='已下载全部单元'; }
  else if(doneCount){ status='已下载 '+doneCount+' / '+total+' 单元'; }
  else if(paused){ status='有未完成下载'; }
  $('olStatus').textContent=status;
  $('olSize').textContent='点击单元卡片右上角圆环下载 · 支持断点续传';
  $('olBar').style.width=pct+'%';
  $('olPct').textContent=pct+'%';
  $('olMsg').textContent='已下载 '+doneCount+' / '+total+' 单元';
  var rm=$('olRemove'); if(rm) rm.style.display=(doneCount||paused||OL_RUNNING)?'inline-block':'none';
  if(!OL_RUNNING && $('olHint')) $('olHint').textContent='';
}
function olPaint(){ olPaintUnits(); olPaintSettings(); }
async function olInit(){
  if(!OL_MANIFEST){
    try{
      var r=await fetch('offline-manifest.json',{cache:'no-store'});
      if(!r.ok) throw new Error('HTTP '+r.status);
      OL_MANIFEST=await r.json();
      OL_FILEMAP={};
      (OL_MANIFEST.files||[]).forEach(function(f){ OL_FILEMAP[f.path]=f; });
    }catch(e){
      if($('olSize')) $('olSize').textContent='离线清单读取失败';
      if($('olHint')) $('olHint').textContent='请联网后重试：'+e.message;
      return;
    }
  }
  var m=OL_MANIFEST, st=olGet();
  if(st && !st.units && st.state==='done'){
    var units={};
    olUnitKeys().forEach(function(k){ var info=m.units[k]; units[k]={state:'done',done:(info.files||[]).length,total:(info.files||[]).length,doneBytes:info.bytes||0,totalBytes:info.bytes||0}; });
    olSet({v:m.v,units:units});
  } else if(st && st.units && st.v && st.v!==m.v){
    try{ var cache=await caches.open(OL_CACHE); var reqs=await cache.keys(); for(var i=0;i<reqs.length;i++) await cache.delete(reqs[i]); }catch(e){}
    olSet({v:m.v,units:{}});
  } else if(!st || !st.units){
    olSet({v:m.v,units:{}});
  } else {
    var changed=false;
    Object.keys(st.units).forEach(function(k){ if(st.units[k] && st.units[k].state==='run'){ st.units[k].state='pause'; changed=true; } });
    if(changed) olSet(st);
  }
  olPaint();
}
async function olToggleUnit(uk){
  if(!OL_MANIFEST) await olInit();
  if(!OL_MANIFEST) return;
  var x=olInfoOf(uk); if(!x) return;
  var u=UNITS.find(function(v){ return v.key===uk; });
  if(x.state==='done'){ toast('Unit '+(u?u.n:uk)+' 已下载'); return; }
  if(OL_RUNNING && OL_ACTIVE===uk){ OL_STOP=1; return; }
  if(OL_RUNNING){ var au=UNITS.find(function(v){ return v.key===OL_ACTIVE; }); toast('正在下载 Unit '+(au?au.n:OL_ACTIVE)+'，请稍候'); return; }
  olRunUnit(uk);
}
async function olRunUnit(uk){
  if(!OL_MANIFEST) await olInit();
  if(!OL_MANIFEST || OL_RUNNING) return;
  if(!window.caches){ toast('当前浏览器不支持离线缓存'); return; }
  var info=olUnitInfo(uk); if(!info) return;
  var u=UNITS.find(function(x){ return x.key===uk; });
  var files=olUnitFiles(uk);
  OL_STOP=0; OL_RUNNING=true; OL_ACTIVE=uk;
  OL_PROG={done:0,total:files.length,doneBytes:0,totalBytes:info.bytes||0};
  olSaveUnit(uk,'run',0,0,files.length,info.bytes||0);
  olPaint();
  if(navigator.storage && navigator.storage.persist){ try{ await navigator.storage.persist(); }catch(e){} }
  var cache;
  try{ cache=await caches.open(OL_CACHE); }
  catch(e){ OL_RUNNING=false; OL_ACTIVE=''; olSaveUnit(uk,'fail',0,0,files.length,info.bytes||0); olPaint(); $('olHint').textContent='无法打开离线缓存：'+e.message; return; }
  var cached=new Array(files.length), done=0, bytes=0;
  for(var i=0;i<files.length;i++){
    if(OL_STOP) break;
    try{ if(await cache.match(files[i].path,{ignoreSearch:true})){ cached[i]=1; done++; bytes+=files[i].bytes||0; } }catch(e){}
    if(i%20===0){ OL_PROG.done=done; OL_PROG.doneBytes=bytes; olSaveUnit(uk,'run',done,bytes,files.length,info.bytes||0); olPaint(); }
  }
  OL_PROG.done=done; OL_PROG.doneBytes=bytes;
  if(OL_STOP){ OL_RUNNING=false; OL_ACTIVE=''; olSaveUnit(uk,'pause',done,bytes,files.length,info.bytes||0); olPaint(); toast('已暂停 · 可继续下载'); return; }
  olSaveUnit(uk,'run',done,bytes,files.length,info.bytes||0); olPaint();
  var missing=[];
  for(var j=0;j<files.length;j++){ if(!cached[j]) missing.push(files[j]); }
  if(!missing.length){
    await olCacheCrossShell(cache);
    OL_RUNNING=false; OL_ACTIVE='';
    olSaveUnit(uk,'done',files.length,info.bytes||bytes,files.length,info.bytes||0);
    olPaint(); toast('Unit '+(u?u.n:uk)+' 已下载 · 断网可用'); return;
  }
  var idx=0, fail=0;
  async function worker(){
    while(true){
      if(OL_STOP) return;
      var f=missing[idx++]; if(!f) return;
      try{
        var resp=await fetch(f.path,{cache:'no-store',headers:{'x-offline-pack':'1'}});
        if(resp && resp.ok){ await cache.put(f.path,resp); done++; bytes+=f.bytes||0; }
        else fail++;
      }catch(e){ fail++; }
      OL_PROG.done=done; OL_PROG.doneBytes=bytes;
      if(done%4===0 || done===files.length){
        olSaveUnit(uk,'run',done,bytes,files.length,info.bytes||0);
        olPaint();
      }
    }
  }
  await Promise.all([worker(),worker(),worker(),worker()]);
  if(OL_STOP){ OL_RUNNING=false; OL_ACTIVE=''; olSaveUnit(uk,'pause',done,bytes,files.length,info.bytes||0); olPaint(); toast('已暂停 · 可继续下载'); return; }
  await olCacheCrossShell(cache);
  OL_RUNNING=false; OL_ACTIVE='';
  if(fail){ olSaveUnit(uk,'fail',done,bytes,files.length,info.bytes||0); olPaint(); $('olHint').textContent='Unit '+(u?u.n:uk)+' 有 '+fail+' 个文件未完成，点圆环可继续补齐。'; toast('部分文件未完成，可继续下载'); }
  else { olSaveUnit(uk,'done',files.length,info.bytes||bytes,files.length,info.bytes||0); olPaint(); toast('Unit '+(u?u.n:uk)+' 已下载 · 断网可用'); }
}
async function olCacheCrossShell(cache){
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
async function olRemoveAll(){
  if(!OL_MANIFEST || !confirm('移除全部单元离线内容？只会释放缓存，学习进度保留。')) return;
  if(OL_RUNNING){ toast('请先暂停当前下载'); return; }
  try{ var cache=await caches.open(OL_CACHE); var reqs=await cache.keys(); for(var i=0;i<reqs.length;i++) await cache.delete(reqs[i]); }catch(e){}
  olSet({v:OL_MANIFEST.v,units:{}});
  olPaint(); toast('离线内容已移除');
}'''


def transform(path):
    nl = "\r\n" if "\r\n" in open(path, "rb").read().decode("utf-8", "ignore") else "\n"
    s = open(path, "rb").read().decode("utf-8").replace("\r\n", "\n")
    orig = s

    if "#shelfRoot .ol-ring" not in s and OLD_CSS in s:
        s = s.replace(OLD_CSS, NEW_CSS)
    if 'id="olBtn"' in s and OLD_HTML in s:
        s = s.replace(OLD_HTML, NEW_HTML)
    if "data-ol-ring" not in s:
        s2, n = re.subn(
            r"function renderShelf\(\)\{.*?\n\}\n\n/\* ═══════════ 单元页 ═══════════ \*/",
            NEW_SHELF + "\n\n/* ═══════════ 单元页 ═══════════ */",
            s, count=1, flags=re.S)
        if n != 1:
            raise RuntimeError("renderShelf replace failed: " + path)
        s = s2
    if "function olToggleUnit(" not in s:
        s2, n = re.subn(
            r"var OL_CACHE='think-content';.*?\nif\(setBtn\) setBtn\.addEventListener\('click', settingsOpen\);",
            NEW_JS + "\nif(setBtn) setBtn.addEventListener('click', settingsOpen);",
            s, count=1, flags=re.S)
        if n != 1:
            raise RuntimeError("offline JS replace failed: " + path)
        s = s2
    s = s.replace("if($('olBtn')) $('olBtn').addEventListener('click', olDownload);\n", "")
    s = s.replace("if($('olRemove')) $('olRemove').addEventListener('click', olRemove);",
                  "if($('olRemove')) $('olRemove').addEventListener('click', olRemoveAll);")

    if s != orig:
        with open(path, "w", encoding="utf-8", newline=nl) as f:
            f.write(s)
        return True
    return False


if __name__ == "__main__":
    for p in TARGETS:
        print("OK" if transform(p) else "ALREADY", os.path.relpath(p, ROOT))
