# -*- coding: utf-8 -*-
"""把剑桥本地词音接入所有词汇诊断页 / 单元词汇页。

- 生成 assets/word_audio_index.js（只收录 src=cambridge* 的词，缺项走 TTS 兜底）。
- 所有诊断页 <head> 注入共享脚本；speak() 前置本地音频播放。
- Think F 12 个主题诊断页内联 window.VOICE 同步为剑桥来源。
- Think 1 主题词汇页新增「听」按钮（共享同一份剑桥音频）。
- 模板同步修改，避免重新生成回退。
"""
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
ARCHIVE = os.path.normpath(os.path.join(ROOT, "..", "00_词汇音频"))
IDX_PATH = os.path.join(ARCHIVE, "audio_index.json")
JS_PATH = os.path.join(ROOT, "assets", "word_audio_index.js")
REPORT_PATH = os.path.join(ROOT, "reports", "剑桥词音页面接入_2026-12-08.json")

INJECT = "<!-- CAMBRIDGE_AUDIO_JS -->\n<script src=\"{src}\"></script>\n"

SPEAK_TTS = '''function speak(text, rate){
  if (!window.speechSynthesis){ alert('当前浏览器不支持语音朗读。'); return; }
  try{
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = 'en-GB'; u.rate = rate || 0.85;
    const v = voices.find(v => /en[-_]GB/i.test(v.lang)) || voices.find(v => /^en/i.test(v.lang));
    if (v) u.voice = v;
    speechSynthesis.speak(u);
  }catch(e){}
}'''

SPEAK_LOCAL = '''function speak(text, rate){
  var k = String(text||"").toLowerCase().replace(/[^a-z' ]/g,"").trim();
  var v = (window.VOICE||{})[k] || (window.VOICE||{})[k.replace(/\\s+/g,"")];
  if (v && v.f) { try { var a = new Audio(window.AUD_BASE + v.f); a.play(); return; } catch(e){} }
  playSeq(String(text||"").split(/[\\s']+/).filter(Boolean), 0);
}'''

LOCAL_PREFIX = "  try { if (window.wordAudioSpeak && window.wordAudioSpeak(text, rate)) return; } catch(e){}\n"


def read(p):
    # 统一读成 \n，写回时再转 CRLF；否则精确替换会被 \r\n 打断
    with open(p, encoding="utf-8") as f:
        return f.read()


