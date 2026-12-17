# MCQ 转录任务说明（2024–2025 新卷，无 mark scheme）

## 0. 你的产出

为指定 session 的 20 道选择题各生成一个题目对象，写入 `questionbank/data/batches/<batch>.json`：

```json
{ "questions": [ ...20 个对象... ], "image_option_questions": [12, 34], "note": "..." }
```

- 只写这一份 JSON（外加把用到的插图复制到 `data/figures/`，见 §3）。**不要改** `questions.json`、`taxonomy.json`、`tools/` 下任何脚本、其它批次文件。
- 写完必须用自带 Python 跑一遍自检（§6）并在结束消息里报告：题数、`needs_review` 题号、图片题号、任何你不确定的答案。

## 1. 项目与素材位置

项目根：`D:\Education\IB Studio\Physic\Test paper\HL test\questionbank`
- 题目截图：`draft/<session>/q01.png … q40.png`（已含题号、题干、全部选项；用 `read_image` 逐张看清再写）。
- 原始文本（仅辅助核对数字/符号，不要直接照抄，原 PDF 的公式被拆碎）：`draft/<session>/draft.json` 的 `questions[i].raw_text`、`pages[i].page`。
- 已有同类批次范例：`data/batches/mech_p1.json`（mcq 结构）、`data/batches/p1_2019n_b.json`。
- 分类表：`data/taxonomy.json`（topic id、gap id、难度定义）。
- Python：`C:\Users\Jie\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe`，运行前设 `$env:PYTHONUTF8="1"`。

**这些卷没有 markscheme。** 每题答案必须由你自己推导、并复核一遍（把四个选项逐一代入检验）。推导出的答案写 `"answer_source": "derived"`；如果图/表让你无法确定选项对应关系，写 `"needs_review": true` 并给出 `"review_note"`（中文，说明疑点），仍要给出你认为最可能的答案。

## 2. 题目对象字段

```json
{
  "id": "p1-2024m-tz1-q01",
  "source": { "session": "p1-2024m-tz1", "paper": "Paper 1 (HL)", "question": 1, "page": 3, "marks": 1 },
  "topic": "mechanics",
  "subtopic": "中文小标题（6–14 字，具体到考点，如“斜面摩擦与匀速平衡”）",
  "syllabus": "2.2",
  "difficulty": 1,
  "type": "mcq",
  "stem": "英文题干，公式用 $...$；不要带题号；不要混入选项",
  "figure": null,
  "option_mode": "text",
  "options": { "A": "...", "B": "...", "C": "...", "D": "..." },
  "answer": "B",
  "answer_source": "derived",
  "explanation": "中文解析：先给思路，再代入/推理，最后指出正确项；错误项为何错也顺带点一句。2–5 句，公式用 $...$。",
  "covers": ["newton-laws"],
  "diagnostics": {
    "A": { "gap": "newton-laws", "why": "选 A 的学生哪里想错了（中文一句，具体）" },
    "C": { "gap": "friction", "why": "..." },
    "D": { "gap": "momentum", "why": "..." }
  }
}
```

字段约定：
- `id` = `<session>-qNN`（两位题号）；`source.session` 用分配给你的 session key，`source.paper` 用 taxonomy 里该 session 的 `paper`（`Paper 1 (HL)` 或 `Paper 1A (HL)`）；`page` 取 `draft.json` 里的 `page`；`marks` 填 1。
- `topic` 必须是 taxonomy 的 12 个 topic id 之一；`syllabus` 填对应大纲小节号（如 2.2、3.1、4.4、5.2、6.2、8.2、9.1、11.1、12.1 等；不确定就填最接近的主节，如 "2"）。
- `difficulty` 1–5：1 = 基本概念/单一公式直接套；2 = 单一公式 + 简单两步；3 = 多步推理/两个概念联动；4 = 多步综合 + 易错分析；5 = 最难（多过程/多原理综合）。
- `covers`：1–2 个 gap id（来自 `taxonomy.json` 的 `gaps`，且 `gaps[id].topic` 应与本题 topic 一致；若确有跨章节，选主考点的 gap 为主）。
- `diagnostics`：**必须给每个错误选项**（3 个）写 `{gap, why}`；`gap` 从 taxonomy 的 gap id 里选最贴近"学生为什么选这个错项"的那个；`why` 要具体（指出错误操作/误用公式/误读条件），不要写"粗心"这类空话。
- 文风：题干/选项保持英文原样（可把换行合成一段）；数学用 LaTeX：单位 `\mathrm{m\,s^{-1}}`、`\mathrm{kg\,m^{-3}}`、温度 `^\circ\mathrm{C}`、下标 `I_0`、分数 `\frac{a}{b}` 或 `\dfrac{a}{b}`；避免 Unicode 上下标（如 10²、m s⁻¹ 一律写成 LaTeX）。
- 表格类题干（如"下列哪项正确"的三行表格）优先用 `$\begin{array}{c|c} ... \end{array}$` 写进 stem；如果表格太复杂/选项是图，用 §3 的 image 模式。

