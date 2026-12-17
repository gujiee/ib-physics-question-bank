#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
extract_paper.py — 把一份 IB 物理试卷 PDF 按题目切片。

做三件事：
1. 用题号（页面左侧 "12." 这种独立行）定位每道题的纵向范围；
2. 把每道题渲染成高分辨率 PNG（annots=False，自动忽略学生手写批注）；
3. 尽量自动找出题目里的插图区域，单独裁一张 figure PNG；
4. 输出一个 draft JSON，供后续"AI 转录 + 人工校对"使用。

用法：
    python tools/extract_paper.py "D:/.../Physics_paper_1__TZ1_HL2022.pdf" \
        --out draft/p1-2022 --zoom 2.6

输出：
    <out>/draft.json         题目切片元数据（页码、y 范围、原始文本、figure 位置）
    <out>/q01.png ...        整题截图，用作转录与校对时的"原图"
    <out>/q01-fig.png        自动裁出的插图（没有图就不生成）
"""
from __future__ import annotations

import argparse
import json
import os
import re

import pymupdf

# 题号行：例如 "12.\t"、或 "12."
QNUM_RE = re.compile(r"^(\d{1,2})\.\s*$")

# 页脚区域（"Turn over"、页码）不参与题目范围
FOOTER_Y = 770


def page_lines(pg: pymupdf.Page):
    """返回页面上的文字行：[(y0, x0, text), ...]，已按 y 排序。"""
    rows = []
    for block in pg.get_text("dict")["blocks"]:
        if block.get("type") != 0:
            continue
        for line in block["lines"]:
            text = "".join(span["text"] for span in line["spans"])
            x0, y0 = line["bbox"][0], line["bbox"][1]
            rows.append((y0, x0, text))
    rows.sort(key=lambda r: (r[0], r[1]))
    return rows


def page_text_boxes(pg: pymupdf.Page):
    """文字行的精确 bbox + 文本，用于把坐标轴标签并进插图区域。"""
    boxes = []
    for block in pg.get_text("dict")["blocks"]:
        if block.get("type") != 0:
            continue
        for line in block["lines"]:
            text = "".join(span["text"] for span in line["spans"])
            if text.strip():
                boxes.append((pymupdf.Rect(line["bbox"]), text))
    return boxes


def question_starts(pg: pymupdf.Page):
    """页面内所有题号的 (y, number)。"""
    starts = []
    for y0, x0, text in page_lines(pg):
        m = QNUM_RE.match(text.strip())
        if m and x0 < 90:
            starts.append((y0, int(m.group(1))))
    return starts


def cluster_rects(rects, gap=8.0):
    """把彼此靠近的绘图矩形合并成簇，用于识别一整张插图。"""
    rects = [pymupdf.Rect(r) for r in rects if r.width * r.height >= 0]
    clusters: list[pymupdf.Rect] = []
    for r in rects:
        merged = r
        rest = []
        for c in clusters:
            box = pymupdf.Rect(c)
            pad = pymupdf.Rect(c.x0 - gap, c.y0 - gap, c.x1 + gap, c.y1 + gap)
            if pad.intersects(merged):
                merged |= box
            else:
                rest.append(c)
        rest.append(merged)
        clusters = rest
    return clusters


def find_figures(pg: pymupdf.Page, y0: float, y1: float):
    """在 [y0, y1] 内寻找成块的矢量图，返回 figure 的 bbox 列表。

    矢量图里通常没有坐标轴文字（"temperature"、"time"、"0" 等是普通文本），
    所以要把紧贴图形边缘的文字行一起扩进来，否则裁出来的图会被切掉标签。
    """
    rects = []
    for item in pg.get_drawings():
        r = item["rect"]
        # 忽略细线（分数线、括号、表格线），只保留有面积的图形
        if r.width < 1.5 or r.height < 1.5:
            continue
        if r.y1 < y0 or r.y0 > y1:
            continue
        rects.append(r)
    figures = []
    for c in cluster_rects(rects):
        if c.width >= 70 and c.height >= 50:  # 太小的簇是公式部件，不是插图
            figures.append(pymupdf.Rect(c))
    # 大于半页的簇多半是误判，丢弃
    page_box = pg.rect
    figures = [f for f in figures if f.width < page_box.width * 0.85 and f.height < page_box.height * 0.75]

    # 把紧邻图形的"标签"文字并入（坐标轴名、0、点标签等）。
    # 只认短文本行，且只在原始图形框外扩 12pt 的范围内找，避免把题干/选项吞进来。
    text_boxes = page_text_boxes(pg)
    for i, fig in enumerate(figures):
        grown = pymupdf.Rect(fig)
        pad = pymupdf.Rect(fig.x0 - 12, fig.y0 - 12, fig.x1 + 12, fig.y1 + 12)
        for box, text in text_boxes:
            label = text.strip()
            if len(label) > 24 or box.height > 20:
                continue  # 只可能是标签，题干/选项句子一律不要
            if pad.intersects(box) and box.y0 >= fig.y0 - 14 and box.y1 <= fig.y1 + 14:
                grown |= box
        figures[i] = grown
    return figures


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--out", required=True)
    ap.add_argument("--zoom", type=float, default=2.6, help="渲染倍率，2.6 约 187 dpi")
    ap.add_argument("--first-page", type=int, default=1, help="从第几页开始（1 起）")
    ap.add_argument("--last-page", type=int, default=0, help="到第几页结束（0=最后）")
    args = ap.parse_args()

    doc = pymupdf.open(args.pdf)
    os.makedirs(args.out, exist_ok=True)
    mat = pymupdf.Matrix(args.zoom, args.zoom)

    # 1. 收集所有题号，并算出每题的范围（本题题号 y → 下一题号 y）
    starts = []  # (page_index, y, number)
    last = args.last_page or doc.page_count
    for pno in range(args.first_page - 1, min(last, doc.page_count)):
        for y, num in question_starts(doc[pno]):
            if y < FOOTER_Y:
                starts.append((pno, y, num))

    draft = {
        "source_pdf": os.path.abspath(args.pdf),
        "page_count": doc.page_count,
        "zoom": args.zoom,
        "questions": [],
    }

    for idx, (pno, y, num) in enumerate(starts):
        # 该题在本题之后、同页下一个题号之前的范围
        next_same_page = [s for s in starts[idx + 1:] if s[0] == pno]
        y1 = next_same_page[0][1] - 4 if next_same_page else FOOTER_Y
        pg = doc[pno]

        clip = pymupdf.Rect(30, max(y - 5, 0), pg.rect.width - 30, min(y1 + 4, pg.rect.height))
        pix = pg.get_pixmap(clip=clip, matrix=mat, annots=False)  # annots=False 去掉手写批注
        q_png = f"q{num:02d}.png"
        pix.save(os.path.join(args.out, q_png))

        # 2. 尝试自动找插图
        figs = find_figures(pg, y, y1)
        fig_files = []
        for k, fr in enumerate(figs):
            pad = 6
            fclip = pymupdf.Rect(fr.x0 - pad, fr.y0 - pad, fr.x1 + pad, fr.y1 + pad)
            fpix = pg.get_pixmap(clip=fclip, matrix=mat, annots=False)
            fname = f"q{num:02d}-fig{k + 1}.png"
            fpix.save(os.path.join(args.out, fname))
            fig_files.append({"file": fname, "bbox": [round(v, 1) for v in fr]})

        raw_text = pg.get_text(clip=clip)
        draft["questions"].append(
            {
                "number": num,
                "page": pno + 1,
                "bbox": [round(v, 1) for v in clip],
                "crop": q_png,
                "figures": fig_files,
                "raw_text": raw_text,
            }
        )
        print(f"q{num:02d}  p{pno + 1}  figs={len(fig_files)}  {q_png}")

    with open(os.path.join(args.out, "draft.json"), "w", encoding="utf-8") as f:
        json.dump(draft, f, ensure_ascii=False, indent=2)
    print(f"\n共 {len(draft['questions'])} 题 → {args.out}")


if __name__ == "__main__":
    main()
