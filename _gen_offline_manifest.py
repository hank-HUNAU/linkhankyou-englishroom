# -*- coding: utf-8 -*-
"""生成两站按单元离线清单 offline-manifest.json。

每个单元包含：共享外壳 + 本单元篇章页/音频/字幕/词汇诊断/主题词/数据/词音。
浏览器按单元写入 think-content 缓存，支持断点续传。
"""
import collections
import json
import struct
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent
SITES = [
    ("Think F", ROOT, "offline-manifest.json"),
    ("Think 1", ROOT / "tk1", "offline-manifest.json"),
]
VERSION = "2026-12-15.4"


def add(out, base, rel, kind):
    p = base / rel
    if p.is_file():
        out.append({"path": rel.replace("\\", "/"), "bytes": p.stat().st_size, "kind": kind})


def load_voice_index():
    s = (ROOT / "assets" / "word_audio_index.js").read_text(encoding="utf-8")
    m = re.search(r"window\.WORD_VOICE\s*=\s*(\{.*?\});", s, re.S)
    return json.loads(m.group(1)) if m else {}


def voice_file(voice, word):
    k = re.sub(r"[^a-z' ]+", " ", str(word or "").lower())
    k = re.sub(r"\s+", " ", k).strip()
    if not k:
        return None
    v = voice.get(k) or voice.get(k.replace(" ", "")) or voice.get(k.split(" ")[0])
    return v.get("f") if v and v.get("f") else None


def page_unit_map(base):
    s = (base / "index.html").read_text(encoding="utf-8")
    pat = re.compile(r"""["']?key["']?\s*:\s*["'](u(\d+)_[^"']+)["']\s*,\s*["']?p["']?\s*:\s*["']p?(\d+)["']""")
    mp = {}
    for key, u, p in pat.findall(s):
        mp[int(p)] = int(u)
    # Think F p202 深链篇归入 Unit 12（Moving about 延伸阅读）
    if base.name != "tk1":
        mp[202] = 12
    return mp


def unit_words(base, files, unit):
    """收集单元词汇（词汇诊断 RAW + 主题词汇 JSON），返回词音文件名集合。"""
    voice = load_voice_index()
    words = []
    for f in files:
        p = f["path"]
        if f["kind"] == "vocab":
            m = re.search(r"_u(\d+)_p", p)
            if not m or int(m.group(1)) != unit:
                continue
            txt = (base / p).read_text(encoding="utf-8")
            rm = re.search(r"const RAW\s*=\s*(\[.*?\]);", txt, re.S)
            if not rm:
                continue
            try:
                arr = json.loads(rm.group(1))
            except Exception:
                continue
            for row in arr:
                if row:
                    words.append(row[0])
    theme_rel = ("00_主题词汇/theme_u%d.json" % unit) if base.name != "tk1" else ("assets/theme_u%d.json" % unit)
    theme_path = base / theme_rel
    if theme_path.is_file():
        try:
            arr = json.loads(theme_path.read_text(encoding="utf-8"))
            for row in arr:
                words.append(row.get("w") or row.get("en"))
        except Exception:
            pass
    out = set()
    for w in words:
        fn = voice_file(voice, w)
        if not fn:
            continue
        rel = ("assets/word_audio/" + fn) if base.name != "tk1" else ("../assets/word_audio/" + fn)
        if (base / rel).is_file():
            out.add(rel)
    return out


