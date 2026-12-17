#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把 data/*.json 生成静态题库网站 dist/。

用法：
    python tools/build_site.py            # 生成到 dist/
    python tools/build_site.py --serve    # 生成后用 8000 端口起本地预览

输出结构：
    dist/index.html            题库首页（筛选 + 卡片列表）
    dist/q/<id>.html           每道题一个网页
    dist/assets/style.css
    dist/assets/app.js
    dist/assets/img/...        插图
    dist/assets/vendor/katex/  KaTeX（离线渲染公式）
"""

from __future__ import annotations

import argparse
import html
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def asset_version(rel: str) -> str:
    """给静态资源加短哈希版本号，避免 GitHub Pages/CDN 缓存住旧样式。"""
    try:
        return hashlib.md5((SRC / rel).read_bytes()).hexdigest()[:8]
    except OSError:
        return "0"
DATA = ROOT / "data"
SRC = ROOT / "src"
DIST = ROOT / "dist"

DIFF_LABEL = {
    1: "基本知识点",
    2: "单一公式应用",
    3: "两步推理",
    4: "多步综合",
    5: "综合压轴",
}


# --------------------------------------------------------------------------
# 小工具
# --------------------------------------------------------------------------

def esc(text: str) -> str:
    """转义 HTML，但保留数学公式原样（KaTeX 读的是 textContent，转义后会还原）。"""
    return html.escape(text, quote=False)


def plain(text: str) -> str:
    """把一段含 LaTeX 的文本压成用于搜索的纯文本。"""
    t = text.replace("$", " ")
    t = re.sub(r"\\[a-zA-Z]+\*?", " ", t)   # \frac \sqrt 等命令名
    t = re.sub(r"[{}^_\\]", " ", t)
    t = re.sub(r"\s+", " ", t)
    return t.strip()


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)



def paper_short(session):
    if session.startswith("p2-"):
        return "P2"
    if session.startswith("p3-"):
        return "P3"
    if session.startswith("p1a-"):
        return "P1A"
    if session.startswith("p1b-"):
        return "P1B"
    return "P1"


def session_label(sessions: dict, key: str) -> str:
    """taxonomy.sessions 里每套卷子是 {"label": ..., "paper": ..., "session": ...}。"""
    info = sessions.get(key)
    if isinstance(info, dict):
        return info.get("label") or info.get("session") or key
    return info or key


class Site:
    """集中拼 HTML 片段，避免模板里到处拼字符串。"""

    def __init__(self, title: str, prefix: str, descr: str = ""):
        self.title = title
        self.prefix = prefix          # 相对站点根的前缀："" 或 "../"
        self.descr = descr

    def head(self, page_title: str, body_class: str = "") -> str:
        return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(page_title)}</title>
<meta name="description" content="{esc(self.descr)}">
<link rel="stylesheet" href="{self.prefix}assets/vendor/katex/katex.min.css">
<link rel="stylesheet" href="{self.prefix}assets/style.css?v={asset_version('assets/style.css')}">
</head>
<body class="{body_class}">"""

    def header(self, right: str = "") -> str:
        return f"""<header class="site-header">
  <div class="wrap">
    <div class="brand">
      <a href="{self.prefix}index.html"><span class="mark">PH</span> {esc(self.title)}</a>
      <small>IB Physics HL · 习题库</small>
    </div>
    <div class="header-spacer"></div>
    {right}
  </div>
</header>"""

    def footer(self, extra_script: str = "") -> str:
        extra = f'\n<script src="{self.prefix}{extra_script}?v={asset_version(extra_script)}"></script>' if extra_script else ""
        return f"""<footer class="site-footer">
  <div class="wrap">
    <p>题目版权归 International Baccalaureate Organization 所有，本页仅用于个人教学与练习，请勿公开传播。
    用 KaTeX 在浏览器端排版公式，无需联网。</p>
  </div>
</footer>
<script src="{self.prefix}assets/vendor/katex/katex.min.js"></script>
<script src="{self.prefix}assets/vendor/katex/contrib/auto-render.min.js"></script>
<script src="{self.prefix}assets/app.js?v={asset_version('assets/app.js')}"></script>{extra}
</body>
</html>"""


