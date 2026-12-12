# -*- coding: utf-8 -*-
"""把 p096 页头改版复刻到 Think F / Think 1 全部篇章页。

改动：同一行左「Unit N · Pxx」、右篇章标题；删除「N 句 · N 段」统计。
幂等：已是新模板的页面跳过；保留每页原换行风格（F=CRLF、TK1=LF）。
"""
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
REPORT = os.path.join(ROOT, "reports", "篇章页页头全量复刻_2026-12-12.json")

OLD_CSS = ".titles{min-width:0;flex:1}"
NEW_CSS = (".titles{min-width:0;flex:1;display:flex;align-items:baseline;"
           "justify-content:space-between;gap:12px}")
OLD_H1_CSS = (".titles h1{font-size:16.5px;font-weight:800;white-space:nowrap;"
              "overflow:hidden;text-overflow:ellipsis}")
MID_H1_CSS = (".titles h1{font-size:16.5px;font-weight:800;white-space:nowrap;"
              "overflow:hidden;text-overflow:ellipsis;flex:1;text-align:right}")
NEW_H1_CSS = (".titles h1{font-size:16.5px;font-weight:800;white-space:nowrap;"
              "overflow:hidden;text-overflow:ellipsis;flex:1;text-align:right;"
              "min-width:0}")
OLD_SUB_CSS = ".titles .sub{font-size:11.5px;color:var(--ink3);font-family:var(--fnum)}"
NEW_SUB_CSS = (".titles .sub{font-size:11.5px;color:var(--ink3);font-family:var(--fnum);"
               "flex:none;white-space:nowrap}")
OLD_H1_RE = re.compile(
    r'<div class="titles">\s*<h1 id="tTitle">([^<]*)</h1>\s*'
    r'<div class="sub" id="tSub"></div>\s*</div>', re.S)
NEW_H1_RE = re.compile(
    r'<div class="titles">\s*<div class="sub" id="tSub"></div>\s*'
    r'<h1 id="tTitle">([^<]*)</h1>\s*</div>', re.S)
OLD_JS = ("$('tSub').textContent = B.u + ' · p' + PG + ' · ' + "
          "SEGS.length + ' 句 · ' + PARA.length + ' 段';")
NEW_JS = "$('tSub').textContent = B.u + ' · P' + PG;"


def newline_of(path):
    b = open(path, "rb").read()
    return "\r\n" if b.count(b"\r\n") == b.count(b"\n") and b.count(b"\n") else "\n"


def main():
    files = sorted(glob.glob(os.path.join(ROOT, "篇章页", "*.html")) +
                   glob.glob(os.path.join(ROOT, "tk1", "篇章页", "*.html")))
    report = {"total": len(files), "patched": 0, "already": 0, "files": [], "anomalies": []}
    for p in files:
        rel = os.path.relpath(p, ROOT).replace("\\", "/")
        nl = newline_of(p)
        s = open(p, encoding="utf-8").read()
        changes = []

        if OLD_CSS in s:
            s = s.replace(OLD_CSS, NEW_CSS, 1)
            changes.append("css")
        elif NEW_CSS not in s:
            report["anomalies"].append({"file": rel, "part": "css"})

        if OLD_H1_CSS in s:
            s = s.replace(OLD_H1_CSS, NEW_H1_CSS, 1)
            changes.append("h1css")
        elif MID_H1_CSS in s:
            s = s.replace(MID_H1_CSS, NEW_H1_CSS, 1)
            changes.append("h1css-minw")
        elif NEW_H1_CSS not in s:
            report["anomalies"].append({"file": rel, "part": "h1css"})

        if OLD_SUB_CSS in s:
            s = s.replace(OLD_SUB_CSS, NEW_SUB_CSS, 1)
            changes.append("subcss")
        elif NEW_SUB_CSS not in s:
            report["anomalies"].append({"file": rel, "part": "subcss"})

        m = OLD_H1_RE.search(s)
        if m:
            title = m.group(1)
            replacement = ('<div class="titles">\n'
                           '      <div class="sub" id="tSub"></div>\n'
                           '      <h1 id="tTitle">' + title + '</h1>\n'
                           '    </div>')
            s = s[:m.start()] + replacement + s[m.end():]
            changes.append("html")
        elif not NEW_H1_RE.search(s):
            report["anomalies"].append({"file": rel, "part": "html"})

        if OLD_JS in s:
            s = s.replace(OLD_JS, NEW_JS, 1)
            changes.append("js")
        elif NEW_JS not in s:
            report["anomalies"].append({"file": rel, "part": "js"})

        if changes:
            with open(p, "w", encoding="utf-8", newline=nl) as f:
                f.write(s)
            report["patched"] += 1
        else:
            report["already"] += 1
        report["files"].append({"file": rel, "changes": changes, "newline": repr(nl)})

    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print("total", report["total"], "patched", report["patched"],
          "already", report["already"], "anomalies", len(report["anomalies"]))
    for a in report["anomalies"][:20]:
        print("ANOMALY", a)
    print("report", REPORT)


if __name__ == "__main__":
    main()
