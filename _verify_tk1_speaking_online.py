# -*- coding: utf-8 -*-
"""Think 1 48 课（含 6 篇口语）静态总验收。只读。"""
import hashlib
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent
SITE = ROOT / "tk1"
BASE = pathlib.Path(r"E:\04 少儿原版课程\04 综合课程 THINK_1_A2\听读数据底座_重建_2026-12-01")
ORAL = ["p018", "p036", "p054", "p072", "p090", "p108"]
SLUG = {"p018": "freeactivities", "p036": "apologising", "p054": "suggestions",
        "p072": "repetition", "p090": "compliments", "p108": "sympathising"}
LID = {"p018": "U1-4", "p036": "U3-4", "p054": "U5-4", "p072": "U7-4",
       "p090": "U9-4", "p108": "U11-4"}
MF = {r["page"]: r for r in json.load(open(BASE / "00_manifest/篇目清单.json", encoding="utf-8"))["rows"]}
TR = json.load(open(BASE / "06_TAA/译文表_口语_20261205.json", encoding="utf-8"))


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def obj_span(t, marker, start=0):
    i = t.find(marker, start)
    assert i >= 0, marker
    j = t.find("{", i)
    depth, k, instr = 0, j, False
    while k < len(t):
        c = t[k]
        if instr:
            if c == "\\":
                k += 2
                continue
            if c == '"':
                instr = False
        else:
            if c == '"':
                instr = True
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return j, k + 1
        k += 1
    raise AssertionError(marker)


errs = []
def chk(cond, label):
    if not cond:
        errs.append(label)


timeline = load(SITE / "assets/timeline.json")
rep = load(SITE / "_adapt_report.json")
be = load(SITE / "_book_extra.json")
bank = load(SITE / "_quiz_bank.json")
cat = load(SITE / "catalog.json")
pages = sorted(timeline, key=lambda x: int(x[1:]))
lessons = rep["lessons"]

chk(len(pages) == 48, "timeline 篇数 %d" % len(pages))
chk(sum(len(v) for v in timeline.values()) == 1634, "timeline 句数 %d" % sum(len(v) for v in timeline.values()))
chk(len(lessons) == 48, "lessons 数 %d" % len(lessons))
chk(len({x["lid"] for x in lessons}) == 48, "lid 重复")
chk(len({x["page"] for x in lessons}) == 48, "page 重复")
chk(set(pages) == {x["page"] for x in lessons}, "lessons/timeline 页集合不一致")
chk(len(be["book"]) == 48 and len(be["ug"]) == 48, "book_extra 覆盖")
chk(cat["courses"][0]["lessons"] == 48, "catalog lessons")
chk(len({k for k, v in bank.items() if isinstance(v, dict) and "quiz" in v}) == 48, "题库键数")
chk(sum(len(v["quiz"]) for k, v in bank.items() if isinstance(v, dict) and "quiz" in v) == 449, "题库题数")

# 每篇四层数据、字幕、音频、译文与 arts 拼接
for pg in pages:
    p3 = pg[1:]
    num = int(p3)
    tl = load(SITE / "data/tl" / ("tk1_%s.json" % pg))
    zh = load(SITE / "data/zh" / ("译文_tk1_%s.json" % pg))
    lfiles = [f for f in (SITE / "data/L").glob("U*-*.json")
              if load(f).get("bookPage") == pg]
    chk(len(lfiles) == 1, pg + " data/L 映射 %d" % len(lfiles))
    if not lfiles:
        continue
    lj = load(lfiles[0])
    n = len(tl["sentences"])
    chk(n == len(zh["entries"]) == len(lj["sentences"]) == len(timeline[pg]),
        "%s 句数 tl=%d zh=%d L=%d timeline=%d" % (pg, n, len(zh["entries"]), len(lj["sentences"]), len(timeline[pg])))
    chk(all(e["zh"] for e in zh["entries"]), pg + " 缺译文")
    chk(all(a["en"] == b["en"] for a, b in zip(zh["entries"], lj["sentences"])), pg + " zh/L 英文不一致")
    chk(all(a["zh"] == b["zh"] for a, b in zip(zh["entries"], lj["sentences"])), pg + " zh/L 中文不一致")
    chk(all(abs(a["start_s"] - b["t"]) < 0.0005 and abs(a["end_s"] - b["t2"]) < 0.0005
            for a, b in zip(tl["sentences"], lj["sentences"])), pg + " tl/L 时间不一致")
    arts = [s for para in be["book"][p3]["arts"] for s in para]
    chk(arts == [s["text"] for s in tl["sentences"]], pg + " arts 拼接≠句级文本")
    for rel in ("assets/tk1_%s.mp3" % pg, "assets/subtitles/p%s.srt" % p3,
                "assets/subtitles/tk1_%s.srt" % pg, "assets/subtitles/tk1_%s.lrc" % pg):
        chk((SITE / rel).exists() and (SITE / rel).stat().st_size > 0, pg + " 缺资源 " + rel)

