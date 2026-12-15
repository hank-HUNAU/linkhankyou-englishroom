# -*- coding: utf-8 -*-
"""静态验收：词汇诊断结果 / 档案环节精简（方案 C = P1+P2+P3）。"""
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
    "if (s !== 'fuzzy' && s !== 'unknown') return;",
    "${statusLabelEx(rec.status)} ｜ 已复习",
    "当前：${statusLabelEx(rec.status)} ｜ 错",
    "<td class=\"badge-cell ${cls}\">${statusLabelEx(s)}</td>",
    "<h3 class=\"ana-title\">词汇知识维度分布</h3>",
    "拼写near-miss",
    "待巩固 → 掌握",
    "会（含待巩固）",
    "两轨判据：① 自评轨",
    "const totalUncertain",
    "const totalNear",
    "<div class=\"k\">不确定</div>",
]
NEW_TOKENS = [
    "if (s === 'known' && !(rec.lastReviewAt && rec.nextReviewAt)) return;",
    "会（未稳固）→ 会（稳固）",
    "按间隔重复自动安排；答对拉长间隔，答错 5 分钟后重试。",
    "自评 <b>${c.passU ? '✓ 已完成' : '待完成'}</b>",
    "<h3 class=\"ana-title\">整体投入</h3>",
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
    tmp = tempfile.mkdtemp(prefix="vqresult_")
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
    rp = os.path.join(ROOT, "reports", "词汇诊断_结果档案精简_静态验收_2026-12-15.json")
    os.makedirs(os.path.dirname(rp), exist_ok=True)
    with open(rp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    return 0 if total_err == 0 and not js_bad else 1


if __name__ == "__main__":
    sys.exit(main())
