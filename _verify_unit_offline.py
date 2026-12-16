# -*- coding: utf-8 -*-
"""静态验收：站点离线缓存按单元下载（清单 + 单元卡圆环 + 断点续传代码）。"""
import collections
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
REPORT = os.path.join(ROOT, "reports", "站点离线缓存_按单元下载_静态验收_2026-12-15.json")


def check_manifest(rel, base, expected_kinds):
    path = os.path.join(ROOT, rel)
    m = json.load(open(path, encoding="utf-8"))
    errs = []
    if m.get("v") != "2026-12-15.4":
        errs.append("manifest-version:" + str(m.get("v")))
    if m.get("unitCount") != 12 or len(m.get("units") or {}) != 12:
        errs.append("units-count")
    top = {f["path"]: f for f in m.get("files") or []}
    used = set()
    per_unit = {}
    for k in [str(i) for i in range(1, 13)]:
        u = (m.get("units") or {}).get(k)
        if not u:
            errs.append("missing-unit:" + k)
            continue
        fs = u.get("files") or []
        if not fs:
            errs.append("empty-unit:" + k)
        if len(fs) != len(set(fs)):
            errs.append("dup-in-unit:" + k)
        if abs(sum(top[p]["bytes"] for p in fs if p in top) - u.get("bytes", -1)) > 1:
            errs.append("unit-bytes:" + k)
        # P1：每单元必须有 bundle 元数据，bundle 文件落盘且在单元 files 内
        b = u.get("bundle") or {}
        bp = b.get("path", "")
        if not bp or b.get("count", 0) < 1:
            errs.append("bundle-meta:" + k)
        if bp and (bp not in fs or bp not in top or not os.path.isfile(os.path.join(base, bp))):
            errs.append("bundle-file:" + k)
        if bp and abs(os.path.getsize(os.path.join(base, bp)) - b.get("bytes", -1)) > 1:
            errs.append("bundle-bytes:" + k)
        for p in fs:
            if p not in top:
                errs.append("missing-top-file:" + p)
            if not os.path.isfile(os.path.join(base, p)):
                errs.append("missing-disk-file:" + p)
        used.update(fs)
        per_unit[k] = collections.Counter(top[p]["kind"] for p in fs if p in top)
        if per_unit[k]["page"] < 4:
            errs.append("pages<4:" + k)
        if per_unit[k]["audio"] < 4:
            errs.append("audio<4:" + k)
        if per_unit[k]["vocab"] < 3:
            errs.append("vocab<3:" + k)
    if used != set(top):
        errs.append("top-not-equal-unit-union")
    if abs(sum(f["bytes"] for f in top.values()) - m.get("totalBytes", -1)) > 1:
        errs.append("total-bytes")
    kinds = collections.Counter(f["kind"] for f in top.values())
    for k, v in expected_kinds.items():
        if kinds.get(k, 0) != v:
            errs.append("kind-%s:%d!=%d" % (k, kinds.get(k, 0), v))
    if any(per_unit[k]["page"] < 4 for k in per_unit):
        errs.append("page-coverage")
    return {
        "file": rel, "version": m.get("v"), "units": len(m.get("units") or {}),
        "totalFiles": m.get("totalFiles"), "totalMB": round(m.get("totalBytes", 0) / 1024 / 1024, 1),
        "kinds": dict(kinds),
        "unitFiles": {k: len(v["files"]) for k, v in (m.get("units") or {}).items()},
        "errors": errs,
    }


def check_page(rel):
    p = os.path.join(ROOT, rel)
    s = open(p, encoding="utf-8").read()
    errs = []
    for tok in ("可学习", "olDownload", 'id="olBtn"', "离线模式", 'id="olStatus"', "移除全部离线内容"):
        if tok in s:
            errs.append("residual:" + tok)
    for tok in ('class="ol-ring"', "data-ol-ring", "function olToggleUnit(", "async function olRunUnit(",
                "async function olCacheCrossShell(", "function olPaintSettings(", "OL_MANIFEST.units",
                "断点续传", "已下载", "offline-manifest.json?cb=", "离线清单读取失败",
                "OL_BUNDLE_SPEEDUP_V1", "async function olUnpackBundle(",
                "worker(),worker(),worker(),worker(),worker(),worker(),worker(),worker()"):
        if tok not in s:
            errs.append("missing:" + tok)
    scripts = re.findall(r"<script[^>]*>(.*?)</script>", s, re.S)
    bad = []
    tmp = tempfile.mkdtemp(prefix="unitoff_")
    for i, js in enumerate(scripts):
        fp = os.path.join(tmp, "%s_%d.js" % (rel.replace("/", "_"), i))
        open(fp, "w", encoding="utf-8").write(js)
        r = subprocess.run(["node", "--check", fp], capture_output=True, text=True)
        if r.returncode:
            bad.append({"script": i, "err": r.stderr.strip().splitlines()[:3]})
    if bad:
        errs.append("js-syntax")
    return {"file": rel, "scripts": len(scripts), "js_bad": bad, "errors": errs}


def main():
    report = {"files": [], "errors": []}
    report["files"].append(check_manifest("offline-manifest.json", ROOT, {
        "shell": 6, "meta": 5, "icon": 3, "page": 49, "audio": 49,
        "subtitle": 64, "vocab": 48, "theme": 24, "word_audio": 1063, "bundle": 12,
    }))
    report["files"].append(check_manifest("tk1/offline-manifest.json", os.path.join(ROOT, "tk1"), {
        "shell": 5, "meta": 6, "icon": 3, "page": 48, "audio": 48,
        "subtitle": 144, "vocab": 42, "theme": 25, "data": 144, "word_audio": 1425, "bundle": 12,
    }))
    for rel in ("index.html", "tk1/index.html"):
        report["files"].append(check_page(rel))
    for f in report["files"]:
        if f["errors"]:
            report["errors"].append({"file": f["file"], "errors": f["errors"]})
    report["verdict"] = "PASS" if not report["errors"] else "FAIL"
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8", newline="\n") as fp:
        json.dump(report, fp, ensure_ascii=False, indent=2)
    for f in report["files"]:
        print(f["file"], "errors", len(f["errors"]), f.get("totalFiles", ""), f.get("scripts", ""))
        for e in f["errors"]:
            print("  ERR", e)
    print("VERDICT", report["verdict"])
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