def build(course, base, out_name):
    files = []
    for rel, kind in [
        ("index.html", "shell"), ("ui.css", "shell"), ("ui.js", "shell"),
        ("timeline-from-srt.js", "shell"), ("manifest.webmanifest", "shell"),
        ("sw.js", "shell"), ("login.html", "shell"),
        ("_book_extra.json", "meta"), ("_quiz_bank.json", "meta"),
        ("catalog.json", "meta"), ("assets/timeline.json", "meta"),
        ("assets/icon-192.png", "icon"), ("assets/icon-512.png", "icon"),
        ("assets/apple-touch-icon.png", "icon"),
        ("主题词汇.html", "theme"),
        ("assets/word_audio_index.js", "meta"),
        ("词汇诊断/干扰项审校.js", "meta"),
    ]:
        add(files, base, rel, kind)

    for pattern, kind in [
        ("篇章页/*.html", "page"),
        ("assets/tk1_p*.mp3", "audio"),
        ("assets/p*.mp3", "audio"),
        ("assets/subtitles/*", "subtitle"),
        ("assets/theme_u*.json", "theme"),
        ("00_主题词汇/theme_u*.json", "theme"),
        ("00_主题词汇/词汇诊断_theme_u*.html", "theme"),
        ("词汇诊断/词汇诊断_*.html", "vocab"),
        ("data/L/*.json", "data"),
        ("data/tl/*.json", "data"),
        ("data/zh/*.json", "data"),
        ("assets/word_audio/*.mp3", "word_audio"),
    ]:
        for p in sorted(base.glob(pattern)):
            add(files, base, str(p.relative_to(base)), kind)

    if base.name == "tk1":
        add(files, base, "../assets/word_audio_index.js", "meta")
        for p in sorted((ROOT / "assets" / "word_audio").glob("*.mp3")):
            add(files, base, "../assets/word_audio/" + p.name, "word_audio")

    # 去重
    seen, unique = set(), []
    for f in files:
        if f["path"] in seen:
            continue
        seen.add(f["path"])
        unique.append(f)
    by_path = {f["path"]: f for f in unique}

    # 共享文件（每个单元都需要的应用外壳与全局元数据）
    shared_kinds = {"shell", "meta", "icon"}
    shared = [f["path"] for f in unique if f["kind"] in shared_kinds]
    extra_shared = [f["path"] for f in unique if f["kind"] == "theme" and "theme_u" not in f["path"]]
    for p in extra_shared:
        if p not in shared:
            shared.append(p)

    page_units = page_unit_map(base)
    unit_files = collections.defaultdict(list)
    unassigned = []

    def assign(unit, path):
        if path in by_path and path not in unit_files[unit]:
            unit_files[unit].append(path)

    # 为每个单元先放共享文件
    for uk in range(1, 13):
        for p in shared:
            assign(uk, p)

    for f in unique:
        p, k = f["path"], f["kind"]
        if p in shared:
            continue
        unit = None
        if k == "page":
            m = re.search(r"读写_(?:tk1_)?(\d+)_", p)
            if m:
                unit = page_units.get(int(m.group(1)))
        elif k == "audio":
            m = re.search(r"(?:tk1_)?p(\d+)\.mp3$", p)
            if m:
                unit = page_units.get(int(m.group(1)))
        elif k == "subtitle":
            m = re.search(r"p(\d+)\.", p)
            if m:
                unit = page_units.get(int(m.group(1)))
        elif k == "vocab":
            m = re.search(r"_u(\d+)_p", p)
            if m:
                unit = int(m.group(1))
        elif k == "theme":
            m = re.search(r"theme_u(\d+)", p)
            if m:
                unit = int(m.group(1))
        elif k == "data":
            m = re.search(r"/U(\d+)-", p)
            if m:
                unit = int(m.group(1))
            else:
                m = re.search(r"tk1_p(\d+)\.json$", p)
                if m:
                    unit = page_units.get(int(m.group(1)))
        elif k == "word_audio":
            continue  # 由 unit_words 精确分配
        if unit:
            assign(unit, p)
        else:
            unassigned.append((k, p))

    # 词音按单元词汇分配
    for uk in range(1, 13):
        for rel in unit_words(base, unique, uk):
            assign(uk, rel)

    if unassigned:
        print("  WARN unassigned", course, unassigned[:12])

    # P1：每单元把所有词音 mp3 拼成单个二进制 bundle（4B 头长 + JSON 索引 + mp3 字节流）。
    # 网络请求从每单元上百个词音降到 1 个；无 base64 膨胀，体积≈词音原大小。
    bundle_dir = base / "offline_bundles"
    bundle_dir.mkdir(exist_ok=True)
    bundle_meta = {}
    for uk in range(1, 13):
        wa = sorted(p for p in unit_files.get(uk, []) if by_path[p]["kind"] == "word_audio")
        items, blob = [], bytearray()
        for rel in wa:
            data = (base / rel).read_bytes()
            items.append({"p": rel, "o": len(blob), "n": len(data)})
            blob.extend(data)
        header = json.dumps({"unit": str(uk), "items": items}, ensure_ascii=False,
                            separators=(",", ":")).encode("utf-8")
        rel_bundle = "offline_bundles/voice_u%s.bin" % uk
        (base / rel_bundle).write_bytes(struct.pack("<I", len(header)) + header + bytes(blob))
        bf = {"path": rel_bundle, "bytes": (base / rel_bundle).stat().st_size, "kind": "bundle"}
        unique.append(bf)
        by_path[rel_bundle] = bf
        assign(uk, rel_bundle)
        bundle_meta[str(uk)] = {"path": rel_bundle, "bytes": bf["bytes"], "count": len(items)}
    print("  bundles", course, sum(m["count"] for m in bundle_meta.values()), "word-audio packed")

    units = {}
    used = set()
    for uk in range(1, 13):
        paths = unit_files.get(uk, [])
        if not paths:
            raise RuntimeError("empty unit %s %s" % (course, uk))
        units[str(uk)] = {
            "bytes": sum(by_path[p]["bytes"] for p in paths),
            "files": paths,
            "bundle": bundle_meta[str(uk)],
        }
        used.update(paths)

    # 顶层 files 只保留真正被单元引用到的文件（去掉模板/旧听写页/未被词表引用的词音）
    top_files = [f for f in unique if f["path"] in used]
    doc = {
        "v": VERSION,
        "course": course,
        "updatedAt": "2026-12-15",
        "note": "按单元离线包：单元卡圆环下载本单元页面/音频/字幕/词汇/词音；词音走单文件 bundle 加速（一次请求拆包写入），写入 think-content，支持断点续传。",
        "unitCount": 12,
        "totalFiles": len(top_files),
        "totalBytes": sum(f["bytes"] for f in top_files),
        "shared": shared,
        "units": units,
        "files": top_files,
    }
    (base / out_name).write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print("OK", course, len(top_files), "files", round(doc["totalBytes"] / 1024 / 1024, 1), "MB")
    for uk in sorted(units, key=int):
        u = units[uk]
        print("   U%-2s %3d files %5.1f MB" % (uk, len(u["files"]), u["bytes"] / 1024 / 1024))


if __name__ == "__main__":
    for course, base, name in SITES:
        build(course, base, name)
