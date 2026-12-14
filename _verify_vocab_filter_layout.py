# -*- coding: utf-8 -*-
"""静态验收：词汇诊断筛选精简 + 顶栏方案B。
逐文件校验结构断言 + 残留 + 换行；抽出内联脚本落临时目录供 node --check。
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

OLD_TOKENS = [
    "data-shownat", "filterTime", "filterChanges",
    "即将进入下一组", "进入下一组…", "三档状态对应", "不会的词清零",
    'data-act="fuzzy"', "眼熟",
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

    # 顶栏结构
    if 'class="topbar"' not in s:
        errs.append("no-topbar")
    if 'id="backBtn"' not in s:
        errs.append("no-backBtn")
    if 'class="top-line"' not in s:
        errs.append("no-top-line")
    if s.count(".top-line { display:flex") != 1:
        errs.append("top-line-css-count=" + str(s.count(".top-line { display:flex")))
    if 'id="topLoc"' not in s:
        errs.append("no-topLoc")
    if "getElementById('topLoc')" not in s:
        errs.append("no-topLoc-js")
    if "const cls = uiTier(st);" not in s:
        errs.append("no-two-tier-cls")

    # 残留
    for tok in OLD_TOKENS:
        if tok in s:
            errs.append("residual:" + tok)

    # 自动翻页
    if "autoAdvanceTimer = setTimeout" in s:
        errs.append("auto-advance-still-on")
    if "点右侧箭头进入下一组" not in s:
        errs.append("no-manual-hint")

    # 内联脚本
    scripts = re.findall(r"<script[^>]*>(.*?)</script>", s, re.S)
    return errs, len(scripts), scripts, nl

def main():
    fs = files()
    tmp = tempfile.mkdtemp(prefix="vqcheck_")
    total_err = 0
    js_bad = []
    nl_count = {"LF": 0, "CRLF": 0}
    script_count = 0
    report = {"total": len(fs), "files": [], "errors": []}
    for p in fs:
        rel = os.path.relpath(p, ROOT).replace("\\", "/")
        errs, nscript, scripts, nl = check_file(p)
        nl_count[nl] += 1
        script_count += nscript
        is_tpl = "_模板_" in rel
        for i, js in enumerate(scripts):
            if is_tpl and "__RAW__" in js:
                continue  # 模板占位符脚本，非实际页面，跳过
            fp = os.path.join(tmp, "s_%d_%d.js" % (fs.index(p), i))
            with open(fp, "w", encoding="utf-8") as f:
                f.write(js)
            r = subprocess.run(["node", "--check", fp], capture_output=True, text=True)
            if r.returncode != 0:
                js_bad.append((rel, i, r.stderr.strip().splitlines()[:3]))
        if errs:
            total_err += 1
            report["errors"].append({"file": rel, "errors": errs})
        report["files"].append({"file": rel, "nl": nl, "scripts": nscript, "errors": errs})

    print("files", len(fs), "nl", nl_count, "scripts", script_count)
    print("structure_error_files", total_err, "js_error_scripts", len(js_bad))
    for e in report["errors"][:20]:
        print("  ERR", e["file"], e["errors"])
    for rel, i, msg in js_bad[:20]:
        print("  JSERR", rel, i, msg)
    rp = os.path.join(ROOT, "reports", "词汇诊断_筛选精简与顶栏改版_静态验收_2026-12-14.json")
    os.makedirs(os.path.dirname(rp), exist_ok=True)
    with open(rp, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    return 0 if total_err == 0 and not js_bad else 1

if __name__ == "__main__":
    sys.exit(main())
