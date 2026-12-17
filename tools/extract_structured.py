#!/usr/bin/env python3
"""拆分 Paper 2 / Paper 3 这类"结构化大题"：
   一题可能横跨 1–4 页，且分 (a)(b)(c)(i) 多个小问。
   产出：每题若干张页面截图（原卷内容，保真）+ 评分细则截图 + 小问与分值。
用法：
   python tools/extract_structured.py --paper <pdf> --ms <markscheme.pdf> \
       --session p2-2019n2 --label "Paper 2 (HL)" --out draft/p2-2019n2 --zoom 2.2
"""
from __future__ import annotations

import argparse
import json
import os
import re

import pymupdf

PART_RE = re.compile(r"^\(([a-d])\)(?:\s*\(([ivx]{1,4})\))?")
SUB_RE = re.compile(r"^\(([ivx]{1,4})\)")
MARK_RE = re.compile(r"\[(\d+)\]")
OPTION_RE = re.compile(r"^Option\s+([A-D])\b")
JUNK_RE = re.compile(r"[\ufffd\u0000-\u0008\u000b\u000c\u000e-\u001f\u001a\u001b\u25a0-\u25ff]+")


def clean(text: str) -> str:
    text = JUNK_RE.sub(" ", text)
    text = text.replace("\u00a0", " ")
    text = re.sub(r"[ \t]{2,}", " ", text)
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())


def page_lines(pg):
    out = []
    for block in pg.get_text("dict")["blocks"]:
        if block.get("type"):
            continue
        for line in block["lines"]:
            t = "".join(span["text"] for span in line["spans"]).strip()
            if t:
                out.append((round(line["bbox"][1], 1), round(line["bbox"][0], 1), t))
    return out


def find_question_starts(doc, min_page=2):
    starts = []
    for pno in range(min_page, doc.page_count):
        for y, x, t in page_lines(doc[pno]):
            m = re.fullmatch(r"(\d{1,2})\.", t)
            if m and x < 95:
                starts.append({"page": pno + 1, "q": int(m.group(1)), "y": y})
    # 去重：同一题号只保留第一次出现
    seen, out = set(), []
    for s in starts:
        if s["q"] in seen:
            continue
        seen.add(s["q"])
        out.append(s)
    return out


def find_option_ranges(doc):
    out = []
    for pno in range(doc.page_count):
        for y, x, t in page_lines(doc[pno]):
            m = OPTION_RE.match(t)
            if m:
                out.append({"option": m.group(1), "page": pno + 1, "y": y})
    return out


def find_ms_starts(doc, min_page=3):
    rows = []
    for pno in range(min_page, doc.page_count):
        for y, x, t in page_lines(doc[pno]):
            m = re.fullmatch(r"(\d{1,2})\.?", t)
            if m and x < 92:
                rows.append({"page": pno + 1, "q": int(m.group(1)), "x": x, "y": y})
    return rows


def paper_ranges(doc, starts):
    last_page = doc.page_count
    bottom = doc[0].rect.height - 62
    out = []
    for i, s in enumerate(starts):
        if i + 1 < len(starts):
            nxt = starts[i + 1]
            end_page, end_y = nxt["page"], nxt["y"] - 4
        else:
            end_page, end_y = last_page, bottom
        out.append({**s, "end_page": end_page, "end_y": end_y})
    return out


def ms_ranges(rows, doc, numbers):
    bottom = doc[0].rect.height - 62
    by_q = {}
    for r in rows:
        by_q.setdefault(r["q"], []).append(r)
    out = {}
    for q in numbers:
        rs = by_q.get(q)
        if not rs:
            continue
        first, last = rs[0], rs[-1]
        # 结束：同页上出现下一个题号的第一行
        end_page, end_y = last["page"], bottom
        later = [r for r in rows if r["page"] == last["page"] and r["y"] > last["y"] + 1]
        if later:
            end_page, end_y = later[0]["page"], later[0]["y"] - 4
        out[q] = {"start_page": first["page"], "start_y": first["y"] - 4,
                  "end_page": end_page, "end_y": end_y}
    return out


def render_segments(doc, seg, zoom, out_dir, prefix, pad=6, top_pad=None):
    """把 [start_page/start_y, end_page/end_y] 渲染成若干张 PNG，返回文件列表。"""
    mat = pymupdf.Matrix(zoom, zoom)
    files = []
    W = doc[0].rect.width
    H = doc[0].rect.height
    for page in range(seg["start_page"], seg["end_page"] + 1):
        pg = doc[page - 1]
        tp = pad if top_pad is None else top_pad
        y0 = seg["start_y"] - tp if page == seg["start_page"] else 54
        y1 = seg["end_y"] + pad if page == seg["end_page"] else H - 58
        if y1 - y0 < 20:
            continue
        rect = pymupdf.Rect(30, max(40, y0), W - 30, min(H - 40, y1))
        pix = pg.get_pixmap(clip=rect, matrix=mat, annots=False)
        name = f"{prefix}-p{len(files) + 1}.png"
        pix.save(os.path.join(out_dir, name))
        files.append({"src": f"figures/{name}", "w": pix.width, "h": pix.height})
    return files


