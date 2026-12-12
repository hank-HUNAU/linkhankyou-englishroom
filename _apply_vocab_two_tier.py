# -*- coding: utf-8 -*-
"""词汇诊断「三档 → 学生两档」改造（方案 B）。

设计：学生只见「会 / 不会」两按钮；内部仍保留 unknown / fuzzy / known 三层。
- 自评点「会」→ 内部记 fuzzy（待巩固），需后续测试/拼写通过才升 known；
- 点「不会」→ unknown；
- 测试分两组：不会=看词选义；会=待巩固先中→英、已掌握语境填空；
- 统计/矩阵/导出对外聚合为两档，报告用小字保留「待巩固 N」计数（不出现「眼熟」档位）。

幂等：已改造页面跳过；保留每页原换行风格。
用法：
  python _apply_vocab_two_tier.py --dry            # 只扫描
  python _apply_vocab_two_tier.py --file <path>    # 单文件
  python _apply_vocab_two_tier.py                  # 模板 + 全部诊断页
"""
import argparse
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
VDIR = os.path.join(ROOT, "词汇诊断")
REPORT = os.path.join(ROOT, "reports", "词汇诊断_两档化_2026-12-12.json")

# ---------------------------------------------------------------- 精确替换表
REPL = []

def R(name, old, new):
    REPL.append((name, old, new))

# 1 教程文案
R("tutorial",
  '<li><b>① 筛选</b> — 标记：会 / 眼熟 / 不会</li>',
  '<li><b>① 筛选</b> — 标记：会 / 不会</li>')

# 2 状态标签 + 对外档位映射
R("status-label",
  """function statusLabel(s){
  return s === 'known' ? '会' : s === 'fuzzy' ? '眼熟' : s === 'unknown' ? '不会' : '未标记';
}""",
  """function uiTier(s){ return s === 'unknown' ? 'unknown' : (s === 'fuzzy' || s === 'known') ? 'known' : ''; }
function statusLabel(s){
  return (s === 'known' || s === 'fuzzy') ? '会' : s === 'unknown' ? '不会' : '未标记';
}
function statusLabelEx(s){
  return s === 'fuzzy' ? '会 · 待巩固' : statusLabel(s);
}""")

# 3 卡片外观按对外档位
R("card-cls",
  "  const cls = st === 'known' ? 'known' : st === 'fuzzy' ? 'fuzzy' : st === 'unknown' ? 'unknown' : '';",
  "  const cls = uiTier(st);")

# 4 卡片两按钮
R("card-buttons",
  """        <button class="ok ${st==='known'?'active':''}" data-act="known">✓ 会</button>
        <button class="fz ${st==='fuzzy'?'active':''}" data-act="fuzzy">◐ 眼熟</button>
        <button class="no ${st==='unknown'?'active':''}" data-act="unknown">✗ 不会</button>""",
  """        <button class="ok ${uiTier(st)==='known'?'active':''}" data-act="known">✓ 会</button>
        <button class="no ${uiTier(st)==='unknown'?'active':''}" data-act="unknown">✗ 不会</button>""")

# 5 学习卡升级角标
R("upgrade-tag",
  '    <div class="upgrade-tag">↑ 眼熟</div>',
  '    <div class="upgrade-tag">↑ 待巩固</div>')

# 5b 学习卡常驻「待巩固」小角标（内部 fuzzy 卡在队列中可见，仍不出现「眼熟」）
R("fuzzy-chip-css",
  """.upgrade-tag {
  position: absolute; top: 50%; left: 50%;""",
  """.fuzzy-chip{position:absolute;top:0;left:0;font-size:10px;font-weight:800;padding:3px 9px;border-radius:10px 0 10px 0;background:#fef3c7;color:#b45309;border:1px solid rgba(217,119,6,.35);white-space:nowrap;}

.upgrade-tag {
  position: absolute; top: 50%; left: 50%;""")