## 3. 图与图片选项

- 题干带图：`extract_paper.py` 已把图裁成 `draft/<session>/qNN-figK.png`。对每题：
  1. `Copy-Item "draft/<session>/qNN-fig1.png" "data/figures/<session>-qNN-fig1.png"`（多张都复制）；
  2. 设 `"figure": { "src": "<session>-qNN-fig1.png", "alt": "中文图注（描述图里有什么轴/标注/受力）", "caption": "可选短标题" }`。多图时用 fig1 作 figure，其余在 alt 里说明。
  - 若 `draft/<session>/` 里没有 `qNN-fig*.png`，但截图里明显有图（说明自动裁图漏了），不要编造：把 `qNN.png` 复制为 `data/figures/<session>-qNN-full.png`，设 `"figure": {"src":"<session>-qNN-full.png","alt":"题干与配图（原卷）"}`，并在 `review_note` 里写"图未自动裁出，暂用整题截图"。
- 选项是图（四个小图/箭头/电路图/表格）：设
  ```json
  "option_mode": "image",
  "options": { "A": "", "B": "", "C": "", "D": "" },
  "options_image": { "src": "<session>-qNN-options.png", "alt": "选项图（A–D）" }
  ```
  并把 `draft/<session>/qNN.png` 复制为 `data/figures/<session>-qNN-options.png`；题号记入批次 JSON 的 `"image_option_questions": [...]`。此时 `options` 仍保留四个空字符串，`answer` 照常给字母。注意：`options` 为空串时自检脚本会跳过"答案在选项里"的检查，这是预期的。

## 4. 逐题流程（务必按此做，20 题约 8–12 步）

1. 先读 `data/taxonomy.json` 的 topics/gaps，记住 gap id 列表。
2. 用 `read_image` 一次看 3–4 张 `qNN.png`（并行调用），边看边记：题干、选项、图、你的答案与理由。
3. 20 题看完后一次性写 JSON（按题号顺序）；写完后微调 covers/diagnostics。
4. 跑自检；修到 0 error；再处理 `needs_review` 标记。

## 5. 常见坑

- 截图里含手写批注/划线的（个别题）：以印刷体为准，忽略手写。
- 选项三行表格（如"水平分量 / 垂直分量"）：用 `\begin{array}` 或逐项写成文字（如 "A. horizontal $T\cos\theta$, vertical $T\sin\theta$"），不要让选项文字错位。
- 单位陷阱（cm、ms、μF、eV）、角度（°rad）、有效数字是常见命题点，解析里点到。
- 不要把选项字母写进 stem；不要把题号写进 stem。
- JSON 里反斜杠要双写（`"$\\frac{1}{2}$"`）；写完必须能被 `json.load` 解析。
- 答案字母要与你 explanation 的结论一致（写完抽 3 题复核）。

## 6. 自检（结束时必须执行并把输出贴进结束消息）

