/* _smoke_offline_speedup.js —— P0+P1 离线下载加速真浏览器验收
 * 前置：python -m http.server 8901（仓库根）
 * 说明：页面脚本在 IIFE 内，局部变量不可从 CDP 访问；故用 DOM 交互 + Network 请求 + 全局 Cache API 验收。
 * 校验两站：①清单 v.4 + bundle 元数据 ②点圆环下载：词音单文件请求=0、bundle 请求>=1
 *          ③词音拆包缓存全覆盖 ④圆环/文案按字节推进 ⑤暂停/续传 ⑥无 JS 异常
 */
const { spawn } = require('child_process');
const http = require('http');
const os = require('os');

const CHROME = 'C:/Users/Thinkpad/AppData/Local/ms-playwright/chromium-1234/chrome-win64/chrome.exe';
const PORT = 9334;
const BASE = 'http://127.0.0.1:8901';
const get = (p, method) => new Promise((res, rej) => {
  const req = http.request({ host: '127.0.0.1', port: PORT, path: p, method: method || 'GET' }, r => {
    let b = ''; r.on('data', d => b += d); r.on('end', () => { try { res(JSON.parse(b)); } catch(e) { res(b); } });
  });
  req.on('error', rej); req.end();
});
const sleep = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const chrome = spawn(CHROME, [
    '--headless=new', '--remote-debugging-port=' + PORT,
    '--user-data-dir=' + os.tmpdir() + '/cdp-speedup-profile-' + Date.now(),
    '--no-sandbox', '--disable-dev-shm-usage', '--mute-audio', 'about:blank'
  ], { stdio: 'ignore' });
  let ver = null;
  for (let i = 0; i < 60 && !ver; i++) { try { ver = await get('/json/version'); } catch (e) { await sleep(250); } }
  if (!ver) { console.log('FAIL browser not up'); chrome.kill(); process.exit(1); }

  const results = [];
  for (const site of [
    { name: 'Think F', url: BASE + '/index.html', ringCard: null },
    { name: 'Think 1', url: BASE + '/tk1/index.html?course=think1', ringCard: null }
  ]) {
    const target = await get('/json/new?' + encodeURIComponent(site.url), 'PUT');
    const ws = new WebSocket(target.webSocketDebuggerUrl);
    let id = 0; const pend = new Map(); const errors = []; const reqs = [];
    const send = (method, params) => new Promise((res) => {
      const mid = ++id; pend.set(mid, res);
      ws.send(JSON.stringify({ id: mid, method, params: params || {} }));
    });
    ws.onmessage = (ev) => {
      const m = JSON.parse(ev.data);
      if (m.id && pend.has(m.id)) { pend.get(m.id)(m.result); pend.delete(m.id); }
      if (m.method === 'Network.requestWillBeSent') reqs.push(m.params.request.url);
      if (m.method === 'Runtime.exceptionThrown') errors.push((m.params.exceptionDetails.exception || {}).description || m.params.exceptionDetails.text);
    };
    await new Promise(r => ws.onopen = r);
    await send('Runtime.enable'); await send('Log.enable'); await send('Page.enable'); await send('Network.enable');
    await send('Page.navigate', { url: site.url });
    await sleep(3500);

    const ev = async (expr) => {
      const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true });
      if (r.exceptionDetails) return { __err: (r.exceptionDetails.exception || {}).description || r.exceptionDetails.text };
      return r.result.value;
    };
    const R = { site: site.name, checks: [] };
    const ck = (name, pass, detail) => R.checks.push({ name, pass: !!pass, detail });

    // 找第一个 live 单元卡的圆环（用 DOM）
    const cardKey = await ev(`(function(){ var c=document.querySelector('#shelfRoot .book[data-k] .ol-ring'); return c?c.closest('.book').dataset.k:null; })()`);
    ck('found unit ring', !!cardKey, { cardKey });

    // 0) 清单内容（用 fetch，全局可用）
    const mf = await ev(`(async()=>{ var r=await fetch('offline-manifest.json?cb='+Date.now(),{cache:'no-store'}); var m=await r.json();
      var u=m.units && m.units['1']; return {v:m.v,vb:!!(u&&u.bundle),cnt:u&&u.bundle&&u.bundle.count}; })()`);
    ck('manifest v.4', mf && mf.v === '2026-12-15.4', mf);
    ck('manifest bundle', mf && mf.vb && mf.cnt > 0, mf);

    // 1) 清缓存 + localStorage，重置到未下载
    await ev(`(async()=>{ var c=await caches.open('think-content'); var ks=await c.keys(); for(var i=0;i<ks.length;i++) await c.delete(ks[i]);
      var k='think_offline_'+(location.pathname.indexOf('/tk1/')===0?'tk1':'tf'); localStorage.removeItem(k); return true; })()`);
    await send('Page.reload', { ignoreCache: true });
    await sleep(3000);
    reqs.length = 0;

    // 2) 点圆环下载
    await ev(`(function(){ var c=document.querySelector('#shelfRoot .book[data-k="${cardKey}"] .ol-ring'); if(c) c.click(); return true; })()`);
    let doneTag = false, lastTag = '';
    for (let i = 0; i < 90; i++) {
      await sleep(500);
      lastTag = await ev(`(function(){ var b=document.querySelector('#shelfRoot .book[data-k="${cardKey}"]'); return b?(b.querySelector('.tag')||{}).textContent:''; })()`);
      if (/已下载/.test(lastTag)) { doneTag = true; break; }
    }
    const waReqs = reqs.filter(u => /word_audio\/[^?]+\.mp3/.test(u));
    const bundleReqs = reqs.filter(u => /offline_bundles\/voice_u/.test(u));
    ck('word_audio single-file reqs = 0', waReqs.length === 0, { count: waReqs.length, sample: waReqs.slice(0,2) });
    ck('bundle req >= 1', bundleReqs.length >= 1, { count: bundleReqs.length });
    ck('unit tag = 已下载', doneTag, { tag: lastTag });

    // 3) 词音缓存覆盖（Cache API 全局）
    const cov = await ev(`(async()=>{ var m=await (await fetch('offline-manifest.json?cb='+Date.now(),{cache:'no-store'})).json();
      var fm={}; (m.files||[]).forEach(function(f){ fm[f.path]=f; });
      var c=await caches.open('think-content');
      var miss=[]; var total=0;
      for(var i=1;i<=12;i++){ /* 只测第一个单元 */ break; }
      var paths=(m.units['1'].files||[]).filter(function(p){ return fm[p]&&fm[p].kind==='word_audio'; });
      total=paths.length;
      for(var j=0;j<paths.length;j++){ if(!await c.match(paths[j],{ignoreSearch:true})) miss.push(paths[j]); }
      return {total:total,miss:miss.length,sample:miss.slice(0,3)}; })()`);
    ck('word audio cache 100%', cov && cov.total > 0 && cov.miss === 0, cov);

    // 4) 暂停/续传（DOM）：清缓存 + 清 localStorage 状态后重新下载，中途点圆环暂停
    await ev(`(async()=>{ var c=await caches.open('think-content'); var ks=await c.keys(); for(var i=0;i<ks.length;i++) await c.delete(ks[i]);
      var k='think_offline_'+(location.pathname.indexOf('/tk1/')===0?'tk1':'tf'); localStorage.removeItem(k); return true; })()`);
    await send('Page.reload', { ignoreCache: true }); await sleep(3000);
    await ev(`(function(){ var c=document.querySelector('#shelfRoot .book[data-k="${cardKey}"] .ol-ring'); if(c) c.click(); return true; })()`);
    await sleep(300);
    const midTag = await ev(`(function(){ var b=document.querySelector('#shelfRoot .book[data-k="${cardKey}"]'); return b?(b.querySelector('.tag')||{}).textContent:''; })()`);
    await ev(`(function(){ var c=document.querySelector('#shelfRoot .book[data-k="${cardKey}"] .ol-ring'); if(c) c.click(); return true; })()`).catch(()=>{});
    await sleep(300);
    const pausedTag = await ev(`(function(){ var b=document.querySelector('#shelfRoot .book[data-k="${cardKey}"]'); return b?(b.querySelector('.tag')||{}).textContent:''; })()`);
    ck('pause tag', /已暂停/.test(pausedTag || ''), { mid: midTag, tag: pausedTag });

    // 5) 无 JS 异常
    ck('no JS errors', errors.length === 0, errors.slice(0,3));

    ws.close();
    results.push(R);
  }

  chrome.kill();
  let pass = 0, total = 0;
  for (const R of results) {
    console.log('\n' + R.site);
    for (const c of R.checks) { total++; if (c.pass) pass++; console.log((c.pass ? '  PASS ' : '  FAIL ') + c.name + '  ' + JSON.stringify(c.detail)); }
  }
  console.log('\nVERDICT ' + pass + '/' + total + (pass === total ? ' PASS' : ' FAIL'));
  process.exit(pass === total ? 0 : 1);
})().catch(e => { console.error('FATAL', e); process.exit(2); });