R("fuzzy-chip-html",
  '    <div class="upgrade-tag">↑ 待巩固</div>',
  """    ${rec.status === 'fuzzy' ? '<div class="fuzzy-chip">待巩固</div>' : ''}
    <div class="upgrade-tag">↑ 待巩固</div>""")

# 6 筛选点击：点「会」首次记 fuzzy
R("filter-click",
  """    if (rec.status === act) rec.status = 'none';
    else rec.status = act;""",
  """    if (uiTier(rec.status) === act) rec.status = 'none';
    else rec.status = act === 'known' ? 'fuzzy' : 'unknown';""")

# 7 筛选卡片刷新（去掉 .fz，避免 null）
R("filter-refresh",
  """    card.classList.remove('known','fuzzy','unknown','prio');
    const ns = rec.status;
    if (ns !== 'none') card.classList.add(ns);
    if (rec.isPriority) card.classList.add('prio');
    card.querySelector('.ok').classList.toggle('active', ns === 'known');
    card.querySelector('.fz').classList.toggle('active', ns === 'fuzzy');
    card.querySelector('.no').classList.toggle('active', ns === 'unknown');""",
  """    card.classList.remove('known','fuzzy','unknown','prio');
    const tier = uiTier(rec.status);
    if (tier) card.classList.add(tier);
    if (rec.isPriority) card.classList.add('prio');
    card.querySelector('.ok').classList.toggle('active', tier === 'known');
    card.querySelector('.no').classList.toggle('active', tier === 'unknown');""")

# 8 文案：学习页
R("skip-spell",
  "fb.innerHTML = '已跳过验证 · 保持「眼熟」';",
  "fb.innerHTML = '已跳过验证 · 保持「待巩固」';")
R("unknown-first-correct",
  "showHint('✅ 记忆正确 · 还需连续答对 1 次才能升级为「眼熟」', 'hint', 1700);",
  "showHint('✅ 记忆正确 · 还需再确认 1 次', 'hint', 1700);")
R("upgrade-to-fuzzy-tag",
  "showUpgradeTag(card, '↑ 已升级为眼熟');",
  "showUpgradeTag(card, '↑ 已记入「会」');")
R("upgrade-to-fuzzy-hint",
  "showHint(`✓ 已升级为「眼熟」｜ 下次复习：${days} 天后`, 'done', 2400);",
  "showHint(`✓ 已记入「会」，待巩固｜ 下次复习：${days} 天后`, 'done', 2400);")
R("need-1-more",
  "还需连续答对 1 次才能升级为「会」",
  "还需再确认 1 次")
R("upgrade-to-known",
  "showHint('✓ 已升级为「会」', 'done', 1800);",
  "showHint('✓ 已标记为「会」', 'done', 1800);")

# 9 测试状态机文案
R("msg-1-more",
  "msg = '✓ 答对 · 还需连续答对 1 次才能升级';",
  "msg = '✓ 答对 · 还需再确认 1 次';")
R("msg-to-fuzzy",
  "msg = '↑ 已升级为「眼熟」';",
  "msg = '↑ 已记入「会」· 待巩固';")
R("msg-to-known",
  "msg = '↑ 已升级为「会」';",
  "msg = '↑ 已标记为「会」';")
R("msg-down-fuzzy",
  "msg = '↓ 已降为「眼熟」';",
  "msg = '↓ 已标记「待巩固」';")

# 10 测试分组：两组
R("test-groups",
  """  const groups = [
    { key:'unknown', icon:'✗', cls:'unknown', title:'不会的词', count:u,
      dim:'形式识别 + 意义识别', mode:'看词选义', desc:'目标：建立形式与意义的初步联结。' },
    { key:'fuzzy', icon:'◐', cls:'fuzzy', title:'眼熟的词', count:f,
      dim:'形式产出 + 意义产出', mode:'中→英填空', desc:'目标：从接受性知识过渡到产出性知识。' },
    { key:'known', icon:'✓', cls:'known', title:'会的词', count:k,
      dim:'用法产出 + 深度知识', mode:'语境填空', desc:'目标：检验能否在语境中灵活使用。' }
  ];""",
  """  const groups = [
    { key:'unknown', icon:'✗', cls:'unknown', title:'不会的词', count:u,
      dim:'形式识别 + 意义识别', mode:'看词选义', desc:'目标：建立形式与意义的初步联结。' },
    { key:'known', icon:'✓', cls:'known', title:'会的词', count:k + f,
      dim:'意义产出 + 用法产出', mode:'中→英填空 / 语境填空',
      desc:'待巩固的词先做中→英填空，已掌握的词做语境填空。' }
  ];""")