def write(p, s):
    with open(p, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(s)


def build_js(cam_map):
    data = json.dumps(cam_map, ensure_ascii=False, separators=(",", ":"))
    return """/* 剑桥词典本地词音索引：只收录 src=cambridge* 的条目；缺项交给 TTS 兜底。 */
window.WORD_VOICE = %s;
/* 以脚本自身 URL 为基准，避免 tk1/词汇诊断/ 下相对路径落到 tk1/assets/ */
window.AUD_BASE = (function(){
  try { return new URL('word_audio/', document.currentScript.src).href; }
  catch(e) { return '/assets/word_audio/'; }
})();
window.wordAudioUrl = function(text){
  var k = String(text||'').toLowerCase().replace(/[^a-z' ]/g,' ').replace(/\\s+/g,' ').trim();
  var V = window.WORD_VOICE || {};
  var v = V[k] || V[k.replace(/\\s+/g,'')] || V[k.split(' ')[0]];
  return v && v.f ? (window.AUD_BASE || '../assets/word_audio/') + v.f : '';
};
window.wordAudioPlay = function(text){
  var url = window.wordAudioUrl(text);
  if (!url) return false;
  try {
    if (window.__wordAudio) { try { window.__wordAudio.pause(); } catch(e){} }
    window.__wordAudio = new Audio(url);
    window.__wordAudio.play();
    return true;
  } catch(e) { return false; }
};
window.wordAudioSpeak = function(text, rate){
  if (window.wordAudioPlay(text)) return true;
  if (!window.speechSynthesis) return false;
  try {
    window.speechSynthesis.cancel();
    var u = new SpeechSynthesisUtterance(String(text||''));
    u.lang = 'en-GB'; u.rate = rate || 0.85;
    try {
      var vs = window.speechSynthesis.getVoices ? window.speechSynthesis.getVoices() : [];
      for (var i=0; i<vs.length; i++) {
        if (/en[-_]GB/i.test(vs[i].lang)) { u.voice = vs[i]; break; }
      }
    } catch(e2){}
    window.speechSynthesis.speak(u);
    return true;
  } catch(e) { return false; }
};
""" % data


def patch_speak(s):
    n = 0
    for old in (SPEAK_TTS, SPEAK_LOCAL):
        if old in s:
            new = old.replace("{\n", "{\n" + LOCAL_PREFIX, 1)
            s = s.replace(old, new)
            n += 1
    return s, n


def inject_script(s, rel):
    if "CAMBRIDGE_AUDIO_JS" in s:
        return s, False
    if "</head>" not in s:
        return s, False
    return s.replace("</head>", INJECT.format(src=rel) + "</head>", 1), True


def replace_inline_voice(s, cam_map):
    data = json.dumps(cam_map, ensure_ascii=False, separators=(",", ":"))
    pat = re.compile(r"<script>window\.VOICE=\{.*?\};</script>", re.S)
    if not pat.search(s):
        return s, False
    return pat.sub(lambda m: "<script>window.VOICE=" + data + ";</script>", s, count=1), True


def patch_tk1_theme(s):
    changes = []
    # 术语收口（此前动态文案遗漏）
    for old, new in ((" 主题词汇 · Think 1", " 单元词汇 · Think 1"),
                     (" · 主题词汇'", " · 单元词汇'")):
        if old in s:
            s = s.replace(old, new)
            changes.append("title-terminology")
    # 播放按钮样式
    anchor = "  .w-pos{font-size:11px;font-weight:700;color:var(--pur-d);background:var(--pur-l);border-radius:6px;padding:1px 7px}"
    if anchor in s and ".w-speak{" not in s:
        css = anchor + "\n  .w-speak{margin-left:auto;flex:none;width:28px;height:28px;border:1px solid var(--pur-l);border-radius:8px;background:#fff;color:var(--pur-d);font-size:12px;font-weight:800;cursor:pointer}\n  .w-speak:active{transform:scale(.94)}"
        s = s.replace(anchor, css, 1)
        changes.append("button-css")
    # 渲染按钮
    old = "'<div class=\"w-top\"><span class=\"w-en\">' + esc(x.w) + '</span>' + ipa + pos + '</div>'"
    new = "'<div class=\"w-top\"><span class=\"w-en\">' + esc(x.w) + '</span>' + ipa + pos + '<button class=\"w-speak\" type=\"button\" data-w=\"' + esc(x.w) + '\" aria-label=\"播放发音\">听</button></div>'"
    if old in s:
        s = s.replace(old, new, 1)
        changes.append("button-render")
    # 事件绑定
    anchor2 = "  list.querySelectorAll('.w-zh').forEach(function(el){"
    if anchor2 in s and "querySelectorAll('.w-speak')" not in s:
        block = """  list.querySelectorAll('.w-speak').forEach(function(btn){
    btn.addEventListener('click', function(e){
      e.stopPropagation();
      try { window.wordAudioSpeak(btn.getAttribute('data-w'), 0.85); } catch(err){}
    });
  });
"""
        s = s.replace(anchor2, block + anchor2, 1)
        changes.append("button-handler")
    return s, changes


def main():
    with open(IDX_PATH, encoding="utf-8") as f:
        idx = json.load(f)
    cam_map = {k: {"f": v["f"], "src": v["src"]}
               for k, v in idx.items()
               if str(v.get("src", "")).startswith("cambridge") and v.get("f")}
    os.makedirs(os.path.dirname(JS_PATH), exist_ok=True)
    with open(JS_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(build_js(cam_map))

    targets = []
    targets += sorted(glob.glob(os.path.join(ROOT, "词汇诊断", "*.html")))
    targets += sorted(glob.glob(os.path.join(ROOT, "00_主题词汇", "词汇诊断_theme_u*.html")))
    targets += sorted(glob.glob(os.path.join(ROOT, "tk1", "词汇诊断", "*.html")))
    theme_pages = [os.path.join(ROOT, "00_主题词汇", "词汇诊断_theme_u%d.html" % i) for i in range(1, 13)]
    archive_tpl = os.path.join(ROOT, "..", "..", "课程资产", "课程资源汇总", "词汇", "_模板_词汇诊断页.html")
    if os.path.exists(archive_tpl):
        targets.append(archive_tpl)

    report = {"cambridge_entries": len(cam_map), "js": os.path.relpath(JS_PATH, ROOT), "files": []}
    for p in targets:
        if not os.path.isfile(p):
            continue
        s = read(p)
        tk1_diag = os.path.normpath(p).startswith(os.path.normpath(os.path.join(ROOT, "tk1", "词汇诊断")))
        rel = "../../assets/word_audio_index.js" if tk1_diag else "../assets/word_audio_index.js"
        s, injected = inject_script(s, rel)
        s, speak_n = patch_speak(s)
        voice_replaced = False
        if os.path.basename(p).startswith("词汇诊断_theme_u"):
            s, voice_replaced = replace_inline_voice(s, cam_map)
        if injected or speak_n or voice_replaced:
            write(p, s)
        report["files"].append({
            "path": os.path.relpath(p, ROOT),
            "injected": injected,
            "speak_patched": speak_n,
            "voice_replaced": voice_replaced,
        })

    # Think 1 主题词汇页：注入共享脚本 + 播放按钮 + 术语收口
    tk1_theme = os.path.join(ROOT, "tk1", "主题词汇.html")
    s = read(tk1_theme)
    # 该页在 tk1/ 下，共享 JS 同样用 ../assets/
    s, injected = inject_script(s, "../assets/word_audio_index.js")
    s, changes = patch_tk1_theme(s)
    if injected or changes:
        write(tk1_theme, s)
    report["tk1_theme"] = {"injected": injected, "changes": changes}

    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print("共享词音条目", len(cam_map))
    print("处理页面", len(report["files"]))
    print("注入脚本", sum(1 for x in report["files"] if x["injected"]))
    print("speak 补丁", sum(x["speak_patched"] for x in report["files"]))
    print("内联 VOICE 刷新", sum(1 for x in report["files"] if x["voice_replaced"]))
    print("Think1 主题页", report["tk1_theme"])
    print("报告", REPORT_PATH)


if __name__ == "__main__":
    main()
