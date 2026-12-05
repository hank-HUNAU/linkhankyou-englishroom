# -*- coding: utf-8 -*-
"""把重建底座 6 篇口语上线到 Think 1 站点（48 课 / 1634 句）。

最小增量：不重跑 42 课生成器，不覆盖既有数据；只新增 6 篇的四层数据、
音频/字幕、独立篇章页，并外科式修改 index.html 的 PASSAGES / FOLLOW_* / DB.TL。
时间轴口径统一取 06_TAA/字幕，与 12-05 已上线的 42 课一致。
"""
import hashlib
import json
import pathlib
import re
import shutil
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent
SITE = ROOT / "tk1"
BASE = pathlib.Path(r"E:\04 少儿原版课程\04 综合课程 THINK_1_A2\听读数据底座_重建_2026-12-01")
TAA = BASE / "06_TAA" / "字幕"
BACKUP = BASE / "_site_backup_20261205_speaking"
AUDIO_WORK = BASE / "_site_audio_oral_20261205"
FFMPEG = pathlib.Path(r"D:\我的文档\audio-aligner-v4.0.0\ffmpeg\ffmpeg.exe")
TRANS = json.load(open(BASE / "06_TAA/译文表_口语_20261205.json", encoding="utf-8"))
MF = {r["page"]: r for r in json.load(open(BASE / "00_manifest/篇目清单.json", encoding="utf-8"))["rows"]}
DEF = {r["page"]: r for r in json.load(open(BASE / "00_manifest/口语篇定义.json", encoding="utf-8"))["rows"]}

