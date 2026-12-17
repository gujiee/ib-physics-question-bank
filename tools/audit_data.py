"""题库数据体检：找"失图、公式写坏、字段缺失、答案对不上"等问题。

用法：
  python tools/audit_data.py            # 打印问题清单
  python tools/audit_data.py --strict   # 有问题就返回码 1（给 CI 用）
"""

import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
FIG = os.path.join(DATA, "figures")

# 非数学文本里不该出现的字符（应该写成 LaTeX）
BAD_UNICODE = {
    "×": r"\times", "÷": r"\div", "°": r"^\circ", "Ω": r"\Omega",
    "²": "^2", "³": "^3", "⁻": "^-", "¹": "^1", "⁰": "^0",
    "μ": r"\mu", "θ": r"\theta", "λ": r"\lambda", "ω": r"\omega",
    "√": r"\sqrt", "≈": r"\approx", "≥": r"\geq", "≤": r"\leq", "±": r"\pm",
    "→": r"\rightarrow", "Δ": r"\Delta", "π": r"\pi", "α": r"\alpha",
    "β": r"\beta", "γ": r"\gamma", "ρ": r"\rho", "φ": r"\phi", "Φ": r"\Phi",
    "ε": r"\varepsilon", "τ": r"\tau", "Σ": r"\Sigma", "∝": r"\propto",
    "≠": r"\neq", "⇒": r"\Rightarrow", "∫": r"\int", "∞": r"\infty",
}

# 题干里出现这些词，通常意味着配了图
FIGURE_HINTS = re.compile(
    r"\b(shown|diagram|graph|figure|sketch|as represented)\b", re.I
)


MATH_RE = re.compile(
    r"\$\$(.+?)\$\$"      # $$...$$ 展示公式（可跨行）
    r"|\\\[(.+?)\\\]"   # \[...\]
    r"|\\\((.+?)\\\)"   # \(...\)
    r"|\$(.+?)\$",          # $...$
    re.S,
)


def math_spans(text):
    """把字符串切成 (是否数学, 内容) 片段：支持 $$ / \\[ \\] / \\( \\) / $...$。"""
    out = []
    last = 0
    for m in MATH_RE.finditer(text):
        if m.start() > last:
            out.append((False, text[last:m.start()]))
        seg = next(g for g in m.groups() if g is not None)
        out.append((True, seg))
        last = m.end()
    if last < len(text):
        out.append((False, text[last:]))
    return out


