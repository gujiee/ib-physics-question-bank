"""把 Paper 2 / Paper 3 的结构化题（原卷页面图 + 评分细则页面图）生成批次文件。

输入：
  draft/<session>/draft.json        题目页面图 / markscheme 页面图 / 分值拆分
  data/batches/structured_tags.json 子代理打好的 topic / subtopic / syllabus / difficulty / summary

输出：
  data/batches/structured_2019n2.json  （{ "questions": [...] }）

用法：python tools/build_structured.py
"""

import argparse
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DRAFT = os.path.join(ROOT, "draft")
DATA = os.path.join(ROOT, "data")
FIG_DIR = os.path.join(DATA, "figures")

SESSIONS = [
    ("p2-2019n2", os.path.join(DRAFT, "p2-2019n2", "draft.json"), "Paper 2 (HL)"),
    ("p3-2019n2", os.path.join(DRAFT, "p3-2019n2", "draft.json"), "Paper 3 (HL)"),
]

# Paper 3 Section B 的 Option 区块（按题号）
OPTION_RANGES = [
    (3, 6, "A"), (7, 10, "B"), (11, 14, "C"), (15, 17, "D"),
]


def clean_summary(text):
    return re.sub(r"\s+", " ", text or "").strip()


def first_sentence(stem, limit=140):
    text = clean_summary(stem)
    text = re.sub(r"^\d{1,2}\.\s*", "", text)
    return text[:limit]


def figure_list(items):
    out = []
    for it in items or []:
        src = it.get("src") if isinstance(it, dict) else it
        if not src:
            continue
        name = os.path.basename(src)
        path = os.path.join(FIG_DIR, name)
        if os.path.exists(path):
            out.append({"src": "figures/" + name})
        else:
            print("    ! 缺图 %s" % src)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", help="只生成某一套卷，如 p2-2022n2")
    ap.add_argument("--paper", default="Paper 2 (HL)", help="试卷标签")
    ap.add_argument("--tags", default="structured_tags.json", help="data/batches 下的标签文件名")
    ap.add_argument("--out", default="structured_2019n2.json", help="输出批次文件名")
    args = ap.parse_args()

    sessions = SESSIONS
    if args.session:
        sessions = [(args.session, os.path.join(DRAFT, args.session, "draft.json"), args.paper)]

    tags = json.load(open(os.path.join(DATA, "batches", args.tags), encoding="utf-8"))["items"]
    tagmap = {}
    for t in tags:
        tagmap[(t["session"], int(t["number"]))] = t

    questions = []
    for session, draft_path, paper in sessions:
        draft = json.load(open(draft_path, encoding="utf-8"))
        for q in draft["questions"]:
            num = int(q["number"])
            tag = tagmap.get((session, num))
            if not tag:
                print("  ! 缺 tag：%s q%02d" % (session, num))
                continue
            option = q.get("option")
            if option is None and session.startswith("p3-"):
                for lo, hi, opt in OPTION_RANGES:
                    if lo <= num <= hi:
                        option = opt
            pages = figure_list(q.get("pages"))
            ms_pages = figure_list(q.get("ms_pages"))
            if not pages:
                print("  ! 题目页面图缺失：%s q%02d" % (session, num))
                continue
            qid = "%s-q%02d" % (session, num)
            questions.append({
                "id": qid,
                "source": {
                    "session": session,
                    "paper": paper,
                    "question": num,
                    "page": int(q["page"]),
                    "marks": int(q.get("total_marks") or 0),
                },
                "topic": tag["topic"],
                "subtopic": tag["subtopic"],
                "syllabus": tag.get("syllabus", ""),
                "difficulty": int(tag["difficulty"]),
                "type": "structured",
                "option": option,
                "stem": first_sentence(q.get("stem", "")),
                "summary": clean_summary(tag.get("summary", "")),
                "pages": pages,
                "ms_pages": ms_pages,
                "parts": q.get("parts") or [],
                "tags": tag.get("tags") or [],
                "covers": tag.get("covers") or [],
                "diagnostics": {},
                "raw_text": clean_summary(q.get("raw_text", ""))[:1500],
            })
        print("%s：%d 题" % (session, sum(1 for x in questions if x["source"]["session"] == session)))

    out = os.path.join(DATA, "batches", args.out)
    json.dump({"questions": questions}, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("共 %d 题 → %s" % (len(questions), out))


if __name__ == "__main__":
    main()

