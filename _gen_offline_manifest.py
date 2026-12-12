# -*- coding: utf-8 -*-
"""生成两站离线包清单 offline-manifest.json（浏览器缓存整本书用）。"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent
SITES = [
    ("Think F", ROOT, "offline-manifest.json"),
    ("Think 1", ROOT / "tk1", "offline-manifest.json"),
]


def add(out, base, rel, kind):
    p = base / rel
    if p.is_file():
        out.append({"path": rel.replace("\\", "/"), "bytes": p.stat().st_size, "kind": kind})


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
    ]:
        add(files, base, rel, kind)

    for pattern, kind in [
        ("篇章页/*.html", "page"),
        ("assets/tk1_p*.mp3", "audio"),
        ("assets/p*.mp3", "audio"),
        ("assets/subtitles/*", "subtitle"),
        ("assets/theme_u*.json", "theme"),
        ("00_主题词汇/*.html", "theme"),
        ("词汇诊断/*.html", "vocab"),
        ("data/L/*.json", "data"),
        ("data/tl/*.json", "data"),
        ("data/zh/*.json", "data"),
        ("assets/word_audio/*.mp3", "word_audio"),
        ("assets/word_audio_index.js", "meta"),
    ]:
        for p in sorted(base.glob(pattern)):
            add(files, base, str(p.relative_to(base)), kind)

    # Think 1 复用根目录的剑桥词音与索引（页面路径为 ../assets/...）
    if base.name == "tk1":
        add(files, base, "../assets/word_audio_index.js", "meta")
        for p in sorted((ROOT / "assets" / "word_audio").glob("*.mp3")):
            add(files, base, "../assets/word_audio/" + p.name, "word_audio")

    # 去重（同一路径只保留一次）
    seen, unique = set(), []
    for f in files:
        if f["path"] in seen:
            continue
        seen.add(f["path"])
        unique.append(f)
    doc = {
        "v": "2026-12-12.1",
        "course": course,
        "updatedAt": "2026-12-12",
        "note": "整本书离线包：页面/音频/字幕/词汇数据；由设置区下载进 think-content 缓存，断网可用。",
        "totalFiles": len(unique),
        "totalBytes": sum(f["bytes"] for f in unique),
        "files": unique,
    }
    (base / out_name).write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print("OK", course, len(unique), "files", round(doc["totalBytes"] / 1024 / 1024, 1), "MB")


if __name__ == "__main__":
    for course, base, name in SITES:
        build(course, base, name)
