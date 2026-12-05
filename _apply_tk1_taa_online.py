# -*- coding: utf-8 -*-
"""把 48 篇重建底座的 TAA 版时间轴投影到 Think 1 现有 42 课站点。

范围：只改已有 42 课；不新增 6 篇口语，不改音频，不改文本。
改动：assets/subtitles（两套命名）、assets/timeline.json、data/tl、data/L、index.html 与 42 个篇章页的内联 DB.TL。
备份：写到底座目录 _site_backup_20261205/（在 git 仓库外）。
"""
import json
import pathlib
import re
import shutil

REPO = pathlib.Path(__file__).resolve().parent
SITE = REPO / "tk1"
BASE = pathlib.Path(r"E:\04 少儿原版课程\04 综合课程 THINK_1_A2\听读数据底座_重建_2026-12-01")
TAA = BASE / "06_TAA" / "字幕"
BACKUP = BASE / "_site_backup_20261205"
BACKUP.mkdir(parents=True, exist_ok=True)


def norm(s):
    return " ".join(str(s).split())


def backup(rel):
    src = SITE / rel
    if not src.exists():
        return
    dst = BACKUP / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists():
        shutil.copy2(src, dst)


manifest = json.load(open(BASE / "00_manifest/篇目清单.json", encoding="utf-8"))["rows"]
old_timeline = json.load(open(SITE / "assets/timeline.json", encoding="utf-8"))
pages = sorted(old_timeline, key=lambda x: int(x[1:]))
assert len(pages) == 42, "站点 timeline 应为 42 篇，实际 %d" % len(pages)
mf = {r["page"]: r for r in manifest}
assert all(p in mf for p in pages), "有站点页不在底座 manifest"

# 页面映射：data/L/U*-*.json 的 bookPage
L_BY_PAGE = {}
for f in sorted((SITE / "data/L").glob("U*-*.json")):
    d = json.load(open(f, encoding="utf-8"))
    pg = d.get("bookPage", "")
    if pg in pages:
        assert pg not in L_BY_PAGE, "data/L 重复页 %s" % pg
        L_BY_PAGE[pg] = f
assert set(L_BY_PAGE) == set(pages), "data/L 覆盖不全：缺 %s" % sorted(set(pages) - set(L_BY_PAGE))

new_timeline = {}
report = []
for pg in pages:
    num = pg[1:]
    aj = json.load(open(TAA / ("对齐_%s.json" % pg), encoding="utf-8"))
    new = aj["sentences"]
    src_lines = json.load(open(BASE / "01_TB源文本" / ("源文本_%s.json" % pg), encoding="utf-8"))["sentences"]
    assert len(new) == len(src_lines), "%s 句数不一致" % pg
    assert [norm(s["text"]) for s in new] == [norm(s) for s in src_lines], "%s TAA 文本≠源文本" % pg

    # 备份将被改的文件
    for rel in ["assets/timeline.json", "assets/subtitles/%s.srt" % pg,
                "assets/subtitles/tk1_%s.srt" % pg, "assets/subtitles/tk1_%s.lrc" % pg,
                "data/tl/tk1_%s.json" % pg, str(L_BY_PAGE[pg].relative_to(SITE)),
                "index.html"]:
        backup(rel)
    for h in (SITE / "篇章页").glob("*.html"):
        backup(str(h.relative_to(SITE)))

    # 字幕：两套命名都同步，避免旧文件残留
    shutil.copy2(TAA / (pg + ".srt"), SITE / "assets/subtitles" / (pg + ".srt"))
    shutil.copy2(TAA / (pg + ".srt"), SITE / "assets/subtitles" / ("tk1_" + pg + ".srt"))
    shutil.copy2(TAA / (pg + ".lrc"), SITE / "assets/subtitles" / ("tk1_" + pg + ".lrc"))

    # data/tl：保留原有文本与元数据，只替换时间
    tp = SITE / "data/tl" / ("tk1_%s.json" % pg)
    tl = json.load(open(tp, encoding="utf-8"))
    assert len(tl["sentences"]) == len(new), "%s data/tl 句数不一致" % pg
    for s, n in zip(tl["sentences"], new):
        assert norm(s["text"]) == norm(n["text"]), "%s data/tl 文本不一致" % pg
        s["start_s"] = n["start_s"]
        s["end_s"] = n["end_s"]
        s["dur_s"] = round(n["end_s"] - n["start_s"], 3)
    src_note = tl.get("source", "")
    if "TAA 边界合并" not in src_note:
        tl["source"] = (src_note + "；2026-12-05 TAA 高置信边界合并上线").strip("；")
    json.dump(tl, open(tp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # data/L：保留 conf/译文，只替换 t/t2
    lp = L_BY_PAGE[pg]
    lj = json.load(open(lp, encoding="utf-8"))
    assert len(lj["sentences"]) == len(new), "%s data/L 句数不一致" % pg
    for s, n in zip(lj["sentences"], new):
        assert norm(s["en"]) == norm(n["text"]), "%s data/L 文本不一致" % pg
        s["t"] = n["start_s"]
        s["t2"] = n["end_s"]
    json.dump(lj, open(lp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    new_timeline[pg] = [[n["start_s"], n["end_s"]] for n in new]
    report.append({"page": pg, "n": len(new), "adopted": sum(1 for n in new if n.get("time_src") == "taa")})

# timeline.json
json.dump(new_timeline, open(SITE / "assets/timeline.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)

# 内联 DB.TL：index.html + 所有篇章页
dbtl = "DB.TL=" + json.dumps(
    {str(int(pg[1:])): new_timeline[pg] for pg in pages},
    separators=(",", ":"), ensure_ascii=False) + ";"
pat = re.compile(r"DB\.TL=\{.*?\};", re.S)
html_files = [SITE / "index.html"] + sorted((SITE / "篇章页").glob("*.html"))
changed_html = []
for h in html_files:
    t = h.read_text(encoding="utf-8")
    t2, n = pat.subn(dbtl, t, count=1)
    if n != 1:
        raise SystemExit("DB.TL 替换失败：%s（匹配 %d）" % (h.name, n))
    if t2 != t:
        h.write_text(t2, encoding="utf-8")
        changed_html.append(h.name)

json.dump({"pages": len(pages), "sentences": sum(r["n"] for r in report),
           "taa_adopted": sum(r["adopted"] for r in report),
           "html_changed": len(changed_html), "per_page": report},
          open(BASE / "_site投影验收_20261205.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("DONE pages=%d sentences=%d taa_adopted=%d html_changed=%d backup=%s" %
      (len(pages), sum(r["n"] for r in report), sum(r["adopted"] for r in report),
       len(changed_html), BACKUP))
