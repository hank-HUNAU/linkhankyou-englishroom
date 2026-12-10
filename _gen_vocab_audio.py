# -*- coding: utf-8 -*-
"""词汇音频拉取器：剑桥词典英音真人发音（主）→ 有道（仅剑桥缺失时兜底）→ edge_tts。
   2026-12-08 订正：此前注释称「剑桥媒体带浏览器头也 403」已过时；实测加 User-Agent
   即可直抓 dictionary.cambridge.org 词条页内 uk_pron mp3，完整升级见
   _upgrade_vocab_audio_cambridge.py。
   词源 = 主题词汇 theme_uN.json（仓库 00_主题词汇/，含全部单元）+ 12 篇篇章词汇产出 json 的 tokens（kind=word 的 lemma）。
   落盘 = 正典 Think F 教材资产/00_词汇音频/<word>.mp3
   索引 = audio_index.json {word: {f, src}}（落归档 00_词汇音频/ 一份）。
   用法：python _gen_vocab_audio.py"""
import json, os, re, sys, time, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
PH = os.path.join(ROOT, "skills", "词汇教学技能包-20260928", "british-phonetics", "scripts")
sys.path.insert(0, PH)
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
def dictvoice_url(word, t="2"):
    return "https://dict.youdao.com/dictvoice?audio=" + urllib.parse.quote(word) + "&type=" + t  # type=2 英音

def cambridge_uk(word):
    """剑桥英音真人音频 URL；先直抓词条页，失败再走第三方 API；无词条返回 ""。
    2026-12-08 修：直抓词条页内 /media/english/uk_pron/...mp3 已实测可用（需 UA），
    不再因旧「403」判断熔断。"""
    try:
        page = "https://dictionary.cambridge.org/dictionary/english/" + urllib.parse.quote(word)
        req = urllib.request.Request(page, headers=UA)
        with urllib.request.urlopen(req, timeout=15) as r:
            html = r.read().decode("utf-8", "ignore")
        m = re.search(r'<source[^>]+src="(/media/english/uk_pron/[^"]+\.mp3)"', html)
        if m:
            return "https://dictionary.cambridge.org" + m.group(1)
    except Exception:
        pass
    try:
        url = "https://dictionary-api.eliaschen.dev/api/dictionary/en-cn/" + urllib.parse.quote(word)
        req = urllib.request.Request(url, headers={**UA, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=12) as r:
            d = json.loads(r.read().decode("utf-8", "ignore"))
        for p in (d.get("pronunciation") or []):
            if p.get("lang") == "uk" and p.get("url"):
                return p["url"]
    except Exception:
        return ""
    return ""
AUD = os.path.join(ROOT, "..", "00_词汇音频")  # ROOT=github在线推送; ROOT/.. 即 Think F 教材资产
os.makedirs(AUD, exist_ok=True)

try:
    import edge_tts
    HAVE_TTS = True
except ImportError:
    HAVE_TTS = False

# ── 词集合 ──
words = {}
T00 = os.path.join(ROOT, "00_主题词汇")
for f in sorted(glob_json(T00, "theme_u*.json")) if False else []:
    pass
import glob
for f in glob.glob(os.path.join(T00, "theme_u*.json")):
    for w in json.load(open(f, encoding="utf-8")):
        words.setdefault(w["w"].lower().strip(), "theme")
VD = os.path.join(ROOT, "词汇诊断", "篇章词汇_产出")
for f in glob.glob(os.path.join(VD, "u*.json")):
    if os.path.basename(f).startswith("__") or f.endswith(".vocab.json"):
        continue
    try:
        d = json.load(open(f, encoding="utf-8"))
    except Exception:
        continue
    for t in d.get("tokens", []):
        if t.get("kind") == "word" and t.get("lemma"):
            words.setdefault(t["lemma"].lower().strip(), "passage")
print("词总数:", len(words), flush=True)

# ── 拉取 ──
def dl(url, word, force=False):
    bn = "".join(c for c in word if c.isalnum()) or "w"
    path = os.path.join(AUD, bn + ".mp3")
    if not force and os.path.exists(path) and os.path.getsize(path) > 200:
        return os.path.basename(path)
    try:
        req = urllib.request.Request(url, headers={**UA, "Referer": "https://dictionary.cambridge.org/"})
        with urllib.request.urlopen(req, timeout=20) as r:
            data = r.read()
        if len(data) < 200:
            return ""
        open(path, "wb").write(data)
        return os.path.basename(path)
    except Exception:
        return ""

async def tts(word):
    bn = "".join(c for c in word if c.isalnum()) or "w"
    out = os.path.join(AUD, bn + ".mp3")
    await edge_tts.Communicate(word, "en-GB-LibbyNeural").save(out)
    return os.path.basename(out)

import asyncio
IDX_PATH = os.path.join(AUD, "audio_index.json")
OLD = json.load(open(IDX_PATH, encoding="utf-8")) if os.path.exists(IDX_PATH) else {}
idx = dict(OLD)                                    # 保留既有来源标注（cache 判定要读旧值）
UPGRADE = "--upgrade-youdao" in sys.argv           # 把历史 youdao 兜底音频重新按剑桥主源取
done = 0
for w in sorted(words):
    bn = "".join(c for c in w if c.isalnum()) or "w"
    path = os.path.join(AUD, bn + ".mp3")
    prev_src = (OLD.get(w) or {}).get("src", "")
    need_upgrade = UPGRADE and prev_src in ("youdao-uk", "", "none")
    if os.path.exists(path) and os.path.getsize(path) > 200 and not need_upgrade:
        idx[w] = {"f": bn + ".mp3", "src": prev_src or "cache"}
        done += 1
        continue
    # 主源：剑桥 UK 真人（直抓词条页 / 第三方 API 取剑桥媒体 URL）；兜底：有道英音；最终：edge_tts
    # 2026-12-08：剑桥媒体加 User-Agent 即可下载，旧的「全局熔断」已移除。
    f = ""
    src = ""
    cu = cambridge_uk(w)
    if cu:
        f = dl(cu, w, force=need_upgrade)
        if f:
            src = "cambridge"
    if not f:
        f = dl(dictvoice_url(w), w, force=need_upgrade)
        if f:
            src = "youdao-uk"
    if not f and HAVE_TTS:
        try:
            f = asyncio.run(tts(w)); src = "edge_tts"
        except Exception as e:
            print("  tts 失败", w, str(e)[:60], flush=True)
    if f:
        idx[w] = {"f": f, "src": src or "none"}
    else:
        idx[w] = {"f": "", "src": "none"}
    done += 1
    if done % 25 == 0:
        print("进度 %d/%d" % (done, len(words)), flush=True)
        json.dump(idx, open(os.path.join(AUD, "audio_index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    time.sleep(0.35)

json.dump(idx, open(AUD + "/../audio_index.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# 索引统一落盘归档 00_词汇音频/audio_index.json（见上），不再写仓库根
ok = sum(1 for v in idx.values() if v["f"])
print("完成: %d/%d 有音频 | src 分布: %s" % (ok, len(idx),
      {s: sum(1 for v in idx.values() if v["src"] == s) for s in set(v["src"] for v in idx.values())}))
