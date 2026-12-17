# -*- coding: utf-8 -*-
"""二级细化：
1) 用 subtopic 关键词修正/补充三级知识点（尤其是电磁感应、磁场、热力学、波粒二象性等原本没有 gap 的区域）
2) 生成 data/learning.json：三级知识点 → 各难度可用题目，供"诊断 → 针对性练习"使用
"""
import json
import os
import re
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

# 关键词 → 三级 topic（按顺序匹配，先命中先用）
RULES = [
    (r"感应|楞次|法拉第|Lenz|Faraday|induced emf|电磁感应", "D.4.1"),
    (r"带电粒子.*磁场|磁场中.*圆周|velocity selector|正交场", "D.3.1"),
    (r"磁场|magnetic field|磁通", "D.2.3"),
    (r"热力学第一|绝热|等温|first law|entropy|熵", "B.4.1"),
    (r"德布罗意|de Broglie|波粒二象|matter wave", "E.2.3"),
    (r"光电|photoelectric|逸出功", "E.2.1"),
    (r"能级|energy level|线状光谱|line spectra", "E.2.2"),
    (r"半衰期|half-life|衰变", "E.3.1"),
    (r"结合能|binding energy|质量亏损|mass defect", "E.4.2"),
    (r"裂变|fission", "E.4.1"),
    (r"聚变|fusion|恒星|stellar", "E.5.1"),
    (r"宇宙|红移|redshift|cosmolog", "E.5.2"),
    (r"驻波|standing wave|谐波", "C.4.1"),
    (r"多普勒|Doppler", "C.5.1"),
    (r"偏振|polaris", "C.3.3"),
    (r"衍射|光栅|diffraction|grating", "C.3.2"),
    (r"干涉|interference", "C.3.1"),
    (r"透镜|lens|成像|image formation|镜子|mirror", "C.3.4"),
    (r"理想气体|ideal gas|状态方程", "B.3.1"),
    (r"动理论|kinetic theory|方均根|rms speed", "B.3.2"),
    (r"比热|潜热|specific heat|latent", "B.1.1"),
    (r"加热曲线|heating curve|相变|phase change", "B.1.3"),
    (r"传导|对流|辐射|conduction|convection|radiation", "B.1.2"),
    (r"黑体|black.?body|发射率|emissivity", "B.2.2"),
    (r"反照率|albedo|温室|greenhouse", "B.2.1"),
    (r"电容|capacitor|capacitance", "B.5.5"),
    (r"电阻率|resistivity|电阻", "B.5.2"),
    (r"内阻|internal resistance|电动势|emf", "B.5.4"),
    (r"电路|circuit|基尔霍夫|Kirchhoff", "B.5.3"),
    (r"转动惯量|角动量|angular momentum|moment of inertia", "A.4.2"),
    (r"力矩|torque|转动平衡", "A.4.1"),
    (r"相对论|relativity|时间膨胀|长度收缩|Lorentz", "A.5.1"),
    (r"抛体|projectile|平抛|斜抛", "A.1.3"),
    (r"动量|冲量|momentum|impulse|碰撞|collision", "A.2.3"),
    (r"摩擦|friction|斜面|incline", "A.2.2"),
    (r"圆周|向心|centripetal|circular", "A.2.4"),
    (r"功率|power|做功|work done", "A.3.1"),
    (r"能量守恒|conservation of energy", "A.3.2"),
    (r"不确定度|uncertainty|误差|有效数字|percentage error", "A.0.2"),
    (r"单位|units|量纲|dimensions", "A.0.1"),
    (r"斜率|graph|图像|线性", "A.0.3"),
]

def main():
    tree = json.load(open(os.path.join(DATA, "taxonomy3.json"), encoding="utf-8"))
    idx = {}
    for ch in tree["chapters"]:
        for sec in ch["sections"]:
            for t in sec["topics"]:
                idx[t["id"]] = (ch["id"], sec["id"], t["id"])

    qpath = os.path.join(DATA, "questions.json")
    raw = json.load(open(qpath, encoding="utf-8"))
    questions = raw["questions"] if isinstance(raw, dict) else raw

    added = 0
    for q in questions:
        text = " ".join(
            str(q.get(k) or "") for k in ("subtopic", "summary", "syllabus", "tags")
        ) + " " + " ".join(str(t) for t in (q.get("tags") or []))
        candidates = []
        for pat, tid in RULES:
            if re.search(pat, text, re.I):
                candidates.append(tid)
        # 关键词命中的知识点并入（最多保留 3 个，避免噪声）
        for tid in candidates:
            if tid not in q["paths"] and len(q["paths"]) < 3:
                q["paths"].append(tid)
                added += 1
        q["paths"] = q["paths"][:3]
        q["chapters"] = sorted({idx[t][0] for t in q["paths"] if t in idx})
        q["sections"] = sorted({idx[t][1] for t in q["paths"] if t in idx})

    with open(qpath, "w", encoding="utf-8") as f:
        json.dump(raw, f, ensure_ascii=False, indent=2)

    # ------------------------------------------------ 学习索引 learning.json
    by_topic = defaultdict(lambda: {str(d): [] for d in range(1, 6)})
    for q in questions:
        d = str(q.get("difficulty"))
        for t in q["paths"]:
            by_topic[t][d].append(q["id"])
    for t, buckets in by_topic.items():
        for d in buckets:
            buckets[d].sort()

    learning = {
        "version": 1,
        "scheme": "Recall Ladder learning index",
        "topics": {
            t: {
                "chapter": idx[t][0],
                "section": idx[t][1],
                "by_difficulty": by_topic[t],
                "count": sum(len(v) for v in by_topic[t].values()),
            }
            for t in sorted(by_topic)
        },
    }
    with open(os.path.join(DATA, "learning.json"), "w", encoding="utf-8") as f:
        json.dump(learning, f, ensure_ascii=False, indent=2)

    # ------------------------------------------------ 报告
    ch = Counter()
    for q in questions:
        for c in q["chapters"]:
            ch[c] += 1
    print("关键词补充了", added, "个归属")
    print("多归属题:", sum(1 for q in questions if len(q["paths"]) > 1))
    print("覆盖的三级知识点:", len(by_topic), "/", len(idx))
    print("一级主题:", dict(sorted(ch.items())))
    missing = [t for t in idx if t not in by_topic]
    print("无题三级点:", ", ".join(sorted(missing)))
    # 每个一级主题下、每个难度的题量（用于判断能否跑 3→4→5 阶梯）
    print("\n各主题难度分布:")
    for c in "ABCDE":
        row = [0] * 5
        for q in questions:
            if c in q["chapters"]:
                row[int(q["difficulty"]) - 1] += 1
        print("  %s: %s" % (c, " / ".join("D%d=%d" % (i + 1, v) for i, v in enumerate(row))))

if __name__ == "__main__":
    main()