def check_math(field, text, issues):
    """检查一段含 LaTeX 的文本，返回问题列表。"""
    if text.count("$") % 2 == 1:
        issues.append(f"{field}: $ 数量为奇数（公式未闭合）：{text[:60]!r}")
    depth = 0
    for i, ch in enumerate(text):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                issues.append(f"{field}: 花括号不配对：{text[:60]!r}")
                break
    if depth > 0:
        issues.append(f"{field}: 花括号未闭合：{text[:60]!r}")
    for is_math, seg in math_spans(text):
        if is_math:
            if re.search(r"(?<!\\)%", seg):
                issues.append(f"{field}: 数学模式里出现未转义的 %：{seg[:40]!r}")
            if not seg.strip():
                issues.append(f"{field}: 空公式 $$：{text[:40]!r}")
            if re.search(r"\\(frac|dfrac|tfrac)\s*\{", seg) and seg.count("{") < 2:
                issues.append(f"{field}: 分式缺参数：{seg[:40]!r}")
        else:
            for ch, fix in BAD_UNICODE.items():
                if ch in seg:
                    issues.append(f"{field}: 非数学区出现 Unicode 字符 {ch!r}（建议写 {fix}）：{seg[:50]!r}")
                    break


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    taxonomy = json.load(open(os.path.join(DATA, "taxonomy.json"), encoding="utf-8"))
    raw = json.load(open(os.path.join(DATA, "questions.json"), encoding="utf-8"))
    questions = raw["questions"] if isinstance(raw, dict) else raw
    topic_ids = {t["id"] for t in taxonomy["topics"]}
    gap_ids = set((taxonomy.get("gaps") or {}).keys())
    sessions = set(taxonomy.get("sessions") or {})
    diff_ids = {d["level"] for d in taxonomy.get("difficulty") or []}

    problems = []
    used_images = set()

    def need_image(qid, src, what):
        name = os.path.basename(src)
        used_images.add(name)
        if not os.path.exists(os.path.join(FIG, name)):
            problems.append(f"{qid}: 找不到{what} {name}")

    seen = set()
    for q in questions:
        qid = q.get("id") or "<无 id>"
        if qid in seen:
            problems.append(f"{qid}: id 重复")
        seen.add(qid)

        # 基础字段
        for field in ("source", "topic", "difficulty", "type"):
            if not q.get(field):
                problems.append(f"{qid}: 缺字段 {field}")
        if not q.get("stem") and not q.get("summary"):
            problems.append(f"{qid}: stem 与 summary 都为空")
        if q.get("topic") and q["topic"] not in topic_ids:
            problems.append(f"{qid}: 未知 topic {q['topic']!r}")
        if q.get("difficulty") not in diff_ids:
            problems.append(f"{qid}: 难度 {q.get('difficulty')!r} 不在 1–5")
        sess = (q.get("source") or {}).get("session")
        if sess and sess not in sessions:
            problems.append(f"{qid}: 试卷 {sess!r} 未在 taxonomy.sessions 登记")

        # 文本 / 公式
        check_math(f"{qid}.stem", q.get("stem") or "", problems)
        if q.get("subtopic"):
            check_math(f"{qid}.subtopic", q["subtopic"], problems)
        if q.get("explanation"):
            check_math(f"{qid}.explanation", q["explanation"], problems)

        # 插图
        fig = q.get("figure")
        if fig:
            need_image(qid, fig.get("src", ""), "插图")
        if q.get("option_mode") == "image":
            oi = q.get("options_image") or {}
            need_image(qid, oi.get("src", ""), "选项图")
        for p in q.get("pages") or []:
            need_image(qid, p.get("src", ""), "题目页面图")
        for p in q.get("ms_pages") or []:
            need_image(qid, p.get("src", ""), "评分细则图")

        # 选择题
        if q.get("type", "mcq") == "mcq":
            opts = q.get("options") or {}
            if q.get("option_mode") == "image":
                if not q.get("options_image"):
                    problems.append(f"{qid}: option_mode=image 但没有 options_image")
            else:
                if set(opts) != {"A", "B", "C", "D"}:
                    problems.append(f"{qid}: 选项不是 A–D 四个（实际 {sorted(opts)}）")
                for k, v in opts.items():
                    check_math(f"{qid}.options.{k}", v or "", problems)
                    if not (v or "").strip():
                        problems.append(f"{qid}: 选项 {k} 是空的")
            if q.get("answer") not in ("A", "B", "C", "D"):
                problems.append(f"{qid}: answer={q.get('answer')!r} 不合法")
            elif q.get("option_mode") != "image" and q["answer"] not in opts:
                problems.append(f"{qid}: answer={q['answer']} 不在选项里")
            for g in q.get("covers") or []:
                if g not in gap_ids:
                    problems.append(f"{qid}: covers 里的 gap {g!r} 未定义")
            for opt, diag in (q.get("diagnostics") or {}).items():
                if opt not in ("A", "B", "C", "D"):
                    problems.append(f"{qid}: diagnostics 的键 {opt!r} 不是选项")
                if diag.get("gap") and diag["gap"] not in gap_ids:
                    problems.append(f"{qid}: diagnostics.{opt}.gap {diag['gap']!r} 未定义")
        # 结构化题
        else:
            if not q.get("summary"):
                problems.append(f"{qid}: 结构化题缺 summary")
            if not (q.get("pages") and q.get("ms_pages")):
                problems.append(f"{qid}: 结构化题缺 pages 或 ms_pages")

        # 上标丢失：如 "1.0 × 105 Pa"、"3.4 10-3"
        for field_name, value in (("stem", q.get("stem") or ""), ("explanation", q.get("explanation") or "")):
            if re.search(r"\d\s*[×x]\s*10(?!\s*\^)\d", value):
                problems.append(f"{qid}.{field_name}: 疑似上标丢失（× 10 后面的指数没写成 10^{{n}}）：{value[:60]!r}")

        # 疑似失图：题干说 shown / diagram，但没有 figure
        stem = q.get("stem") or ""
        if (q.get("type", "mcq") == "mcq" and not fig
                and not q.get("options_image") and FIGURE_HINTS.search(stem)):
            problems.append(f"{qid}: 题干提到\"shown/diagram/graph\"但没有 figure（疑似失图）")

    # 与拆卷草稿交叉核对：原卷有插图、但题库里 figure 为空
    draft_figs = {}
    for d in sorted(os.listdir(os.path.join(ROOT, "draft"))):
        dj = os.path.join(ROOT, "draft", d, "draft.json")
        if not os.path.exists(dj):
            continue
        try:
            dd = json.load(open(dj, encoding="utf-8"))
        except Exception:
            continue
        for qd in dd.get("questions") or []:
            draft_figs[(d, int(qd.get("number", 0)))] = len(qd.get("figures") or [])
    bank = {(q["source"]["session"], int(q["source"]["question"])): q for q in questions
            if q.get("source") and q["source"].get("number") is not None or True}
    checked = 0
    for (sess, num), nfig in draft_figs.items():
        q = next((x for x in questions if x["source"]["session"] == sess and int(x["source"]["question"]) == num), None)
        if not q or q.get("type") == "structured":
            continue
        checked += 1
        if q.get("option_mode") == "image":
            continue
        if nfig and not q.get("figure"):
            problems.append(f"{sess}-q{num:02d}: 原卷有 {nfig} 张插图，但题库里 figure 为空（疑似失图）")

    # 未被引用的图（可能是多余文件，不算错，只提示）
    all_images = {f for f in os.listdir(FIG) if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))}
    orphans = sorted(all_images - used_images)

    # 分两类：真错误 vs 风格提示（中文解析里用 ×、²、° 等 Unicode 属可接受写法）
    errors = [p for p in problems if "非数学区出现 Unicode 字符" not in p]
    hints = [p for p in problems if "非数学区出现 Unicode 字符" in p]

    print(f"题目总数：{len(questions)}（其中结构化简答 {sum(1 for q in questions if q.get('type') == 'structured')} 道）")
    print(f"图片总数：{len(all_images)}，被引用：{len(used_images)}，未引用：{len(orphans)}（含待用的选项图/页面图）")
    print()
    if errors:
        print(f"发现 {len(errors)} 个错误：")
        for p in errors:
            print("  ✗", p)
    else:
        print(f"✓ 数据层检查全部通过（0 个错误）")
    if hints:
        print()
        print(f"另有 {len(hints)} 条风格提示（不影响显示，可忽略）：")
        for p in hints[:8]:
            print("  ·", p)
        if len(hints) > 8:
            print(f"  · …另有 {len(hints) - 8} 条同类提示")

    if args.strict and errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
