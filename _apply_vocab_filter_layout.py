# -*- coding: utf-8 -*-
"""词汇诊断「筛选环节精简 + 顶栏方案B」改造。

顶栏方案B：取消大标题（完整篇名保留在 <title>/导出报告），顶栏第一行改为
「← 返回」 + 短定位「Unit N · Pxxx」（JS 从 PASSAGE.key 解析）+ 统计胶囊。

P1：筛选卡隐藏重点星标；移除自动翻页（改非自动提示）；修教程旧「三档」文案。
    （筛选卡两档视觉已在上一轮两档化完成，本轮无改动，仅静态断言。）
P2：筛选卡隐藏词性/CEFR 徽章；「全部」分类不再重复总数；删只写不读的埋点
    filterTime/filterChanges；结果页「清零」改称「自评已完成」。

幂等：已改造页面跳过；保留每页原换行风格（Think F CRLF / Think 1 LF）。
用法：
  python _apply_vocab_filter_layout.py --dry
  python _apply_vocab_filter_layout.py --file <path>
  python _apply_vocab_filter_layout.py
"""
import argparse
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
VDIR = os.path.join(VDIR := os.path.join(ROOT, "词汇诊断"), "")
REPORT = os.path.join(ROOT, "reports", "词汇诊断_筛选精简与顶栏改版_2026-12-14.json")

REPL = []

def R(name, old, new, check=None):
    # check: 幂等判定串；默认用 new（new 为空时用 old 不存在判定）
    REPL.append((name, old, new, check))

# ---------------- 顶栏方案 B ----------------
TOPBAR_OPEN_OLD = '''  <div class="topbar">
    <div class="back-row" data-vocab-back="1">
    <button class="back-home" id="backBtn" type="button" title="返回单元词汇 / 篇章学习">
      <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 12H5"/><path d="M12 19l-7-7 7-7"/></svg><span>返回单元页</span>
    </button>
  </div>
  <div class="top-row">
      <div class="top-title">'''
TOPBAR_OPEN_NEW = '''  <div class="topbar">
  <div class="top-row">
    <div class="top-line">
      <div class="back-row" data-vocab-back="1">
        <button class="back-home" id="backBtn" type="button" title="返回单元词汇 / 篇章学习">
          <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 12H5"/><path d="M12 19l-7-7 7-7"/></svg><span>返回</span>
        </button>
      </div>
      <div class="top-title" id="topLoc">'''

TITLE_CSS_OLD = '''.top-title {
  font-weight: 900;
  font-size: 20px;
  letter-spacing: -.04em;
  line-height: 1;
  background-image:
    var(--brand-powder),
    linear-gradient(135deg, #1e1b4b 0%, #312e81 60%, #0e7490 100%);
  background-size: 100% 100%, 100% 100%, 100% 100%, 100% 100%, 100% 100%, 100% 100%;
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  filter:
    drop-shadow(0 1px 0 rgba(255,255,255,.4))
    drop-shadow(0 3px 14px rgba(124,58,237,.25));
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  padding-bottom: 3px;
}'''
TITLE_CSS_NEW = '''.top-title {
  font-weight: 800;
  font-size: 12.5px;
  letter-spacing: 0;
  line-height: 1.2;
  color: #64748b;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}'''

TOPROW_CSS_OLD = '''.top-row {
  display: flex; align-items: center; justify-content: space-between;
  gap: 10px; padding: 0 2px;
}'''
TOPROW_CSS_NEW = '''.top-line { display:flex; align-items:center; gap:10px; min-width:0; width:100%; }
.top-line .back-row { margin:0; flex:none; }
.top-line .top-title { flex:1; min-width:0; }
.top-line .top-sub { flex:none; }
.top-row {
  display: flex; align-items: center; justify-content: space-between;
  gap: 10px; padding: 0 2px;
}'''

# ---------------- P1 ----------------
R("tutorial-copy",
  "      · 三档状态对应接受性 → 产出性知识的连续体<br>",
  "      · 两档自评：会 / 不会；系统会在测试后区分「待巩固」与「掌握」<br>")

R("star-hide",
  "  const prio = rec.isPriority ? ' prio' : '';",
  "  const prio = mode === 'filter' ? '' : (rec.isPriority ? ' prio' : '');")