# --------------------------------------------------------------------------
# 首页
# --------------------------------------------------------------------------

def build_index(site: Site, questions: list[dict], taxonomy: dict) -> str:
    topics = taxonomy["topics"]
    topic_by_id = {t["id"]: t for t in topics}
    sessions = taxonomy.get("sessions", {})

    questions = sorted(questions, key=lambda q: (q["difficulty"], q["source"]["question"]))

    # 知识点筛选按钮（按知识点定义的顺序，没有题目的也列出来但置灰）
    topic_buttons = ['<button class="chip-btn" type="button" data-filter-topic="all" aria-pressed="true">全部<span class="n"></span></button>']
    for t in topics:
        count = sum(1 for q in questions if q["topic"] == t["id"])
        disabled = " disabled" if count == 0 else ""
        topic_buttons.append(
            f'<button class="chip-btn" type="button" data-filter-topic="{t["id"]}" '
            f'aria-pressed="false"{disabled}>{esc(t["name"])}<span class="n"></span></button>'
        )

    diff_buttons = ['<button class="chip-btn" type="button" data-filter-difficulty="all" aria-pressed="true">全部<span class="n"></span></button>']
    for level in range(1, 6):
        count = sum(1 for q in questions if q["difficulty"] == level)
        disabled = " disabled" if count == 0 else ""
        diff_buttons.append(
            f'<button class="chip-btn" type="button" data-filter-difficulty="{level}" '
            f'aria-pressed="false"{disabled}>{level} 档 · {DIFF_LABEL[level]}<span class="n"></span></button>'
        )

    cards = [build_card(q, topic_by_id[q["topic"]], sessions) for q in questions]

    # 哪些知识点已经备齐一整套自适应测验所需的题量
    need = {1: 5, 2: 4, 3: 3, 4: 2, 5: 1}
    ready = []
    for t in topics:
        counts = {d: sum(1 for q in questions if q.get("type") == "mcq" and q["topic"] == t["id"] and q["difficulty"] == d)
                  for d in need}
        if all(counts[d] >= need[d] for d in need):
            ready.append((t["name"], sum(counts.values())))

    if ready:
        hero_cta = ('      <p class="hero-cta"><a class="btn btn-primary" href="quiz.html">开始自适应测验 →</a>'
                    '<span class="hero-note">' +
                    "、".join(f"{name}（{n} 题）" for name, n in ready) +
                    " 已就绪：从难度 3 开始，答错按考点自动降档补漏。</span></p>\n")
    else:
        hero_cta = ""

    n_topics = len({q["topic"] for q in questions})
    session_names = sorted({session_label(sessions, q["source"]["session"]) for q in questions})

    return "\n".join([
        site.head("IB Physics HL 习题库", "page-index"),
        site.header(
        '<span class="header-nav">'
        '<a class="header-link" href="quiz.html">自适应测验</a>'
        '<a class="header-link" href="#about">使用说明</a>'
        "</span>"
    ),
        """<main class="wrap">
  <section class="hero">
    <h1>IB Physics HL 习题库</h1>
    <p>每道题一页，公式用 LaTeX 排版，按难度分 1–5 档、按知识点归类。点开题目即可作答并立刻看到解析。</p>
    <ul class="stats">""",
        f'      <li><b data-total>{len(questions)}</b>道题</li>',
        f'      <li><b>{n_topics}</b>个知识点</li>',
        f'      <li><b>{len(session_names)}</b>套试卷</li>',
        "    </ul>\n",
        hero_cta,
        """  </section>

  <div class="toolbar">
    <div class="filter-row">
      <span class="filter-label">难度</span>
      <div class="chips">""" + "\n        ".join(diff_buttons) + """</div>
    </div>
    <div class="filter-row">
      <span class="filter-label">知识点</span>
      <div class="chips">""" + "\n        ".join(topic_buttons) + """</div>
    </div>
    <div class="filter-row">
      <label class="search">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="m20 20-3.5-3.5"></path></svg>
        <input type="search" placeholder="搜索关键词，例如 momentum、电阻、latent heat" data-search autocomplete="off">
      </label>
      <button class="reset-btn" type="button" data-reset hidden>清除筛选</button>
    </div>
  </div>

  <div class="result-line">
    <span>共 <strong data-count>""" + str(len(questions)) + """</strong> 道题</span>
    <span>按难度从易到难排列</span>
  </div>

  <div class="grid" data-grid>""",
        "\n".join(cards),
        """  </div>

  <div class="empty" data-empty hidden>
    <strong>没有符合条件的题目</strong>
    换个难度或知识点试试，或者清除筛选。
  </div>

  <section id="about" class="hero" style="padding-top:0">
    <p style="font-size:14px">数据来源：""" + esc("、".join(session_names)) + """。共 """ + str(len(questions)) + """ 道题；
    完整题库只需把同一套数据文件扩充到全部试卷即可，页面会自动生成。</p>
  </section>
</main>""",
        site.footer(),
    ])


