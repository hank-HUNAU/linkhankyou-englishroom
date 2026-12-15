# -*- coding: utf-8 -*-
"""词汇诊断「结果 / 档案环节精简」改造（方案 C = P1+P2+P3）。

P1 正确性与两档口径：
- 复习计划补全 known（已掌握但已排程/到期的词不再被过滤）
- 复习计划列表、高频错词、完整档案改用 statusLabel()，学生端不再出现「会 · 待巩固」
- 矩阵「待巩固 → 掌握」改为「会（未稳固）→ 会（稳固）」

P2 去冗余与术语：
- 概览删除与顶部统计重复的「词汇知识维度分布」三条占比条
- 完成卡压成两行（自评/测试/覆盖）
- 复习计划理论长句压成一句；「会（含待巩固）」改「会」

P3 整体投入保留 4 项：
- 保留：听音次数 / 学习时长 / 测试题数 / 平均正确率
- 移除：不确定 / 拼写 near-miss

幂等：已改造页面跳过；保留每页原换行风格。
用法：
  python _apply_vocab_result_slim.py --dry
  python _apply_vocab_result_slim.py --file <path>
  python _apply_vocab_result_slim.py
"""
import argparse
import glob
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
VDIR = os.path.join(ROOT, "词汇诊断")
TKVDIR = os.path.join(ROOT, "tk1", "词汇诊断")
REPORT = os.path.join(ROOT, "reports", "词汇诊断_结果档案精简_2026-12-15.json")

RULES = []

def R(name, old, new, check=None):
    RULES.append((name, old, new, check))

# ---------------- P1 ----------------
R("schedule-include-known",
  "    const s = rec.status;\n"
  "    if (s !== 'fuzzy' && s !== 'unknown') return;\n"
  "    const st = reviewStatusOf(rec);",
  "    const s = rec.status;\n"
  "    if (s !== 'fuzzy' && s !== 'known' && s !== 'unknown') return;\n"
  "    if (s === 'known' && !(rec.lastReviewAt && rec.nextReviewAt)) return;\n"
  "    const st = reviewStatusOf(rec);",
  check="if (s === 'known' && !(rec.lastReviewAt && rec.nextReviewAt)) return;")

R("schedule-status-two-tier",
  "            <span class=\"meta\">${statusLabelEx(rec.status)} ｜ 已复习 ${rec.reviewCount || 0} 次</span>",
  "            <span class=\"meta\">${statusLabel(rec.status)} ｜ 已复习 ${rec.reviewCount || 0} 次</span>",
  check="<span class=\"meta\">${statusLabel(rec.status)} ｜ 已复习")

R("wrong-status-two-tier",
  "          <span class=\"meta\">当前：${statusLabelEx(rec.status)} ｜ 错 <span class=\"count\">${rec.wrongCount}</span> / 测 ${rec.testCount}</span>",
  "          <span class=\"meta\">当前：${statusLabel(rec.status)} ｜ 错 <span class=\"count\">${rec.wrongCount}</span> / 测 ${rec.testCount}</span>",
  check="<span class=\"meta\">当前：${statusLabel(rec.status)} ｜ 错")

R("detail-status-two-tier",
  "            <td class=\"badge-cell ${cls}\">${statusLabelEx(s)}</td>",
  "            <td class=\"badge-cell ${cls}\">${statusLabel(s)}</td>",
  check="<td class=\"badge-cell ${cls}\">${statusLabel(s)}</td>")

R("matrix-two-tier-label",
  "<div class=\"k\">待巩固 → 掌握</div>",
  "<div class=\"k\">会（未稳固）→ 会（稳固）</div>")

# ---------------- P2 ----------------
R("overview-remove-dims-vars",
  "function renderOverview(k, f, u, prioCount, none){\n"
  "  const total = TOTAL_COUNT;\n"
  "  const pct = n => total ? (n / total * 100) : 0;\n"
  "  const dims = [\n"
  "    { label:'不会（形式-意义识别）', count: u, color:'linear-gradient(90deg, #EF4444, #DC2626)' },\n"
  "    { label:'会（意义产出 + 用法产出）', count: k + f, color:'linear-gradient(90deg, #22C55E, #16A34A)' },\n"
  "    { label:'未评估', count: none, color:'linear-gradient(90deg, #CBD5E1, #94A3B8)' }\n"
  "  ];\n",
  "function renderOverview(k, f, u, prioCount, none){\n")

