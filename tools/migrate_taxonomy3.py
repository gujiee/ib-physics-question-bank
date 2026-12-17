# -*- coding: utf-8 -*-
"""把题库迁移到 IB DP Physics (2025) 的五主题三级分类。

一级：5 个主题（A–E）
二级：每个主题 4–5 个 section
三级：具体知识点（最细一层）

同时：
- 给每道题写 `paths`（可多个）：本题涉及的第三级知识点（多问/综合题会有多条）
- 写 `chapters` / `sections`（去重后的一、二级），供筛选
- 生成 data/taxonomy3.json
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

# ---------------------------------------------------------------- 三级分类树
CHAPTERS = [
    {
        "id": "A",
        "name": "Space, time and motion",
        "name_zh": "空间、时间与运动",
        "color": "#2f4fd6",
        "sections": [
            {
                "id": "A.1",
                "name": "Kinematics",
                "name_zh": "运动学",
                "topics": [
                    ("A.1.1", "Motion graphs", "运动图像"),
                    ("A.1.2", "Uniformly accelerated motion", "匀变速直线运动"),
                    ("A.1.3", "Projectile motion", "抛体运动"),
                    ("A.1.4", "Relative motion and frames", "相对运动与参考系"),
                ],
            },
            {
                "id": "A.2",
                "name": "Forces and momentum",
                "name_zh": "力与动量",
                "topics": [
                    ("A.2.1", "Newton's laws and free-body diagrams", "牛顿定律与受力分析"),
                    ("A.2.2", "Friction and inclined planes", "摩擦与斜面"),
                    ("A.2.3", "Momentum, impulse and collisions", "动量、冲量与碰撞"),
                    ("A.2.4", "Circular motion and centripetal force", "圆周运动与向心力"),
                ],
            },
            {
                "id": "A.3",
                "name": "Work, energy and power",
                "name_zh": "功、能量与功率",
                "topics": [
                    ("A.3.1", "Work, power and efficiency", "功、功率与效率"),
                    ("A.3.2", "Conservation of energy", "能量守恒"),
                    ("A.3.3", "Elastic and inelastic interactions", "弹性与非弹性作用"),
                ],
            },
            {
                "id": "A.4",
                "name": "Rigid body mechanics (HL)",
                "name_zh": "刚体力学（HL）",
                "topics": [
                    ("A.4.1", "Torque and rotational equilibrium", "力矩与转动平衡"),
                    ("A.4.2", "Moment of inertia and angular momentum", "转动惯量与角动量"),
                ],
            },
            {
                "id": "A.5",
                "name": "Galilean and special relativity",
                "name_zh": "伽利略与狭义相对论",
                "topics": [
                    ("A.5.1", "Time dilation and length contraction", "时间膨胀与长度收缩"),
                    ("A.5.2", "Relativistic energy and momentum", "相对论能量与动量"),
                ],
            },
            {
                "id": "A.0",
                "name": "Measurement and data analysis",
                "name_zh": "测量与数据分析",
                "topics": [
                    ("A.0.1", "SI units and dimensions", "SI 单位与量纲"),
                    ("A.0.2", "Uncertainty, errors and significant figures", "不确定度、误差与有效数字"),
                    ("A.0.3", "Graphs and linearisation", "图像与线性化"),
                ],
            },
        ],
    },
    {
        "id": "B",
        "name": "The particulate nature of matter",
        "name_zh": "物质的粒子性",
        "color": "#a76a12",
        "sections": [
            {
                "id": "B.1",
                "name": "Thermal energy transfers",
                "name_zh": "热传递",
                "topics": [
                    ("B.1.1", "Specific heat capacity and latent heat", "比热容与潜热"),
                    ("B.1.2", "Conduction, convection and radiation", "传导、对流与辐射"),
                    ("B.1.3", "Heating curves and phase change", "加热曲线与相变"),
                ],
            },
            {
                "id": "B.2",
                "name": "Greenhouse effect",
                "name_zh": "温室效应",
                "topics": [
                    ("B.2.1", "Energy balance and albedo", "能量收支与反照率"),
                    ("B.2.2", "Emissivity and black-body radiation", "发射率与黑体辐射"),
                ],
            },
            {
                "id": "B.3",
                "name": "Gas laws",
                "name_zh": "气体定律",
                "topics": [
                    ("B.3.1", "Ideal gas law", "理想气体状态方程"),
                    ("B.3.2", "Kinetic theory of gases", "气体动理论"),
                ],
            },
            {
                "id": "B.4",
                "name": "Thermodynamics",
                "name_zh": "热力学",
                "topics": [
                    ("B.4.1", "First law and thermodynamic processes", "热力学第一定律与过程"),
                    ("B.4.2", "Entropy and the second law", "熵与热力学第二定律"),
                ],
            },
            {
                "id": "B.5",
                "name": "Current and circuits",
                "name_zh": "电流与电路",
                "topics": [
                    ("B.5.1", "Charge, current and drift velocity", "电荷、电流与漂移速度"),
                    ("B.5.2", "Resistance and resistivity", "电阻与电阻率"),
                    ("B.5.3", "Series, parallel circuits and Kirchhoff's laws", "串并联电路与基尔霍夫定律"),
                    ("B.5.4", "EMF, internal resistance and power", "电动势、内阻与功率"),
                    ("B.5.5", "Capacitance and capacitor circuits", "电容与电容电路"),
                ],
            },
        ],
    },
    {
        "id": "C",
        "name": "Wave behaviour",
        "name_zh": "波的行为",
        "color": "#6d28d9",
        "sections": [
            {
                "id": "C.1",
                "name": "Simple harmonic motion",
                "name_zh": "简谐运动",
                "topics": [
                    ("C.1.1", "SHM kinematics and energy", "简谐运动运动学与能量"),
                    ("C.1.2", "Damping and resonance", "阻尼与共振"),
                ],
            },
            {
                "id": "C.2",
                "name": "Wave model",
                "name_zh": "波模型",
                "topics": [
                    ("C.2.1", "Wave properties and the wave equation", "波的性质与波方程"),
                    ("C.2.2", "Wave graphs, phase and path difference", "波形图、相位与波程差"),
                ],
            },
            {
                "id": "C.3",
                "name": "Wave phenomena",
                "name_zh": "波的现象",
                "topics": [
                    ("C.3.1", "Superposition and interference", "叠加与干涉"),
                    ("C.3.2", "Diffraction and gratings", "衍射与光栅"),
                    ("C.3.3", "Polarisation", "偏振"),
                    ("C.3.4", "Reflection, refraction and lenses", "反射、折射与透镜"),
                ],
            },
            {
                "id": "C.4",
                "name": "Standing waves and resonance",
                "name_zh": "驻波与共振",
                "topics": [
                    ("C.4.1", "Standing waves on strings and in pipes", "弦与管中的驻波"),
                    ("C.4.2", "Harmonics and resonance conditions", "谐波与共振条件"),
                ],
            },
            {
                "id": "C.5",
                "name": "Doppler effect",
                "name_zh": "多普勒效应",
                "topics": [
                    ("C.5.1", "Doppler shift for sound and light", "声与光的多普勒频移"),
                ],
            },
        ],
    },
    {
        "id": "D",
        "name": "Fields",
        "name_zh": "场",
        "color": "#0e7490",
        "sections": [
            {
                "id": "D.1",
                "name": "Gravitational fields",
                "name_zh": "引力场",
                "topics": [
                    ("D.1.1", "Newton's law of gravitation and field strength", "万有引力定律与场强"),
                    ("D.1.2", "Gravitational potential and potential energy", "引力势与势能"),
                    ("D.1.3", "Orbital motion and satellites", "轨道运动与卫星"),
                ],
            },
            {
                "id": "D.2",
                "name": "Electric and magnetic fields",
                "name_zh": "电场与磁场",
                "topics": [
                    ("D.2.1", "Coulomb's law and electric field", "库仑定律与电场"),
                    ("D.2.2", "Electric potential and potential difference", "电势与电势差"),
                    ("D.2.3", "Magnetic fields and forces", "磁场与磁场力"),
                ],
            },
            {
                "id": "D.3",
                "name": "Motion in electromagnetic fields",
                "name_zh": "电磁场中的运动",
                "topics": [
                    ("D.3.1", "Charged particles in magnetic fields", "磁场中的带电粒子"),
                    ("D.3.2", "Crossed fields and velocity selection", "正交场与速度选择"),
                ],
            },
            {
                "id": "D.4",
                "name": "Induction",
                "name_zh": "电磁感应",
                "topics": [
                    ("D.4.1", "Magnetic flux and Faraday's law", "磁通量与法拉第定律"),
                    ("D.4.2", "Lenz's law and motional EMF", "楞次定律与动生电动势"),
                ],
            },
        ],
    },
    {
        "id": "E",
        "name": "Nuclear and quantum physics",
        "name_zh": "核物理与量子物理",
        "color": "#5b21b6",
        "sections": [
            {
                "id": "E.1",
                "name": "Structure of the atom",
                "name_zh": "原子结构",
                "topics": [
                    ("E.1.1", "Atomic models and spectra", "原子模型与光谱"),
                    ("E.1.2", "Nuclear notation and nuclide charts", "核素表示与核素图"),
                ],
            },
            {
                "id": "E.2",
                "name": "Quantum physics",
                "name_zh": "量子物理",
                "topics": [
                    ("E.2.1", "Photoelectric effect and the photon model", "光电效应与光子模型"),
                    ("E.2.2", "Energy levels and line spectra", "能级与线状光谱"),
                    ("E.2.3", "de Broglie wavelength and wave-particle duality", "德布罗意波长与波粒二象性"),
                ],
            },
            {
                "id": "E.3",
                "name": "Radioactive decay",
                "name_zh": "放射性衰变",
                "topics": [
                    ("E.3.1", "Decay law and half-life", "衰变定律与半衰期"),
                    ("E.3.2", "Decay modes and nuclear equations", "衰变方式与核反应方程"),
                ],
            },
            {
                "id": "E.4",
                "name": "Fission",
                "name_zh": "裂变",
                "topics": [
                    ("E.4.1", "Fission and chain reactions", "裂变与链式反应"),
                    ("E.4.2", "Binding energy and mass defect", "结合能与质量亏损"),
                ],
            },
            {
                "id": "E.5",
                "name": "Fusion and stars",
                "name_zh": "聚变与恒星",
                "topics": [
                    ("E.5.1", "Stellar fusion and stellar evolution", "恒星聚变与演化"),
                    ("E.5.2", "Cosmology and redshift", "宇宙学与红移"),
                ],
            },
        ],
    },
]

# ------------------------------------------------ 旧 gap / 旧 topic 到三级的映射
GAP_TO_TOPIC = {
    "kin-graph": "A.1.1",
    "kin-equations": "A.1.2",
    "projectile": "A.1.3",
    "newton-laws": "A.2.1",
    "friction": "A.2.2",
    "momentum": "A.2.3",
    "energy-work": "A.3.1",
    "circular": "A.2.4",
    "units-si": "A.0.1",
    "uncertainty": "A.0.2",
    "sig-figs": "A.0.2",
    "graph-analysis": "A.0.3",
    "ideal-gas-law": "B.3.1",
    "kinetic-theory": "B.3.2",
    "specific-heat-latent": "B.1.1",
    "thermal-transfer": "B.1.2",
    "wave-basics": "C.2.1",
    "shm": "C.1.1",
    "superposition-interference": "C.3.1",
    "standing-waves": "C.4.1",
    "doppler": "C.5.1",
    "polarization": "C.3.3",
    "diffraction-grating": "C.3.2",
    "circuit-analysis": "B.5.3",
    "resistance-resistivity": "B.5.2",
    "emf-internal-resistance": "B.5.4",
    "capacitance": "B.5.5",
    "electric-field": "D.2.1",
    "gravitational-field": "D.1.1",
    "orbital-motion": "D.1.3",
    "photoelectric-effect": "E.2.1",
    "energy-levels": "E.2.2",
    "radioactive-decay": "E.3.1",
    "nuclear-energy": "E.4.2",
    "particles": "E.1.2",
    "energy-sources": "B.2.1",
    "power-efficiency": "A.3.1",
}

# 旧 topic 的默认落点（当某题没有 covers 时兜底）
TOPIC_DEFAULT = {
    "measurement": "A.0.2",
    "mechanics": "A.1.2",
    "thermal": "B.1.1",
    "waves": "C.2.1",
    "electricity": "B.5.3",
    "fields": "D.1.1",
    "modern": "E.1.1",
    "energy": "B.1.2",
    "relativity": "A.5.1",
    "engineering": "A.4.1",
    "imaging": "C.3.4",
    "astrophysics": "E.5.1",
}


def build_tree():
    chapters = []
    for ch in CHAPTERS:
        secs = []
        for sec in ch["sections"]:
            secs.append(
                {
                    "id": sec["id"],
                    "name": sec["name"],
                    "name_zh": sec["name_zh"],
                    "topics": [
                        {"id": t[0], "name": t[1], "name_zh": t[2]}
                        for t in sec["topics"]
                    ],
                }
            )
        chapters.append(
            {
                "id": ch["id"],
                "name": ch["name"],
                "name_zh": ch["name_zh"],
                "color": ch["color"],
                "sections": secs,
            }
        )
    return {
        "version": 1,
        "scheme": "IB DP Physics (2025) — 5 themes / 3 levels",
        "note": "一级主题 → 二级 section → 三级 topic；一道题可属于多个三级 topic。",
        "chapters": chapters,
        "gap_map": GAP_TO_TOPIC,
        "topic_default": TOPIC_DEFAULT,
    }


def index(tree):
    """三级 id 反查 (chapter, section, topic)。"""
    idx = {}
    for ch in tree["chapters"]:
        for sec in ch["sections"]:
            for t in sec["topics"]:
                idx[t["id"]] = (ch["id"], sec["id"], t["id"])
    return idx


def main():
    tree = build_tree()
    idx = index(tree)
    with open(os.path.join(DATA, "taxonomy3.json"), "w", encoding="utf-8") as f:
        json.dump(tree, f, ensure_ascii=False, indent=2)

    qpath = os.path.join(DATA, "questions.json")
    raw = json.load(open(qpath, encoding="utf-8"))
    questions = raw["questions"] if isinstance(raw, dict) else raw

    multi = 0
    unresolved = []
    for q in questions:
        topics = []
        for gap in q.get("covers") or []:
            tid = GAP_TO_TOPIC.get(gap)
            if tid and tid not in topics:
                topics.append(tid)
        if not topics:
            tid = TOPIC_DEFAULT.get(q.get("topic"))
            if tid:
                topics.append(tid)
            else:
                unresolved.append(q["id"])
        # 大题的 paths 就是本题涉及的各个三级知识点
        q["paths"] = topics
        q["chapters"] = sorted({idx[t][0] for t in topics if t in idx})
        q["sections"] = sorted({idx[t][1] for t in topics if t in idx})
        if len(topics) > 1:
            multi += 1

    with open(qpath, "w", encoding="utf-8") as f:
        json.dump(raw, f, ensure_ascii=False, indent=2)

    # ---------------------------------------------------------------- 统计
    from collections import Counter

    ch_counts = Counter()
    sec_counts = Counter()
    topic_counts = Counter()
    for q in questions:
        for t in q["chapters"]:
            ch_counts[t] += 1
        for s in q["sections"]:
            sec_counts[s] += 1
        for p in q["paths"]:
            topic_counts[p] += 1

    print("题库总数:", len(questions))
    print("多归属题（涉及 2 个以上三级知识点）:", multi)
    print("未归类:", unresolved)
    print("\n一级主题分布:")
    for ch in tree["chapters"]:
        print("  %s %-38s %3d 题" % (ch["id"], ch["name"], ch_counts.get(ch["id"], 0)))
    print("\n二级 section 分布:")
    for ch in tree["chapters"]:
        for sec in ch["sections"]:
            print("  %-6s %-44s %3d" % (sec["id"], sec["name"], sec_counts.get(sec["id"], 0)))
    print("\n三级 topic 覆盖数（有题的）:", len(topic_counts), "/ 总数", len(idx))
    empty = [t for t in idx if t not in topic_counts]
    print("暂时没有题目的三级知识点:", ", ".join(sorted(empty)))


if __name__ == "__main__":
    main()
