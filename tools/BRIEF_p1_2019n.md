# 任务：把 2019 年 11 月 IB Physics HL Paper 1 的选择题转录成题库 JSON

这是一套**数字排版**的真题 PDF（不是扫描件）。已经帮你准备好了每道题的渲染图、原始文本、插图，
你只需要**看图 + 读文本 → 写成 JSON**。不要修改除自己输出文件之外的任何文件。

## 你可以用的素材（都在 `D:\Education\IB Studio\Physic\Test paper\HL test\questionbank\` 下）

| 用途 | 路径 |
| --- | --- |
| 整题渲染图（2.6 倍，最清楚） | `draft\p1-2019n2\qNN.png`（NN 为两位题号，如 q07.png） |
| 选项区域渲染图（A. 到题目末尾） | `data\figures\p1-2019n2-qNN-options.png` |
| PDF 文本层（公式会乱，仅用于核对英文措辞） | `draft\p1-2019n2\raw\qNN.txt` |
| 题目插图（已裁好，可直接引用） | `data\figures\p1-2019n2-qNN-figK.png` |
| 官方答案 | `draft\p1-2019n2\answers.json`（`{"1":"D","2":"C",...}`） |

**答案以 answers.json 为准**，不要自己重算答案；但要自己写解析，解析必须能推出这个答案。

## 输出

写一个 JSON 文件（UTF-8，`{"questions": [...]}`），路径见你的任务说明。
只写分配给你的题号。**跳过**已经入库的题号（任务说明里会列出）。

## 每道题的字段

```json
{
  "id": "p1-2019n2-q13",
  "source": {"session": "p1-2019n2", "paper": "Paper 1 (HL)", "question": 13, "page": 8, "marks": 1},
  "topic": "waves",
  "subtopic": "折射率与临界角（中文短语，6–14 字）",
  "syllabus": "4.4",
  "difficulty": 2,
  "type": "mcq",
  "stem": "英文题干，公式用 $...$ 包起来",
  "figure": {"src": "figures/p1-2019n2-q13-fig1.png", "alt": "英文或中文一句话描述", "caption": "可选说明"},
  "option_mode": "text",
  "options": {"A": "...", "B": "...", "C": "...", "D": "..."},
  "answer": "B",
  "explanation": "中文解析，2–4 句，说清为什么选它、其它选项错在哪。",
  "tags": ["refraction", "critical-angle"],
  "covers": ["wave-basics"],
  "diagnostics": {"A": {"gap": "wave-basics", "why": "中文一句话：选 A 说明什么误解"}}
}
```

### 字段规则

- `id`：`p1-2019n2-qNN`（题号两位补零）。
- `source.page`：该题起始页码（见 `raw\qNN.txt` 第一行）。
- `topic`：只能用这 8 个之一：`measurement` `mechanics` `thermal` `waves` `electricity` `fields` `modern` `energy`。
- `stem`：**英文原文照抄**（不要翻译），数学符号改成 LaTeX：
  - 行内公式用 `$...$`；分数用 `\frac{a}{b}`；根号 `\sqrt{2}`；希腊字母 `\mu` `\theta` `\lambda` `\omega` 等；
  - 单位写在公式里：`$4.0\ \mathrm{m\,s^{-1}}$`；数量级：`$3.0\times10^{8}\ \mathrm{m\,s^{-1}}$`；
  - 下标的字母用 `_{}`：`$v_{1}$`、`$E_{k}$`；不要用 Unicode 上下标（²、₀）。
- `figure`：有插图时填 `{"src": "figures/p1-2019n2-qNN-figK.png", "alt": "..."}`，K 从 1 开始按 `raw\qNN.txt` 里的 FIGURES 顺序；没有插图就写 `null`。
- `option_mode`：
  - 选项是**文字/公式** → `"text"`，填 `options`（A–D 四个字符串，允许含 `$...$`）。
  - 选项是**四张图/四个箭头/四条曲线**（无法用文字表达）→ `"image"`，`options` 写 `null`，
    并加 `"options_image": {"src": "figures/p1-2019n2-qNN-options.png", "alt": "四个选项的示意图"}`。
- `answer`：`A`/`B`/`C`/`D`。
- `explanation`：中文，2–4 句。要写出关键公式或判断依据，不要只说"所以选 B"。
- `covers`：1–2 个考点 id，只能从下面列表里选：
  - measurement: `units-si` `uncertainty` `sig-figs` `graph-analysis`
  - mechanics: `kin-equations` `kin-graph` `projectile` `newton-laws` `friction` `momentum` `energy-work` `circular`
  - thermal: `ideal-gas-law` `kinetic-theory` `specific-heat-latent` `thermal-transfer`
  - waves: `wave-basics` `shm` `superposition-interference` `standing-waves` `doppler` `polarization` `diffraction-grating`
  - electricity: `circuit-analysis` `resistance-resistivity` `emf-internal-resistance` `capacitance`
  - fields: `electric-field` `gravitational-field` `orbital-motion`
  - modern: `photoelectric-effect` `energy-levels` `radioactive-decay` `nuclear-energy` `particles`
  - energy: `energy-sources` `power-efficiency`
- `diagnostics`：**力学题**尽量给每个错误选项写一条；其它知识点可以写 `{}`。
  格式 `{"A": {"gap": "<考点id>", "why": "中文一句话：选 A 说明哪种误解"}}`。
- `syllabus`：填 IB 大纲编号（2.1、3.2、4.4、5.3、6.2、7.1、8.2、9.4、10.1、11.2、12.1 之类），不确定就按知识点估一个。
- `difficulty`（1–5）：
  - 1 = 直接背概念/单位，或一步代入；
  - 2 = 单一公式 + 单位换算/读图；
  - 3 = 两步推理（先求中间量再算）；
  - 4 = 多步综合（两个以上公式串联，或要判断图形/表格）；
  - 5 = 该卷最难（P1 里很少，确实综合才给 5）。
  同一套卷里请拉开档次，不要全是 2。

## 排版与措辞要求

1. `stem` 里不要出现题号（如 "13." 不要写进去），也不要把选项文字混进 `stem`。
2. 题干里如果有"the graph shows…"，就把图放进 `figure`，并在 `stem` 保留原话。
3. 选项文字保持原样，包括大小写和斜体变量（变量放 `$...$` 里）。
4. 不要编造原文没有的数据；看不清就看大图 `qNN.png`。

## 自检（提交前必须做）

- JSON 能被 `json.load` 解析（用 `python -c "import json;json.load(open('你的文件',encoding='utf-8'))"` 检查）。
- 每道题的 `answer` 与 `answers.json` 一致。
- `figure` / `options_image` 里的 `src` 去掉 `figures/` 前缀后，文件在 `data\figures\` 下真实存在。
- 题目数量与你分配的数量一致，没有漏题、没有重复 id。