def build_card(q: dict, topic: dict, sessions: dict) -> str:
    num = q["source"]["question"]
    session = session_label(sessions, q["source"]["session"])
    dots = "".join(
        f'<span class="dot{" on" if i <= q["difficulty"] else ""}"></span>' for i in range(1, 6)
    )
    is_struct = q.get("type") == "structured"

    thumb_src = None
    if q.get("figure"):
        thumb_src = q["figure"]["src"]
    elif is_struct and q.get("pages"):
        thumb_src = q["pages"][0]["src"]
    elif q.get("option_mode") == "image" and q.get("options_image"):
        thumb_src = q["options_image"]["src"]
    thumb = ""
    if thumb_src:
        thumb = (f'\n      <img class="thumb" src="assets/img/{esc(thumb_src.split("/")[-1])}" '
                 f'alt="题目示意图">')

    badges = []
    if is_struct:
        badges.append(str(q["source"].get("paper", "结构化")))
        badges.append(f'{q["source"].get("marks", 0)} 分')
        if q.get("option"):
            badges.append(f'Option {q["option"]}')
    elif q.get("option_mode") == "image":
        badges.append("图形选项")
    badges_html = ""
    if badges:
        badges_html = ('\n      <div class="badges">' +
                       "".join(f'<span class="badge">{esc(b)}</span>' for b in badges) + "</div>")

    card_text = q.get("summary") or q["stem"]
    search_text = plain(" ".join([
        q["stem"],
        q.get("summary", ""),
        " ".join((q.get("options") or {}).values() or []),
        q.get("subtopic", ""),
        " ".join(q.get("tags", [])),
        topic["name"],
        topic.get("name_en", ""),
        (q.get("raw_text", "") or "")[:1500],
    ]))
    type_attr = ' data-type="structured"' if is_struct else ' data-type="mcq"'
    return f"""    <a class="card{" card-structured" if is_struct else ""}" href="q/{esc(q['id'])}.html"
       data-card data-topic="{esc(q['topic'])}" data-difficulty="{q['difficulty']}"{type_attr}
       data-text="{html.escape(search_text, quote=True)}">
      <div class="card-top">
        <span class="qnum">Q{num:02d}</span>
        <span class="topic" style="--topic-color:{topic['color']}">{esc(topic['name'])}</span>
        <span class="spacer"></span>
        <span class="diff"><span class="dots" data-level="{q['difficulty']}">{dots}</span>{q['difficulty']}</span>
      </div>
      <div class="stem">{esc(card_text)}</div>{thumb}{badges_html}
      <div class="card-foot">
        <span>{esc(session)}</span>
        <span class="more">查看题目 →</span>
      </div>
    </a>"""