R("overview-remove-dims-bars",
  "    <h3 class=\"ana-title\">词汇知识维度分布</h3>\n"
  "    <p class=\"ana-sub\">依据 Nation（2013）框架，当前各维度词汇占比。</p>\n"
  "    ${dims.map(d => `\n"
  "      <div class=\"bar-row\">\n"
  "        <div class=\"bar-label\">${d.label}</div>\n"
  "        <div class=\"bar-track\"><div class=\"bar-fill\" style=\"width:${pct(d.count)}%;background:${d.color}\"></div></div>\n"
  "        <div class=\"bar-val\">${d.count} 词 (${pct(d.count).toFixed(0)}%)</div>\n"
  "      </div>`).join('')}\n"
  "    <h3 class=\"ana-title\" style=\"margin-top:24px;\">整体投入</h3>",
  "    <h3 class=\"ana-title\">整体投入</h3>")

R("overview-completion-card",
  "        <div style=\"font-size:12px;opacity:.92;line-height:1.6;\">\n"
  "          两轨判据：① 自评轨——全部词已完成自评 ② 测试轨——测试正确率 ≥80%<br>\n"
  "          ① 自评轨 <b>${c.u}</b> 个不会（${c.passU ? '✓ 自评已完成' : '待完成'}）<br>\n"
  "          ② 测试轨 <b>${c.tests ? pct + '%' : '未测试'}</b>（${c.passAcc ? '✓ 达标' : '需 ≥80%'}）· 已覆盖 ${c.covered}/${c.total} 词<br>\n"
  "          ${c.done ? '可以进入该章的复习了。' : '回到「②学习 / ③测试」补齐后再回来这里查看。'}\n"
  "        </div>",
  "        <div style=\"font-size:12px;opacity:.92;line-height:1.6;\">\n"
  "          自评 <b>${c.passU ? '✓ 已完成' : '待完成'}</b>（不会 ${c.u} 个） · 测试 <b>${c.tests ? pct + '%' : '未测试'}</b>${c.tests ? (c.passAcc ? ' ✓' : '（需 ≥80%）') : ''}<br>\n"
  "          覆盖 ${c.covered}/${c.total} 词 · ${c.done ? '可以进入复习了。' : '回到「②学习 / ③测试」补齐。'}\n"
  "        </div>")

R("schedule-intro-slim",
  "    <p class=\"ana-sub\">\n"
  "      基于间隔重复（Spaced Repetition）理论，答对后间隔按 1→2→4→7→15→30→60 天递增；答错则重置为 5 分钟后重试。\n"
  "    </p>",
  "    <p class=\"ana-sub\">按间隔重复自动安排；答对拉长间隔，答错 5 分钟后重试。</p>")

R("schedule-kpi-label",
  "        <div class=\"k\">会（含待巩固）</div>",
  "        <div class=\"k\">会</div>")

R("comment-term",
  "②拼写near-miss",
  "②拼写接近")

# ---------------- P3 ----------------
R("overview-remove-extra-kpi-vars",
  "      const totalTests = recs.reduce((s, r) => s + r.testCount, 0);\n"
  "      const totalCorrect = recs.reduce((s, r) => s + r.correctCount, 0);\n"
  "      const totalUncertain = recs.reduce((s, r) => s + (r.uncertainCount || 0), 0);\n"
  "      const totalNear = recs.reduce((s, r) => s + (r.nearMissCount || 0), 0);\n"
  "      const avgRate = totalTests ? (totalCorrect / totalTests * 100).toFixed(1) : '—';",
  "      const totalTests = recs.reduce((s, r) => s + r.testCount, 0);\n"
  "      const totalCorrect = recs.reduce((s, r) => s + r.correctCount, 0);\n"
  "      const avgRate = totalTests ? (totalCorrect / totalTests * 100).toFixed(1) : '—';",
  check="      const totalCorrect = recs.reduce((s, r) => s + r.correctCount, 0);\n      const avgRate")

