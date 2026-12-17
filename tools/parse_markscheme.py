#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
parse_markscheme.py — 从 Paper 1 的 markscheme PDF 里抽取选择题答案表。

IB 的 P1 markscheme 最后一页是一张表，文字抽取顺序是"左列题号→左列答案→中列题号→…"，
所以直接按 (题号, 答案) 成对读取，再按题号排序即可。

用法：
    python tools/parse_markscheme.py "<markscheme.pdf>" --out answers.json
"""
from __future__ import annotations

import argparse
import json

import pymupdf


def parse(pdf_path: str) -> dict:
    doc = pymupdf.open(pdf_path)
    text = "\n".join(pg.get_text() for pg in doc)
    lines = [ln.strip() for ln in text.splitlines()]
    pairs = []
    i = 0
    while i < len(lines) - 1:
        m = lines[i]
        if m.rstrip(".").isdigit() and len(m.rstrip(".")) <= 2:
            num = int(m.rstrip("."))
            ans = lines[i + 1].strip()
            if ans in {"A", "B", "C", "D", "-", "–"}:
                pairs.append((num, ans if ans in "ABCD" else None))
                i += 2
                continue
        i += 1
    table = {}
    for num, ans in pairs:
        if 1 <= num <= 60:
            table[num] = ans
    return dict(sorted(table.items()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--out", default="answers.json")
    args = ap.parse_args()
    table = parse(args.pdf)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(table, f, ensure_ascii=False, indent=2)
    print(f"{len(table)} answers -> {args.out}")


if __name__ == "__main__":
    main()