# --------------------------------------------------------------------------
# 题目页
# --------------------------------------------------------------------------

TIME_TARGET = {1: 45, 2: 75, 3: 120, 4: 160, 5: 210}


def fmt_sec(sec: int) -> str:
    return f"{sec // 60}:{sec % 60:02d}"


def time_target(q: dict) -> int:
    """建议用时（秒）：选择题按难度档，结构化大题按 1 分 ≈ 1 分钟（至少 2 分钟）。"""
    if q.get("type") == "structured":
        return max(120, int(q["source"].get("marks", 1) or 1) * 60)
    return TIME_TARGET.get(int(q.get("difficulty", 3) or 3), 120)


def build_question(site: Site, q: dict, topic: dict, prev_q, next_q) -> str:
    num = q["source"]["question"]
    session_label_text = site.session_label(q["source"]["session"])
    is_struct = q.get("type") == "structured"

    dots = "".join(
        f'<span class="dot{" on" if i <= q["difficulty"] else ""}"></span>' for i in range(1, 6)
    )

    marks = q["source"].get("marks", 1)
    meta_extra = ""
    if is_struct:
        meta_extra = f" · {esc(str(q['source'].get('paper', '')))}"
        if q.get("option"):
            meta_extra += f" · Option {esc(str(q['option']))}"

    tgt = time_target(q)
    timer_html = f"""
    <div class="qtimer" data-timer data-qid="{esc(q['id'])}" data-target="{tgt}">
      <span class="qtimer-title">本题用时</span>
      <span class="qtimer-clock" data-clock>0:00</span>
      <span class="qtimer-target">建议 ≤ {fmt_sec(tgt)}</span>
      <label class="qtimer-mode"><input type="checkbox" data-timer-mode> 限时模式</label>
      <span class="qtimer-state" data-timer-state>计时中…</span>
      <button class="qtimer-reset" type="button" data-timer-reset hidden>重新计时</button>
    </div>"""

    figure_html = ""
    if q.get("figure"):
        fig = q["figure"]
        figure_html = f"""
      <figure class="figure">
        <img src="../assets/img/{esc(fig['src'].split('/')[-1])}" alt="{esc(fig.get('alt', ''))}">
        <figcaption>{esc(fig.get('caption', ''))}</figcaption>
      </figure>"""

    derived_note = ""
    if q.get("answer_source") == "derived":
        derived_note = (
            '<p class="hint derived-note">本题原卷未提供官方 mark scheme，答案与解析由题库推导，'
            '仅供参考；如与教师答案不一致以教师为准。</p>'
        )

    if is_struct:
        pages_html = "\n".join(
            f'        <figure class="page-img"><img src="../assets/img/{esc(p["src"].split("/")[-1])}" '
            f'alt="原卷题目第 {i + 1} 页"></figure>'
            for i, p in enumerate(q.get("pages", []))
        )
        ms_html = "\n".join(
            f'          <figure class="page-img"><img src="../assets/img/{esc(p["src"].split("/")[-1])}" '
            f'alt="评分细则第 {i + 1} 页"></figure>'
            for i, p in enumerate(q.get("ms_pages", []))
        )
        parts = q.get("parts") or []
        parts_line = ""
        if parts:
            parts_line = " · ".join(f'{esc(p.get("label", ""))} {p.get("marks", 0)} 分' for p in parts)
        body = f"""
    <div class="pages">
{pages_html}
    </div>

    <div class="qactions">
      <button class="btn btn-primary" type="button" data-reveal>显示评分细则</button>
      <span class="hint" data-hint>题目取自原卷（含答题框），下方可展开官方 mark scheme</span>
    </div>

    <section class="answer" data-answer-box hidden>
      <h3>评分细则 · 本题共 {marks} 分</h3>
      {f'<p class="hint">{parts_line}</p>' if parts_line else ''}
      <div class="ms-pages">
{ms_html}
      </div>
    </section>"""
    else:
        if q.get("option_mode") == "image" and q.get("options_image"):
            oi = q["options_image"]
            options_html = "".join(
                f"""        <button class="opt opt-img" type="button" data-option="{key}">
          <span class="letter">{key}</span>
        </button>"""
                for key in "ABCD"
            )
            body = f"""
    <figure class="figure options-figure">
      <img src="../assets/img/{esc(oi['src'].split('/')[-1])}" alt="{esc(oi.get('alt', '四个选项'))}">
      <figcaption>{esc(oi.get('caption', '选项示意图（A–D 对应图上四个选项）'))}</figcaption>
    </figure>

    <div class="options options-chips" role="group" aria-label="选项">
{options_html}
    </div>

    <div class="qactions">
      <button class="btn btn-primary" type="button" data-reveal>显示答案与解析</button>
      <span class="hint" data-hint>也可以直接按键盘 A / B / C / D 作答</span>
    </div>

    <section class="answer" data-answer-box hidden>
      <h3>答案与解析</h3>
      <p class="verdict" data-verdict></p>
      <div class="ex">{esc(q['explanation'])}</div>{derived_note}
    </section>"""
        else:
            options_html = "".join(
                f"""        <button class="opt" type="button" data-option="{key}">
          <span class="letter">{key}</span>
          <span class="body">{esc(q['options'].get(key, ''))}</span>
        </button>"""
                for key in "ABCD"
            )
            body = f"""
    <div class="options" role="group" aria-label="选项">
{options_html}
    </div>

    <div class="qactions">
      <button class="btn btn-primary" type="button" data-reveal>显示答案与解析</button>
      <span class="hint" data-hint>也可以直接按键盘 A / B / C / D 作答</span>
    </div>

    <section class="answer" data-answer-box hidden>
      <h3>答案与解析</h3>
      <p class="verdict" data-verdict></p>
      <div class="ex">{esc(q['explanation'])}</div>{derived_note}
    </section>"""

    def nav_item(item, direction):
        if not item:
            return '<span class="placeholder"></span>'
        arrow = "←" if direction == "prev" else "→"
        cls = "prev" if direction == "prev" else "next"
        inner = (f'{arrow} 上一题<br>' if direction == "prev" else f'下一题 {arrow}<br>')
        return (
            f'<a class="{cls}" href="{esc(item["id"])}.html">'
            f'<span>{inner}</span><strong>{paper_short(item["source"]["session"])} '
            f'Q{item["source"]["question"]:02d} · {esc(site.topic_name(item["topic"]))}</strong></a>'
        )

    data_attrs = f'data-question="{esc(q["id"])}"'
    if not is_struct:
        data_attrs += f' data-answer="{q["answer"]}"'

    return "\n".join([
        site.head(f'Q{num:02d} · {topic["name"]} · IB Physics HL 习题库', "page-question"),
        site.header(
            '<span class="header-nav">'
            '<a class="header-link" href="../quiz.html">自适应测验</a>'
            '<a class="header-link" href="../index.html">返回题库</a>'
            "</span>"
        ),
        f"""<main class="wrap" {data_attrs}>
  <nav class="qbar">
    <a class="back" href="../index.html">← 全部题目</a>
    <span class="sep">/</span>
    <span>{esc(session_label_text)}</span>
  </nav>

  <article class="qmain{' qmain-structured' if is_struct else ''}">
    <div class="qmeta">
      <span class="qnum">Q{num:02d}</span>
      <span class="topic" style="--topic-color:{topic['color']}">{esc(topic['name'])}</span>
      <span class="diff"><span class="dots" data-level="{q['difficulty']}">{dots}</span>难度 {q['difficulty']} · {DIFF_LABEL.get(q['difficulty'], '')}</span>
      <span>· {esc(q.get('subtopic', ''))}</span>
      <span>· {marks} 分{meta_extra}</span>
    </div>

    <div class="qstem">{esc(q.get('summary') or q['stem'])}</div>{figure_html}{timer_html}{body}
  </article>

  <nav class="qnav">
    {nav_item(prev_q, "prev")}
    {nav_item(next_q, "next")}
  </nav>
</main>""",
        site.footer(),
    ])


