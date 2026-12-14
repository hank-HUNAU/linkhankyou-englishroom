# -*- coding: utf-8 -*-
"""词汇诊断「学习环节精简」改造（方案 C = P1+P2+P3）。

P1 去重复（必修）：
- 删除重复的 .fuzzy-chip CSS 规则（保留一条）
- 删除重复的 fuzzy-chip HTML 输出行（保留一条）
- upgrade-tag 静态文案「↑ 待巩固」→「↑ 已记入会」，与 fuzzy-chip 常驻角标区分口径

P2 降视觉噪音：
- 学习卡隐藏词性/CEFR 徽章（badges 始终为空，筛选页已隐藏）
- 页头提示与卡内「先回忆意思」二选一：页头只保留「今日待复习 N 个」实用信息，
  去掉「先回忆」文案（卡内 recall-hint 保留，揭示后自动消失，更贴合提取练习）

P3 信息归位：
- review-tag 与 fuzzy-chip 并存归一：fuzzy 状态已有 fuzzy-chip「待巩固」，
  不再输出 review-tag（其余状态保留）。动态更新处有 if(rtag) 守卫，安全。

幂等：已改造页面跳过；保留每页原换行风格。
用法：
  python _apply_vocab_study_slim.py --dry
  python _apply_vocab_study_slim.py --file <path>
  python _apply_vocab_study_slim.py
"""
import argparse
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
VDIR = os.path.join(ROOT, "词汇诊断")
TKVDIR = os.path.join(ROOT, "tk1", "词汇诊断")
REPORT = os.path.join(ROOT, "reports", "词汇诊断_学习环节精简_2026-12-14.json")

REPL = []

def R(name, old, new, check=None):
    REPL.append((name, old, new, check))

# ---------------- P1 ----------------
# 1/2 重复规则用正则压成一条（模板/旧版 2 条，新版 3 条）
FZ_CSS = ".fuzzy-chip{position:absolute;top:0;left:0;font-size:10px;font-weight:800;padding:3px 9px;border-radius:10px 0 10px 0;background:#fef3c7;color:#b45309;border:1px solid rgba(217,119,6,.35);white-space:nowrap;}"
FZ_CSS_RE = re.compile(r'(?:' + re.escape(FZ_CSS) + r'\n?\s*){2,}')
FZ_HTML_LINE = '''    ${rec.status === 'fuzzy' ? '<div class="fuzzy-chip">待巩固</div>' : ''}'''
FZ_HTML_RE = re.compile(r'(?:' + re.escape(FZ_HTML_LINE) + r'\n){2,}')

# 3. upgrade-tag 静态文案与 fuzzy-chip 区分
R("upgrade-tag-text", '    <div class="upgrade-tag">↑ 待巩固</div>',
  '    <div class="upgrade-tag">↑ 已记入会</div>')

# ---------------- P2 ----------------
# 4. 学习卡隐藏词性/CEFR 徽章（badges 始终为空）
R("badges-study-hide",
  "  const badges = mode === 'filter' ? '' : `<div class=\"badges\">\n      <span class=\"pos\">${esc(w.pos)}</span>\n      ${w.level !== '—' ? `<span class=\"lvl\">${esc(w.level)}</span>` : ''}\n    </div>`;",
  "  const badges = '';")

# 5. 页头提示去「先回忆」重复文案（卡内 recall-hint 保留），只留「待复习」实用信息
#    两套模板：旧版「💡 先回忆意思，再点卡片查看释义」/ 新版「💡 先回忆 · 点卡看释义」
R("hint-static-old",
  '<span class="hint-text" id="studyHintText">💡 先回忆意思，再点卡片查看释义</span>',
  '<span class="hint-text" id="studyHintText">💡 逐词回忆，点卡片核对释义</span>')
R("hint-static-new",
  '<span class="hint-text" id="studyHintText">💡 先回忆 · 点卡看释义</span>',
  '<span class="hint-text" id="studyHintText">💡 逐词回忆，点卡片核对释义</span>')
R("hint-dyn-old",
  '    if (dueCount > 0) hintEl.textContent = `💡 今日待复习 ${dueCount} 个 · 先回忆，再点卡片查看释义`;\n    else hintEl.textContent = `💡 先回忆意思，再点卡片查看释义`;',
  '    if (dueCount > 0) hintEl.textContent = `💡 今日待复习 ${dueCount} 个`;\n    else hintEl.textContent = `💡 逐词回忆，点卡片核对释义`;')
R("hint-dyn-new",
  '    if (dueCount > 0) hintEl.textContent = `🔔 待复习 ${dueCount}`;\n    else hintEl.textContent = `💡 先回忆 · 点卡看释义`;',
  '    if (dueCount > 0) hintEl.textContent = `💡 今日待复习 ${dueCount} 个`;\n    else hintEl.textContent = `💡 逐词回忆，点卡片核对释义`;')

