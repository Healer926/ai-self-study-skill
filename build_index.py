# -*- coding: utf-8 -*-
"""
概念目录页生成器（build_index.py）
==================================

用途
----
读取仓库根目录的 concepts.json（概念地图唯一数据源），做三件事：

1. 校验：概念 id 唯一、依赖指向存在、来源 key 存在、课次存在、依赖图无环。
2. 生成 index.html：统计条 + 概念关系图（SVG，按依赖分层）+ 按课次分组的清单。
3. 注入导航：把「前置 / 相关 / 顺序 / 课次」导航块写进每个概念页。
   用 <!--CONCEPT-NAV-START--> / <!--CONCEPT-NAV-END--> 标记，可反复运行不重复插入。

用法
----
    python build_index.py           # 校验 + 生成 + 注入
    python build_index.py --check   # 只校验已有概念页的结构，不改文件

改概念或加概念之后，重新跑一次本脚本即可。
"""

import io
import json
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(HERE, "concepts.json")
INDEX = os.path.join(HERE, "index.html")
MATDIR = os.path.join(HERE, "learning-materials")

# 课次配色：从「基础蓝」渐变到「进阶紫」，视觉上就指向 AI 阶段
LESSON_COLORS = {
    7: "#2563eb", 8: "#0e7490", 9: "#0f766e", 10: "#4d7c0f",
    11: "#b45309", 12: "#be185d", 13: "#6d28d9",
}

# 仓库里早先按同一 Skill 生成的资料，不属于本次 21 个概念，单独成组
LEGACY = [
    ("agent.html", "Agent（智能体）", "自主感知—决策—执行循环的 AI 系统"),
    ("llm-context.html", "大模型的上下文 Context", "模型一次推理可见的文本范围与窗口约束"),
    ("skill.html", "Skill（可复用技能）", "把任务方法固化成可复用、可版本化的技能包"),
    ("concept-relationship.html", "三者关系说明", "Agent / 上下文 / Skill 的角色、流程图与个人理解"),
    ("rag.html", "RAG（检索增强生成）", "用同一 Skill 生成的额外概念演示"),
]

NAV_START = "<!--CONCEPT-NAV-START-->"
NAV_END = "<!--CONCEPT-NAV-END-->"
NAV_SLOT = "<!--CONCEPT-NAV-->"

# ---------------------------------------------------------------- 载入与校验


def load():
    with io.open(MANIFEST, encoding="utf-8") as f:
        data = json.load(f)
    concepts = data["concepts"]
    ids = [c["id"] for c in concepts]
    errors = []

    dup = set(i for i in ids if ids.count(i) > 1)
    if dup:
        errors.append("概念 id 重复：%s" % "、".join(sorted(dup)))

    known = set(ids)
    lesson_ns = set(l["n"] for l in data["lessons"])
    src_keys = set(data["sources"].keys())

    for c in concepts:
        if c["lesson"] not in lesson_ns:
            errors.append("%s：课次 %s 不在 lessons 里" % (c["id"], c["lesson"]))
        for field in ("prereq", "related"):
            for r in c.get(field, []):
                if r not in known:
                    errors.append("%s 的 %s 指向不存在的概念 %s" % (c["id"], field, r))
                if r == c["id"]:
                    errors.append("%s 的 %s 指向了自己" % (c["id"], field))
        for s in c["sources"]:
            if s not in src_keys:
                errors.append("%s 引用了未定义的来源 %s" % (c["id"], s))
        if not 2 <= len(c["sources"]) <= 4:
            errors.append("%s 的来源数量是 %d，应保持 2–4 条" % (c["id"], len(c["sources"])))
        for key in ("id", "zh", "en", "lesson", "def", "prereq", "related", "sources", "map"):
            if key not in c:
                errors.append("%s 缺少字段 %s" % (c.get("id", "?"), key))

    # 环检测（DFS）
    color = {}
    graph = dict((c["id"], list(c["prereq"])) for c in concepts)

    def dfs(n, path):
        color[n] = 1
        for m in graph.get(n, []):
            if color.get(m) == 1:
                errors.append("依赖成环：%s" % " → ".join(path + [n, m]))
            elif not color.get(m):
                dfs(m, path + [n])
        color[n] = 2

    for n in ids:
        if not color.get(n):
            dfs(n, [])

    return data, concepts, errors


