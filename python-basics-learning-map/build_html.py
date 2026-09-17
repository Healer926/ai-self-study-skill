#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 python-basics-learning-map.md 转成带样式的 HTML。

自定义语法（仅本文件使用，不是标准 Markdown）：
  @@lede 文本                      → 页头的一句话定位
  @@meta 文本                      → 页头的元信息行
  @@stats|值|标签|值|标签|...      → 顶部统计卡（4 组）
  @@info|甲|乙|丙|丁               → 课次信息条
  @@half|py|小字|标题              → 半场标题（py / ai 两种配色）
  :::goals ... :::                 → 学习目标框（内部是有序列表）
  :::ok ... :::                    → 绿色提示框
  :::warn ... :::                  → 黄色警示框
  :::aha ... :::                   → 紫色要点框
  <!--svg-path-->                  → 替换为内嵌路径图 SVG

用法： python build_html.py
"""

import html
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "python-basics-learning-map.md")
OUT = os.path.join(HERE, "python-basics-learning-map.html")

# ---------------------------------------------------------------- 样式

CSS = """
  :root{
    --bg:#f5f7fa; --card:#ffffff; --ink:#16202b; --sub:#5b6675;
    --line:#e3e8ee;
    --py:#306998; --py-soft:#e8f0f8;
    --ai:#6b4e9b; --ai-soft:#f0eaf9;
    --warn:#8a6100; --warn-bg:#fff8e6; --warn-line:#f3e2b3;
    --ok:#0f6e56; --ok-bg:#e6f6f0;
    --code-bg:#f6f8fa; --code-line:#dde3ea;
  }
  *{box-sizing:border-box;margin:0;padding:0}
  body{font-family:-apple-system,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
       background:var(--bg);color:var(--ink);line-height:1.78;padding:32px 16px;
       font-size:15px;-webkit-font-smoothing:antialiased}
  .wrap{max-width:960px;margin:0 auto}

  header{background:var(--py);color:#fff;border-radius:16px;padding:32px;margin-bottom:20px;
       position:relative;overflow:hidden}
  header::after{content:"";position:absolute;right:-30px;top:-30px;width:150px;height:150px;
       background:var(--ai);border-radius:50%;opacity:.35}
  header h1{font-size:27px;line-height:1.35;margin-bottom:10px;position:relative}
  header .def{font-size:15px;opacity:.94;position:relative;max-width:670px}
  header .meta{margin-top:16px;font-size:13px;opacity:.88;position:relative;
       border-top:1px solid rgba(255,255,255,.28);padding-top:12px}

  .stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:20px}
  .stat{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px}
  .stat b{display:block;font-size:21px;color:var(--py);line-height:1.3}
  .stat span{font-size:12px;color:var(--sub)}

  .card{background:var(--card);border:1px solid var(--line);border-radius:14px;
        padding:24px 26px;margin-bottom:18px}
  .card>h2{font-size:19px;color:var(--py);margin-bottom:14px;
        border-left:4px solid var(--py);padding-left:11px;line-height:1.45}
  h3{font-size:15.5px;margin:20px 0 8px}
  h3:first-of-type{margin-top:12px}
  h4{font-size:14px;margin:16px 0 6px;color:#1f4e79;font-weight:600;
     border-left:3px solid var(--py-soft);padding-left:9px}
  p{margin:9px 0}
  ul,ol{margin-left:22px}
  li{margin:5px 0}
  a{color:var(--py)}
  hr{border:none;border-top:1px solid var(--line);margin:18px 0}
  code{font-family:"Cascadia Code",Consolas,Monaco,"Courier New",monospace;
       background:var(--code-bg);border:1px solid var(--code-line);border-radius:5px;
       padding:1px 5px;font-size:13px;color:#1f4e79}
  pre{background:var(--code-bg);border:1px solid var(--code-line);border-left:3px solid var(--py);
      border-radius:8px;padding:14px 16px;overflow-x:auto;margin:11px 0}
  pre code{background:none;border:none;padding:0;font-size:13px;line-height:1.7;
      color:#20303f;white-space:pre}
  .cmt{color:#7a8899}

  table{border-collapse:collapse;width:100%;margin-top:10px;font-size:14px}
  th,td{border:1px solid var(--line);padding:9px 11px;text-align:left;vertical-align:top}
  th{background:var(--py-soft);font-weight:600;color:#1f4e79}
  tbody tr:nth-child(even){background:#fbfcfd}

  .lesson{border:1px solid var(--line);border-radius:16px;background:var(--card);
          margin-bottom:22px;overflow:hidden}
  .lesson-head{background:var(--py);color:#fff;padding:20px 26px}
  .lesson-head .no{font-size:12px;letter-spacing:.08em;opacity:.85}
  .lesson-head h2{font-size:21px;margin:4px 0 0;color:#fff}
  .lesson-body{padding:6px 26px 26px}
  .lesson.l1 .lesson-head{background:#306998}
  .lesson.l2 .lesson-head{background:#3a6497}
  .lesson.l3 .lesson-head{background:#476098}
  .lesson.l4 .lesson-head{background:#565a97}
  .lesson.l5 .lesson-head{background:#615498}
  .lesson.l6 .lesson-head{background:#6b4e9b}

  .info{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0 4px}
  .info div{background:#f8fafc;border:1px solid var(--line);border-radius:9px;
       padding:7px 13px;font-size:13px;color:var(--sub)}

  .half-title{font-size:15px;margin:22px 0 4px;padding:8px 14px;border-radius:9px;
       font-weight:600}
  .half-title.py{background:var(--py-soft);color:var(--py)}
  .half-title.ai{background:var(--ai-soft);color:var(--ai)}
  .half-title .n{font-size:11px;font-weight:400;opacity:.82;letter-spacing:.04em;
       margin-right:8px}

  .check{list-style:none;margin-left:0}
  .check li{display:flex;gap:9px;align-items:flex-start;margin:7px 0;font-size:14px}
  .check input{margin-top:6px;flex-shrink:0;width:15px;height:15px;accent-color:var(--py)}

  .goals{background:#f8fafc;border:1px solid var(--line);border-radius:10px;
       padding:14px 18px;margin:14px 0}
  .goals ol{margin-left:20px;font-size:14px}

  .warn{background:var(--warn-bg);border:1px solid var(--warn-line);color:var(--warn);
        border-radius:10px;padding:13px 16px;font-size:14px;margin:12px 0}
  .warn b{color:#6b4b00}
  .ok{background:var(--ok-bg);border:1px solid #bfe6d8;color:var(--ok);
      border-radius:10px;padding:13px 16px;font-size:14px;margin:12px 0}
  .ok b{color:#085041}
  .ok ol{margin-left:20px}
  .ok li{margin:5px 0}
  .aha{background:var(--ai-soft);border:1px solid #d9cdf0;border-radius:12px;
       padding:14px 18px;margin:12px 0}
  .aha b{color:#4a3570}

  .diagram{background:#fbfcfd;border:1px solid var(--line);border-radius:12px;
       padding:16px 14px 8px;margin:16px 0}
  .diagram .cap{font-size:12px;color:var(--sub);text-align:center;margin-top:4px}

  footer{text-align:center;color:var(--sub);font-size:13px;margin-top:22px;padding:16px}
  footer b{color:var(--py)}

  @media (max-width:720px){
    .stats{grid-template-columns:repeat(2,1fr)}
    body{padding:18px 10px}
    .card,.lesson-body{padding-left:16px;padding-right:16px}
    .lesson-head{padding:16px}
    table{font-size:13px}
    th,td{padding:7px 8px}
  }
  @media print{
    body{background:#fff;padding:0;font-size:12px}
    .card,.lesson,.stat,.diagram{break-inside:avoid;border-color:#ccc}
    header{background:var(--py)!important;-webkit-print-color-adjust:exact;print-color-adjust:exact}
    .lesson-head{-webkit-print-color-adjust:exact;print-color-adjust:exact}
    th{-webkit-print-color-adjust:exact;print-color-adjust:exact}
  }
"""

# ---------------------------------------------------------------- 内嵌路径图（浅色版，供打印）

SVG_PATH = """
<div class="diagram">
<svg width="100%" viewBox="0 0 680 220" role="img"
     xmlns="http://www.w3.org/2000/svg"
     font-family="system-ui, -apple-system, 'Segoe UI', sans-serif">
<title>阶段一六次课的能力递进路径</title>
<desc>从处理一个数据，逐步长大到处理一批数据、数据间关系、可复用函数，最后接入真实世界。</desc>
<defs>
  <marker id="da" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6"
    orient="auto-start-reverse">
    <path d="M2 1L8 5L2 9" fill="none" stroke="context-stroke" stroke-width="1.5"
      stroke-linecap="round" stroke-linejoin="round"/>
  </marker>
</defs>

<rect x="41" y="52" width="88" height="70" rx="8" fill="#E6F1FB" stroke="#185FA5" stroke-width="0.5"/>
<text x="85" y="70" text-anchor="middle" dominant-baseline="central" font-size="11" fill="#185FA5">第 1 次课</text>
<text x="85" y="90" text-anchor="middle" dominant-baseline="central" font-size="12" font-weight="500" fill="#0C447C">起步与环境</text>
<text x="85" y="108" text-anchor="middle" dominant-baseline="central" font-size="11" fill="#185FA5">1 个数据</text>

<path d="M132 82 L140 87 L132 92" fill="none" stroke="#888780" stroke-width="1.5"
  stroke-linecap="round" stroke-linejoin="round"/>

<rect x="143" y="52" width="88" height="70" rx="8" fill="#E6F1FB" stroke="#185FA5" stroke-width="0.5"/>
<text x="187" y="70" text-anchor="middle" dominant-baseline="central" font-size="11" fill="#185FA5">第 2 次课</text>
<text x="187" y="90" text-anchor="middle" dominant-baseline="central" font-size="12" font-weight="500" fill="#0C447C">字符串加工</text>
<text x="187" y="108" text-anchor="middle" dominant-baseline="central" font-size="11" fill="#185FA5">1 段文本</text>

<path d="M234 82 L242 87 L234 92" fill="none" stroke="#888780" stroke-width="1.5"
  stroke-linecap="round" stroke-linejoin="round"/>

<rect x="245" y="52" width="88" height="70" rx="8" fill="#E6F1FB" stroke="#185FA5" stroke-width="0.5"/>
<text x="289" y="70" text-anchor="middle" dominant-baseline="central" font-size="11" fill="#185FA5">第 3 次课</text>
<text x="289" y="90" text-anchor="middle" dominant-baseline="central" font-size="12" font-weight="500" fill="#0C447C">列表与元组</text>
<text x="289" y="108" text-anchor="middle" dominant-baseline="central" font-size="11" fill="#185FA5">1 批数据</text>

<path d="M336 82 L344 87 L336 92" fill="none" stroke="#888780" stroke-width="1.5"
  stroke-linecap="round" stroke-linejoin="round"/>

<rect x="347" y="52" width="88" height="70" rx="8" fill="#E6F1FB" stroke="#185FA5" stroke-width="0.5"/>
<text x="391" y="70" text-anchor="middle" dominant-baseline="central" font-size="11" fill="#185FA5">第 4 次课</text>
<text x="391" y="90" text-anchor="middle" dominant-baseline="central" font-size="12" font-weight="500" fill="#0C447C">字典与集合</text>
<text x="391" y="108" text-anchor="middle" dominant-baseline="central" font-size="11" fill="#185FA5">词与频次</text>

<path d="M438 82 L446 87 L438 92" fill="none" stroke="#888780" stroke-width="1.5"
  stroke-linecap="round" stroke-linejoin="round"/>

<rect x="449" y="52" width="88" height="70" rx="8" fill="#E6F1FB" stroke="#185FA5" stroke-width="0.5"/>
<text x="493" y="70" text-anchor="middle" dominant-baseline="central" font-size="11" fill="#185FA5">第 5 次课</text>
<text x="493" y="90" text-anchor="middle" dominant-baseline="central" font-size="12" font-weight="500" fill="#0C447C">循环与函数</text>
<text x="493" y="108" text-anchor="middle" dominant-baseline="central" font-size="11" fill="#185FA5">可复用积木</text>

<path d="M540 82 L548 87 L540 92" fill="none" stroke="#888780" stroke-width="1.5"
  stroke-linecap="round" stroke-linejoin="round"/>

<rect x="551" y="52" width="88" height="70" rx="8" fill="#E6F1FB" stroke="#185FA5" stroke-width="0.5"/>
<text x="595" y="70" text-anchor="middle" dominant-baseline="central" font-size="11" fill="#185FA5">第 6 次课</text>
<text x="595" y="90" text-anchor="middle" dominant-baseline="central" font-size="12" font-weight="500" fill="#0C447C">文件与实战</text>
<text x="595" y="108" text-anchor="middle" dominant-baseline="central" font-size="11" fill="#185FA5">真实世界</text>

<line x1="340" y1="126" x2="340" y2="144" stroke="#6b4e9b" stroke-width="1.5"
  marker-end="url(#da)"/>

<rect x="230" y="148" width="220" height="32" rx="16" fill="#EEEDFE" stroke="#534AB7" stroke-width="0.5"/>
<text x="340" y="164" text-anchor="middle" dominant-baseline="central" font-size="12"
  font-weight="500" fill="#3C3489">阶段二 · 人工智能理论与应用</text>

<text x="340" y="198" text-anchor="middle" dominant-baseline="central" font-size="11"
  fill="#888780">前六次课的全部目的：为这一格做好准备</text>
</svg>
<div class="cap">阶段一的能力递进：每一次课都拿着上一次课的半成品继续往下做</div>
</div>
"""

# ---------------------------------------------------------------- 行内标记

INLINE_CODE = re.compile(r"`([^`]+)`")
BOLD = re.compile(r"\*\*([^*]+)\*\*")
LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)]+)\)")


def inline(text):
    """先转义 HTML，再套用行内 markdown。"""
    s = html.escape(text, quote=False)
    spans = []

    def stash(m):
        spans.append(m.group(1))
        return "\x00%d\x00" % (len(spans) - 1)

    s = INLINE_CODE.sub(stash, s)
    s = BOLD.sub(r"<strong>\1</strong>", s)
    s = LINK.sub(r'<a href="\2">\1</a>', s)

    def unstash(m):
        return "<code>%s</code>" % spans[int(m.group(1))]

    return re.sub("\x00(\\d+)\x00", unstash, s)


def render_code(code, lang):
    out = []
    for ln in code.split("\n"):
        e = html.escape(ln, quote=False)
        if lang == "python" and ln.strip().startswith("#"):
            e = '<span class="cmt">%s</span>' % e
        out.append(e)
    return '<pre><code>%s</code></pre>' % "\n".join(out)


def split_row(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [p.replace("\\|", "|").strip() for p in re.split(r"(?<!\\)\|", line)]


def render_table(header, rows):
    parts = ["<table>", "<thead><tr>"]
    for h in header:
        parts.append("<th>%s</th>" % inline(h))
    parts.append("</tr></thead>")
    parts.append("<tbody>")
    for r in rows:
        parts.append("<tr>")
        for idx in range(len(header)):
            cell = r[idx] if idx < len(r) else ""
            parts.append("<td>%s</td>" % inline(cell))
        parts.append("</tr>")
    parts.append("</tbody></table>")
    return "\n".join(parts)


def render_fragment(block):
    """把一个文本片段渲染成段落 / 列表的混合体（供 ::: 块内部使用）。"""
    parts = []
    para = []
    i = 0
    n = len(block)

    def flush_para():
        if para:
            parts.append("<p>%s</p>" % inline(" ".join(x.strip() for x in para)))
            del para[:]

    while i < n:
        line = block[i]
        s = line.strip()
        if s == "":
            flush_para()
            i += 1
            continue
        if re.match(r"^\d+\.\s", s):
            flush_para()
            items = []
            while i < n and re.match(r"^\s*\d+\.\s", block[i]):
                items.append(re.sub(r"^\s*\d+\.\s*", "", block[i]).strip())
                i += 1
            parts.append("<ol>%s</ol>" % "".join("<li>%s</li>" % inline(t) for t in items))
            continue
        if re.match(r"^\s*[-*]\s+", line):
            flush_para()
            items = []
            while i < n and re.match(r"^\s*[-*]\s+", block[i]):
                items.append(re.sub(r"^\s*[-*]\s+", "", block[i]).strip())
                i += 1
            parts.append("<ul>%s</ul>" % "".join("<li>%s</li>" % inline(t) for t in items))
            continue
        para.append(s)
        i += 1

    flush_para()
    return "\n".join(parts)


def render_list(items, ordered):
    tag = "ol" if ordered else "ul"
    parts = ['<%s class="check">' % tag] if (not ordered and all(t[1] for t in items)) else ["<%s>" % tag]
    for text, is_check in items:
        if is_check:
            parts.append('<li><input type="checkbox" disabled> <span>%s</span></li>' % inline(text))
        else:
            parts.append("<li>%s</li>" % inline(text))
    parts.append("</%s>" % tag)
    return "\n".join(parts)


# ---------------------------------------------------------------- 主流程

def main():
    raw = open(SRC, encoding="utf-8").read().replace("<!-- END -->", "")
    lines = raw.split("\n")

    head_title = ""
    head_lede = ""
    head_meta = ""
    stats = []

    body = []
    state = None          # None / "card" / "lesson"
    unknown = []          # 未识别的指令，构建结束后统一告警
    i = 0
    n = len(lines)

    def close_state():
        nonlocal state
        if state == "card":
            body.append("</div>")
        elif state == "lesson":
            body.append("</div>")      # .lesson-body
            body.append("</div>")      # .lesson
        state = None

    while i < n:
        line = lines[i]
        stripped = line.strip()

        # --- 代码围栏
        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            code_lines = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            body.append(render_code("\n".join(code_lines), lang))
            continue

        # --- ::: 块
        if stripped.startswith(":::"):
            kind = stripped[3:].strip()
            block = []
            i += 1
            while i < n and lines[i].strip() != ":::":
                block.append(lines[i])
                i += 1
            i += 1

            if kind == "goals":
                body.append('<div class="goals">\n%s\n</div>' % render_fragment(block))
            else:
                cls = {"ok": "ok", "warn": "warn", "aha": "aha"}.get(kind, "aha")
                body.append('<div class="%s">\n%s\n</div>' % (cls, render_fragment(block)))
            continue

        # --- @@ 单行指令
        if stripped.startswith("@@"):
            rest = stripped[2:]
            # 空格分隔形式：@@lede 文本  /  @@meta 文本
            m2 = re.match(r"^(lede|meta)\s+(.*)$", rest, re.S)
            if m2:
                if m2.group(1) == "lede":
                    head_lede = m2.group(2).strip()
                else:
                    head_meta = m2.group(2).strip()
                i += 1
                continue

            # 竖线分隔形式：@@cmd|参数|参数
            parts = rest.split("|")
            cmd = parts[0].strip()
            args = [p.strip() for p in parts[1:]]
            if cmd == "stats":
                stats = args
            elif cmd == "info":
                chips = "".join("<div>%s</div>" % inline(a) for a in args)
                body.append('<div class="info">%s</div>' % chips)
            elif cmd == "half":
                cls = args[0] if args else "py"
                small = args[1] if len(args) > 1 else ""
                title = args[2] if len(args) > 2 else ""
                body.append(
                    '<div class="half-title %s"><span class="n">%s</span>%s</div>'
                    % (cls, html.escape(small, quote=False), inline(title))
                )
            else:
                unknown.append(stripped[:60])
            i += 1
            continue

        # --- 路径图占位
        if stripped == "<!--svg-path-->":
            body.append(SVG_PATH)
            i += 1
            continue

        # --- 标题
        m = re.match(r"^##\s+第\s*(\d+)\s*次课\s*(.*)$", stripped)
        if m:
            close_state()
            no = int(m.group(1))
            title = m.group(2).strip()
            body.append('<div class="lesson l%d">' % no)
            body.append(
                '<div class="lesson-head"><div class="no">阶段一 · 第 %d 次课</div>'
                "<h2>%s</h2></div>" % (no, inline(title))
            )
            body.append('<div class="lesson-body">')
            state = "lesson"
            i += 1
            continue

        if stripped.startswith("## "):
            close_state()
            title = stripped[3:].strip()
            body.append('<div class="card">')
            body.append("<h2>%s</h2>" % inline(title))
            state = "card"
            i += 1
            continue

        if stripped.startswith("### "):
            body.append("<h3>%s</h3>" % inline(stripped[4:].strip()))
            i += 1
            continue

        if stripped.startswith("#### "):
            body.append("<h4>%s</h4>" % inline(stripped[5:].strip()))
            i += 1
            continue

        if stripped.startswith("# "):
            head_title = stripped[2:].strip()
            i += 1
            continue

        # --- 表格
        if stripped.startswith("|") and i + 1 < n and re.match(r"^\|[\s:\-|]+\|$", lines[i + 1].strip()):
            header = split_row(lines[i])
            i += 2
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append(split_row(lines[i]))
                i += 1
            body.append(render_table(header, rows))
            continue

        # --- 横线
        if stripped in ("---", "***"):
            body.append("<hr>")
            i += 1
            continue

        # --- 列表
        if re.match(r"^\s*-\s*\[[ x]\]\s", line):
            items = []
            while i < n and re.match(r"^\s*-\s*\[[ x]\]\s", lines[i]):
                text = re.sub(r"^\s*-\s*\[[ x]\]\s*", "", lines[i]).strip()
                items.append((text, True))
                i += 1
            body.append(render_list(items, ordered=False))
            continue

        if re.match(r"^\s*[-*]\s+", line):
            items = []
            while i < n and re.match(r"^\s*[-*]\s+", lines[i]) and not re.match(r"^\s*-\s*\[[ x]\]", lines[i]):
                text = re.sub(r"^\s*[-*]\s+", "", lines[i]).strip()
                items.append((text, False))
                i += 1
            body.append(render_list(items, ordered=False))
            continue

        if re.match(r"^\s*\d+\.\s+", line):
            items = []
            while i < n and re.match(r"^\s*\d+\.\s+", lines[i]):
                text = re.sub(r"^\s*\d+\.\s+", "", lines[i]).strip()
                items.append((text, False))
                i += 1
            body.append(render_list(items, ordered=True))
            continue

        # --- 空行
        if stripped == "":
            i += 1
            continue

        # --- 段落
        para = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if nxt == "" or nxt.startswith(("#", "```", "@@", ":::", "|", "---", "<!--")):
                break
            if re.match(r"^\s*[-*]\s+", lines[i]) or re.match(r"^\s*\d+\.\s+", lines[i]):
                break
            para.append(nxt)
            i += 1
        body.append("<p>%s</p>" % inline(" ".join(para)))

    close_state()

    stat_html = ""
    if stats:
        cards = []
        for k in range(0, len(stats) - 1, 2):
            cards.append('<div class="stat"><b>%s</b><span>%s</span></div>'
                         % (html.escape(stats[k], quote=False), inline(stats[k + 1])))
        stat_html = '<div class="stats">%s</div>' % "".join(cards)

    doc = "\n".join([
        "<!DOCTYPE html>",
        '<html lang="zh-CN">',
        "<head>",
        '<meta charset="UTF-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1.0">',
        "<title>%s</title>" % html.escape(head_title, quote=False),
        "<style>%s</style>" % CSS,
        "</head>",
        "<body>",
        '<div class="wrap">',
        "<header>",
        "<h1>%s</h1>" % inline(head_title),
        '<div class="def">%s</div>' % inline(head_lede),
        '<div class="meta">%s</div>' % inline(head_meta),
        "</header>",
        stat_html,
        "\n".join(body),
        "<footer>阶段一 6 次课 · 540 分钟 · 全部使用 Python 标准库，不依赖任何第三方库<br>"
        "<b>配套代码与真实语料见同目录的 code/ 与 data/</b></footer>",
        "</div>",
        "</body>",
        "</html>",
    ])

    open(OUT, "w", encoding="utf-8").write(doc)
    print("已生成: %s" % OUT)
    print("字符数: %d" % len(doc))
    print("行数  : %d" % doc.count("\n"))

    # 关键内容自查：这些为空说明指令没被识别
    problems = []
    if not head_title:
        problems.append("文档标题为空")
    if not head_lede:
        problems.append("@@lede 未生效（页头定位为空）")
    if not head_meta:
        problems.append("@@meta 未生效（页头元信息为空）")
    if len(stats) != 8:
        problems.append("@@stats 参数个数异常：%d" % len(stats))
    for u in unknown:
        problems.append("未识别的指令：%s" % u)

    if problems:
        print()
        for pb in problems:
            print("  !! " + pb)
    else:
        print()
        print("  自查通过：页头、统计卡、全部指令均已生效")


if __name__ == "__main__":
    main()
