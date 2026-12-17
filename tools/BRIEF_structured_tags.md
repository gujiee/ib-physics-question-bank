# 结构化大题打标签说明（Paper 2 / Paper 1B / Paper 3，2024–2025）

## 0. 你的产出
为指定 session 的每道结构化题打标签，写入 `questionbank/data/batches/structured_tags_<批次名>.json`：

```json
{ "items": [
  { "session": "p2-2024m-tz1", "number": 1,
    "topic": "mechanics", "subtopic": "中文小标题（6–14 字）", "syllabus": "2.4",
    "difficulty": 3,
    "summary": "20–40 字中文概述：这道题考什么、要求做什么（会显示在题卡与题目页顶部）",
    "tags": ["动量守恒", "非弹性碰撞"],
    "covers": ["momentum", "energy-work"] }
] }
```
只写这一份 JSON；不要改其它任何文件。

## 1. 素材
- `draft/<session>/draft.json`：`questions[]` 每题有 `number`、`page`、`option`（P3 选做块：A=相对论 B=工程 C=影像 D=天体）、`total_marks`、`parts`（各小问分值与标签）、`stem`（题干开头，含公式可能被拆碎）、`raw_text`。必要时可看已切好的页面图 `data/figures/<session>-qNN-pK.png`（用 read_image 看 1–2 张即可判断考点）。
- 分类表：`data/taxonomy.json`：12 个 `topics`、47 个 `gaps`、难度定义 `difficulty`。
- 已有范例：`data/batches/structured_tags_2022n2.json`、`structured_tags.json`（2019）、`structured_tags_n24.json`。

## 2. 字段规则
- `topic`：从 taxonomy 的 12 个 topic id 中选（measurement, mechanics, thermal, waves, electricity, fields, modern, energy, relativity, engineering, imaging, astrophysics）。P3 的 `option` A/B/C/D 分别对应 relativity / engineering / imaging / astrophysics；Section A（option=null）通常是 measurement 或各章综合，按内容判断。
- `subtopic`：中文 6–14 字，具体到考点（如"冲量-动量定理与平均力"）。
- `syllabus`：IB 大纲小节号（如 2.4、3.2、4.4、5.2、6.2、8.2、9.1、11.1、12.1；Option 用 A.2/B.3/C.2/D.1 或就近主节号），不确定就填主节。
- `difficulty` 1–5：1 基本概念/单步；2 单一公式两步；3 多步推理/多概念；4 多步综合+易错；5 最难（多过程/多原理综合）。参考：分值高（≥10 分）、跨多个概念、需要推导/图像分析的给 4–5；纯读图/单位/简单代入给 1–2。
- `summary`：20–40 字中文概述（必须包含题目的核心对象与所求，如"给出球拍对网球的力-时间图，求离拍速度、平均力、接触距离并画速度图"）。
- `covers`：1–3 个 gap id（必须存在于 taxonomy.json 的 gaps；优先选与考点一致的；P3 选做题用 `relativity-*`、`eng-*`、`imaging-*`、`astro-*` 等 gap）。
- `tags`：2–5 个中文关键词（用于检索/展示）。

## 3. 怎么做
1. 读 `data/taxonomy.json` 的 topics、gaps、difficulty。
2. 读 `draft/<session>/draft.json`，逐题看 `stem`、`total_marks`、`parts`、`option`；拿不准考点的题看对应页面图。
3. 一次性写 JSON（按 number 排序），用 Python 校验：JSON 可解析；items 数 = 该 session 题数；`topic` 合法；`covers` 都在 gaps 里；`difficulty` ∈ {1..5}；每条有 subtopic/summary/tags。
4. 结束消息报告：题数、每题 number→topic→difficulty→subtopic 一行、`covers` 里用了哪些 gap、任何拿不准的题。