def depth_of(concepts):
    """最长路径深度：一层只放「依赖已全部出现」的概念。"""
    pre = dict((c["id"], list(c["prereq"])) for c in concepts)
    memo = {}

    def d(n):
        if n in memo:
            return memo[n]
        memo[n] = 0 if not pre[n] else 1 + max(d(p) for p in pre[n])
        return memo[n]

    return dict((c["id"], d(c["id"])) for c in concepts)


def layers_of(concepts):
    """按深度分层，并在层内用重心法排顺序以减少连线交叉。"""
    dep = depth_of(concepts)
    by_id = dict((c["id"], c) for c in concepts)
    n_layer = max(dep.values()) + 1
    layers = [[] for _ in range(n_layer)]
    for c in concepts:
        layers[dep[c["id"]]].append(c["id"])

    rank = {}
    for i, layer in enumerate(layers):
        for j, cid in enumerate(layer):
            rank[cid] = j

    def bary(cid, key):
        ns = [r for r in by_id[cid][key] if r in rank]
        return (sum(rank[r] for r in ns) / len(ns)) if ns else rank[cid]

    for _ in range(4):
        for i in range(1, len(layers)):
            layers[i].sort(key=lambda c: bary(c, "prereq"))
            for j, cid in enumerate(layers[i]):
                rank[cid] = j
        for i in range(len(layers) - 2, -1, -1):
            layers[i].sort(key=lambda c: bary(c, "related"))
            for j, cid in enumerate(layers[i]):
                rank[cid] = j
    return layers


# ------------------------------------------------------------------ 关系图


def build_svg(concepts):
    by_id = dict((c["id"], c) for c in concepts)
    layers = layers_of(concepts)
    dep = depth_of(concepts)

    node_w, node_h, vgap = 126, 44, 58
    hgap = 24
    col_w = node_w + hgap
    pad_l, pad_t = 20, 20

    maxn = max(len(l) for l in layers)
    height = maxn * vgap + pad_t * 2
    width = pad_l * 2 + len(layers) * node_w + (len(layers) - 1) * hgap

    pos = {}
    for i, layer in enumerate(layers):
        x = pad_l + i * col_w
        block = len(layer) * vgap
        top = pad_t + (height - pad_t * 2 - block) / 2.0 + vgap / 2.0
        for j, cid in enumerate(layer):
            cy = top + j * vgap
            pos[cid] = (x, cy)

    out = []
    out.append('<svg class="graph" viewBox="0 0 %d %d" role="img" '
               'aria-label="概念依赖关系图">' % (width, height))
    out.append("<defs>")
    out.append('<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" '
               'markerWidth="6" markerHeight="6" orient="auto-start-reverse">')
    out.append('<path d="M 0 0 L 10 5 L 0 10 z" fill="#9aa4b2"/></marker>')
    out.append("</defs>")
    out.append('<g stroke="#c6ccd6" stroke-width="1.2" fill="none">')
    edges = 0
    for c in concepts:
        x1 = pos[c["id"]][0] + node_w
        y1 = pos[c["id"]][1]
        for p in c["prereq"]:
            x2 = pos[p][0]
            y2 = pos[p][1]
            mid = (x2 + x1) / 2.0
            out.append('<path d="M %.1f %.1f C %.1f %.1f %.1f %.1f %.1f %.1f" '
                       'marker-end="url(#arrow)"/>' % (x2, y2, mid, y2, mid, y1, x1, y1))
            edges += 1
    out.append("</g>")

    for c in concepts:
        x, cy = pos[c["id"]]
        y = cy - node_h / 2.0
        fill = LESSON_COLORS[c["lesson"]]
        out.append('<g><rect x="%.1f" y="%.1f" width="%d" height="%d" rx="9" '
                   'fill="%s" opacity="0.95"/>' % (x, y, node_w, node_h, fill))
        out.append('<text x="%.1f" y="%.1f" fill="#ffffff" fill-opacity="0.72" '
                   'font-size="9.5" font-family="sans-serif">L%d</text>'
                   % (x + 8, y + 14, c["lesson"]))
        out.append('<text x="%.1f" y="%.1f" fill="#ffffff" font-size="12.5" '
                   'font-family="sans-serif" text-anchor="middle">%s</text>'
                   % (x + node_w / 2.0, cy + 4.5, c["zh"]))
        out.append("</g>")
    out.append("</svg>")
    return "\n".join(out), len(layers), edges, max(dep.values()) + 1


# ------------------------------------------------------------------ 目录页