# 10b 旧版（u10–u12）文案兼容
R("old-retry-hint",
  "showHint('✓ 再对 1 次→眼熟', 'hint', 1700);",
  "showHint('✓ 还需再确认 1 次', 'hint', 1700);")
R("old-upgrade-hint",
  "showHint(`↑眼熟 · ${days} 天后`, 'done', 2400);",
  "showHint(`✓ 已记入「会」，待巩固 · ${days} 天后`, 'done', 2400);")

# 11 开始测试：会的组含待巩固
R("start-test-pool",
  """  const pool = group === 'unknown' ? getUnknown()
             : group === 'fuzzy'   ? getFuzzy()
             :                        getKnown();""",
  """  const pool = group === 'unknown' ? getUnknown()
             : group === 'known'   ? getKnown().concat(getFuzzy())
             :                        getKnown();""")

# 12-14 出题模式：会的组按内部状态分流题型
R("mode-render",
  "  const effectiveMode = test.group === 'mix' ? curStatus : test.group;",
  """  const effectiveMode = test.group === 'mix' ? curStatus
    : test.group === 'known' ? (curStatus === 'fuzzy' ? 'fuzzy' : 'known')
    : test.group;""")
R("mode-uncertain",
  "  const effectiveMode = test.group === 'mix' ? rec.status : test.group;",
  """  const effectiveMode = test.group === 'mix' ? rec.status
    : test.group === 'known' ? (rec.status === 'fuzzy' ? 'fuzzy' : 'known')
    : test.group;""")
R("mode-finish",
  "  const effectiveMode = test.group === 'mix' ? getStatus(keyOf(w)) : test.group;",
  """  const effectiveMode = test.group === 'mix' ? getStatus(keyOf(w))
    : test.group === 'known' ? (getStatus(keyOf(w)) === 'fuzzy' ? 'fuzzy' : 'known')
    : test.group;""")

# 15 顶栏统计
R("top-sub",
  "  document.getElementById('topSub').textContent = `✓ ${k} · ◐ ${f} · ✗ ${u} / ${TOTAL_COUNT}`;",
  "  document.getElementById('topSub').textContent = `✓ ${k + f} · ✗ ${u} / ${TOTAL_COUNT}`;")

# 16 结果统计卡
R("result-stats",
  """    <div class="stat"><div class="n">${TOTAL_COUNT}</div><div class="l">总词数</div></div>
    <div class="stat"><div class="n" style="color:#16a34a">${k}</div><div class="l">✓ 会</div></div>
    <div class="stat"><div class="n" style="color:#d97706">${f}</div><div class="l">◐ 眼熟</div></div>
    <div class="stat"><div class="n" style="color:#dc2626">${u}</div><div class="l">✗ 不会</div></div>
    <div class="stat"><div class="n" style="color:#f59e0b">${prioCount}</div><div class="l">★ 重点</div></div>`;""",
  """    <div class="stat"><div class="n">${TOTAL_COUNT}</div><div class="l">总词数</div></div>
    <div class="stat"><div class="n" style="color:#16a34a">${k + f}</div><div class="l">✓ 会</div></div>
    <div class="stat"><div class="n" style="color:#dc2626">${u}</div><div class="l">✗ 不会</div></div>
    <div class="stat"><div class="n" style="color:#f59e0b">${prioCount}</div><div class="l">★ 重点</div></div>
    <div class="stat"><div class="n" style="color:#94a3b8">${none}</div><div class="l">未标记</div></div>`;""")

