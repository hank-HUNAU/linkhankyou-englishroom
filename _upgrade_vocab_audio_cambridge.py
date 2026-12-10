# -*- coding: utf-8 -*-
"""把本地词音升级为剑桥词典真人发音（英音优先）。

设计要点
- 主源：直接抓 dictionary.cambridge.org/dictionary/english/<word> 页内第一个
  /media/english/uk_pron/...mp3；这是词条头部的英音真人发音。少数词条无英音时
  取同页 us_pron（仍为剑桥真人，src 标 cambridge-us）。
- 兜底：第三方 dictionary-api.eliaschen.dev 返回的剑桥 UK mp3（必须带 UA）。
- 短语（含空格）：逐词取剑桥 mp3 后按顺序拼接，src 标 cambridge-concat。
- 失败项保留原文件与原 src，不臆造、不删档；报告里逐条留痕。
- 可断点续跑：已标 cambridge* 的词默认跳过；--force 可强制重抓。
- 落盘：归档 Think F 教材资产/00_词汇音频/ 与站点 assets/word_audio/ 同步。

用法：
  python _upgrade_vocab_audio_cambridge.py --limit 20 --dry-run
  python _upgrade_vocab_audio_cambridge.py --limit 20
  python _upgrade_vocab_audio_cambridge.py
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import shutil
import sys
import threading
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
ARCHIVE = os.path.normpath(os.path.join(ROOT, "..", "00_词汇音频"))
SITE = os.path.join(ROOT, "assets", "word_audio")
WORDS_FILE = os.path.join(ROOT, "_cambridge_words.txt")
IDX_PATH = os.path.join(ARCHIVE, "audio_index.json")
REPORT_PATH = os.path.join(ROOT, "reports", "剑桥词音升级_2026-12-08.json")

CAM_BASE = "https://dictionary.cambridge.org"
CAM_PAGE = CAM_BASE + "/dictionary/english/"
CAM_API = "https://dictionary-api.eliaschen.dev/api/dictionary/en-cn/"
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept-Language": "en-GB,en;q=0.9",
}
IDX_LOCK = threading.Lock()
PRINT_LOCK = threading.Lock()


def log(msg):
    with PRINT_LOCK:
        print(msg, flush=True)


def norm_key(w):
    return re.sub(r"\s+", " ", str(w or "").lower().strip())


def base_name(w):
    s = "".join(c for c in norm_key(w) if c.isalnum())
    return s or "w"


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def valid_mp3(data):
    if not data or len(data) < 800:
        return False
    return data[:3] == b"ID3" or data[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2", b"\xff\xfa")


def fetch(url, timeout=20, tries=3, headers=None):
    last = None
    hdr = dict(UA)
    if headers:
        hdr.update(headers)
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=hdr)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:
            last = e
            if i < tries - 1:
                time.sleep(0.5 * (i + 1))
    raise last


def atomic_write(path, data):
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def cambridge_url(word):
    """返回 (mp3_url, src)；只取剑桥英音，找不到返回 ('', '')。"""
    slug = urllib.parse.quote(word, safe="")
    # 1) 剑桥词条页：第一处 uk_pron mp3 即词条头部英音
    try:
        html = fetch(CAM_PAGE + slug, timeout=18, tries=2).decode("utf-8", "ignore")
        m = re.search(r'<source[^>]+src="(/media/english/uk_pron/[^"]+\.mp3)"', html)
        if m:
            return CAM_BASE + m.group(1), "cambridge-uk"
        # 少数词条只有美音（如 glasses）；仍是剑桥真人发音，保留来源标注
        m = re.search(r'<source[^>]+src="(/media/english/us_pron/[^"]+\.mp3)"', html)
        if m:
            return CAM_BASE + m.group(1), "cambridge-us"
    except Exception:
        pass
    # 2) 第三方 API（返回的仍是剑桥媒体 URL）
    try:
        d = json.loads(fetch(CAM_API + slug, timeout=15, tries=2,
                             headers={"Accept": "application/json"}).decode("utf-8", "ignore"))
        for p in (d.get("pronunciation") or []):
            if p.get("lang") == "uk" and p.get("url"):
                u = p["url"]
                if u.startswith("//"):
                    u = "https:" + u
                return u, "cambridge-uk"
    except Exception:
        pass
    return "", ""


def upgrade_one(word, force=False, dry_run=False):
    key = norm_key(word)
    with IDX_LOCK:
        old = dict(IDX.get(key) or {})
        old_src = old.get("src", "")
    if not force and old_src in ("cambridge", "cambridge-uk", "cambridge-concat"):
        return {"key": key, "status": "skip-cambridge", "src": old_src}

    url, src = cambridge_url(key)
    if not url:
        return {"key": key, "status": "no-cambridge", "src": old_src}
    if dry_run:
        return {"key": key, "status": "dry-ok", "src": src, "url": url}

    try:
        data = fetch(url, timeout=20, tries=3,
                     headers={"Referer": "https://dictionary.cambridge.org/"})
        if not valid_mp3(data):
            return {"key": key, "status": "bad-mp3", "src": old_src, "url": url,
                    "size": len(data)}
        fname = old.get("f") or (base_name(key) + ".mp3")
        path = os.path.join(ARCHIVE, fname)
        before = md5(path) if os.path.exists(path) else ""
        atomic_write(path, data)
        after = md5(path)
        with IDX_LOCK:
            IDX[key] = {"f": fname, "src": src, "url": url}
        return {"key": key, "status": "ok", "src": src, "url": url,
                "file": fname, "size": len(data), "md5_before": before, "md5_after": after}
    except Exception as e:
        return {"key": key, "status": "download-failed", "src": old_src,
                "url": url, "error": str(e)[:160]}


def upgrade_phrases(dry_run=False):
    """短语逐词拼接剑桥音频；任一成分无剑桥音频则跳过，保留原文件。"""
    results = []
    with IDX_LOCK:
        phrase_keys = sorted(k for k, v in IDX.items()
                             if (" " in k or "-" in k) and v.get("f"))
    for key in phrase_keys:
        # 保留撇号缩写（it's / o'clock），连字符按构词成分拆分
        tokens = re.findall(r"[a-z]+(?:'[a-z]+)?", norm_key(key))
        parts = []
        missing = []
        with IDX_LOCK:
            for t in tokens:
                v = IDX.get(t) or {}
                if str(v.get("src", "")).startswith("cambridge") and v.get("f"):
                    p = os.path.join(ARCHIVE, v["f"])
                    if os.path.exists(p):
                        parts.append(p)
                        continue
                missing.append(t)
        if missing or not parts:
            results.append({"key": key, "status": "phrase-missing", "missing": missing})
            continue
        if dry_run:
            results.append({"key": key, "status": "phrase-dry-ok", "parts": len(parts)})
            continue
        with IDX_LOCK:
            fname = IDX[key]["f"]
        path = os.path.join(ARCHIVE, fname)
        before = md5(path) if os.path.exists(path) else ""
        data = b"".join(open(p, "rb").read() for p in parts)
        if not valid_mp3(data):
            results.append({"key": key, "status": "phrase-bad-mp3"})
            continue
        atomic_write(path, data)
        with IDX_LOCK:
            IDX[key] = {"f": fname, "src": "cambridge-concat",
                        "parts": tokens}
        results.append({"key": key, "status": "phrase-ok", "file": fname,
                        "size": len(data), "parts": len(parts),
                        "md5_before": before, "md5_after": md5(path)})
    return results


def sync_site():
    os.makedirs(SITE, exist_ok=True)
    copied = 0
    same = 0
    for name in os.listdir(ARCHIVE):
        if not name.lower().endswith(".mp3"):
            continue
        src = os.path.join(ARCHIVE, name)
        dst = os.path.join(SITE, name)
        if os.path.exists(dst) and md5(src) == md5(dst):
            same += 1
            continue
        shutil.copy2(src, dst)
        copied += 1
    return {"copied": copied, "same": same}


def save_index():
    with IDX_LOCK:
        tmp = IDX_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(IDX, f, ensure_ascii=False, indent=1)
        os.replace(tmp, IDX_PATH)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="只处理前 N 个词（小批验证）")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--force", action="store_true", help="强制重抓（即使已标 cambridge）")
    ap.add_argument("--dry-run", action="store_true", help="只探测 URL，不写文件")
    ap.add_argument("--skip-phrases", action="store_true")
    ap.add_argument("--skip-sync", action="store_true")
    args = ap.parse_args()

    global IDX
    with open(IDX_PATH, encoding="utf-8") as f:
        IDX = json.load(f)

    words = []
    if os.path.exists(WORDS_FILE):
        for line in open(WORDS_FILE, encoding="utf-8"):
            w = norm_key(line)
            if w and " " not in w and w not in words:
                words.append(w)
    # 索引里的单词也纳入，保证既有音频全部覆盖；
    # 额外抽取短语/连字符词中的带撇号成分（it's、o'clock），这些词 _cambridge_words.txt 里被拆开了。
    for k in sorted(IDX):
        for t in re.findall(r"[a-z]+(?:'[a-z]+)?", norm_key(k)):
            if t and t not in words:
                words.append(t)
    if args.limit:
        words = words[:args.limit]

    report = {
        "date": "2026-12-08",
        "source": "Cambridge Dictionary UK pronunciation",
        "limit": args.limit,
        "force": args.force,
        "dry_run": args.dry_run,
        "total_words": len(words),
        "results": [],
        "phrases": [],
        "sync": None,
    }

    log("待处理单词 %d（并发 %d）" % (len(words), args.workers))
    done = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(upgrade_one, w, args.force, args.dry_run): w for w in words}
        for fut in concurrent.futures.as_completed(futs):
            r = fut.result()
            report["results"].append(r)
            done += 1
            if done % 25 == 0 or done == len(words):
                log("进度 %d/%d" % (done, len(words)))
                if not args.dry_run:
                    save_index()

    if not args.skip_phrases:
        log("处理短语条目")
        report["phrases"] = upgrade_phrases(args.dry_run)

    if not args.dry_run:
        save_index()
        if not args.skip_sync:
            report["sync"] = sync_site()
            log("站点同步 %s" % report["sync"])

    from collections import Counter
    status = Counter(r["status"] for r in report["results"])
    phrase_status = Counter(r["status"] for r in report["phrases"])
    src = Counter(v.get("src") for v in IDX.values())
    report["summary"] = {
        "word_status": dict(status),
        "phrase_status": dict(phrase_status),
        "index_src": dict(src),
    }
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    suffix = "_dryrun" if args.dry_run else ""
    if args.limit:
        suffix += "_sample%d" % args.limit
    out = REPORT_PATH.replace(".json", suffix + ".json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    log("报告: %s" % out)
    log("词状态: %s" % dict(status))
    log("短语状态: %s" % dict(phrase_status))
    log("索引来源: %s" % dict(src))


if __name__ == "__main__":
    main()