def build_index_html(data, concepts, layers, edges, maxlayer):
    by_id = dict((c["id"], c) for c in concepts)
    order = [c["id"] for c in concepts]
    n_src = len(data["sources"])
    make_status = lambda f: os.path.exists(os.path.join(MATDIR, f))

    done = sum(1 for c in concepts if make_status(c["id"] + ".html"))

    parts = []
    parts.append("""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AI 基础概念学习目录</title>
<style>
  :root{
    --bg:#f7f8fa; --card:#ffffff; --ink:#1f2329; --sub:#5c6370;
    --line:#e6e8eb; --accent:#3b6ef5; --accent-soft:#eaf0ff;
  }
  *{box-sizing:border-box;margin:0;padding:0}
  body{font-family:-apple-system,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
        background:var(--bg);color:var(--ink);line-height:1.75;padding:32px 16px}
  .wrap{max-width:1100px;margin:0 auto}
  header{background:var(--accent);color:#fff;border-radius:14px;padding:30px 30px;margin-bottom:20px}
  header h1{font-size:26px;margin-bottom:8px}
  header p{opacity:.95;font-size:15px}
  header .who{font-size:13px;opacity:.85;margin-top:10px}
  .stats{display:flex;flex-wrap:wrap;gap:12px;margin-bottom:20px}
  .stat{flex:1 1 150px;background:var(--card);border:1px solid var(--line);
        border-radius:12px;padding:14px 16px}
  .stat b{display:block;font-size:22px;color:var(--accent)}
  .stat span{font-size:13px;color:var(--sub)}
  .card{background:var(--card);border:1px solid var(--line);border-radius:14px;
        padding:22px 24px;margin-bottom:16px}
  .card h2{font-size:18px;color:var(--accent);margin-bottom:12px;
        border-left:4px solid var(--accent);padding-left:10px}
  .card h3{font-size:15px;margin:18px 0 6px}
  .card h3 .topic{font-weight:400;color:var(--sub);font-size:13.5px;margin-left:6px}
  .card h3 .goal{display:block;font-weight:400;color:var(--sub);font-size:13.5px;margin-top:2px}
  .graph{width:100%;height:auto;display:block}
  .legend{display:flex;flex-wrap:wrap;gap:6px 14px;margin-top:14px;font-size:12.5px;color:var(--sub)}
  .legend i{display:inline-block;width:11px;height:11px;border-radius:3px;
        margin-right:5px;vertical-align:-1px}
  .note{font-size:13.5px;color:var(--sub);margin-top:12px}
  ul.mats{list-style:none;margin:0}
  ul.mats li{margin:9px 0}
  ul.mats a{display:block;background:#fff;border:1px solid var(--line);border-radius:12px;
     padding:14px 16px;text-decoration:none;color:var(--ink);font-weight:600;transition:.15s}
  ul.mats a:hover{border-color:var(--accent);box-shadow:0 4px 14px rgba(59,110,245,.12)}
  ul.mats a span{display:block;font-weight:400;color:var(--sub);font-size:13.5px;margin-top:4px}
  ul.mats a em{font-style:normal;font-size:12px;color:var(--sub);font-weight:400}
  .pending{opacity:.62}
  .chip{display:inline-block;font-size:11.5px;padding:1px 9px;border-radius:999px;
        background:var(--accent-soft);color:var(--accent);margin-left:8px;font-weight:400}
  .chip.todo{background:#f0f2f5;color:var(--sub)}
  .pre{font-size:12.5px;color:var(--sub);font-weight:400;margin-top:2px}
  footer{text-align:center;color:var(--sub);font-size:13px;margin-top:22px}
</style>
</head>
<body>
<div class="wrap">
""")

    parts.append('<header>')
    parts.append('<h1>%s</h1>' % data["title"])
    parts.append('<p>%s</p>' % data["subtitle"])
    parts.append('<div class="who">%s · 由 %s 生成 · 概念地图数据源 concepts.json · 来源核验于 %s</div>'
                 % (data["owner"], data["generator"], data["verified_on"]))
    parts.append('</header>')

    parts.append('<div class="stats">')
    for num, label in ((len(concepts), "个概念"), (len(data["lessons"]), "个课次"),
                       (n_src, "条已核实来源"), ("%d" % done, "份资料已生成")):
        parts.append('<div class="stat"><b>%s</b><span>%s</span></div>' % (num, label))
    parts.append('</div>')

    parts.append('<div class="card">')
    parts.append('<h2>概念关系图</h2>')
    parts.append('<p class="note">箭头方向表示<b>前置依赖</b>：先读懂箭头起点，再看终点。'
                 '同一列的概念之间没有强制先后，可以按兴趣读。'
                 '共 %d 个概念、%d 条依赖、%d 层深度。颜色代表所属课次。</p>'
                 % (len(concepts), edges, maxlayer))
    svg, _, _, _ = build_svg(concepts)
    parts.append(svg)
    parts.append('<div class="legend">')
    for l in data["lessons"]:
        parts.append('<span><i style="background:%s"></i>第 %d 次课 · %s</span>'
                     % (LESSON_COLORS[l["n"]], l["n"], l["topic"]))
    parts.append('</div>')
    parts.append('<p class="note">怎么用这份目录：按课次从上往下读最顺；任何一页底部都有'
                 '「前置 / 相关 / 顺序」三组链接，可以顺着关系跳到相邻概念。'
                 '读完一个概念回到本页，就能看到它在整个网络里的位置。</p>')
    parts.append('</div>')

    parts.append('<div class="card">')
    parts.append('<h2>按课次看概念清单</h2>')
    for l in data["lessons"]:
        own = [c for c in concepts if c["lesson"] == l["n"]]
        if not own:
            continue
        parts.append('<h3>第 %d 次课 · %s<span class="topic">%d 个概念</span>'
                     '<span class="goal">%s</span></h3>' % (l["n"], l["topic"], len(own), l["goal"]))
        parts.append('<ul class="mats">')
        for c in own:
            fname = c["id"] + ".html"
            ok = os.path.exists(os.path.join(MATDIR, fname))
            pre = "、".join(by_id[p]["zh"] for p in c["prereq"]) or "无（本页是起点）"
            idx = order.index(c["id"]) + 1
            parts.append('<li><a class="%s" href="learning-materials/%s">%s'
                         '<span>%s %s</span>'
                         '<span class="pre">%d / %d · 前置：%s</span></a></li>'
                         % ("" if ok else "pending", fname, c["zh"],
                            ("<em>%s</em> · " % c["en"]) if c["en"] else "", c["def"],
                            idx, len(order), pre))
            if not ok:
                parts[-1] = parts[-1].replace("</a></li>",
                                              '<span class="chip todo">待生成</span></a></li>')
            else:
                parts[-1] = parts[-1].replace("</a></li>",
                                              '<span class="chip">已生成</span></a></li>')
        parts.append('</ul>')
    parts.append('</div>')

    parts.append('<div class="card">')
    parts.append('<h2>作业首批资料（同一 Skill 生成）</h2>')
    parts.append('<ul class="mats">')
    for fname, title, desc in LEGACY:
        if not os.path.exists(os.path.join(MATDIR, fname)):
            continue
        parts.append('<li><a href="learning-materials/%s">%s<span>%s</span></a></li>'
                     % (fname, title, desc))
    parts.append('</ul>')
    parts.append('<p class="note">这批资料由同一个 <code>concept-learner-skill</code> 生成，'
                 '用来说明 Skill 的可复用性；本页上方 21 个概念是把同一套框架铺满'
                 '13 次课 AI 阶段的成果。</p>')
    parts.append('</div>')

    parts.append('<footer>目录页由 build_index.py 依据 concepts.json 生成 · '
                 '概念资料由 concept-learner-skill 生成</footer>')
    parts.append('</div>\n</body>\n</html>\n')
    return "\n".join(parts)