# ---------------- P3 ----------------
# 6. fuzzy 状态不输出 review-tag（已有 fuzzy-chip），其余状态保留
R("review-tag-fuzzy",
  "  const rtag = `<div class=\"review-tag ${rst}\">${esc(reviewTagText(rec))}</div>`;",
  "  const rtag = rec.status === 'fuzzy' ? '' : `<div class=\"review-tag ${rst}\">${esc(reviewTagText(rec))}</div>`;")


def newline_of(path):
    b = open(path, "rb").read()
    return "\r\n" if b.count(b"\r\n") and b.count(b"\r\n") == b.count(b"\n") else "\n"


def transform(s, stats):
    hits, misses = [], []

    # P1 正则去重：重复 CSS / HTML 规则压成一条（兼容模板 2 条与新版 3 条）
    s2, ncss = FZ_CSS_RE.subn(FZ_CSS + "\n", s)
    s = s2
    hits.append("fuzzy-css-dedup" if ncss else "fuzzy-css-dedup:already")
    s3, nhtml = FZ_HTML_RE.subn(FZ_HTML_LINE + "\n", s)
    s = s3
    hits.append("fuzzy-html-dedup" if nhtml else "fuzzy-html-dedup:already")

    for name, old, new, check in REPL:
        if old in s:
            s = s.replace(old, new)
            hits.append(name)
        else:
            already = False
            if check is not None:
                if check.startswith("!"):
                    already = check[1:] not in s
                else:
                    already = check in s
            elif new and new in s:
                already = new in s
            if already:
                hits.append(name + ":already")
            else:
                misses.append(name)

    # 互斥规则组：旧版/新版提示二选一，只要任一条 hit 就不算 miss
    if any(h.startswith("hint-static-") for h in hits):
        misses = [m for m in misses if not m.startswith("hint-static-")]
    if any(h.startswith("hint-dyn-") for h in hits):
        misses = [m for m in misses if not m.startswith("hint-dyn-")]

    # 断言/残留统计
    stats["fuzzy_css_count"] = s.count(FZ_CSS)
    stats["fuzzy_html_count"] = s.count("'<div class=\"fuzzy-chip\">待巩固</div>'")
    stats["hits"] = hits
    stats["misses"] = misses
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--file", action="append", default=[])
    args = ap.parse_args()

    files = []
    if args.file:
        files = [os.path.abspath(p) for p in args.file]
    else:
        tpl = os.path.join(VDIR, "_模板_词汇诊断页.html")
        if os.path.exists(tpl):
            files.append(tpl)
        files += sorted(glob.glob(os.path.join(VDIR, "词汇诊断_*.html")))
        files += sorted(glob.glob(os.path.join(TKVDIR, "词汇诊断_*.html")))

    report = {"total": len(files), "patched": 0, "already": 0, "files": [], "miss_files": []}
    for p in files:
        rel = os.path.relpath(p, ROOT).replace("\\", "/")
        nl = newline_of(p)
        s = open(p, encoding="utf-8").read()
        stats = {}
        ns = transform(s, stats)
        changed = ns != s
        if changed and not args.dry:
            with open(p, "w", encoding="utf-8", newline=nl) as f:
                f.write(ns)
        report["patched" if changed else "already"] += 1
        report["files"].append({
            "file": rel, "changed": changed,
            "hits": stats["hits"], "misses": stats["misses"],
            "fuzzy_css_count": stats["fuzzy_css_count"],
            "fuzzy_html_count": stats["fuzzy_html_count"],
            "newline": repr(nl),
        })
        if stats["misses"]:
            report["miss_files"].append(rel)

    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    if not args.dry:
        with open(REPORT, "w", encoding="utf-8", newline="\n") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

    print("total", report["total"], "patched", report["patched"],
          "already", report["already"], "miss_files", len(report["miss_files"]))
    bad = [x for x in report["files"] if x["fuzzy_css_count"] != 1 or x["fuzzy_html_count"] != 1]
    print("fuzzy_count_bad", len(bad))
    for fr in bad[:12]:
        print("  BAD", fr["file"], fr["fuzzy_css_count"], fr["fuzzy_html_count"])
    if report["miss_files"]:
        for rel in report["miss_files"][:20]:
            fr = next(x for x in report["files"] if x["file"] == rel)
            print("  MISS", rel, fr["misses"])
    if args.dry:
        print("SAMPLE", report["files"][0]["file"], "hits", report["files"][0]["hits"])


if __name__ == "__main__":
    main()
