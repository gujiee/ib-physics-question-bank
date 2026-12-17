"""给"插图没被自动识别出来"的选择题补裁插图。

思路：题干最后一句（长句）与提问句（以 ? 结尾的那行）之间，就是插图所在的
竖直区间；把这一段渲染出来，再按像素裁到墨迹边界，最后加一点白边保存。

用法：
  python tools/fix_figures.py --draft draft/p1-2019n2 --session p1-2019n2 --nums 2,5,11,13,15,16
"""

import argparse
import json
import os

import pymupdf
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG_DIR = os.path.join(ROOT, "data", "figures")

ZOOM = 3.0
MARGIN_PX = 14


def page_lines(pg):
    out = []
    for block in pg.get_text("dict")["blocks"]:
        if block.get("type"):
            continue
        for line in block["lines"]:
            text = "".join(span["text"] for span in line["spans"]).strip()
            if text:
                bb = line["bbox"]
                out.append((bb[1], bb[3], bb[0], text))
    out.sort()
    return out


def crop_ink(png_path, out_path):
    img = Image.open(png_path).convert("L")
    w, h = img.size
    px = img.load()
    minx, miny, maxx, maxy = w, h, -1, -1
    for y in range(h):
        for x in range(w):
            if px[x, y] < 235:
                if x < minx:
                    minx = x
                if x > maxx:
                    maxx = x
                if y < miny:
                    miny = y
                if y > maxy:
                    maxy = y
    if maxx < 0:
        return False
    box = (max(0, minx - MARGIN_PX), max(0, miny - MARGIN_PX),
           min(w, maxx + MARGIN_PX), min(h, maxy + MARGIN_PX))
    img.crop(box).save(out_path)
    return True


def figure_zone(lines, bbox):
    """返回 (y0, y1)：题干最后一句与提问行之间的空白带。"""
    x0, y0, x1, y1 = bbox
    inside = [ln for ln in lines if y0 - 2 <= ln[0] <= y1 + 2]
    question = None
    for ln in inside:
        if ln[3].rstrip().endswith("?") and len(ln[3]) > 12:
            question = ln          # 取最后一行以 ? 结尾的
    if question is None:
        return None
    stem_y1 = None
    for ln in inside:
        if ln[1] < question[0] - 2 and len(ln[3]) > 40 and not ln[3].startswith("A."):
            stem_y1 = ln[1]
    if stem_y1 is None:
        return None
    top, bottom = stem_y1 + 2, question[0] - 2
    if bottom - top < 22:
        return None
    return top, bottom


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draft", required=True)
    ap.add_argument("--session", required=True)
    ap.add_argument("--nums", required=True)
    ap.add_argument("--zoom", type=float, default=ZOOM)
    args = ap.parse_args()

    draft_path = os.path.join(ROOT, args.draft, "draft.json")
    draft = json.load(open(draft_path, encoding="utf-8"))
    pdf = pymupdf.open(draft["source_pdf"])
    nums = {int(x) for x in args.nums.split(",") if x.strip()}

    os.makedirs(os.path.join(ROOT, "_tmp"), exist_ok=True)
    for q in draft["questions"]:
        if q["number"] not in nums:
            continue
        pg = pdf[q["page"] - 1]
        zone = figure_zone(page_lines(pg), q["bbox"])
        if not zone:
            print("q%02d 找不到插图区间，跳过" % q["number"])
            continue
        top, bottom = zone
        clip = pymupdf.Rect(30, top, pg.rect.width - 30, bottom)
        raw = os.path.join(ROOT, "_tmp", "%s-q%02d-zone.png" % (args.session, q["number"]))
        pix = pg.get_pixmap(clip=clip, matrix=pymupdf.Matrix(args.zoom, args.zoom), annots=False)
        pix.save(raw)
        out = os.path.join(FIG_DIR, "%s-q%02d-fig1.png" % (args.session, q["number"]))
        if crop_ink(raw, out):
            print("q%02d 插图已补裁 %.1f–%.1f → %s" % (q["number"], top, bottom, os.path.basename(out)))
        else:
            print("q%02d 区间内没有墨迹" % q["number"])


if __name__ == "__main__":
    main()
