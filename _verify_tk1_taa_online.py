# -*- coding: utf-8 -*-
"""验收 _apply_tk1_taa_online.py 的 42 课 TAA 站点投影。"""
import hashlib
import json
import pathlib
import re

REPO = pathlib.Path(__file__).resolve().parent
SITE = REPO / "tk1"
BASE = pathlib.Path(r"E:\04 少儿原版课程\04 综合课程 THINK_1_A2\听读数据底座_重建_2026-12-01")
TAA = BASE / "06_TAA" / "字幕"
mf = {r["page"]: r for r in json.load(open(BASE / "00_manifest/篇目清单.json", encoding="utf-8"))["rows"]}
timeline = json.load(open(SITE / "assets/timeline.json", encoding="utf-8"))
pages = sorted(timeline, key=lambda x: int(x[1:]))
errs = []
stat = {"pages": len(pages), "sentences": 0}

for pg in pages:
    new = json.load(open(TAA / ("对齐_%s.json" % pg), encoding="utf-8"))["sentences"]
    stat["sentences"] += len(new)
    exp = [[s["start_s"], s["end_s"]] for s in new]
    if timeline[pg] != exp:
        errs.append((pg, "timeline≠TAA"))
    # data/tl
    tl = json.load(open(SITE / "data/tl" / ("tk1_%s.json" % pg), encoding="utf-8"))
    if len(tl["sentences"]) != len(new):
        errs.append((pg, "data/tl 句数"))
    else:
        for i, (a, b) in enumerate(zip(tl["sentences"], new)):
            if abs(a["start_s"] - b["start_s"]) > 0.0005 or abs(a["end_s"] - b["end_s"]) > 0.0005:
                errs.append((pg, "data/tl 第%d句时间" % (i + 1)))
                break
    # data/L
    lfiles = [f for f in (SITE / "data/L").glob("U*-*.json")
              if json.load(open(f, encoding="utf-8")).get("bookPage") == pg]
    if len(lfiles) != 1:
        errs.append((pg, "data/L 映射 %d" % len(lfiles)))
    else:
        lj = json.load(open(lfiles[0], encoding="utf-8"))
        for i, (a, b) in enumerate(zip(lj["sentences"], new)):
            if abs(a["t"] - b["start_s"]) > 0.0005 or abs(a["t2"] - b["end_s"]) > 0.0005:
                errs.append((pg, "data/L 第%d句时间" % (i + 1)))
                break
    # 字幕文件
    for name, base_suffix in [(pg + ".srt", ".srt"), ("tk1_" + pg + ".srt", ".srt"),
                              ("tk1_" + pg + ".lrc", ".lrc")]:
        a = SITE / "assets/subtitles" / name
        b = TAA / (pg + base_suffix)
        if not a.exists() or a.read_bytes() != b.read_bytes():
            errs.append((pg, "字幕 " + name))
    # 音频只检查存在；站点音频是 64k 转码副本，与 manifest 原始源 md5 不同属预期。
    # 未改动由 git status 另行核验。
    audio = SITE / "assets" / ("tk1_%s.mp3" % pg)
    if not audio.exists():
        errs.append((pg, "站点音频缺失"))

# 内联 DB.TL
expect = "DB.TL=" + json.dumps({str(int(pg[1:])): timeline[pg] for pg in pages},
                               separators=(",", ":"), ensure_ascii=False) + ";"
htmls = [SITE / "index.html"] + sorted((SITE / "篇章页").glob("*.html"))
for h in htmls:
    t = h.read_text(encoding="utf-8")
    m = re.search(r"DB\.TL=.*", t)
    if not m or m.group(0) != expect:
        errs.append((h.name, "内联 DB.TL"))
    if "/* ==TL-DATA-END== */" not in t:
        errs.append((h.name, "TL-DATA-END 缺失"))
    if h.name == "index.html" and "书架首页 / 单元页" not in t:
        errs.append((h.name, "首页主脚本被吞"))

result = {"pages": stat["pages"], "sentences": stat["sentences"],
          "html_checked": len(htmls), "errors": errs}
json.dump(result, open(BASE / "_site投影验收_20261205_verify.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("VERIFY pages=%d sentences=%d html=%d errors=%d" %
      (stat["pages"], stat["sentences"], len(htmls), len(errs)))
for e in errs[:40]:
    print("  ERR", e)