# 17 维度分布：两层
R("overview-dims",
  """  const dims = [
    { label:'形式-意义识别', count: u, color:'linear-gradient(90deg, #EF4444, #DC2626)' },
    { label:'形式-意义产出', count: f, color:'linear-gradient(90deg, #F59E0B, #D97706)' },
    { label:'用法产出',       count: k, color:'linear-gradient(90deg, #22C55E, #16A34A)' },
    { label:'未评估',         count: none, color:'linear-gradient(90deg, #CBD5E1, #94A3B8)' }
  ];""",
  """  const dims = [
    { label:'不会（形式-意义识别）', count: u, color:'linear-gradient(90deg, #EF4444, #DC2626)' },
    { label:'会（意义产出 + 用法产出）', count: k + f, color:'linear-gradient(90deg, #22C55E, #16A34A)' },
    { label:'未评估', count: none, color:'linear-gradient(90deg, #CBD5E1, #94A3B8)' }
  ];""")

# 18 复习计划：状态文本与「会」计数
R("schedule-status",
  "<span class=\"meta\">${statusLabel(rec.status)} ｜ 已复习",
  "<span class=\"meta\">${statusLabelEx(rec.status)} ｜ 已复习")
R("schedule-known-kpi",
  """        <div class="k">已掌握</div>
        <div class="v" style="color:#16a34a;">${getKnown().length}<span class="u"> 词</span></div>""",
  """        <div class="k">会（含待巩固）</div>
        <div class="v" style="color:#16a34a;">${getKnown().length + getFuzzy().length}<span class="u"> 词</span></div>""")

# 19 高频错词状态
R("wrong-status",
  "当前：${statusLabel(rec.status)} ｜ 错",
  "当前：${statusLabelEx(rec.status)} ｜ 错")

# 20 明细表
R("detail-cls",
  "          const cls = s === 'known' ? 'b-known' : s === 'fuzzy' ? 'b-fuzzy' : s === 'unknown' ? 'b-unknown' : 'b-none';",
  "          const cls = (s === 'known' || s === 'fuzzy') ? 'b-known' : s === 'unknown' ? 'b-unknown' : 'b-none';")
R("detail-status",
  '<td class="badge-cell ${cls}">${statusLabel(s)}</td>',
  '<td class="badge-cell ${cls}">${statusLabelEx(s)}</td>')

# 21 判分徽章
R("fb-status", "当前：${statusLabel(newStatus)}", "当前：${statusLabelEx(newStatus)}")

# 22 导出：summary / 复习表 / 档案
R("pdf-summary",
  """    <span>✓ 会：<span class="k">${k}</span></span>
    <span>◐ 眼熟：<span class="f">${f}</span></span>
    <span>✗ 不会：<span class="u">${u}</span></span>""",
  """    <span>✓ 会：<span class="k">${k + f}</span>${f ? `<span style="color:#94a3b8;font-weight:600;">（待巩固 ${f}）</span>` : ''}</span>
    <span>✗ 不会：<span class="u">${u}</span></span>""")
R("pdf-schedule-status",
  '<td style="padding:6px 8px;text-align:center;">${statusLabel(rec.status)}</td>',
  '<td style="padding:6px 8px;text-align:center;">${statusLabelEx(rec.status)}</td>')
R("pdf-item-cls",
  "      const itemCls = s === 'known' ? 'known' : s === 'fuzzy' ? 'fuzzy' : s === 'unknown' ? 'unknown' : '';",
  "      const itemCls = uiTier(s);")
R("pdf-st-cls",
  "      const stCls = 'st-' + (s === 'none' ? 'none' : s);",
  "      const stCls = 'st-' + (s === 'none' ? 'none' : uiTier(s));")
R("pdf-item-status",
  '<span class="status ${stCls}">${statusLabel(s)}</span>',
  '<span class="status ${stCls}">${statusLabelEx(s)}</span>')