# ------------------------------------------------------------------ 导航注入


def nav_block(data, concepts, cid):
    by_id = dict((c["id"], c) for c in concepts)
    order = [c["id"] for c in concepts]
    i = order.index(cid)
    me = by_id[cid]
    lesson = dict((l["n"], l) for l in data["lessons"])[me["lesson"]]

    def link(target):
        t = by_id[target]
        return '<a href="%s.html">%s</a>' % (t["id"], t["zh"])

    rows = []
    rows.append('<div class="navrow"><span class="tag">前置</span> %s</div>'
                % ("".join(link(p) for p in me["prereq"]) or "无 —— 这是整个概念网络的起点"))
    rows.append('<div class="navrow"><span class="tag">相关</span> %s</div>'
                % ("".join(link(r) for r in me["related"]) or "—"))
    seq = []
    if i > 0:
        seq.append('<a href="%s.html">← 上一概念：%s</a>' % (order[i - 1], by_id[order[i - 1]]["zh"]))
    if i < len(order) - 1:
        seq.append('<a href="%s.html">下一概念：%s →</a>' % (order[i + 1], by_id[order[i + 1]]["zh"]))
    rows.append('<div class="navrow"><span class="tag">顺序</span> %s</div>' % "　".join(seq))
    rows.append('<div class="navrow"><span class="tag">课次</span> 第 %d 次课 · %s'
                '　<span class="tag"><a href="../index.html">返回概念目录</a></span></div>'
                % (me["lesson"], lesson["topic"]))

    return (NAV_START + '\n  <div class="card nav">\n    <h2>概念网络导航</h2>\n    '
            + "\n    ".join(rows) + "\n  </div>\n  " + NAV_END)


