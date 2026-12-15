# -*- coding: utf-8 -*-
"""剑桥词音上线前静态验收：音频/索引/页面/清单/缓存版本一次核完。"""
import glob
import hashlib
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
ARCHIVE = os.path.normpath(os.path.join(ROOT, "..", "00_词汇音频"))
SITE = os.path.join(ROOT, "assets", "word_audio")
IDX_PATH = os.path.join(ARCHIVE, "audio_index.json")
JS_PATH = os.path.join(ROOT, "assets", "word_audio_index.js")
REPORT = os.path.join(ROOT, "reports", "剑桥词音验收_2026-12-08.json")


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(65536), b""):
            h.update(c)
    return h.hexdigest()


def valid_mp3(path):
    with open(path, "rb") as f:
        b = f.read(4)
    return len(b) >= 3 and (b[:3] == b"ID3" or b[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2", b"\xff\xfa"))


def main():
    errors = []
    checks = {}

    idx = json.load(open(IDX_PATH, encoding="utf-8"))
    cam = {k: v for k, v in idx.items() if str(v.get("src", "")).startswith("cambridge")}
    checks["index_total"] = len(idx)
    checks["cambridge_entries"] = len(cam)
    if len(cam) < 900:
        errors.append("cambridge_entries too low: %d" % len(cam))

    # 音频文件存在 / 有效 / 双份一致
    bad_header, missing = [], []
    for k, v in cam.items():
        for base in (ARCHIVE, SITE):
            p = os.path.join(base, v["f"])
            if not os.path.isfile(p):
                missing.append(os.path.relpath(p, ROOT))
            elif not valid_mp3(p):
                bad_header.append(os.path.relpath(p, ROOT))
    checks["cambridge_missing_files"] = len(missing)
    checks["cambridge_bad_header"] = len(bad_header)
    if missing:
        errors.append("missing cambridge files: %d" % len(missing))
    if bad_header:
        errors.append("bad mp3 header: %d" % len(bad_header))

    archive_names = sorted(n for n in os.listdir(ARCHIVE) if n.lower().endswith(".mp3"))
    site_names = sorted(n for n in os.listdir(SITE) if n.lower().endswith(".mp3"))
    diff = [n for n in set(archive_names) | set(site_names)
            if n not in archive_names or n not in site_names
            or md5(os.path.join(ARCHIVE, n)) != md5(os.path.join(SITE, n))]
    checks["archive_mp3"] = len(archive_names)
    checks["site_mp3"] = len(site_names)
    checks["archive_site_diff"] = len(diff)
    if diff:
        errors.append("archive/site differ: %d" % len(diff))

    # 共享 JS
    checks["shared_js_exists"] = os.path.isfile(JS_PATH)
    if not checks["shared_js_exists"]:
        errors.append("missing assets/word_audio_index.js")
    else:
        js = open(JS_PATH, encoding="utf-8").read()
        checks["shared_js_bytes"] = len(js.encode("utf-8"))
        checks["shared_js_has_helper"] = "window.wordAudioSpeak" in js
        checks["shared_js_youdao"] = "youdao" in js.lower()
        if not checks["shared_js_has_helper"]:
            errors.append("shared js missing wordAudioSpeak")
        if checks["shared_js_youdao"]:
            errors.append("shared js still references youdao")

    # 页面接入
    targets = []
    targets += sorted(glob.glob(os.path.join(ROOT, "词汇诊断", "*.html")))
    targets += sorted(glob.glob(os.path.join(ROOT, "00_主题词汇", "词汇诊断_theme_u*.html")))
    targets += sorted(glob.glob(os.path.join(ROOT, "tk1", "词汇诊断", "*.html")))
    targets += sorted(glob.glob(os.path.join(ROOT, "tk1", "00_主题词汇", "词汇诊断_theme_u*.html")))
    diagnostic_targets = list(targets)
    page_stats = {"total": 0, "script": 0, "prefix": 0, "prefix_expected": 0,
                  "inline_voice": 0, "youdao_inline": 0}
    for p in targets:
        if not os.path.isfile(p):
            continue
        s = open(p, encoding="utf-8").read()
        page_stats["total"] += 1
        norm = p.replace("\\", "/")
        expected_src = "../../assets/word_audio_index.js" if "/tk1/" in norm else "../assets/word_audio_index.js"
        if 'src="' + expected_src + '"' in s:
            page_stats["script"] += 1
        if p in diagnostic_targets and "function speak(" in s:
            page_stats["prefix_expected"] += 1
            if "window.wordAudioSpeak && window.wordAudioSpeak(text, rate)" in s:
                page_stats["prefix"] += 1
        if "window.VOICE=" in s:
            page_stats["inline_voice"] += 1
            if "youdao" in s[s.find("window.VOICE="):s.find("window.VOICE=") + 200000].lower():
                page_stats["youdao_inline"] += 1
    checks["pages"] = page_stats
    if page_stats["script"] != page_stats["total"]:
        errors.append("script injection incomplete: %d/%d" % (page_stats["script"], page_stats["total"]))
    if page_stats["prefix"] != page_stats["prefix_expected"]:
        errors.append("speak prefix incomplete: %d/%d" % (page_stats["prefix"], page_stats["prefix_expected"]))
    if page_stats["youdao_inline"]:
        errors.append("inline VOICE still has youdao: %d" % page_stats["youdao_inline"])

    tk1 = open(os.path.join(ROOT, "tk1", "主题词汇.html"), encoding="utf-8").read()
    checks["tk1_speak_button"] = "00_主题词汇/词汇诊断_theme_u" in tk1 and "location.replace" in tk1
    checks["tk1_term_leftover"] = "主题词汇'" in tk1 or "主题词汇 · Think 1" in tk1
    if not checks["tk1_speak_button"]:
        errors.append("tk1 legacy theme redirect missing")
    if checks["tk1_term_leftover"]:
        errors.append("tk1 theme page still says 主题词汇")

    # 离线清单 / SW
    for label, path in (("thinkf", os.path.join(ROOT, "offline-manifest.json")),
                        ("think1", os.path.join(ROOT, "tk1", "offline-manifest.json"))):
        d = json.load(open(path, encoding="utf-8"))
        paths = [f["path"] for f in d["files"]]
        checks[label + "_manifest_v"] = d.get("v")
        checks[label + "_manifest_files"] = len(paths)
        checks[label + "_manifest_bytes"] = d.get("totalBytes")
        checks[label + "_word_audio"] = sum(1 for x in paths if "word_audio" in x)
        checks[label + "_word_index"] = any("word_audio_index.js" in x for x in paths)
        if not checks[label + "_word_index"]:
            errors.append(label + " manifest missing word_audio_index.js")
        if checks[label + "_word_audio"] < 1000:
            errors.append(label + " manifest word audio count low")
        if len(d.get("units") or {}) != 12:
            errors.append(label + " manifest units != 12")
    for label, path in (("thinkf", os.path.join(ROOT, "sw.js")),
                        ("think1", os.path.join(ROOT, "tk1", "sw.js"))):
        s = open(path, encoding="utf-8").read()
        m = re.search(r"const V\s*=\s*'([^']+)'", s)
        checks[label + "_sw_v"] = m.group(1) if m else ""
        if checks[label + "_sw_v"] != checks[label + "_manifest_v"]:
            errors.append(label + " sw version mismatch")

    out = {"status": "PASS" if not errors else "FAIL", "errors": errors, "checks": checks}
    with open(REPORT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(out["status"], "errors", len(errors))
    print(json.dumps(checks, ensure_ascii=False, indent=2))
    if errors:
        print("ERRORS:")
        for e in errors:
            print(" -", e)
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