# 23 CSV / XLS 状态列
R("csv-status",
  "i+1, statusLabel(rec.status), dimensionOf(rec.status), rec.isPriority ? '★' : '',",
  "i+1, statusLabelEx(rec.status), dimensionOf(rec.status), rec.isPriority ? '★' : '',")
R("xls-status",
  "<td>${i+1}</td><td>${statusLabel(rec.status)}</td><td>${dimensionOf(rec.status)}</td>",
  "<td>${i+1}</td><td>${statusLabelEx(rec.status)}</td><td>${dimensionOf(rec.status)}</td>")

# 24 修复既有 P0：导出 PDF 模板字符串里的裸 </script> 提前闭合主脚本（u4 4 页）
R("pdf-script-escape",
  "\n</script>\n</body></html>`;",
  "\n<\\/script>\n</body></html>`;")

# ---------------------------------------------------------------- 整段替换：状态转移矩阵
MATRIX_RE = re.compile(r"function renderMatrix\(\)\{.*?\n\}\s*\n(?=function renderWrong)", re.S)
MATRIX_NEW = """function renderMatrix(){
  const labels = { 'known':'会', 'unknown':'不会' };
  const tiers = ['known','unknown'];
  const tierOf = s => (s === 'known' || s === 'fuzzy') ? 'known' : s === 'unknown' ? 'unknown' : null;
  const matrix = { known:{ known:0, unknown:0 }, unknown:{ known:0, unknown:0 } };
  let totalEvents = 0;
  WORDS.forEach(w => {
    getRecord(keyOf(w)).testHistory.forEach(h => {
      const a = tierOf(h.fromStatus), b = tierOf(h.toStatus);
      if (a && b){ matrix[a][b]++; totalEvents++; }
    });
  });

  if (!totalEvents){
    document.getElementById('panel-matrix').innerHTML = `
      <h3 class="ana-title">状态转移矩阵</h3>
      <p class="ana-sub">暂无测试记录。完成测试后，这里会显示每类状态在测试后如何变化。</p>
      <div class="empty" style="padding:40px 0;"><div class="big">📊</div><div>还没有测试数据</div></div>`;
    return;
  }

  const head = `<tr><th>从 ↓ / 到 →</th>${tiers.map(s => `<th>${labels[s]}</th>`).join('')}<th>合计</th></tr>`;
  const rows = tiers.map(a => {
    const rowSum = tiers.reduce((s, b) => s + matrix[a][b], 0);
    const cells = tiers.map(b => {
      const v = matrix[a][b];
      let cls = '';
      if (a === b && v > 0) cls = 'diag';
      else if (b === 'known' && v > 0) cls = 'up';
      else if (b === 'unknown' && v > 0) cls = 'down';
      else if (v === 0) cls = 'zero';
      return `<td class="${cls}">${v}</td>`;
    }).join('');
    return `<tr><td class="row-head">${labels[a]}</td>${cells}<td><b>${rowSum}</b></td></tr>`;
  }).join('');

  const unknownTotal = tiers.reduce((s, b) => s + matrix.unknown[b], 0);
  const unknownToKnown = matrix.unknown.known;
  const unknownRate = unknownTotal ? (unknownToKnown / unknownTotal * 100).toFixed(1) : '—';

  let fuzzyTotal = 0, fuzzyToKnown = 0;
  WORDS.forEach(w => {
    getRecord(keyOf(w)).testHistory.forEach(h => {
      if (h.fromStatus === 'fuzzy'){ fuzzyTotal++; if (h.toStatus === 'known') fuzzyToKnown++; }
    });
  });
  const fuzzyRate = fuzzyTotal ? (fuzzyToKnown / fuzzyTotal * 100).toFixed(1) : '—';

  document.getElementById('panel-matrix').innerHTML = `
    <h3 class="ana-title">状态转移矩阵</h3>
    <p class="ana-sub">每一行表示测试前状态，每一列表示测试后状态。对角线为保持，向上为升级，向下为降级。</p>
    <table class="matrix-table"><thead>${head}</thead><tbody>${rows}</tbody></table>
    <h3 class="ana-title" style="margin-top:24px;">关键转化率</h3>
    <div class="kpi-grid">
      <div class="kpi">
        <div class="k">不会 → 会</div>
        <div class="v">${unknownRate}<span class="u">%</span></div>
        <div style="font-size:10.5px;color:#94a3b8;margin-top:4px;">${unknownToKnown} / ${unknownTotal} 次</div>
      </div>
      <div class="kpi">
        <div class="k">待巩固 → 掌握</div>
        <div class="v">${fuzzyRate}<span class="u">%</span></div>
        <div style="font-size:10.5px;color:#94a3b8;margin-top:4px;">${fuzzyToKnown} / ${fuzzyTotal} 次</div>
      </div>
      <div class="kpi">
        <div class="k">累计测试事件</div>
        <div class="v">${totalEvents}</div>
      </div>
    </div>
  `;
}
"""