R("star-refresh",
  """    if (rec.isPriority) card.classList.add('prio');
    card.querySelector('.ok').classList.toggle('active', tier === 'known');""",
  """    card.querySelector('.ok').classList.toggle('active', tier === 'known');""")

# auto-advance 用正则处理：新版/旧版提示文案不同（本组已完成… / 进入下一组…）
AUTO_RE = re.compile(
  r"  \} else \{\n"
  r"    showHint\('[^']*', 'hint', 2400\);\n"
  r"    autoAdvanceTimer = setTimeout\(\(\) => \{\n"
  r"      autoAdvanceTimer = null;\n"
  r"      hideHint\(\);\n"
  r"      doAutoAdvance\(\);\n"
  r"    \}, 700\);\n"
  r"  \}"
)
AUTO_NEW = "  } else {\n    showHint('本组已完成，点右侧箭头进入下一组', 'hint', 2600);\n  }"

# ---------------- P2 ----------------
R("badges-hide",
  """  const badges = `<div class="badges">
      <span class="pos">${esc(w.pos)}</span>
      ${w.level !== '—' ? `<span class="lvl">${esc(w.level)}</span>` : ''}
    </div>`;""",
  """  const badges = mode === 'filter' ? '' : `<div class="badges">
      <span class="pos">${esc(w.pos)}</span>
      ${w.level !== '—' ? `<span class="lvl">${esc(w.level)}</span>` : ''}
    </div>`;""")

R("cat-all-count",
  '    return `<button data-cat="${c}" class="${currentCat===c?\'active\':\'\'}">${c} ${n}</button>`;',
  '    return `<button data-cat="${c}" class="${currentCat===c?\'active\':\'\'}">${c === \'全部\' ? c : c + \' \' + n}</button>`;')

R("record-fields",
  "    status: 'none', filterTime: 0, filterChanges: 0, isPriority: false,",
  "    status: 'none', isPriority: false,")

R("filter-tracking",
  """    if (rec.status === 'none'){
      const shownAt = parseInt(card.dataset.shownat, 10);
      if (shownAt) rec.filterTime = Date.now() - shownAt;
    } else if (rec.status !== act){
      rec.filterChanges++;
    }
""",
  "", check="!dataset.shownat")

R("shownat-attr", ' data-shownat="${Date.now()}"', "", check="!data-shownat")

R("result-zero-1",
  "两轨判据：① 自评轨——不会的词清零 ② 测试轨——测试正确率 ≥80%<br>",
  "两轨判据：① 自评轨——全部词已完成自评 ② 测试轨——测试正确率 ≥80%<br>")

R("result-zero-2",
  "① 自评轨 <b>${c.u}</b> 个不会（${c.passU ? '✓ 已清零' : '需清零'}）<br>",
  "① 自评轨 <b>${c.u}</b> 个不会（${c.passU ? '✓ 自评已完成' : '待完成'}）<br>")

R("comment-zero",
  "/*P1-C: 自评轨与测试轨分轨——自评轨=不会词清零（自标口径）；测试轨=测试正确率≥80%（仅统计测过的题，附带覆盖度）*/",
  "/*P1-C: 自评轨与测试轨分轨——自评轨=全部词完成自评（自标口径）；测试轨=测试正确率≥80%（仅统计测过的题，附带覆盖度）*/")

# ---------------- 顶栏 JS ----------------
TOPSUB_OLD = """function updateTopSub(){
  const k = getKnown().length, f = getFuzzy().length, u = getUnknown().length;
  document.getElementById('topSub').textContent = `✓ ${k + f} · ✗ ${u} / ${TOTAL_COUNT}`;
}"""
TOPSUB_NEW = """function updateTopSub(){
  const k = getKnown().length, f = getFuzzy().length, u = getUnknown().length;
  document.getElementById('topSub').textContent = `✓ ${k + f} · ✗ ${u} / ${TOTAL_COUNT}`;
  const lm = String(PASSAGE.key||'').match(/^u(\\d+)_p(\\d+)/);
  const loc = document.getElementById('topLoc');
  if (lm && loc) loc.textContent = 'Unit ' + (+lm[1]) + ' · P' + String(lm[2]).padStart(3,'0');
}"""


def newline_of(path):
    b = open(path, "rb").read()
    return "\r\n" if b.count(b"\r\n") and b.count(b"\r\n") == b.count(b"\n") else "\n"