# --------------------------------------------------------------------------
# 主流程
# --------------------------------------------------------------------------

def validate(questions: list[dict], taxonomy: dict) -> list[str]:
    problems = []
    topic_ids = {t["id"] for t in taxonomy["topics"]}
    seen = set()

    def check_image(qid: str, src: str, what: str) -> None:
        path = DATA / "figures" / src.split("/")[-1]
        if not path.exists():
            problems.append(f"{qid}: 找不到{what} {path}")

    for q in questions:
        qid = q.get("id", "<no id>")
        if qid in seen:
            problems.append(f"重复的 id: {qid}")
        seen.add(qid)
        if q.get("topic") not in topic_ids:
            problems.append(f"{qid}: 未知知识点 {q.get('topic')}")
        if q.get("difficulty") not in (1, 2, 3, 4, 5):
            problems.append(f"{qid}: 难度必须是 1–5，实际 {q.get('difficulty')}")
        if q.get("type") == "mcq":
            if q.get("option_mode") == "image":
                if not q.get("options_image"):
                    problems.append(f"{qid}: option_mode=image 但缺少 options_image")
                else:
                    check_image(qid, q["options_image"]["src"], "选项图")
            else:
                opts = q.get("options") or {}
                if set(opts) != set("ABCD"):
                    problems.append(f"{qid}: 选项必须是 A–D 四个")
                if q.get("answer") not in opts:
                    problems.append(f"{qid}: 答案 {q.get('answer')} 不在选项里")
        elif q.get("type") == "structured":
            if not q.get("pages"):
                problems.append(f"{qid}: 结构化题缺少题目页面图 pages")
            for p in q.get("pages", []):
                check_image(qid, p["src"], "题目页图")
            if not q.get("ms_pages"):
                problems.append(f"{qid}: 结构化题缺少评分细则图 ms_pages")
            for p in q.get("ms_pages", []):
                check_image(qid, p["src"], "评分细则图")
            if not isinstance(q.get("source", {}).get("marks"), int):
                problems.append(f"{qid}: 结构化题需要 source.marks")
        else:
            problems.append(f"{qid}: type 必须是 mcq 或 structured，实际 {q.get('type')}")
        if q.get("figure"):
            check_image(qid, q["figure"]["src"], "插图")
        for key in ("subtopic",):
            if not q.get(key):
                problems.append(f"{qid}: 缺少字段 {key}")
        if q.get("type") == "mcq":
            for key in ("stem", "explanation"):
                if not q.get(key):
                    problems.append(f"{qid}: 缺少字段 {key}")
        elif not q.get("summary"):
            problems.append(f"{qid}: 结构化题缺少 summary")
    return problems