# 兼容两种「会的词」初始写法（模板 count:k / 已被上一版改成 f+k）
TEST_GROUP_FALLBACKS = [
    ("""    { key:'known', icon:'✓', cls:'known', title:'会的词', count:k,
      dim:'用法产出 + 深度知识', mode:'语境填空', desc:'目标：检验能否在语境中灵活使用。' }
  ];""",
     """    { key:'known', icon:'✓', cls:'known', title:'会的词', count:k + f,
      dim:'意义产出 + 用法产出', mode:'中→英填空 / 语境填空',
      desc:'待巩固的词先做中→英填空，已掌握的词做语境填空。' }
  ];"""),
]


def newline_of(path):
    b = open(path, "rb").read()
    return "\r\n" if b.count(b"\r\n") and b.count(b"\r\n") == b.count(b"\n") else "\n"


def transform(s, stats):
    """返回 (new_text, hit_names)。对 REPL 中存在的串做替换；不存在的记 miss。"""
    hits, misses = [], []
    for name, old, new in REPL:
        if old in s:
            s = s.replace(old, new)
            hits.append(name)
        elif new in s:
            hits.append(name + ":already")
        else:
            misses.append(name)
    # 兼容分支
    for i, (old, new) in enumerate(TEST_GROUP_FALLBACKS):
        if old in s:
            s = s.replace(old, new)
            hits.append("test-groups-known")
        elif new in s:
            hits.append("test-groups-known:already")
    # 矩阵整段
    m = MATRIX_RE.search(s)
    if m:
        s = s[:m.start()] + MATRIX_NEW + s[m.end():]
        hits.append("matrix")
    elif "tierOf" in s and "待巩固 → 掌握" in s:
        hits.append("matrix:already")
    else:
        misses.append("matrix")
    stats["hits"] = hits
    stats["misses"] = misses
    stats["residual"] = s.count("眼熟")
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
        if changed:
            report["patched"] += 1
        else:
            report["already"] += 1
        has_miss = [m for m in stats["misses"]]
        report["files"].append({"file": rel, "changed": changed,
                                "hits": stats["hits"], "misses": has_miss,
                                "residual_yanshu": stats["residual"],
                                "newline": repr(nl)})
        if has_miss:
            report["miss_files"].append(rel)
        if stats["residual"]:
            report.setdefault("residual_files", []).append(rel)

    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    if not args.dry:
        with open(REPORT, "w", encoding="utf-8", newline="\n") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
    print("total", report["total"], "patched", report["patched"],
          "already", report["already"], "files_with_miss", len(report["miss_files"]),
          "residual_files", len(report.get("residual_files", [])))
    if report.get("residual_files"):
        print("RESIDUAL 眼熟:", report["residual_files"][:10])
    if report["miss_files"]:
        print("MISS FILES:")
        for rel in report["miss_files"][:30]:
            fr = next(x for x in report["files"] if x["file"] == rel)
            print(" ", rel, "->", fr["misses"])
    if args.dry:
        for fr in report["files"][:3]:
            print("SAMPLE", fr["file"], "changed", fr["changed"], "hits", len(fr["hits"]), "misses", fr["misses"])


if __name__ == "__main__":
    main()