R("overview-remove-extra-kpi-cards",
  "        <div class=\"kpi\"><div class=\"k\">平均正确率</div><div class=\"v\">${avgRate}<span class=\"u\">${avgRate !== '—' ? '%' : ''}</span></div></div>\n"
  "        <div class=\"kpi\"><div class=\"k\">不确定</div><div class=\"v\">${totalUncertain}</div></div>\n"
  "        <div class=\"kpi\"><div class=\"k\">拼写near-miss</div><div class=\"v\">${totalNear}</div></div>\n"
  "      </div>`;",
  "        <div class=\"kpi\"><div class=\"k\">平均正确率</div><div class=\"v\">${avgRate}<span class=\"u\">${avgRate !== '—' ? '%' : ''}</span></div></div>\n"
  "      </div>`;")


def newline_of(path):
    b = open(path, "rb").read()
    return "\r\n" if b.count(b"\r\n") and b.count(b"\r\n") == b.count(b"\n") else "\n"


def transform(s, stats):
    hits, misses = [], []
    for name, old, new, check in RULES:
        if old in s:
            s = s.replace(old, new)
            hits.append(name)
            continue
        if check:
            already = (check[1:] not in s) if check.startswith("!") else (check in s)
        else:
            already = bool(new) and new in s
        if already:
            hits.append(name + ":already")
        else:
            misses.append(name)
    stats["hits"] = hits
    stats["misses"] = misses
    stats["residuals"] = {
        "schedule_old_filter": s.count("if (s !== 'fuzzy' && s !== 'unknown') return;"),
        "schedule_ex": s.count("${statusLabelEx(rec.status)} ｜ 已复习"),
        "wrong_ex": s.count("当前：${statusLabelEx(rec.status)} ｜ 错"),
        "detail_ex": s.count("<td class=\"badge-cell ${cls}\">${statusLabelEx(s)}</td>"),
        "dims_title": s.count("<h3 class=\"ana-title\">词汇知识维度分布</h3>"),
        "kpi_near": s.count("拼写near-miss"),
        "matrix_old": s.count("待巩固 → 掌握"),
        "sched_old_label": s.count("会（含待巩固）"),
        "complete_old": s.count("两轨判据：① 自评轨"),
        "new_known_filter": s.count("if (s === 'known' && !(rec.lastReviewAt && rec.nextReviewAt)) return;"),
        "new_kpi_count": s.count("<div class=\"kpi\"><div class=\"k\">听音次数</div>") + s.count("<div class=\"k\">学习时长</div>") + s.count("<div class=\"k\">测试题数</div>"),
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
            "residuals": stats["residuals"], "newline": repr(nl),
        })
        if stats["misses"]:
            report["miss_files"].append(rel)

    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    if not args.dry:
        with open(REPORT, "w", encoding="utf-8", newline="\n") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

    print("total", report["total"], "patched", report["patched"],
          "already", report["already"], "miss_files", len(report["miss_files"]))
    bad = []
    for x in report["files"]:
        r = x["residuals"]
        if any(r[k] for k in ("schedule_old_filter", "schedule_ex", "wrong_ex", "detail_ex",
                              "dims_title", "kpi_near", "matrix_old", "sched_old_label", "complete_old")):
            bad.append(x)
        elif r["new_known_filter"] != 1:
            bad.append(x)
    print("residual_bad", len(bad))
    for fr in bad[:12]:
        print("  BAD", fr["file"], fr["residuals"])
    if report["miss_files"]:
        for rel in report["miss_files"][:20]:
            fr = next(x for x in report["files"] if x["file"] == rel)
            print("  MISS", rel, fr["misses"])
    if args.dry:
        print("SAMPLE", report["files"][0]["file"], "hits", report["files"][0]["hits"])


if __name__ == "__main__":
    main()