def copy_assets() -> None:
    # 静态资源
    (DIST / "assets").mkdir(parents=True, exist_ok=True)
    shutil.copy2(SRC / "assets" / "style.css", DIST / "assets" / "style.css")
    shutil.copy2(SRC / "assets" / "app.js", DIST / "assets" / "app.js")
    shutil.copy2(SRC / "assets" / "quiz.js", DIST / "assets" / "quiz.js")
    shutil.copy2(SRC / "assets" / "learn.js", DIST / "assets" / "learn.js")

    # KaTeX（离线，不依赖 CDN）
    katex_src = SRC / "vendor" / "katex"
    katex_dst = DIST / "assets" / "vendor" / "katex"
    if not katex_src.exists():
        raise SystemExit("缺少 src/vendor/katex，请先下载 KaTeX 发行包")
    if katex_dst.exists():
        shutil.rmtree(katex_dst)
    shutil.copytree(katex_src, katex_dst)

    # 插图
    img_dst = DIST / "assets" / "img"
    if img_dst.exists():
        shutil.rmtree(img_dst)
    img_dst.mkdir(parents=True, exist_ok=True)
    for src in sorted((DATA / "figures").glob("*")):
        if src.is_file():
            shutil.copy2(src, img_dst / src.name)


def build_quiz(site: Site, questions: list[dict], taxonomy: dict) -> str:
    """自适应测验页：题目数据内嵌成 window.QB_QUIZ，file:// 打开也能用。"""
    keep = ("id", "topic", "difficulty", "subtopic", "stem", "options", "answer",
            "explanation", "covers", "diagnostics", "figure", "option_mode", "options_image")
    payload = {
        "topics": [{"id": t["id"], "name": t["name"], "color": t["color"]} for t in taxonomy["topics"]],
        "gaps": taxonomy.get("gaps", {}),
        "diffName": {d["level"]: d["name"] for d in taxonomy.get("difficulty", [])},
        "questions": [
            {k: q[k] for k in keep if k in q}
            for q in sorted([q for q in questions if q.get("type") == "mcq"],
                            key=lambda x: (x["difficulty"], x["source"]["question"]))
        ],
    }
    blob = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")

    return "\n".join([
        site.head("自适应测验 · IB Physics HL 习题库", "page-quiz"),
        site.header(
            '<span class="header-nav">'
            '<a class="header-link" href="index.html">全部题目</a>'
            '<a class="header-link" href="index.html#about">使用说明</a>'
            "</span>"
        ),
        '<main class="wrap quiz-main"><div id="quiz-app"></div></main>',
        f'<script>window.QB_QUIZ = {blob};</script>',
        site.footer("assets/quiz.js"),
    ])

