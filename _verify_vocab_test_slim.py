# -*- coding: utf-8 -*-
"""静态验收：词汇诊断测试环节精简（方案 C = P1+P2+P3）。"""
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
    "从三组各抽几题",
    "`当前状态：${statusLabel(curStatus)}`",
    "statusLabelEx(newStatus)",
    "用时 ${fmtMs(timeMs)}",
    "<h3>本轮状态变化</h3>",
    "<h3>需要复习的单词",
    "全部答对，太棒了！",
    "系统会在测试后区分「待巩固」与「掌握」",
    "msg = '↑ 已记入「会」· 待巩固';",
    "msg = '↓ 已标记「待巩固」';",
]
NEW_TOKENS = [
    "从各档词汇中抽题，快速检查整体状态",
    "`题型：${testModeLabel(effectiveMode, w)}`",
    "function testModeLabel(mode, w){",
    "<h2 class=\"sec-title\">按当前掌握情况选题型</h2>",
    "会与不会的题目类型不同；答错后会自动安排再次复习。",
    "msg = '↑ 已记入「会」';",
    "msg = '↓ 需再复习';",
    "<h3>本轮结果</h3>",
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

    for tok in OLD_TOKENS:
        if tok in s:
            errs.append("residual:" + tok)
    for tok in NEW_TOKENS:
        n = s.count(tok)
        if n != 1:
            errs.append("count:" + tok + "=" + str(n))

    scripts = re.findall(r"<script[^>]*>(.*?)</script>", s, re.S)
    return errs, len(scripts), scripts, nl


def main():
    fs = files()
    tmp = tempfile.mkdtemp(prefix="vqtest_")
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
        report["files"].append({"file": rel, "nl": nl, "scripts": nscript, "errors": errs})

    print("files", len(fs), "nl", nl_count, "scripts", script_count)
    print("structure_error_files", total_err, "js_error_scripts", len(js_bad))
    for e in report["errors"][:20]:
        print("  ERR", e["file"], e["errors"])
    for rel, i, msg in js_bad[:20]:
        print("  JSERR", rel, i, msg)
    rp = os.path.join(ROOT, "reports", "词汇诊断_测试环节精简_静态验收_2026-12-14.json")
    os.makedirs(os.path.dirname(rp), exist_ok=True)
    with open(rp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    return 0 if total_err == 0 and not js_bad else 1


if __name__ == "__main__":
    sys.exit(main())
