# -*- coding: utf-8 -*-
"""静态验收：两站单元词汇已切到最新四步词汇诊断页（24 页）。"""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(ROOT, "词汇诊断", "_模板_词汇诊断页.html")
REPORT = os.path.join(ROOT, "reports", "单元词汇最新页面_静态验收_2026-12-15.json")

OLD = ["眼熟", 'data-act="fuzzy"', "三档状态", "分页自动翻页"]
NEW = ["uiTier", "function testModeLabel(", 'data-act="known"', "<h3>本轮结果</h3>",
       '<h3 class="ana-title">整体投入</h3>', "function statusLabel(s)"]
PLACEHOLDERS = ["__PAGETITLE__", "__UNIT_NO__", "__NWORDS__", "__KEY__", "__TITLE__", "__CATS__", "/*__RAW__*/", "/*__CATS__*/"]


def pages():
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, "00_主题词汇", "词汇诊断_theme_u*.html"))):
        out.append(("TF", p))
    for p in sorted(glob.glob(os.path.join(ROOT, "tk1", "00_主题词汇", "词汇诊断_theme_u*.html"))):
        out.append(("TK1", p))
    return out


def check_page(site, p, tmp, idx):
    s = open(p, encoding="utf-8").read()
    errs = []
    n = int(re.search(r"theme_u(\d+)\.html$", p).group(1))
    if "const PASSAGE = {" not in s or ("key: \"theme_u%d\"" % n) not in s:
        errs.append("key")
    title = "Unit %d · 单元词汇" % n
    tm = re.search(r'title:\s*("(?:[^"\\]|\\.)*")', s)
    try:
        page_title = json.loads(tm.group(1)) if tm else ""
    except Exception:
        page_title = ""
    if page_title != title:
        errs.append("title:%r" % page_title)
    for ph in PLACEHOLDERS:
        if ph in s:
            errs.append("placeholder:" + ph)
    for tok in OLD:
        if tok in s:
            errs.append("old:" + tok)
    for tok in NEW:
        if tok not in s:
            errs.append("missing:" + tok)
    if s.count("</script>") != 5 or s.count("<\\/script>") != 1:
        errs.append("script-closing-count")
    exp_audio = "../../assets/word_audio_index.js" if site == "TK1" else "../assets/word_audio_index.js"
    exp_audit = "../词汇诊断/干扰项审校.js"
    if ('src="%s"' % exp_audio) not in s:
        errs.append("audio-script:" + exp_audio)
    if ('src="%s"' % exp_audit) not in s:
        errs.append("audit-script:" + exp_audit)
    scripts = re.findall(r"<script[^>]*>(.*?)</script>", s, re.S)
    bad = []
    for i, js in enumerate(scripts):
        if not js.strip():
            continue
        fp = os.path.join(tmp, "t_%d_%d.js" % (idx, i))
        open(fp, "w", encoding="utf-8").write(js)
        r = subprocess.run(["node", "--check", fp], capture_output=True, text=True)
        if r.returncode:
            bad.append({"script": i, "err": r.stderr.strip().splitlines()[:3]})
    if bad:
        errs.append("js-syntax")
    raw = json.loads(re.search(r"const RAW\s*=\s*(\[.*?\]);", s, re.S).group(1))
    cats = json.loads(re.search(r"const CATS\s*=\s*(\[.*?\]);", s, re.S).group(1))
    return {
        "site": site, "file": os.path.relpath(p, ROOT).replace("\\", "/"), "unit": n,
        "words": len(raw), "cats": len(cats), "scripts": len(scripts), "errors": errs,
        "rawHeaders": raw and raw[0],
    }


def main():
    tmp = tempfile.mkdtemp(prefix="themelatest_")
    report = {"pages": [], "entry": [], "errors": []}
    all_pages = pages()
    if len(all_pages) != 24:
        report["errors"].append("page-count:%d" % len(all_pages))
    for i, (site, p) in enumerate(all_pages):
        x = check_page(site, p, tmp, i)
        report["pages"].append(x)
        if x["errors"]:
            report["errors"].append({"file": x["file"], "errors": x["errors"]})

    # 入口检查
    tk1_idx = open(os.path.join(ROOT, "tk1", "index.html"), encoding="utf-8").read()
    tf_idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    entry_checks = [
        ("TF-index-entry", "00_主题词汇/词汇诊断_' + themeKey(unitKey) + '.html" in tf_idx),
        ("TK1-index-entry", "00_主题词汇/词汇诊断_' + themeKey(unitKey) + '.html" in tk1_idx),
        ("TK1-legacy-redirect", "00_主题词汇/词汇诊断_theme_u' + u + '.html" in open(os.path.join(ROOT, "tk1", "主题词汇.html"), encoding="utf-8").read()),
    ]
    for n, ok in entry_checks:
        report["entry"].append({"name": n, "pass": ok})
        if not ok:
            report["errors"].append("entry:" + n)

    # 离线清单包含每单元最新单元词汇页 + 审校脚本
    for rel, prefix in (("offline-manifest.json", ""), ("tk1/offline-manifest.json", "")):
        m = json.load(open(os.path.join(ROOT, rel), encoding="utf-8"))
        if m.get("v") != "2026-12-15.3":
            report["errors"].append("manifest-v:" + rel)
        for k in [str(i) for i in range(1, 13)]:
            want = "00_主题词汇/词汇诊断_theme_u%s.html" % k
            if want not in m["units"][k]["files"]:
                report["errors"].append("manifest-unit-theme:%s:%s" % (rel, k))
        top = {f["path"] for f in m["files"]}
        if "词汇诊断/干扰项审校.js" not in top:
            report["errors"].append("manifest-missing-audit-js:" + rel)

    report["verdict"] = "PASS" if not report["errors"] else "FAIL"
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print("pages", len(all_pages), "verdict", report["verdict"], "errors", len(report["errors"]))
    for e in report["errors"][:30]:
        print("  ERR", e)
    for x in report["pages"][:3] + report["pages"][12:15]:
        print(" ", x["file"], x["words"], x["cats"], x["scripts"], "errors", len(x["errors"]))
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