def build_learn(site: Site, questions: list[dict], taxonomy: dict) -> str:
    """学习路径页（Recall Ladder）：三级知识点 + 阶梯训练 + 间隔复习 + 书面反馈。

    数据同样内嵌，file:// 下也能离线使用。
    """
    tax3 = load_json(DATA / "taxonomy3.json")
    learning = load_json(DATA / "learning.json")

    keep = ("id", "difficulty", "stem", "options", "option_mode", "options_image",
            "answer", "explanation", "diagnostics", "paths", "figure", "subtopic")
    # 只有选择题能进学习路径：结构化题（P2/P3 页面图）没有选项
    mcq_map = {
        q["id"]: {k: q[k] for k in keep if k in q}
        for q in questions
        if q.get("type") == "mcq"
    }

    def topic_field(tid: str, field: str) -> str:
        for c in tax3["chapters"]:
            for sec in c["sections"]:
                for t in sec["topics"]:
                    if t["id"] == tid:
                        return t[field]
        return tid

    topics_payload = {}
    for tid, info in learning["topics"].items():
        by_diff = {}
        for d in range(1, 6):
            ids = [qid for qid in info.get("by_difficulty", {}).get(str(d), []) if qid in mcq_map]
            by_diff[str(d)] = ids
        if not any(by_diff.values()):
            continue
        topics_payload[tid] = {
            "id": tid,
            "chapter": info["chapter"],
            "section": info["section"],
            "name": topic_field(tid, "name"),
            "name_zh": topic_field(tid, "name_zh"),
            "by_difficulty": by_diff,
            "count": sum(len(v) for v in by_diff.values()),
        }

    payload = {
        "version": tax3.get("version", 1),
        "base": "",
        "chapters": [
            {
                "id": c["id"],
                "name": c["name"],
                "name_zh": c["name_zh"],
                "sections": [
                    {"id": s["id"], "name": s["name"], "name_zh": s["name_zh"]}
                    for s in c["sections"]
                ],
            }
            for c in tax3["chapters"]
        ],
        "topics": topics_payload,
        "questions": mcq_map,
        "gaps": taxonomy.get("gaps", {}),
        "gapToTopic": tax3.get("gap_map", {}),
    }
    blob = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")

    return "\n".join([
        site.head("学习路径 · Recall Ladder", "page-learn"),
        site.header(
            '<span class="header-nav">'
            '<a class="header-link" href="index.html">全部题目</a>'
            '<a class="header-link" href="quiz.html">自适应测验</a>'
            "</span>"
        ),
        '<main class="wrap rl-main"><div id="rl-root"></div></main>',
        f'<script>window.RL_DATA = {blob};</script>',
        site.footer("assets/learn.js"),
    ])


