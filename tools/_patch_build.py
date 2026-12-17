"""一次性给 build_site.py 打补丁：支持结构化大题（type=structured）与图片选项（option_mode=image）。"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "tools" / "build_site.py"
src = TARGET.read_text(encoding="utf-8")

NEW_CARD = '''def build_card(q: dict, topic: dict, sessions: dict) -> str:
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
        thumb = (f'\\n      <img class="thumb" src="assets/img/{esc(thumb_src.split("/")[-1])}" '
                 f'alt="题目示意图" loading="lazy">')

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
        badges_html = ('\\n      <div class="badges">' +
                       "".join(f'<span class="badge">{esc(b)}</span>' for b in badges) + "</div>")

    card_text = q.get("summary") or q["stem"]
    search_text = plain(" ".join([
        q["stem"],
        q.get("summary", ""),
        " ".join(q.get("options", {}).values() or []),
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


'''

NEW_QUESTION = '''def build_question(site: Site, q: dict, topic: dict, prev_q, next_q) -> str:
    num = q["source"]["question"]
    session_label_text = site.session_label(q["source"]["session"])
    is_struct = q.get("type") == "structured"

    dots = "".join(
        f'<span class="dot{" on" if i <= q["difficulty"] else ""}"></span>' for i in range(1, 6)
    )

    marks = q["source"].get("marks", 1)
    meta_extra = ""
    if is_struct:
        meta_extra = f" · {esc(str(q['source'].get('paper', '')))} · {marks} 分"
        if q.get("option"):
            meta_extra += f" · Option {esc(str(q['option']))}"

    figure_html = ""
    if q.get("figure"):
        fig = q["figure"]
        figure_html = f"""
      <figure class="figure">
        <img src="../assets/img/{esc(fig['src'].split('/')[-1])}" alt="{esc(fig.get('alt', ''))}">
        <figcaption>{esc(fig.get('caption', ''))}</figcaption>
      </figure>"""

    if is_struct:
        pages_html = "\\n".join(
            f'        <figure class="page-img"><img src="../assets/img/{esc(p["src"].split("/")[-1])}" '
            f'alt="原卷题目第 {i + 1} 页" loading="lazy"></figure>'
            for i, p in enumerate(q.get("pages", []))
        )
        ms_html = "\\n".join(
            f'          <figure class="page-img"><img src="../assets/img/{esc(p["src"].split("/")[-1])}" '
            f'alt="评分细则第 {i + 1} 页" loading="lazy"></figure>'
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
      <div class="ex">{esc(q['explanation'])}</div>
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
      <div class="ex">{esc(q['explanation'])}</div>
    </section>"""

    def nav_item(item, direction):
        if not item:
            return '<span class="placeholder"></span>'
        arrow = "←" if direction == "prev" else "→"
        cls = "prev" if direction == "prev" else "next"
        inner = (f'{arrow} 上一题<br>' if direction == "prev" else f'下一题 {arrow}<br>')
        return (
            f'<a class="{cls}" href="{esc(item["id"])}.html">'
            f'<span>{inner}</span><strong>Q{item["source"]["question"]:02d} '
            f'{esc(site.topic_name(item["topic"]))}</strong></a>'
        )

    data_attrs = f'data-question="{esc(q["id"])}"'
    if not is_struct:
        data_attrs += f' data-answer="{q["answer"]}"'

    return "\\n".join([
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

    <div class="qstem">{esc(q.get('summary') or q['stem'])}</div>{figure_html}{body}
  </article>

  <nav class="qnav">
    {nav_item(prev_q, "prev")}
    {nav_item(next_q, "next")}
  </nav>
</main>""",
        site.footer(),
    ])


'''

NEW_VALIDATE = '''def validate(questions: list[dict], taxonomy: dict) -> list[str]:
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


'''

# ---- 1) 替换 build_card ----
start = src.index("def build_card(")
end = src.index("# --------------------------------------------------------------------------\n# 题目页")
src = src[:start] + NEW_CARD + src[end:]

# ---- 2) 替换 build_question ----
start = src.index("def build_question(")
end = src.index("# --------------------------------------------------------------------------\n# 主流程")
src = src[:start] + NEW_QUESTION + src[end:]

# ---- 3) 替换 validate ----
start = src.index("def validate(")
end = src.index("def copy_assets(")
src = src[:start] + NEW_VALIDATE + src[end:]

# ---- 4) quiz 只收选择题 ----
old = """        "questions": [
            {k: q[k] for k in keep if k in q}
            for q in sorted(questions, key=lambda x: (x["difficulty"], x["source"]["question"]))
        ],"""
new = """        "questions": [
            {k: q[k] for k in keep if k in q}
            for q in sorted([q for q in questions if q.get("type") == "mcq"],
                            key=lambda x: (x["difficulty"], x["source"]["question"]))
        ],"""
assert old in src
src = src.replace(old, new, 1)

TARGET.write_text(src, encoding="utf-8")
print("patched build_site.py")
