"""为 P1 拆卷结果准备"转录用素材"：

1. draft/<session>/raw/qNN.txt   每题一个文本文件（PAGE + 文本 + FIGURES）
2. data/figures/<session>-qNN-options.png   "选项区域"渲染图（选项是四张图时要用）
3. data/figures/<session>-qNN-figK.png     题目插图（从 draft 里拷过来）

用法：
  python tools/prep_p1_assets.py --draft draft/p1-2022n --session p1-2022n
"""

import argparse
import json
import os
import re
import shutil

import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG_DIR = os.path.join(ROOT, "data", "figures")


def page_lines(pg):
    out = []
    for block in pg.get_text("dict")["blocks"]:
        if block.get("type"):
            continue
        for line in block["lines"]:
            text = "".join(span["text"] for span in line["spans"]).strip()
            if text:
                bb = line["bbox"]
                out.append((bb[1], bb[0], text, bb))
    out.sort()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draft", required=True)
    ap.add_argument("--session", required=True)
    ap.add_argument("--zoom", type=float, default=2.6)
    args = ap.parse_args()

    ddir = os.path.join(ROOT, args.draft)
    draft = json.load(open(os.path.join(ddir, "draft.json"), encoding="utf-8"))
    pdf = pymupdf.open(draft["source_pdf"])
    raw_dir = os.path.join(ddir, "raw")
    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(FIG_DIR, exist_ok=True)

    for q in draft["questions"]:
        n = int(q["number"])
        pg = pdf[q["page"] - 1]
        x0, y0, x1, y1 = q["bbox"]

        # --- 1. raw 文本 ---
        lines = [ln for ln in page_lines(pg) if y0 - 4 <= ln[0] <= y1 + 4]
        text = "\n".join(ln[2] for ln in lines)
        fig_line = ", ".join(os.path.basename(f["file"]) for f in q.get("figures") or [])
        with open(os.path.join(raw_dir, "q%02d.txt" % n), "w", encoding="utf-8") as f:
            f.write("PAGE %d\n\n%s\n\nFIGURES: [%s]\n" % (q["page"], text, fig_line))

        # --- 2. 选项区域渲染图 ---
        opt_y = None
        for y, x, t, bb in lines:
            if re.match(r"^A\.\s*$", t) and y > y0 + 4:
                opt_y = y
                break
        if opt_y is not None:
            clip = pymupdf.Rect(30, opt_y - 6, pg.rect.width - 30, y1 + 4)
            if clip.height > 12:
                pix = pg.get_pixmap(clip=clip, matrix=pymupdf.Matrix(args.zoom, args.zoom), annots=False)
                pix.save(os.path.join(FIG_DIR, "%s-q%02d-options.png" % (args.session, n)))

        # --- 3. 插图拷到 data/figures ---
        for k, fig in enumerate(q.get("figures") or [], start=1):
            src = os.path.join(ddir, fig["file"])
            if os.path.exists(src):
                dst = os.path.join(FIG_DIR, "%s-q%02d-fig%d.png" % (args.session, n, k))
                shutil.copyfile(src, dst)

    print("完成：%s（%d 题）" % (args.session, len(draft["questions"])))


if __name__ == "__main__":
    main()
