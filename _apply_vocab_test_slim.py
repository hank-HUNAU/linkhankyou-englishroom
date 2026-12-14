# -*- coding: utf-8 -*-
"""词汇诊断「测试环节精简」改造（方案 C = P1+P2+P3）。

P1 一致性与硬伤：
- 综合抽测文案「三组」→「各档」
- 反馈不再暴露内部「待巩固」：状态徽章改 statusLabel()，msg 两档化
- 每题顶部「当前状态」→「题型：看词选义/中→英填空/语境填空」

P2 降噪音：
- 测试页标题与导语精简，教程不再讲内部三状态
- 分组卡 dim/desc 两行合成一行题型说明
- 答题反馈去掉「用时 X」

P3 结果页重构：
- 「本轮状态变化」+「需要复习的单词」合并为一份「本轮结果」
- 去掉重复的「全部答对，太棒了！」

幂等：已改造页面跳过；保留每页原换行风格。
用法：
  python _apply_vocab_test_slim.py --dry
  python _apply_vocab_test_slim.py --file <path>
  python _apply_vocab_test_slim.py
"""
import argparse
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
VDIR = os.path.join(ROOT, "词汇诊断")
TKVDIR = os.path.join(ROOT, "tk1", "词汇诊断")
REPORT = os.path.join(ROOT, "reports", "词汇诊断_测试环节精简_2026-12-14.json")

RULES = []

def R(name, old, new, check=None):
    RULES.append((name, old, new, check, "exact"))

def RX(name, pattern, repl, already, count=1):
    RULES.append((name, pattern, repl, already, "regex"))

# ---------------- P1 ----------------
R("mix-text",
  "从三组各抽几题，快速检查整体状态",
  "从各档词汇中抽题，快速检查整体状态")

R("msg-up-two-tier",
  "else { rec.status = 'fuzzy'; rec.isPriority = false; change = 'up'; msg = '↑ 已记入「会」· 待巩固'; }",
  "else { rec.status = 'fuzzy'; rec.isPriority = false; change = 'up'; msg = '↑ 已记入「会」'; }")

R("msg-down-two-tier",
  "else { rec.status = 'fuzzy'; bumpWrong(rec); change = 'down'; msg = '↓ 已标记「待巩固」'; }",
  "else { rec.status = 'fuzzy'; bumpWrong(rec); change = 'down'; msg = '↓ 需再复习'; }")

R("badge-two-tier",
  "  const badgeText = `${result.msg} ｜ 当前：${statusLabelEx(newStatus)}`;",
  "  const badgeText = `${result.msg} ｜ 当前：${statusLabel(newStatus)}`;")

R("progress-compact",
  "  document.getElementById('testProgress').textContent = `第 ${test.idx + 1} / ${total} 题`;",
  "  document.getElementById('testProgress').textContent = `${test.idx + 1} / ${total}`;")

# 顶部题型标签：先把 effectiveMode 提前，再删原位置重复声明
R("mode-tag-move",
  "  document.getElementById('testModeTag').textContent = `当前状态：${statusLabel(curStatus)}`;",
  "  const effectiveMode = test.group === 'mix' ? curStatus\n"
  "    : test.group === 'known' ? (curStatus === 'fuzzy' ? 'fuzzy' : 'known')\n"
  "    : test.group;\n"
  "  document.getElementById('testModeTag').textContent = `题型：${testModeLabel(effectiveMode, w)}`;",
  check="`题型：${testModeLabel(effectiveMode, w)}`")

R("mode-tag-dedup",
  "  const effectiveMode = test.group === 'mix' ? curStatus\n"
  "    : test.group === 'known' ? (curStatus === 'fuzzy' ? 'fuzzy' : 'known')\n"
  "    : test.group;\n\n"
  "  if (effectiveMode === 'unknown'){",
  "  if (effectiveMode === 'unknown'){",
  check="`题型：${testModeLabel(effectiveMode, w)}`")