def inject(concepts, data):
    order = [c["id"] for c in concepts]
    ok, missing = [], []
    for c in concepts:
        path = os.path.join(MATDIR, c["id"] + ".html")
        if not os.path.exists(path):
            missing.append(c["id"])
            continue
        with io.open(path, encoding="utf-8") as f:
            s = f.read()
        block = nav_block(data, concepts, c["id"])
        if NAV_START in s and NAV_END in s:
            s = re.sub(re.escape(NAV_START) + r".*?" + re.escape(NAV_END), lambda m: block, s, flags=re.S)
        elif NAV_SLOT in s:
            s = s.replace(NAV_SLOT, block)
        else:
            missing.append(c["id"] + "（缺导航占位符）")
            continue
        with io.open(path, "w", encoding="utf-8") as f:
            f.write(s)
        ok.append(c["id"])
    return ok, missing, order


# ------------------------------------------------------------------ 结构自检

REQUIRED_SECTIONS = ["① 学习目标", "② 核心问题", "③ 个人化概念解释", "④ 核心机制",
                     "⑤ 具体应用场景", "⑥ 概念辨析", "⑦ 自测问题", "⑧ 自测选择题", "⑨ 参考来源"]


def check_pages(concepts):
    print("=" * 62)
    print("概念页结构自检")
    print("=" * 62)
    bad = 0
    for c in concepts:
        fname = c["id"] + ".html"
        path = os.path.join(MATDIR, fname)
        if not os.path.exists(path):
            print("  %-22s 未生成" % fname)
            bad += 1
            continue
        with io.open(path, encoding="utf-8") as f:
            s = f.read()
        problems = []
        for sec in REQUIRED_SECTIONS:
            if sec not in s:
                problems.append("缺板块「%s」" % sec)
        if '<details>' not in s:
            problems.append("缺可展开参考答案")
        if 'class="quiz q"' not in s:
            problems.append("缺互动选择题")
        if "data-explain" not in s:
            problems.append("选择题缺解析")
        if "CONCEPT-NAV-START" not in s:
            problems.append("未注入导航")
        nq = s.count('class="quiz q"')
        if nq < 3:
            problems.append("选择题只有 %d 道（建议 ≥3）" % nq)
        if s.count("<div") != s.count("</div>"):
            problems.append("div 标签不配对：%d / %d" % (s.count("<div"), s.count("</div>")))
        if s.count("<table>") != s.count("</table>"):
            problems.append("table 标签不配对")
        size = len(s.encode("utf-8"))
        if size < 7000:
            problems.append("体积偏小（%.1f KB），内容可能不足" % (size / 1024.0))
        if problems:
            bad += 1
            print("  %-22s %s" % (fname, "；".join(problems)))
        else:
            print("  %-22s OK  %.1f KB  选择题 %d 道" % (fname, size / 1024.0, nq))
    print("-" * 62)
    print("  通过 %d / %d" % (len(concepts) - bad, len(concepts)))
    return bad


# --------------------------------------------------------------------- main


def main():
    data, concepts, errors = load()
    if errors:
        print("概念地图校验未通过：")
        for e in errors:
            print("  ✗ %s" % e)
        return 1
    print("概念地图校验通过：%d 个概念、%d 个课次、%d 条来源。"
          % (len(concepts), len(data["lessons"]), len(data["sources"])))

    if "--check" in sys.argv:
        return 1 if check_pages(concepts) else 0

    svg, n_layer, edges, maxlayer = build_svg(concepts)
    html = build_index_html(data, concepts, n_layer, edges, maxlayer)
    with io.open(INDEX, "w", encoding="utf-8") as f:
        f.write(html)
    print("已生成 %s（%.1f KB，关系图 %d 层 / %d 条依赖）"
          % (os.path.basename(INDEX), len(html.encode("utf-8")) / 1024.0, n_layer, edges))

    ok, missing, order = inject(concepts, data)
    print("导航注入：成功 %d 个%s"
          % (len(ok), "；未生成 %d 个（%s）" % (len(missing), "、".join(missing)) if missing else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