```powershell
$env:PYTHONUTF8="1"; $py="C:\Users\Jie\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py -c @'
import json,glob,os
root=r"D:\Education\IB Studio\Physic\Test paper\HL test\questionbank"
tax=json.load(open(os.path.join(root,"data","taxonomy.json"),encoding="utf-8"))
tops={t["id"] for t in tax["topics"]}; gaps=set(tax["gaps"]); sess=set(tax["sessions"])
batch=json.load(open(r"<你的批次文件>",encoding="utf-8"))
errs=[]; qs=batch["questions"]
for q in qs:
    qid=q["id"]
    if q["topic"] not in tops: errs.append(qid+" topic")
    if not q.get("subtopic"): errs.append(qid+" subtopic")
    if q["difficulty"] not in (1,2,3,4,5): errs.append(qid+" diff")
    if q["source"]["session"] not in sess: errs.append(qid+" session")
    if q.get("answer") not in ("A","B","C","D"): errs.append(qid+" answer")
    if q.get("option_mode")!="image":
        if set((q.get("options") or {}))!=set("ABCD"): errs.append(qid+" options")
        if q.get("answer") not in (q.get("options") or {}): errs.append(qid+" answer-not-in-options")
    for c in q.get("covers",[]):
        if c not in gaps: errs.append(qid+" cover "+c)
    for k in "ABCD":
        if k==q.get("answer"): continue
        d=(q.get("diagnostics") or {}).get(k)
        if not d or d.get("gap") not in gaps or not d.get("why"): errs.append(qid+" diag "+k)
    for key in ("figure",):
        if q.get(key):
            if not os.path.exists(os.path.join(root,"data","figures",q[key]["src"].split("/")[-1])): errs.append(qid+" fig missing")
    if q.get("options_image"):
        if not os.path.exists(os.path.join(root,"data","figures",q["options_image"]["src"].split("/")[-1])): errs.append(qid+" optimg missing")
print("count",len(qs),"errors",errs)
'@
```

自检通过后，结束消息请列出：
1. 题号→答案→难度 一览（紧凑一行一个）；2. `needs_review` 题号及原因；3. `image_option_questions`；4. 复制了哪些图（可略）；5. 任何你觉得可能错或需要人工复核的答案。


## 7. 官方 mark scheme（重要更新，2026-12-17）

24 份官方评分细则已下载到 `questionbank/_tmp/ms/`，其中选择题答案已解析进 `questionbank/_tmp/ms/_keys.json`（结构：`{session: {"1":"B", ...}}`，键为题号字符串）。**题库现在有官方答案，不再靠推导**：

- 你的题目答案必须**以官方 key 为准**：`"answer_source": "official"`，`answer` 填官方字母。
- 每批 agent 的提示里会给出你负责题号段的官方答案串（如 q01–q10 的 10 个字母）。写完逐题核对：`answer` 与官方串必须一致。
- 若你独立推导的答案与官方不同：**以官方为准**，但把你的推导与疑惑写进该题的 `"review_note": "官方 key 为 X；我推导为 Y，原因是……，建议人工复核"`，并在结束消息里单列出来。
- 其余字段（`covers`、`diagnostics`）照旧：`diagnostics` 的 `gap` 要对应"选这个错项的学生缺什么"，`why` 要具体。
- 自检脚本中把 `answer_source` 检查改为：必须等于 `"official"`。

2024-05 已落盘的 5 个批次（tz1 q11–40、tz2 q01–20）答案已全部与官方 key 核对一致，无需改。

各 session 官方答案串（q01→q40，供你按题号段对照）：
```
p1-2024m-tz1: BBDABCDBDBDCCACAADCDAACAABCAAACCCBCDABDB
p1-2024m-tz2: DCAADBABABBDDCDCBCBADCACBABDDCCDCBBCADBA
p1-2024n:     ACDCCAADAADABDCCABCDDBDDBBCCDBCCCBDCBADB
p1a-2025m-tz1: BBACCABBBADCCDBCBBDCCCDBAADACBDACAAAADCD
p1a-2025m-tz2: BCDDDADCCCCDCDDBBAABABCBAAABADAD?BBCACDB   （39 个，缺 1 个：q33 附近待核对原 PDF）
p1a-2025m-tz3: BCCDDDBABAACCDACAABCCBBDBBADDBCCDBCDAADA
p1a-2025n-tz1: BAAADDADDDBDADADBBCCCABCADBCBACCABDCBBDC
p1a-2025n-tz3: ACBCBDBBADDCBACCBAAABCACDACCBDCBBDDDCDAB
```
注：1A/1B 卷里 Engineering / Astrophysics 选做题的难度按考点广度判定；`topic` 从 taxonomy 的 12 个里选（`relativity`、`engineering`、`imaging`、`astrophysics` 也是合法 topic），对应 gaps 已在 taxonomy 中新增。