R("mode-label-fn",
  "function makeHint(word){\n"
  "  const parts = word.en.split(/\\s+/);\n"
  "  return parts.map(part =>\n"
  "    part.split('').map((ch, i) => i === 0 ? ch : '_').join(' ')\n"
  "  ).join('   ');\n"
  "}\n\n"
  "function renderQuestion(){",
  "function makeHint(word){\n"
  "  const parts = word.en.split(/\\s+/);\n"
  "  return parts.map(part =>\n"
  "    part.split('').map((ch, i) => i === 0 ? ch : '_').join(' ')\n"
  "  ).join('   ');\n"
  "}\n"
  "function testModeLabel(mode, w){\n"
  "  if (mode === 'unknown') return '看词选义';\n"
  "  if (mode === 'fuzzy') return '中→英填空';\n"
  "  if (mode === 'known') return makeCloze(w) ? '语境填空' : '中→英填空';\n"
  "  return '综合';\n"
  "}\n\n"
  "function renderQuestion(){",
  check="function testModeLabel(")

# ---------------- P2 ----------------
RX("setup-title",
  re.compile(r'<h2 class="sec-title">(?:按词汇知识维度分层测试|分层测试)</h2>'),
  '<h2 class="sec-title">按当前掌握情况选题型</h2>',
  '<h2 class="sec-title">按当前掌握情况选题型</h2>')

R("setup-intro",
  "          <p class=\"test-intro\">\n"
  "            依据 Nation（2013）词汇知识框架，不同掌握程度的词测不同维度。<br>\n"
  "            答题后自动安排下次复习时间（间隔重复）。\n"
  "          </p>",
  "          <p class=\"test-intro\">会与不会的题目类型不同；答错后会自动安排再次复习。</p>")

R("tutorial-two-tier",
  "      · 两档自评：会 / 不会；系统会在测试后区分「待巩固」与「掌握」<br>",
  "      · 两档自评：会 / 不会；测试后会按掌握程度安排复习<br>")

R("group-defs",
  "  const groups = [\n"
  "    { key:'unknown', icon:'✗', cls:'unknown', title:'不会的词', count:u,\n"
  "      dim:'形式识别 + 意义识别', mode:'看词选义', desc:'目标：建立形式与意义的初步联结。' },\n"
  "    { key:'known', icon:'✓', cls:'known', title:'会的词', count:k + f,\n"
  "      dim:'意义产出 + 用法产出', mode:'中→英填空 / 语境填空',\n"
  "      desc:'待巩固的词先做中→英填空，已掌握的词做语境填空。' }\n"
  "  ];",
  "  const groups = [\n"
  "    { key:'unknown', icon:'✗', cls:'unknown', title:'不会的词', count:u,\n"
  "      mode:'看词选义', desc:'建立词义联结' },\n"
  "    { key:'known', icon:'✓', cls:'known', title:'会的词', count:k + f,\n"
  "      mode:'中→英填空 / 语境填空', desc:'按掌握程度出题' }\n"
  "  ];")

R("group-meta",
  "      <div class=\"tg-meta\">\n"
  "        测：<span class=\"dim\">${g.dim}</span> ｜ 题型：<b>${g.mode}</b><br>\n"
  "        ${g.desc}\n"
  "      </div>",
  "      <div class=\"tg-meta\">题型：<b>${g.mode}</b> · ${g.desc}</div>")

R("feedback-time-hide",
  "    <div class=\"fb-title\">${ok ? '✅ 回答正确' : (skipped ? '💡 正确答案' : '❌ 回答错误')}\n"
  "      <span style=\"font-weight:600;color:#94a3b8;font-size:11px;margin-left:8px;\">用时 ${fmtMs(timeMs)}</span>\n"
  "    </div>",
  "    <div class=\"fb-title\">${ok ? '✅ 回答正确' : (skipped ? '💡 正确答案' : '❌ 回答错误')}</div>")

