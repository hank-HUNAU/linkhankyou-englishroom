# -*- coding: utf-8 -*-
"""静态验收：词汇诊断学习环节精简（方案 C = P1+P2+P3）。

逐文件校验：重复 fuzzy-chip 已归并、徽章隐藏、提示文案归一、fuzzy 不再输出 review-tag；
同时抽取内联脚本供 node --check，确保批量补丁未破坏 JS。
"""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
VDIR = os.path.join(ROOT, "词汇诊断")
TKVDIR = os.path.join(ROOT, "tk1", "词汇诊断")

FZ_CSS = ".fuzzy-chip{position:absolute;top:0;left:0;font-size:10px;font-weight:800;padding:3px 9px;border-radius:10px 0 10px 0;background:#fef3c7;color:#b45309;border:1px solid rgba(217,119,6,.35);white-space:nowrap;}"
FZ_HTML = """    ${rec.status === 'fuzzy' ? '<div class="fuzzy-chip">待巩固</div>' : ''}"""
HINT_NEW = '<span class="hint-text" id="studyHintText">💡 逐词回忆，点卡片核对释义</span>'
RTAG_NEW = "  const rtag = rec.status === 'fuzzy' ? '' : `<div class=\"review-tag ${rst}\">${esc(reviewTagText(rec))}</div>`;"

OLD_TOKENS = [
    '<div class="upgrade-tag">↑ 待巩固</div>',
    "  const badges = mode === 'filter' ? '' :",
    '💡 先回忆意思，再点卡片查看释义',
    '💡 先回忆 · 点卡看释义',
    '💡 今日待复习 ${dueCount} 个 · 先回忆，再点卡片查看释义',
    '🔔 待复习 ${dueCount}',
    '  const rtag = `<div class="review-tag ${rst}">${esc(reviewTagText(rec))}</div>`;',
]


def files():
    out = [os.path.join(VDIR, "_模板_词汇诊断页.html")]
    out += sorted(glob.glob(os.path.join(VDIR, "词汇诊断_*.html")))
    out += sorted(glob.glob(os.path.join(TKVDIR, "词汇诊断_*.html")))
    return out


def check_file(p):
    b = open(p, "rb").read()
    nl = "CRLF" if b.count(b"\r\n") and b.count(b"\r\n") == b.count(b"\n") else "LF"
    errs = []
    if b"\r\r\n" in b:
        errs.append("CRCRLF")
    s = b.decode("utf-8")

    counts = {
        "fuzzy_css": s.count(FZ_CSS),
        "fuzzy_html": s.count(FZ_HTML),
        "hint_new": s.count(HINT_NEW),
        "rtag_new": s.count(RTAG_NEW),
        "badges_empty": s.count("  const badges = '';"),
        "upgrade_new": s.count('<div class="upgrade-tag">↑ 已记入会</div>'),
    }
    if counts["fuzzy_css"] != 1:
        errs.append("fuzzy_css=" + str(counts["fuzzy_css"]))
    if counts["fuzzy_html"] != 1:
        errs.append("fuzzy_html=" + str(counts["fuzzy_html"]))
    if counts["hint_new"] != 1:
        errs.append("hint_new=" + str(counts["hint_new"]))
    if counts["rtag_new"] != 1:
        errs.append("rtag_new=" + str(counts["rtag_new"]))
    if counts["badges_empty"] != 1:
        errs.append("badges_empty=" + str(counts["badges_empty"]))
    if counts["upgrade_new"] != 1:
        errs.append("upgrade_new=" + str(counts["upgrade_new"]))
    for tok in OLD_TOKENS:
        if tok in s:
            errs.append("residual:" + tok)

    scripts = re.findall(r"<script[^>]*>(.*?)</script>", s, re.S)
    return errs, len(scripts), scripts, nl, counts


def main():
    fs = files()
    tmp = tempfile.mkdtemp(prefix="vqstudy_")
    total_err = 0
    js_bad = []
    nl_count = {"LF": 0, "CRLF": 0}
    script_count = 0
    report = {"total": len(fs), "files": [], "errors": []}
    for p in fs:
        rel = os.path.relpath(p, ROOT).replace("\\", "/")
        errs, nscript, scripts, nl, counts = check_file(p)
        nl_count[nl] += 1
        script_count += nscript
        is_tpl = "_模板_" in rel
        for i, js in enumerate(scripts):
            if is_tpl and "__RAW__" in js:
                continue
            fp = os.path.join(tmp, "s_%d_%d.js" % (fs.index(p), i))
            with open(fp, "w", encoding="utf-8") as f:
                f.write(js)
            r = subprocess.run(["node", "--check", fp], capture_output=True, text=True)
            if r.returncode != 0:
                js_bad.append((rel, i, r.stderr.strip().splitlines()[:3]))
        if errs:
            total_err += 1
            report["errors"].append({"file": rel, "errors": errs})
        report["files"].append({
            "file": rel, "nl": nl, "scripts": nscript, "counts": counts, "errors": errs,
        })

    print("files", len(fs), "nl", nl_count, "scripts", script_count)
    print("structure_error_files", total_err, "js_error_scripts", len(js_bad))
    for e in report["errors"][:20]:
        print("  ERR", e["file"], e["errors"])
    for rel, i, msg in js_bad[:20]:
        print("  JSERR", rel, i, msg)
    rp = os.path.join(ROOT, "reports", "词汇诊断_学习环节精简_静态验收_2026-12-14.json")
    os.makedirs(os.path.dirname(rp), exist_ok=True)
    with open(rp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    return 0 if total_err == 0 and not js_bad else 1


if __name__ == "__main__":
    sys.exit(main())
