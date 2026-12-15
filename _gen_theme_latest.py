# -*- coding: utf-8 -*-
"""重生单元词汇为最新词汇诊断页（四步：筛选/学习/测试/档案，两档自评）。

- Think F：读取 00_主题词汇/词汇诊断_theme_uN.html 现有 RAW/CATS/title，
  用 词汇诊断/_模板_词汇诊断页.html 重新实例化，仍写回原 12 页。
- Think 1：读取 tk1/assets/theme_uN.json，生成 12 个 tk1/00_主题词汇/词汇诊断_theme_uN.html。
存储键统一 theme_uN，学习进度与两站 unit page 的 themeProgress() 对齐。
"""
import ast
import collections
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
TPL_PATH = os.path.join(ROOT, "词汇诊断", "_模板_词汇诊断页.html")
REPORT = os.path.join(ROOT, "reports", "单元词汇最新页面生成_2026-12-15.json")

POS_MAP = {
    "noun": ("n", "名词"),
    "noun noun": ("n", "名词"),
    "plural noun": ("n", "名词"),
    "verb": ("v", "动词"),
    "phrasal verb": ("v", "动词"),
    "adjective": ("adj", "形容词"),
    "adverb": ("adv", "副词"),
    "phrase": ("phr", "短语"),
    "preposition": ("prep", "介词"),
    "ordinal": ("num", "序数词"),
}


def extract_existing(path):
    s = open(path, encoding="utf-8").read()
    raw = json.loads(re.search(r"const RAW\s*=\s*(\[.*?\]);", s, re.S).group(1))
    cats = ast.literal_eval(re.search(r"const CATS\s*=\s*(\[.*?\]);", s, re.S).group(1))
    key = ast.literal_eval(re.search(r"""key:\s*("[^"]*"|'[^']*')""", s).group(1))
    title = ast.literal_eval(re.search(r"""title:\s*("[^"]*"|'[^']*')""", s).group(1))
    return raw, cats, key, title


def raw_from_theme_json(path):
    arr = json.load(open(path, encoding="utf-8"))
    rows = []
    cat_order = []
    for x in arr:
        pos = str(x.get("pos") or "").strip()
        short, cat = POS_MAP.get(pos.lower(), (pos[:4] or "—", "其他"))
        zh = x.get("zh") or x.get("en") or "—"
        ex = x.get("ex") or "—"
        rows.append([x.get("w") or x.get("en") or "", x.get("ipa") or "", short, zh, "—", cat, ex])
        if cat not in cat_order:
            cat_order.append(cat)
    return rows, ["全部"] + cat_order


def instantiate(tpl, key, title, unit, rows, cats, site):
    html = (tpl.replace("/*__RAW__*/", json.dumps(rows, ensure_ascii=False))
               .replace('"__KEY__"', json.dumps(key))
               .replace('"__TITLE__"', json.dumps(title))
               .replace("/*__CATS__*/", json.dumps(cats, ensure_ascii=False))
               .replace("__PAGETITLE__", title)
               .replace("__UNIT_NO__", str(unit))
               .replace("__NWORDS__", str(len(rows))))
    if site == "tk1":
        html = html.replace('<script src="../assets/word_audio_index.js"></script>',
                            '<script src="../../assets/word_audio_index.js"></script>')
    html = html.replace('<script src="干扰项审校.js"></script>',
                        '<script src="../词汇诊断/干扰项审校.js"></script>')
    for ph in ("__PAGETITLE__", "__UNIT_NO__", "__NWORDS__", "__KEY__", "__TITLE__", "__CATS__"):
        if ph in html:
            raise RuntimeError("placeholder not replaced: " + ph)
    if html.count("</script>") != tpl.count("</script>") or html.count("<\\/script>") != tpl.count("<\\/script>"):
        raise RuntimeError("script closing tag count unexpected: raw=%d escaped=%d" %
                           (html.count("</script>"), html.count("<\\/script>")))
    if ("共 %d 词" % len(rows)) not in html:
        raise RuntimeError("word count missing")
    return html


def main():
    tpl = open(TPL_PATH, encoding="utf-8").read()
    report = {"template": os.path.relpath(TPL_PATH, ROOT).replace("\\", "/"), "pages": []}
    # Think F：先收集，后覆盖
    tf_data = []
    for n in range(1, 13):
        p = os.path.join(ROOT, "00_主题词汇", "词汇诊断_theme_u%d.html" % n)
        raw, cats, key, title = extract_existing(p)
        tf_data.append((n, p, raw, cats, key, title))
    for n, p, raw, cats, key, title in tf_data:
        html = instantiate(tpl, key, title, n, raw, cats, "tf")
        open(p, "w", encoding="utf-8", newline="\n").write(html)
        report["pages"].append({"file": os.path.relpath(p, ROOT).replace("\\", "/"), "key": key,
                                "title": title, "words": len(raw), "cats": cats})

    # Think 1：从主题词 JSON 生成
    out_dir = os.path.join(ROOT, "tk1", "00_主题词汇")
    os.makedirs(out_dir, exist_ok=True)
    tk_data = []
    for n in range(1, 13):
        src = os.path.join(ROOT, "tk1", "assets", "theme_u%d.json" % n)
        rows, cats = raw_from_theme_json(src)
        key = "theme_u%d" % n
        title = "Unit %d · 单元词汇" % n
        tk_data.append((n, key, title, rows, cats))
    for n, key, title, rows, cats in tk_data:
        p = os.path.join(out_dir, "词汇诊断_theme_u%d.html" % n)
        html = instantiate(tpl, key, title, n, rows, cats, "tk1")
        open(p, "w", encoding="utf-8", newline="\n").write(html)
        report["pages"].append({"file": os.path.relpath(p, ROOT).replace("\\", "/"), "key": key,
                                "title": title, "words": len(rows), "cats": cats})

    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print("OK pages", len(report["pages"]))
    for x in report["pages"]:
        print("  %-46s %2d words %s" % (x["file"], x["words"], x["cats"]))


if __name__ == "__main__":
    main()