def clean_dist() -> None:
    """只清空 dist 的内容，不删 dist 目录本身（本地预览服务器可能正以它为工作目录）。"""
    DIST.mkdir(parents=True, exist_ok=True)
    for child in DIST.iterdir():
        if child.is_dir():
            shutil.rmtree(child, ignore_errors=True)
        else:
            try:
                child.unlink()
            except PermissionError:
                pass


def build() -> None:
    taxonomy = load_json(DATA / "taxonomy.json")
    raw = load_json(DATA / "questions.json")
    # 允许两种写法：顶层直接是题目数组，或 {"questions": [...]}
    questions = raw["questions"] if isinstance(raw, dict) else raw
    sessions = taxonomy.get("sessions", {})

    problems = validate(questions, taxonomy)
    if problems:
        print("数据校验发现问题：", file=sys.stderr)
        for p in problems:
            print("  -", p, file=sys.stderr)
        raise SystemExit(1)

    site = Site("IB Physics HL 习题库", prefix="",
                descr="IB Physics HL 习题库：每题一页，LaTeX 公式，按难度与知识点筛选")
    site.session_label = lambda key: session_label(sessions, key)
    topic_by_id = {t["id"]: t for t in taxonomy["topics"]}
    site.topic_name = lambda tid: topic_by_id[tid]["name"]

    # 题目页在 /q/ 下，资源路径要多回退一级
    site_q = Site(site.title, prefix="../", descr=site.descr)
    site_q.session_label = site.session_label
    site_q.topic_name = site.topic_name

    if DIST.exists():
        clean_dist()
    (DIST / "q").mkdir(parents=True, exist_ok=True)

    # 排序规则同时决定首页顺序和上一题/下一题
    ordered = sorted(questions, key=lambda q: (q["difficulty"], q["source"]["question"]))

    (DIST / "index.html").write_text(
        build_index(site, questions, taxonomy), encoding="utf-8"
    )

    for i, q in enumerate(ordered):
        prev_q = ordered[i - 1] if i > 0 else None
        next_q = ordered[i + 1] if i + 1 < len(ordered) else None
        page = build_question(site_q, q, topic_by_id[q["topic"]], prev_q, next_q)
        (DIST / "q" / f"{q['id']}.html").write_text(page, encoding="utf-8")

    (DIST / "quiz.html").write_text(build_quiz(site, questions, taxonomy), encoding="utf-8")
    (DIST / "learn.html").write_text(build_learn(site, questions, taxonomy), encoding="utf-8")

    copy_assets()

    total_bytes = sum(f.stat().st_size for f in DIST.rglob("*") if f.is_file())
    print(f"生成完成：{len(ordered)} 道题 → {DIST}")
    print(f"  首页 index.html，题目页 q/*.html，自适应测验 quiz.html，学习路径 learn.html，资源 assets/")
    print(f"  站点总大小 {total_bytes / 1024 / 1024:.1f} MB（其中 KaTeX 字体约 2 MB）")


def main() -> None:
    parser = argparse.ArgumentParser(description="生成静态题库网站")
    parser.add_argument("--serve", action="store_true", help="生成后启动本地预览服务器")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    build()

    if args.serve:
        import http.server
        import functools
        import socketserver

        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(DIST))
        with socketserver.TCPServer(("127.0.0.1", args.port), handler) as httpd:
            print(f"预览地址： http://127.0.0.1:{args.port}/index.html  （Ctrl+C 停止）")
            httpd.serve_forever()


if __name__ == "__main__":
    main()
