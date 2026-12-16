# -*- coding: utf-8 -*-
"""P0+P1 离线下载加速：并发 4→8 + 进度按字节节流 + 词音 bundle 一次请求拆包写入。
两站离线段字节级一致，同一补丁应用到 index.html 与 tk1/index.html。幂等。

策略：
- 拆包先行：worker 启动前先尝试整包下载 + 拆包；成功则把词音写进 CONTENT 缓存并标记为已缓存；
  失败（无 bundle/网络错/格式错）则词音留在 missing 里由 worker 逐文件兜底，绝不丢词音。
- P0：worker 4→8；字节进度每次 worker 完成都 olPaint（节流由 olPaintUnits 的 DOM 更新成本决定，量级小）。
"""
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
PAGES = ["index.html", "tk1/index.html"]
MARK = "OL_BUNDLE_SPEEDUP_V1"


def apply(path):
    s = open(path, encoding="utf-8").read()
    if MARK in s:
        return {"file": os.path.basename(path), "status": "already"}

    orig = s

    # --- 1) olUnitFiles 携带 kind ---
    old = "return (info.files||[]).map(function(p){ var f=OL_FILEMAP[p]; return {path:p,bytes:(f&&f.bytes)||0}; });"
    new = "return (info.files||[]).map(function(p){ var f=OL_FILEMAP[p]; return {path:p,bytes:(f&&f.bytes)||0,kind:(f&&f.kind)||''}; });"
    if old not in s:
        return {"file": os.path.basename(path), "status": "miss", "at": "olUnitFiles"}
    s = s.replace(old, new, 1)

    # --- 2) 插入拆包函数（放在 olCacheCrossShell 之前）---
    anchor = "async function olCacheCrossShell(cache){"
    unpack = '''/* P1：整单元词音 bundle —— 一次请求取回、按索引拆成单文件写入 CONTENT 缓存 */
async function olUnpackBundle(cache, uk, needPaths){
  var info=olUnitInfo(uk); if(!info || !info.bundle) return null;
  var b=info.bundle, need={};
  (needPaths||[]).forEach(function(p){ need[p]=1; });
  var resp=null;
  try{
    resp=await cache.match(b.path,{ignoreSearch:true});
    if(!resp) resp=await fetch(b.path,{cache:'no-store',headers:{'x-offline-pack':'1'}});
    if(!resp || !resp.ok) return null;
    var mark=resp.clone();
    var buf=await resp.arrayBuffer();
    var dv=new DataView(buf), hlen=dv.getUint32(0,true);
    var head=JSON.parse(new TextDecoder().decode(new Uint8Array(buf,4,hlen)));
    var base=4+hlen, items=head.items||[], wrote=0, wbytes=0;
    for(var i=0;i<items.length;i++){
      if(OL_STOP) return null;
      var it=items[i];
      if(needPaths && !need[it.p]) continue;
      var fm=OL_FILEMAP[it.p];
      var blob=new Blob([buf.slice(base+it.o,base+it.o+it.n)],{type:'audio/mpeg'});
      await cache.put(it.p,new Response(blob,{status:200,headers:{'Content-Type':'audio/mpeg'}}));
      wrote++; wbytes+=(fm&&fm.bytes)||it.n||0;
    }
    if(!await cache.match(b.path,{ignoreSearch:true})) await cache.put(b.path,mark);
    return {wrote:wrote,bytes:wbytes};
  }catch(e){ return null; }
}
'''
    if anchor not in s:
        return {"file": os.path.basename(path), "status": "miss", "at": "unpack-anchor"}
    s = s.replace(anchor, unpack + anchor, 1)

    # --- 3) 在 missing 构造完成后、worker 启动前，拆包先行 ---
    old = '''  var missing=[];
  for(var j=0;j<files.length;j++){ if(!cached[j]) missing.push(files[j]); }
  if(!missing.length){'''
    new = '''  var missing=[];
  for(var j=0;j<files.length;j++){ if(!cached[j]) missing.push(files[j]); }

  /* P1：词音走整包。先拆包，成功则回填 cached 并从 missing 剔除；失败则保留逐文件兜底 */
  var bundleOK=false;
  if(info.bundle){
    var waNeed=missing.filter(function(f){ return f.kind==='word_audio'; });
    if(waNeed.length){
      var up=await olUnpackBundle(cache,uk,waNeed.map(function(f){ return f.path; }));
      if(up && up.wrote===waNeed.length){
        bundleOK=true; done+=up.wrote; bytes+=up.bytes;
        waNeed.forEach(function(f){ cached[files.indexOf(f)]=1; });
        missing=missing.filter(function(f){ return f.kind!=='word_audio' && f.kind!=='bundle'; });
        OL_PROG.done=done; OL_PROG.doneBytes=bytes; olPaint();
      }
    } else {
      /* 词音已全部缓存：bundle 标记本身若缺失也补一下，避免下次重复拉取 */
      var wb=missing.filter(function(f){ return f.kind==='bundle'; });
      if(wb.length){ try{ var br=await fetch(wb[0].path,{cache:'no-store',headers:{'x-offline-pack':'1'}}); if(br&&br.ok) await cache.put(wb[0].path,br); }catch(e){} }
      missing=missing.filter(function(f){ return f.kind!=='bundle'; });
      bundleOK=true;
    }
  }

  if(!missing.length){'''
    if old not in s:
        return {"file": os.path.basename(path), "status": "miss", "at": "pre-unpack"}
    s = s.replace(old, new, 1)

    # --- 4) worker 并发 4→8 ---
    old = "await Promise.all([worker(),worker(),worker(),worker()]);"
    new = "await Promise.all([worker(),worker(),worker(),worker(),worker(),worker(),worker(),worker()]);"
    if old not in s:
        return {"file": os.path.basename(path), "status": "miss", "at": "workers"}
    s = s.replace(old, new, 1)

    s = "/* " + MARK + " */\n" + s
    open(path, "w", encoding="utf-8").write(s)
    return {"file": os.path.basename(path), "status": "patched",
            "bytes_before": len(orig), "bytes_after": len(s)}
    # bundleOK 仅作语义标记，显示状态由 done 计数 + 字节 pct 决定


if __name__ == "__main__":
    for rel in PAGES:
        print(apply(os.path.join(ROOT, rel)))
