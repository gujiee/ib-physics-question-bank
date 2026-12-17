# -*- coding: utf-8 -*-
"""给新增选择题补 `paths`，并重建 data/learning.json（Recall Ladder 学习索引）。

背景：2024–2025 新卷题目由解题/出题流程写入 questions.json，但没有走
`migrate_taxonomy3.py` 的 paths 赋值，因此学习路径页（learn.html）只认识
旧的 139 题。本脚本按每题的 `covers`（gap id）映射到三个级知识点，
缺失时按旧 `topic` 兜底，然后把所有选择题重新汇总进 learning.json。

用法：
    python tools/rebuild_learning.py            # 补 paths + 重建 learning.json
    python tools/rebuild_learning.py --dry-run  # 只看会改多少题
"""
import json
import os
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

# gap id → 三级知识点 id。前 37 个与 migrate_taxonomy3.py 一致，后 10 个为新增 gap。
GAP_TO_TOPIC = {
    "kin-graph": "A.1.1", "kin-equations": "A.1.2", "projectile": "A.1.3",
    "newton-laws": "A.2.1", "friction": "A.2.2", "momentum": "A.2.3",
    "energy-work": "A.3.1", "circular": "A.2.4",
    "units-si": "A.0.1", "uncertainty": "A.0.2", "sig-figs": "A.0.2",
    "graph-analysis": "A.0.3",
    "ideal-gas-law": "B.3.1", "kinetic-theory": "B.3.2",
    "specific-heat-latent": "B.1.1", "thermal-transfer": "B.1.2",
    "wave-basics": "C.2.1", "shm": "C.1.1",
    "superposition-interference": "C.3.1", "standing-waves": "C.4.1",
    "doppler": "C.5.1", "polarization": "C.3.3",
    "diffraction-grating": "C.3.2",
    "circuit-analysis": "B.5.3", "resistance-resistivity": "B.5.2",
    "emf-internal-resistance": "B.5.4", "capacitance": "B.5.5",
    "electric-field": "D.2.1", "gravitational-field": "D.1.1",
    "orbital-motion": "D.1.3",
    "photoelectric-effect": "E.2.1", "energy-levels": "E.2.2",
    "radioactive-decay": "E.3.1", "nuclear-energy": "E.4.2",
    "particles": "E.1.2", "energy-sources": "B.2.1",
    "power-efficiency": "A.3.1",
    # 2024–2025 新卷新增 gap
    "relativity-frames": "A.5.1", "relativity-energy": "A.5.2",
    "eng-thermo": "B.4.1", "eng-fluids": "A.3.2", "eng-rotation": "A.4.2",
    "imaging-optics": "C.3.4", "imaging-instruments": "C.3.4",
    "imaging-techniques": "C.3.4",
    "astro-stars": "E.5.1", "astro-cosmology": "E.5.2",
}

# 没有 covers 时的兜底（旧 topic → 三级知识点）
TOPIC_DEFAULT = {
    "measurement": "A.0.2", "mechanics": "A.1.2", "thermal": "B.1.1",
    "waves": "C.2.1", "electricity": "B.5.3", "fields": "D.1.1",
    "modern": "E.2.1", "energy": "B.2.1", "relativity": "A.5.1",
    "engineering": "A.4.2", "imaging": "C.3.4", "astrophysics": "E.5.1",
}


def load(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return json.load(f)


def main():
    dry = "--dry-run" in sys.argv
    qs = load("questions.json")
    questions = qs["questions"]
    tax = load("taxonomy.json")
    tax3 = load("taxonomy3.json")
    gaps = set(tax["gaps"].keys()) if isinstance(tax["gaps"], dict) else {g["id"] for g in tax["gaps"]}

    # 三级索引：topic id → (chapter, section)
    index = {}
    for c in tax3["chapters"]:
        for s in c["sections"]:
            for t in s["topics"]:
                index[t["id"]] = (c["id"], s["id"])

    # 1) 补 paths（只补选择题；结构化题不进学习路径）
    added, no_path = 0, []
    for q in questions:
        if q.get("type") != "mcq":
            continue
        if q.get("paths"):
            continue
        paths = []
        for g in q.get("covers", []) or []:
            tid = GAP_TO_TOPIC.get(g)
            if tid and tid in index and tid not in paths:
                paths.append(tid)
        if not paths:
            tid = TOPIC_DEFAULT.get(q.get("topic", ""))
            if tid and tid in index:
                paths = [tid]
            else:
                no_path.append(q["id"])
                continue
        q["paths"] = paths[:4]
        added += 1

    # 2) gap_map 补上新 gap（learn.js 的补漏定位用）
    gm = tax3.setdefault("gap_map", {})
    for g, t in GAP_TO_TOPIC.items():
        if g in gaps and t in index:
            gm[g] = t

    # 3) 重建 learning.json
    by_topic = defaultdict(lambda: {str(d): [] for d in range(1, 6)})
    for q in questions:
        if q.get("type") != "mcq":
            continue
        d = str(q.get("difficulty"))
        for t in q.get("paths", []):
            if t in index:
                by_topic[t][d].append(q["id"])
    for t, buckets in by_topic.items():
        for d in buckets:
            buckets[d].sort()

    learning = {
        "version": 1,
        "scheme": "Recall Ladder learning index",
        "topics": {
            t: {
                "chapter": index[t][0],
                "section": index[t][1],
                "by_difficulty": by_topic[t],
                "count": sum(len(v) for v in by_topic[t].values()),
            }
            for t in sorted(by_topic)
        },
    }

    total = sum(v["count"] for v in learning["topics"].values())
    print(f"补 paths：{added} 题（无归属 {len(no_path)} 题 {no_path}）")
    print(f"learning.json：{len(learning['topics'])} 个三级知识点，覆盖 {total} 条题目-知识点关联")
    # 每个 topic 的题量（前 10 大）
    top = sorted(learning["topics"].items(), key=lambda kv: -kv[1]["count"])[:10]
    print("题量最多的知识点：" + "，".join(f"{t}={v['count']}" for t, v in top))

    if dry:
        print("（--dry-run，未写入）")
        return
    with open(os.path.join(DATA, "questions.json"), "w", encoding="utf-8") as f:
        json.dump(qs, f, ensure_ascii=False, indent=2)
    with open(os.path.join(DATA, "learning.json"), "w", encoding="utf-8") as f:
        json.dump(learning, f, ensure_ascii=False, indent=2)
    with open(os.path.join(DATA, "taxonomy3.json"), "w", encoding="utf-8") as f:
        json.dump(tax3, f, ensure_ascii=False, indent=2)
    print("已写入 questions.json / learning.json / taxonomy3.json")


if __name__ == "__main__":
    main()