TOKEN_RE = re.compile(r"\(([a-d])\)|\(([ivx]{1,4})\)|\[(\d+)\]")


def extract_parts(text: str):
    """按出现顺序扫描 (a)/(b)... 与分值 [n]，把子问 (i)(ii) 的分值并入所属大题。"""
    parts = []
    current = None
    for m in TOKEN_RE.finditer(text):
        if m.group(1):
            current = {"label": f"({m.group(1)})", "marks": 0}
            parts.append(current)
        elif m.group(2):
            # 子问：确保有一个所属大题；没有就补一个隐式项
            if current is None:
                current = {"label": "(a)", "marks": 0}
                parts.append(current)
        else:
            if current is not None:
                current["marks"] += int(m.group(3))
    return parts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paper", required=True)
    ap.add_argument("--ms", required=True)
    ap.add_argument("--session", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--zoom", type=float, default=2.2)
    args = ap.parse_args()

    paper = pymupdf.open(args.paper)
    ms = pymupdf.open(args.ms)
    fig_dir = os.path.join(os.path.dirname(os.path.abspath(args.out)), "..", "data", "figures")
    fig_dir = os.path.abspath(os.path.join(args.out, "..", "..", "data", "figures"))
    os.makedirs(fig_dir, exist_ok=True)
    os.makedirs(args.out, exist_ok=True)

    starts = find_question_starts(paper)
    ranges = paper_ranges(paper, starts)
    options = find_option_ranges(paper)
    # 目录页（第 2 页）也会列 "Option A — …"，那不是正文章节，过滤掉
    sb_pages = [pno + 1 for pno in range(2, paper.page_count)
                if any(t.strip() == "Section B" for _, _, t in page_lines(paper[pno]))]
    if sb_pages:
        options = [o for o in options if o["page"] >= sb_pages[0]]
    ms_rows = find_ms_starts(ms)
    ms_map = ms_ranges(ms_rows, ms, [r["q"] for r in ranges])

    questions = []
    for seg in ranges:
        q = seg["q"]
        # 题目页截图
        pfiles = render_segments(paper, {"start_page": seg["page"], "start_y": seg["y"],
                                         "end_page": seg["end_page"], "end_y": seg["end_y"]},
                                 args.zoom, fig_dir, f"{args.session}-q{q:02d}")
        # 评分细则截图
        mfiles = []
        if q in ms_map:
            m = ms_map[q]
            mfiles = render_segments(ms, {"start_page": m["start_page"], "start_y": m["start_y"],
                                          "end_page": m["end_page"], "end_y": m["end_y"]},
                                     args.zoom, fig_dir, f"{args.session}-q{q:02d}-ms", top_pad=22)
        # 文本
        chunks = []
        for page in range(seg["page"], seg["end_page"] + 1):
            pg = paper[page - 1]
            y0 = seg["y"] - 4 if page == seg["page"] else 50
            y1 = seg["end_y"] + 4 if page == seg["end_page"] else pg.rect.height - 55
            chunks.append(pg.get_text("text", clip=pymupdf.Rect(30, y0, pg.rect.width - 30, y1)))
        raw = clean("\n".join(chunks))
        parts = extract_parts(raw)
        # 小问之前的引导语
        idx = raw.find(parts[0]["label"]) if parts else -1
        stem = raw[:idx].strip() if idx > 0 else raw[:400].strip()
        stem = re.sub(r"\s+", " ", stem)[:600]
        # 选项归属
        option = None
        for o in options:
            if (o["page"], o["y"]) <= (seg["page"], seg["y"]):
                option = o["option"]
        questions.append({
            "number": q,
            "page": seg["page"],
            "end_page": seg["end_page"],
            "option": option,
            "pages": pfiles,
            "ms_pages": mfiles,
            "total_marks": sum(p["marks"] for p in parts),
            "parts": parts,
            "stem": stem,
            "raw_text": raw,
        })

    draft = {"source_pdf": os.path.basename(args.paper), "ms_pdf": os.path.basename(args.ms),
             "session": args.session, "label": args.label, "zoom": args.zoom,
             "questions": questions}
    with open(os.path.join(args.out, "draft.json"), "w", encoding="utf-8") as f:
        json.dump(draft, f, ensure_ascii=False, indent=1)

    print(f"{args.session}: {len(questions)} 题")
    for q in questions:
        print(f"  q{q['number']:02d} p{q['page']}-{q['end_page']} opt={q['option']} "
              f"marks={q['total_marks']} parts={[p['label'] + str(p['marks']) for p in q['parts']][:6]} "
              f"imgs={len(q['pages'])} ms={len(q['ms_pages'])}")


if __name__ == "__main__":
    main()