# 口语专项
for pg in ORAL:
    p3 = pg[1:]
    num = int(p3)
    chk(pg in timeline, pg + " 未进 timeline")
    chk(pg in bank and bank[pg]["quiz"] == [], pg + " 题库口径")
    chk("无客观答案键" in bank[pg].get("src", ""), pg + " 题库留痕")
    src = pathlib.Path(MF[pg]["audio_abs"])
    chk(src.exists() and md5(src) == MF[pg]["md5"], pg + " 源音频 md5 变化")
    tr = TR[pg]
    zhdoc = load(SITE / "data/zh" / ("译文_tk1_%s.json" % pg))
    chk(len(tr) == len(zhdoc["entries"]), pg + " 译文条数")
    chk(all(re.search(r"[\u4e00-\u9fff]", z) for z in tr), pg + " 译文无中文")
    chk(not any(re.search(r"[A-Za-z]{3,}", z) for z in tr), pg + " 译文残留英文")
    chk(all(not re.search(r"flow=dictate|逐句听写|dictate", (SITE / "篇章页" / f).read_text(encoding="utf-8"))
            for f in [x.name for x in (SITE / "篇章页").glob("读写_tk1_%s_*.html" % p3)]), pg + " 篇章页听写残留")

# index.html 数据块
idx = (SITE / "index.html").read_text(encoding="utf-8")
for name, want in (("FOLLOW_FILES", 48), ("FOLLOW_META", 48)):
    m = re.search(r"window\.%s=(\{.*?\});" % name, idx)
    chk(bool(m), name + " 缺失")
    if m:
        chk(len(json.loads(m.group(1))) == want, name + " 数量 %d" % len(json.loads(m.group(1))))
for unit in (1, 3, 5, 7, 9, 11):
    m = re.search(r'Object\.assign\(PASSAGES, \{"%d":(\[.*?\])\}\);' % unit, idx)
    chk(bool(m), "PASSAGES U%d 缺失" % unit)
    if m:
        arr = json.loads(m.group(1))
        chk(len(arr) == 4, "PASSAGES U%d 篇数 %d" % (unit, len(arr)))
        chk(sum(1 for x in arr if x["kind"] == "口语") == 1, "PASSAGES U%d 口语缺失" % unit)
for pg in ORAL:
    p3 = pg[1:]
    chk(("读写_tk1_%s_%s.html" % (p3, SLUG[pg])) in idx, pg + " FOLLOW_FILES 页未接线")
chk("/* ==TL-DATA-END== */" in idx and "书架首页 / 单元页" in idx, "首页脚本边界")

# 篇章页数量与内联译文
htmls = sorted((SITE / "篇章页").glob("读写_tk1_*.html"))
chk(len(htmls) == 48, "篇章页数 %d" % len(htmls))
for pg in ORAL:
    p3 = pg[1:]
    f = SITE / "篇章页" / ("读写_tk1_%s_%s.html" % (p3, SLUG[pg]))
    chk(f.exists(), pg + " 篇章页缺失")
    if not f.exists():
        continue
    t = f.read_text(encoding="utf-8")
    s, e = obj_span(t, "var DB=")
    db = json.loads(t[s:e])
    en_keys = {e2["en"] for e2 in load(SITE / "data/zh" / ("译文_tk1_%s.json" % pg))["entries"]}
    chk(set(db["ZH"]) == en_keys, pg + " 页面 DB.ZH 键不一致")
    chk(("var PG=%d;" % int(p3)) in t, pg + " PG 不一致")
    chk("<title>%s</title>" % load(SITE / "data/tl" / ("tk1_%s.json" % pg))["title"] in t, pg + " title 不一致")

result = {"status": "PASS" if not errs else "FAIL", "pages": len(pages),
          "sentences": sum(len(v) for v in timeline.values()),
          "oral_pages": len(ORAL), "oral_sentences": sum(len(TR[p]) for p in ORAL),
          "html": len(htmls), "errors": errs}
dump_path = BASE / "_site投影验收_20261205_口语_verify.json"
json.dump(result, open(dump_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("VERIFY48 %s pages=%d sentences=%d oral=%d/%d html=%d errors=%d" %
      (result["status"], len(pages), result["sentences"], len(ORAL),
       result["oral_sentences"], len(htmls), len(errs)))
for e in errs[:40]:
    print("  ERR", e)
