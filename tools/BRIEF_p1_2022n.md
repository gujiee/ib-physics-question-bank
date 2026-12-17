# Paper 1（2022 年 10 月 N22，HL）转录任务说明

你要把一组 IB Physics HL Paper 1 选择题，从原卷截图转录成结构化 JSON。

## 素材位置（全部在本机）

- 项目根目录：`D:\Education\IB Studio\Physic\Test paper\HL test\questionbank`
- 每题整题截图：`draft/p1-2022n/qNN.png`（NN 为两位数题号，2.6 倍清晰度）
- 每题纯文本：`draft/p1-2022n/raw/qNN.txt`（含题目文本、选项文本；公式字符可能是乱码，**只作参考**）
- 选项区域渲染图：`data/figures/p1-2022n-qNN-options.png`（当四个选项本身是四张图时使用）
- 题目插图：`data/figures/p1-2022n-qNN-figK.png`（已裁好的图，只有部分题有）
- 参考答案：`draft/p1-2022n/answers.json`（题号 → A/B/C/D），**以它为准**

## 转录要求

用 `read_image` 打开 `qNN.png` 看图转录；文本只作辅助，**一切以图为准**。

每题输出一个对象：

```json
{
  "id": "p1-2022n-q02",
  "source": {"session": "p1-2022n", "paper": "Paper 1 (HL)", "question": 2, "page": 3, "marks": 1},
  "topic": "mechanics",
  "subtopic": "中文短语，6–14 字，说清考点",
  "syllabus": "2.1",
  "difficulty": 2,
  "type": "mcq",
  "stem": "题干英文，公式用 $...$",
  "figure": {"src": "figures/p1-2022n-q02-fig1.png", "alt": "中文说明这张图", "caption": ""},
  "option_mode": "text",
  "options": {"A": "...", "B": "...", "C": "...", "D": "..."},
  "answer": "B",
  "explanation": "中文解析，含关键公式与推导，2–5 句",
  "tags": ["关键词1", "关键词2"],
  "covers": ["momentum"],
  "diagnostics": {"A": {"gap": "momentum", "why": "把动量当标量/漏掉方向"},
                  "C": {"gap": "momentum", "why": "..."},
                  "D": {"gap": "momentum", "why": "..."}}
}
```

规则：

1. **没有插图就写 `"figure": null`**；有插图就写 `figures/p1-2022n-qNN-figK.png`（k 从 1 开始，按已有文件枚举）。
2. 四个选项本身是图像（四个小图、四张电路图、四张表）时：`"option_mode": "image"`，`"options": {}`，并写 `"options_image": {"src": "figures/p1-2022n-qNN-options.png", "alt": "四个选项示意图"}`。
3. 公式一律 `$...$`：分数 `\frac{}{}`、根号 `\sqrt{}`、单位用 `\ \mathrm{m\,s^{-1}}`；**禁止 Unicode 上下标与 ×÷°Ω**（用 `\times`、`\div`、`^\circ`、`\Omega`）。
4. `stem` 只是题干，不要把选项混进去；不要以题号开头。
5. `difficulty` 1–5：1=定义/单位/读数，2=一步套公式，3=两步推理，4=多步综合，5=P1 中极少见。
6. `topic` 必须是：measurement / mechanics / thermal / waves / electricity / fields / modern / energy。
7. `covers` 与 `diagnostics.gap` 只能用这些 id：kin-graph, kin-equations, projectile, newton-laws, friction, momentum, energy-work, circular, units-si, uncertainty, sig-figs, graph-analysis, ideal-gas-law, kinetic-theory, specific-heat-latent, thermal-transfer, wave-basics, shm, superposition-interference, standing-waves, doppler, polarization, diffraction-grating, circuit-analysis, resistance-resistivity, emf-internal-resistance, capacitance, electric-field, gravitational-field, orbital-motion, photoelectric-effect, energy-levels, radioactive-decay, nuclear-energy, particles, energy-sources, power-efficiency
8. `diagnostics` 只写给错误选项（3 个），每题都要写；`why` 一句话说明学生为什么会错选。
9. 输出文件：`data/batches/p1_2022n_<slice>.json`，内容 `{"questions": [...]}`，UTF-8 无 BOM，按题号升序。

## 参考答案与插图情况

| 题号 | 答案 | 已有插图文件数 |
| --- | --- | --- |
| 01 | A | 0 |
| 02 | B | 0 |
| 03 | D | 5 |
| 04 | C | 1 |
| 05 | B | 1 |
| 06 | B | 0 |
| 07 | C | 0 |
| 08 | D | 0 |
| 09 | C | 1 |
| 10 | B | 0 |
| 11 | D | 0 |
| 12 | A | 0 |
| 13 | A | 1 |
| 14 | A | 1 |
| 15 | A | 0 |
| 16 | D | 0 |
| 17 | B | 1 |
| 18 | D | 1 |
| 19 | C | 1 |
| 20 | C | 0 |
| 21 | D | 0 |
| 22 | B | 0 |
| 23 | D | 0 |
| 24 | C | 0 |
| 25 | B | 0 |
| 26 | A | 4 |
| 27 | A | 0 |
| 28 | C | 0 |
| 29 | A | 1 |
| 30 | D | 0 |
| 31 | D | 0 |
| 32 | D | 0 |
| 33 | B | 1 |
| 34 | A | 1 |
| 35 | C | 0 |
| 36 | B | 0 |
| 37 | C | 0 |
| 38 | B | 0 |
| 39 | C | 0 |
| 40 | A | 0 |

> 标 `已有插图文件数 = 0` 的题，若题干里出现 "shown"/"diagram"/"graph" 等字样，说明自动裁图漏了；此时仍写 `figure: null`，并在最终回复里列出这些题号（我会统一补裁）。

## 分工

- **A**：题号 2, 3, 4, 7, 9, 10, 11, 12（8 题）→ 写 `data/batches/p1_2022n_a.json`
- **B**：题号 13, 14, 15, 16, 17, 18, 20, 21, 22, 23（10 题）→ 写 `data/batches/p1_2022n_b.json`
- **C**：题号 24, 25, 26, 27, 28, 29, 30, 31, 32, 33（10 题）→ 写 `data/batches/p1_2022n_c.json`
- **D**：题号 34, 35, 36, 37, 38, 39, 40（7 题）→ 写 `data/batches/p1_2022n_d.json`