def transform(s, stats):
    hits, misses = [], []

    # 顶栏 HTML：两步（三步合一）：open 结构 + 闭合 top-line
    if 'id="topLoc"' in s:
        hits.append("topbar-html:already")
    elif TOPBAR_OPEN_OLD in s:
        s = s.replace(TOPBAR_OPEN_OLD, TOPBAR_OPEN_NEW)
        # 闭合 top-line：在 top-sub 行后、top-row 的 </div> 之后再补一个 </div>
        pat = re.compile(r'(<div class="top-sub" id="topSub">[^<]*</div>\s*</div>)(\s*<nav class="nav-pills">)')
        s2, n = pat.subn(lambda m: m.group(1) + "\n    </div>" + m.group(2), s, count=1)
        if n == 1:
            s = s2
            hits.append("topbar-html")
        else:
            misses.append("topbar-html-close")
    else:
        misses.append("topbar-html-open")

    # 顶栏 CSS：标题样式 + top-line 规则 + media 覆盖
    for name, old, new in (
        ("top-title-css", TITLE_CSS_OLD, TITLE_CSS_NEW),
        ("top-line-css", TOPROW_CSS_OLD, TOPROW_CSS_NEW),
        ("media-title", "  .top-title { font-size: 16px; letter-spacing: -.03em; }",
                        "  .top-title { font-size: 11.5px; }"),
    ):
        # 注意 top-line-css 的 new 内含 old（.top-row 块），必须先判 new
        if new in s:
            hits.append(name + ":already")
        elif old in s:
            s = s.replace(old, new, 1)
            hits.append(name)
        else:
            misses.append(name)

    # 顶栏 JS
    if TOPSUB_OLD in s:
        s = s.replace(TOPSUB_OLD, TOPSUB_NEW, 1)
        hits.append("top-loc-js")
    elif "getElementById('topLoc')" in s:
        hits.append("top-loc-js:already")
    else:
        misses.append("top-loc-js")

    # 自动翻页：正则去 setTimeout（兼容新旧提示文案）
    s2, n = AUTO_RE.subn(AUTO_NEW, s)
    if n:
        s = s2
        hits.append("auto-advance")
    elif "点右侧箭头进入下一组" in s:
        hits.append("auto-advance:already")
    else:
        misses.append("auto-advance")

    # 文本替换规则
    for name, old, new, check in REPL:
        if old in s:
            s = s.replace(old, new)
            hits.append(name)
        else:
            # 幂等判定：优先 check 串；否则用 new；删除型规则（new 空）用 check 串消失判定
            already = False
            if check is not None:
                if check == "":
                    already = True
                elif check in s:
                    already = True
                elif check.startswith("!") and check[1:] not in s:
                    already = True
            elif new and new in s:
                already = True
            if already:
                hits.append(name + ":already")
            else:
                misses.append(name)

    # 静态断言（非改动）：筛选卡两档视觉已在上一轮完成
    stats["two_tier_ok"] = ("const cls = uiTier(st);" in s and "data-act=\"fuzzy\"" not in s)
    stats["hits"] = hits
    stats["misses"] = misses
    stats["residual"] = {
        "三档状态": s.count("三档状态"),
        "不会词清零": s.count("不会词清零"),
        "filterTime": s.count("filterTime"),
        "filterChanges": s.count("filterChanges"),
        "即将进入下一组": s.count("即将进入下一组"),
    }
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
        files += sorted(glob.glob(os.path.join(ROOT, "tk1", "词汇诊断", "词汇诊断_*.html")))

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
            "two_tier_ok": stats["two_tier_ok"], "residual": stats["residual"],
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
    bad_res = [x for x in report["files"] if any(v for v in x["residual"].values()) or not x["two_tier_ok"]]
    print("residual_or_tier_bad", len(bad_res))
    for fr in bad_res[:12]:
        print("  BAD", fr["file"], fr["residual"], "tier", fr["two_tier_ok"])
    if report["miss_files"]:
        for rel in report["miss_files"][:20]:
            fr = next(x for x in report["files"] if x["file"] == rel)
            print("  MISS", rel, fr["misses"])
    if args.dry:
        print("SAMPLE", report["files"][0]["file"], "hits", report["files"][0]["hits"])


if __name__ == "__main__":
    main()