# ---------------- P3 ----------------
OLD_DONE_BLOCK = r'''      ${test.changes.length ? `
        <div class="done-changes">
          <h3>本轮状态变化</h3>
          <ul>
            ${test.changes.map(c => `
              <li>
                <span class="${c.change === 'up' ? 'arrow-up' : c.change === 'down' ? 'arrow-down' : 'arrow-keep'}">
                  ${c.change === 'up' ? '↑' : c.change === 'down' ? '↓' : '·'}
                </span>
                <span><b>${esc(c.word.en)}</b></span>
                <span style="color:#94a3b8;font-size:12px;">${esc(c.msg.replace(/^[↑↓·★🤔]\s*/, ''))}</span>
              </li>`).join('')}
          </ul>
        </div>` : ''}

      ${test.wrong.length
        ? `<div class="wrong-list">
             <h3>需要复习的单词（${test.wrong.length}）</h3>
             <ul>${test.wrong.map(w => `<li>
                <span>${esc(w.en)}</span>
                <em>${esc(w.ipa)}</em>
                <span class="zh">${esc(w.pos)} ${esc(w.zh)}</span>
                <button class="speak" data-say="${esc(w.en)}">🔊</button>
              </li>`).join('')}</ul>
           </div>`
        : '<p style="color:#16a34a;font-weight:800;margin-top:12px;">全部答对，太棒了！</p>'}
'''
NEW_DONE_BLOCK = r'''      ${test.changes.length ? `
        <div class="done-changes">
          <h3>本轮结果</h3>
          <ul>
            ${test.changes.map(c => `
              <li>
                <span class="${c.change === 'up' ? 'arrow-up' : c.change === 'down' ? 'arrow-down' : 'arrow-keep'}">
                  ${c.change === 'up' ? '↑' : c.change === 'down' ? '↓' : '·'}
                </span>
                <span><b>${esc(c.word.en)}</b></span>
                <span style="color:#64748b;font-size:12px;">${esc(c.word.zh)}</span>
                <span style="color:#94a3b8;font-size:12px;">${esc(c.msg.replace(/^[↑↓·★🤔]\s*/, ''))}</span>
              </li>`).join('')}
          </ul>
        </div>` : ''}
'''
R("done-merge-lists", OLD_DONE_BLOCK, NEW_DONE_BLOCK, check="<h3>本轮结果</h3>")


def newline_of(path):
    b = open(path, "rb").read()
    return "\r\n" if b.count(b"\r\n") and b.count(b"\r\n") == b.count(b"\n") else "\n"


def transform(s, stats):
    hits, misses = [], []
    for name, old, new, check, kind in RULES:
        if kind == "exact":
            if old in s:
                s = s.replace(old, new)
                hits.append(name)
                continue
            already = (check in s) if check else (bool(new) and new in s)
        else:
            s, n = old.subn(new, s, count=1)
            if n:
                hits.append(name)
                continue
            already = check in s
        if already:
            hits.append(name + ":already")
        else:
            misses.append(name)

    stats["hits"] = hits
    stats["misses"] = misses
    stats["residuals"] = {
        "mix_old": s.count("从三组各抽几题"),
        "mode_tag_old": s.count("`当前状态：${statusLabel(curStatus)}`"),
        "badge_ex": s.count("statusLabelEx(newStatus)"),
        "time_span": s.count("用时 ${fmtMs(timeMs)}"),
        "done_old": s.count("<h3>本轮状态变化</h3>") + s.count("<h3>需要复习的单词"),
        "done_new": s.count("<h3>本轮结果</h3>"),
        "mode_label_fn": s.count("function testModeLabel("),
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
    bad = [x for x in report["files"]
           if any(x["residuals"][k] for k in ("mix_old", "mode_tag_old", "badge_ex", "time_span", "done_old"))
           or x["residuals"]["done_new"] != 1 or x["residuals"]["mode_label_fn"] != 1]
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