# (page, lesson id, unit, page no, slug, arts spans 0-based inclusive, intro)
ORAL = [
    ("p018", "U1-4", 1, 18, "freeactivities", [(0, 9), (10, 21), (22, 31), (32, 40)],
     "Developing Speaking：谈论业余爱好"),
    ("p036", "U3-4", 3, 36, "apologising", [(0, 8), (9, 18), (19, 28), (29, 35), (36, 43)],
     "Developing Speaking：道歉与回应"),
    ("p054", "U5-4", 5, 54, "suggestions", [(0, 6), (7, 15), (16, 29), (30, 40)],
     "Developing Speaking：提出建议并回应"),
    ("p072", "U7-4", 7, 72, "repetition", [(0, 14), (15, 34), (35, 48)],
     "Developing Speaking：请求重复与澄清"),
    ("p090", "U9-4", 9, 90, "compliments", [(0, 18), (19, 33), (34, 41), (42, 49)],
     "Developing Speaking：赞美与回应"),
    ("p108", "U11-4", 11, 108, "sympathising", [(0, 14), (15, 28), (29, 46)],
     "Developing Speaking：表达同情与安慰"),
]
PAGES = [x[0] for x in ORAL]
assert len(PAGES) == 6


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def dump(p, obj):
    pathlib.Path(p).parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def norm(s):
    return " ".join(str(s).split())


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def jline(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def backup(rel):
    src = SITE / rel
    if not src.exists():
        return
    dst = BACKUP / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists():
        shutil.copy2(src, dst)


def obj_span(t, marker, start=0):
    i = t.find(marker, start)
    assert i >= 0, "锚点缺失: " + marker
    j = t.find("{", i)
    assert j >= 0, "对象起点缺失: " + marker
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
    raise AssertionError("括号不平衡: " + marker)


def replace_line(t, prefix, new_line):
    idx = t.find(prefix)
    assert idx >= 0, "锚点缺失: " + prefix
    ls = t.rfind("\n", 0, idx) + 1
    le = t.find("\n", idx)
    le = len(t) if le < 0 else le
    return t[:ls] + new_line + t[le:]


def main():
    assert FFMPEG.exists(), FFMPEG
    BACKUP.mkdir(parents=True, exist_ok=True)
    AUDIO_WORK.mkdir(parents=True, exist_ok=True)

    timeline = load(SITE / "assets/timeline.json")
    be = load(SITE / "_book_extra.json")
    report = load(SITE / "_adapt_report.json")
    bank = load(SITE / "_quiz_bank.json")
    catalog = load(SITE / "catalog.json")
    assert len(timeline) == 42, len(timeline)
    assert not (set(PAGES) & set(timeline)), "口语页已存在，勿重复运行"
    book, ug = be["book"], be["ug"]
    existing_lids = {x["lid"] for x in report["lessons"]}
    assert not (existing_lids & {x[1] for x in ORAL}), "口语课已在 _adapt_report"
    assert isinstance(bank, dict)

    for rel in ("index.html", "assets/timeline.json", "_book_extra.json",
                "_adapt_report.json", "_quiz_bank.json", "catalog.json"):
        backup(rel)

    per_page = []
    for pg, lid, unit, num, slug, spans, intro in ORAL:
        src3 = pg[1:]
        src_lines = [x if isinstance(x, str) else x["text"]
                     for x in load(BASE / "01_TB源文本" / ("源文本_%s.json" % pg))["sentences"]]
        aj = load(TAA / ("对齐_%s.json" % pg))
        zh = TRANS[pg]
        n = len(src_lines)
        assert len(zh) == n == aj["n_sent"], (pg, n, len(zh), aj["n_sent"])
        assert [norm(s["text"]) for s in aj["sentences"]] == [norm(s) for s in src_lines], pg + " TAA 文本≠源文本"
        seen = {}
        for en, z in zip(src_lines, zh):
            if en in seen:
                assert seen[en] == z, "重复英文句译文不一致：%s %s" % (pg, en)
            seen[en] = z
        cover = [i for a, b in spans for i in range(a, b + 1)]
        assert cover == list(range(n)), "%s arts 分段未完整覆盖" % pg

        title = DEF[pg]["title"]
        sk = MF[pg]["srcKey"]
        src_audio = pathlib.Path(MF[pg]["audio_abs"])
        assert src_audio.exists(), src_audio
        before = md5(src_audio)

        # 音频：源只增不改；站点副本 64k 单声道
        work_audio = AUDIO_WORK / (lid + ".mp3")
        if not work_audio.exists():
            subprocess.run([str(FFMPEG), "-y", "-loglevel", "error", "-i", str(src_audio),
                            "-ac", "1", "-b:a", "64k", str(work_audio)], check=True)
        assert md5(src_audio) == before, "源音频被改动 " + str(src_audio)
        site_audio = SITE / "assets" / ("tk1_%s.mp3" % pg)
        assert not site_audio.exists(), "站点音频已存在 " + str(site_audio)
        shutil.copy2(work_audio, site_audio)
        assert md5(site_audio) == md5(work_audio)

        # 字幕：TAA 版三件套，与 42 课口径一致
        subdir = SITE / "assets" / "subtitles"
        shutil.copy2(TAA / (pg + ".srt"), subdir / (pg + ".srt"))
        shutil.copy2(TAA / (pg + ".srt"), subdir / ("tk1_%s.srt" % pg))
        shutil.copy2(TAA / (pg + ".lrc"), subdir / ("tk1_%s.lrc" % pg))

        sentences = []
        for i, s in enumerate(aj["sentences"]):
            sentences.append({
                "i": i, "start_s": s["start_s"], "end_s": s["end_s"],
                "dur_s": round(s["end_s"] - s["start_s"], 3),
                "text": src_lines[i],
            })
        entries = [{"i": i, "en": src_lines[i], "zh": zh[i]} for i in range(n)]

        pkey = "u%d_%d" % (unit, num)
        dump(SITE / "data/tl" / ("tk1_%s.json" % pg), {
            "unit": "U%d" % unit, "passage_key": pkey, "page": pg,
            "title": title, "type": "口语", "n_sent": n,
            "duration_s": aj["duration_s"],
            "source": "Think 1 重建底座 06_TAA/字幕/对齐_%s.json；2026-12-05 口语上线；译文 R1–R4" % pg,
            "sentences": sentences,
        })
        dump(SITE / "data/zh" / ("译文_tk1_%s.json" % pg), {
            "passage_key": pkey, "page": pg, "unit": unit,
            "standard": TRANS["standard"],
            "n_sent": n, "n_unique_keys": len(seen), "entries": entries,
        })

        if unit == 1:
            Ldoc = {
                "id": lid, "no": 4, "title": title, "titleZh": "",
                "audio": "assets/tk1_%s.mp3" % pg, "duration": aj["duration_s"],
                "question": None, "unit": "Unit 1", "part": "口语", "partCn": "口语",
                "bookPage": pg, "srcKey": sk,
                "sentences": [
                    {"i": i, "t": sentences[i]["start_s"], "t2": sentences[i]["end_s"],
                     "en": src_lines[i], "zh": zh[i], "conf": s.get("conf", 1.0), "src": "taa"}
                    for i, s in enumerate(aj["sentences"])
                ],
            }
        else:
            Ldoc = {
                "id": sk, "no": float("%d.04" % unit), "title": title, "titleZh": "",
                "audio": "assets/tk1_%s.mp3" % pg, "duration": aj["duration_s"],
                "question": None, "unit": unit, "part": "口语", "bookPage": pg, "srcKey": sk,
                "sentences": [
                    {"i": i, "t": sentences[i]["start_s"], "t2": sentences[i]["end_s"],
                     "en": src_lines[i], "zh": zh[i], "conf": s.get("conf", 1.0), "src": "taa"}
                    for i, s in enumerate(aj["sentences"])
                ],
            }
        dump(SITE / "data/L" / (lid + ".json"), Ldoc)

        timeline[pg] = [[s["start_s"], s["end_s"]] for s in sentences]
        book[src3] = {
            "u": "Unit %d" % unit, "audio": "../assets/tk1_%s.mp3" % pg, "title": title,
            "arts": [[src_lines[i] for i in range(a, b + 1)] for a, b in spans],
        }
        ug[src3] = {"key": pkey, "lid": lid, "board": "口语", "p": str(num)}
        bank[pg] = {
            "title": title,
            "src": "TB %s Developing Speaking 无客观答案键；本题库仅收书内明确答案，口语篇不收题（2026-12-05 上线说明）" % pg,
            "quiz": [],
        }
        report["lessons"].append({
            "lid": lid, "srcKey": sk, "page": pg, "key": pkey, "board": "口语",
            "n_sent": n, "n_zh": sum(1 for z in zh if z), "audio_md5": md5(site_audio),
            "source": "重建底座 06_TAA/字幕 + 译文表_口语_20261205；2026-12-05 上线",
            "gates": {
                "G1_sent_count": True, "G2_timeline_exact": True, "G3_text_exact": True,
                "G3_zh_complete": all(zh), "G4_audio_md5": md5(src_audio) == before,
                "G5_namespace": True,
            },
        })
        per_page.append({"page": pg, "title": title, "n": n, "adopted": sum(1 for s in aj["sentences"] if s.get("time_src") == "taa")})
        print("OK data", lid, pg, "n=%d" % n, "arts=%d" % len(spans))

    # 时间轴与元数据
    timeline = dict(sorted(timeline.items(), key=lambda kv: int(kv[0][1:])))
    dump(SITE / "assets/timeline.json", timeline)
    be["note"] = "Think 1 按 Think F 契约重制；48 课（12 单元 × 4），口语 6 篇于 2026-12-05 上线"
    dump(SITE / "_book_extra.json", be)
    report["source"] = "Think 1 42 课 + 重建底座 6 篇口语（2026-12-05 上线，timeline 48 篇 1634 句）"
    dump(SITE / "_adapt_report.json", report)
    bank["note"] = ("Think 1 题库 · 100% 教师用书书内答案。42 篇阅读/听力/文化共 449 题；"
                    "6 篇口语 Developing Speaking 无客观答案键，设空题数组并留痕，不臆造题目。")
    dump(SITE / "_quiz_bank.json", bank)
    catalog["courses"][0]["lessons"] = 48
    catalog["courses"][0]["desc"] = "48 课（12 单元 × 4）· 42 篇阅读/听力/文化 + 6 篇口语 · 按 Think F 4 层数据契约"
    catalog["courses"][0]["note"] = "{ID}=课号 U1-1..U12-4；口语为 U1/U3/U5/U7/U9/U11 的 U*-4"
    catalog["updatedAt"] = "2026-12-05"
    dump(SITE / "catalog.json", catalog)

    # index.html：FOLLOW_* / PASSAGES / DB.TL 外科式增量
    idx_path = SITE / "index.html"
    t = idx_path.read_text(encoding="utf-8")
    follow_files = {p3num(pg): {"page": "读写_tk1_%s_%s.html" % (p3num(pg), slug)}
                    for pg, _, _, _, slug, _, _ in ORAL}
    follow_meta = {"p" + p3num(pg): {"q": 0, "s": len(TRANS[pg]), "v": 0}
                   for pg in PAGES}
    for name, added in (("FOLLOW_FILES", follow_files), ("FOLLOW_META", follow_meta)):
        m = re.search(r"window\.%s=(\{.*?\});" % name, t)
        assert m, name
        d = json.loads(m.group(1))
        assert not (set(d) & set(added)), name + " 键冲突"
        d.update(added)
        t = t[:m.start()] + "window.%s=%s;" % (name, jline(d)) + t[m.end():]

    for pg, lid, unit, num, slug, spans, intro in ORAL:
        entry = {"key": "u%d_%d" % (unit, num), "p": str(num), "kind": "口语",
                 "title": DEF[pg]["title"], "intro": intro, "demo": False}
        m = re.search(r'Object\.assign\(PASSAGES, \{"%d":(\[.*?\])\}\);' % unit, t)
        assert m, "PASSAGES unit %d" % unit
        arr = json.loads(m.group(1))
        assert not any(x["p"] == str(num) for x in arr), "PASSAGES 重复 " + pg
        arr.append(entry)
        new = 'Object.assign(PASSAGES, {"%d":%s});' % (unit, jline(arr))
        t = t[:m.start()] + new + t[m.end():]

    dbtl = "DB.TL=" + jline({str(int(k[1:])): v for k, v in timeline.items()}) + ";"
    t, n = re.subn(r"DB\.TL=.*", lambda m: dbtl, t, count=1)
    assert n == 1, "DB.TL 替换失败"
    assert "/* ==TL-DATA-END== */" in t and "书架首页 / 单元页" in t, "首页脚本边界被破坏"
    idx_path.write_text(t, encoding="utf-8")

    # 6 个独立篇章页：从已上线 p012 页取引擎骨架，替换数据块
    tpl = (SITE / "篇章页" / "读写_tk1_012_doenjoylife.html").read_text(encoding="utf-8")
    dbtl_obj = {str(int(k[1:])): v for k, v in timeline.items()}
    for pg, lid, unit, num, slug, spans, intro in ORAL:
        src3 = pg[1:]
        b = book[src3]
        zhmap = {e["en"]: e["zh"] for e in entries_of(pg)}
        h = tpl
        s, e = obj_span(h, "var DB=")
        h = h[:s] + jline({"ZH": zhmap, "LEVEL": {}, "TOPIC": {}, "TRAP": {}, "ENTITY": {},
                           "ENTITYMULTI": {}, "BASE": {}, "TITLE_START": {}, "SPE": {}}) + h[e:]
        s, e = obj_span(h, "DB.TL=")
        h = h[:s] + jline(dbtl_obj) + h[e:]
        s, e = obj_span(h, "var BOOK=")
        h = h[:s] + jline({str(num): b}) + h[e:]
        pos = 0
        n_extra = 0
        while True:
            try:
                s, e = obj_span(h, "var BOOK_EXTRA=", pos)
            except AssertionError:
                break
            h = h[:s] + jline({str(num): b}) + h[e:]
            pos = s + len(jline({str(num): b})) + 1
            n_extra += 1
        assert n_extra >= 1, "BOOK_EXTRA 未找到"
        lines = h.split("\n")
        lines = [ln for ln in lines if not (
            re.match(r"^\s*DB\.ZH\[", ln) or
            re.match(r"^\s*Object\.assign\(DB\.ZH", ln) or
            re.match(r"^\s*DB\.ZH\s*=\s*Object\.assign", ln))]
        h = "\n".join(lines)
        h = replace_line(h, "<title>", "<title>%s</title>" % DEF[pg]["title"])
        h = replace_line(h, '<h1 id="tTitle">', '<h1 id="tTitle">%s</h1>' % DEF[pg]["title"])
        h = replace_line(h, "var PG=", "var PG=%d;" % num)
        assert "flow=dictate" not in h and "逐句听写" not in h and "dictate" not in h
        assert "tSub" in h and "DB.ZH" in h and ("var PG=%d;" % num) in h
        dst = SITE / "篇章页" / ("读写_tk1_%s_%s.html" % (src3, slug))
        assert not dst.exists(), "篇章页已存在 " + str(dst)
        dst.write_text(h, encoding="utf-8")
        print("OK page", pg, dst.name, "sentences", len(zhmap))

    dump(BASE / "_site投影验收_20261205_口语.json", {
        "pages": len(timeline), "sentences": sum(len(v) for v in timeline.values()),
        "oral_pages": PAGES, "oral_sentences": sum(len(TRANS[pg]) for pg in PAGES),
        "per_page": per_page,
    })
    print("DONE pages=%d sentences=%d oral=%d/%d" % (
        len(timeline), sum(len(v) for v in timeline.values()),
        len(PAGES), sum(len(TRANS[pg]) for pg in PAGES)))


def p3num(pg):
    return pg[1:]


def entries_of(pg):
    en = [x if isinstance(x, str) else x["text"]
          for x in load(BASE / "01_TB源文本" / ("源文本_%s.json" % pg))["sentences"]]
    zh = TRANS[pg]
    return [{"i": i, "en": en[i], "zh": zh[i]} for i in range(len(en))]


if __name__ == "__main__":
    main()
