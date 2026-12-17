"""为「选项是图」的选择题裁剪选项区域图。

用法：
    python tools/crop_options.py <session> <q1,q2,...> [--zoom 3]

从 draft/<session>/draft.json 里取每题的页面与 bbox，在题目范围内找到选项标签
"A." 所在行，从该行上方一点裁到本题区域底部，自动裁掉空白边，输出到
data/figures/<session>-qNN-options.png。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pymupdf
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
FIG = DATA / "figures"


def ink_bbox(path: Path):
    img = Image.open(path).convert("L")
    w, h = img.size
    px = img.load()
    mnx, mny, mxx, mxy = w, h, -1, -1
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            if px[x, y] < 235:
                if x < mnx:
                    mnx = x
                if x > mxx:
                    mxx = x
                if y < mny:
                    mny = y
                if y > mxy:
                    mxy = y
    if mxx < 0:
        return None
    return (mnx, mny, mxx, mxy)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("session")
    ap.add_argument("numbers")
    ap.add_argument("--zoom", type=float, default=3.0)
    ap.add_argument("--pad", type=float, default=6.0)
    args = ap.parse_args()

    draft_dir = ROOT / "draft" / args.session
    draft = json.loads((draft_dir / "draft.json").read_text(encoding="utf-8"))
    doc = pymupdf.open(draft["source_pdf"])
    numbers = [int(x) for x in args.numbers.split(",") if x.strip()]
    tmp = ROOT / "_tmp"
    tmp.mkdir(exist_ok=True)
    ok = 0
    for num in numbers:
        q = next((x for x in draft["questions"] if x["number"] == num), None)
        if q is None:
            print(f"  q{num:02d}: draft 里找不到", file=sys.stderr)
            continue
        pg = doc[q["page"] - 1]
        x0, y0, x1, y1 = q["bbox"]
        # 在题目范围内找 "A." 选项起始行
        a_y = None
        for b in pg.get_text("dict")["blocks"]:
            if b.get("type"):
                continue
            for line in b["lines"]:
                t = "".join(s["text"] for s in line["spans"]).strip()
                if t == "A." or t.startswith("A. ") or t.startswith("A.\t"):
                    ly = line["bbox"][1]
                    if y0 - 2 <= ly <= y1 + 2:
                        if a_y is None or ly < a_y:
                            a_y = ly
        if a_y is None:
            print(f"  q{num:02d}: 未找到 A. 行，跳过", file=sys.stderr)
            continue
        top = max(y0, a_y - 10)
        clip = pymupdf.Rect(24, top, pg.rect.width - 24, min(y1 + 4, pg.rect.height - 40))
        raw = tmp / f"{args.session}-q{num:02d}-opt-raw.png"
        pix = pg.get_pixmap(clip=clip, matrix=pymupdf.Matrix(args.zoom, args.zoom), annots=False)
        pix.save(raw)
        bb = ink_bbox(raw)
        if not bb:
            print(f"  q{num:02d}: 选项区域是空白？", file=sys.stderr)
            continue
        img = Image.open(raw)
        w, h = img.size
        m = int(args.pad * args.zoom)
        box = (max(0, bb[0] - m), max(0, bb[1] - m), min(w, bb[2] + m + 1), min(h, bb[3] + m + 1))
        out = FIG / f"{args.session}-q{num:02d}-options.png"
        img.crop(box).save(out)
        print(f"  q{num:02d}: {out.name} {box[2]-box[0]}x{box[3]-box[1]}")
        ok += 1
    print(f"完成 {ok}/{len(numbers)} 张 → {FIG}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
