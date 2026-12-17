# IB Physics HL 习题库（PDF → 网页题库）

把 IB Physics HL 的 PDF 试卷，整理成一个**可以离线打开、每题一页、公式用 LaTeX 排版、按难度和知识点筛选**的静态网站。

目前已把 **31 套卷、608 道题** 收进题库（2019–2025 年，含 2025 新纲 Paper 1A / 1B）：

- **选择题 421 道**：2023 年 5 月/11 月 Paper 1、2022 年 11 月、2024 年 5 月 TZ1/TZ2、2024 年 11 月，以及 2025 新纲 Paper 1A（2025 年 5 月 TZ1/TZ2/TZ3、2025 年 11 月 TZ1/TZ3）——全部是 LaTeX 文字题，带选项级诊断；
- **结构化简答 187 道**：2019 年 11 月 P2（11）/ P3（17）、2022 年 11 月 P2（10）、2024 年 5 月 P2 TZ1/TZ2（11 + 10）、2024 年 11 月 P2/P3（11 + 21）、2024 年 5 月 P3 TZ1/TZ2（20 + 21）、2025 年 5 月 Paper 1B（TZ1/TZ2/TZ3，3+2+2）、2025 年 11 月 Paper 1B（TZ1/TZ3，3+2）、2025 年 5 月 P2（TZ1/TZ2/TZ3，9+8+8）、2025 年 11 月 P2（TZ1/TZ3，8+10）——整题保留原卷页面图 + 官方评分细则页面图（mark scheme），不进选择题引擎。

> ⚠️ 仅收录「数字版」PDF；2026 年 5 月/11 月那批扫描件（带手写笔迹）尚未数字化处理，见 README 末尾「已知缺口」。
> 再换一套卷子只要重复「提取 → 转录 → 构建」三步，网站会自动生成全部页面。

- 站点入口：`dist/index.html`（双击即可打开，无需服务器、无需联网）
- 制作方法（推荐先读）：[`docs/题库制作方案.md`](docs/题库制作方案.md)
- 数据文件：`data/questions.json`（题目）、`data/taxonomy.json`（知识点与难度定义）

---

## 一、马上看效果

```powershell
# 直接双击也能看（file:// 协议下 KaTeX 字体同样可用）
start dist\index.html
```

想在手机上或其他电脑上访问，起一个本地服务器：

```powershell
python tools\build_site.py --serve --port 8123
# 浏览器打开 http://127.0.0.1:8123/
```

或者双击 `预览站点.cmd`（会自动构建并起服务）。

---

## 二、目录结构

```
questionbank/
├─ data/
│  ├─ questions.json       # 题库数据（唯一需要人工维护的“内容源”）
│  ├─ taxonomy.json        # 知识点、难度档定义、考点(gaps)、试卷登记
│  ├─ batches/             # 分卷/分批的题目片段，合并成 questions.json
│  └─ figures/             # 插图、原卷页面图、评分细则图（PNG）
├─ src/
│  ├─ assets/style.css     # 站点样式
│  ├─ assets/app.js        # 筛选、答题、键盘、localStorage 记忆
│  ├─ assets/quiz.js       # 自适应测验引擎
│  └─ vendor/katex/        # KaTeX 0.16.22（离线渲染公式，约 2 MB）
├─ tools/
│  ├─ extract_paper.py     # ① P1：PDF → 每题截图 + 插图 + 草稿 JSON
│  ├─ extract_structured.py# ① P2/P3：PDF → 题目页面图 + 评分细则页面图
│  ├─ parse_markscheme.py  # ② markscheme → 答案表
│  ├─ fix_figures.py       # ② 补裁自动识别漏掉的插图
│  ├─ prep_p1_assets.py    # ② P1：批量导出每题文字 + 选项区图 + 插图（转录前准备）
│  ├─ build_structured.py  # ② P2/P3 草稿 + 标签 → 批次 JSON
│  ├─ merge_questions.py   # ③ 合并 data/batches/*.json → questions.json
│  ├─ build_site.py        # ④ 数据 + 模板 → dist/ 静态网站
│  ├─ build_publish.py     # ④ dist/ → publish/（GitHub Pages 发布目录：+.nojekyll +404.html）
│  ├─ audit_data.py        # ⑤ 数据层体检：失图/公式上标丢失/选项/文件缺失（--strict 可当 CI 门禁）
│  ├─ apply_official_keys.py # ⑥ 用官方答案表覆盖/校验批次里的 answer（2024–2025 批次）
│  ├─ rebuild_learning.py  # ⑥ 给新题补 paths 并重建 learning.json（Recall Ladder 学习索引）
│  ├─ crop_options.py      # ② 把选项区裁成 options_image（图像选项题）
│  ├─ serve.py             # 本地预览服务器（禁用缓存，改了文件刷新即可见）
│  ├─ audit_site.js        # ⑤ 浏览器层体检：全部页面逐页查 KaTeX 报错、失图、残留 $（608 题约 10 分钟）
│  ├─ check_site.js        # ⑤ 无头 Chrome 自检（筛选/答题/公式/图片）
│  ├─ check_quiz.js        # ⑤ 自适应测验四条路径自检
│  └─ shot.js              # 截图工具（调 Chrome DevTools Protocol）
├─ 发布到GitHub.ps1        # 一键：打包 publish/ → git 提交 → 推送到 GitHub
├─ docs/发布到GitHub-Pages.md  # 发布步骤、三种方式、常见问题、版权提醒
├─ draft/p1-2019n2/        # 提取出来的原图与草稿（中间产物，可删）
├─ draft/p2-2019n2/        # 结构化大题的页面图与草稿
├─ draft/p3-2019n2/
├─ _shots/                 # 自检截图
├─ publish/                # 发布产物（= dist/ + .nojekyll + 404.html + README），推送给 GitHub 的就是它
└─ dist/                   # 本地构建产物，可直接双击 index.html 离线看
```

**内容只在 `data/` 里改，永远不要手改 `dist/`**——那是生成出来的，下次构建会被覆盖。

---

## 三、常用命令

```powershell
$py = "C:\Users\Jie\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONUTF8 = "1"      # 不设的话，Windows 控制台打印中文会报 UnicodeEncodeError

# 拆卷：每道题一张 PNG + 每张插图一张 PNG + draft.json
& $py tools\extract_paper.py "..\..\All\Physics_paper_1__TZ1_HL2023N.pdf" --out draft\p1-2023n --zoom 2.6

# 解析答案表
& $py tools\parse_markscheme.py "..\..\HL\2023-10\Physics_paper_1__TZ1_HL_markscheme.pdf" --out draft\p1-2023n\answers.json

# Paper 2 / Paper 3：拆成"题目页面图 + 评分细则页面图"
& $py tools\extract_structured.py --paper "..\..\HL\2019-11\Physics_paper_2__HL.pdf" `
    --ms "..\..\HL\2019-11\Physics_paper_2__HL_markscheme.pdf" `
    --session p2-2019n2 --label "Paper 2 (HL)" --out draft\p2-2019n2

# 把结构化题的草稿 + 标签生成批次文件（--session 指定某套卷），然后合并所有批次
& $py tools\build_structured.py                       # 默认：2019 的 P2 + P3
& $py tools\build_structured.py --session p2-2022n2 --paper "Paper 2 (HL)" `
    --tags structured_tags_2022n2.json --out structured_2022n2.json
& $py tools\merge_questions.py

# P1 转录前的准备：每题文字 + 选项区图 + 插图，统一拷进 data/figures
& $py tools\prep_p1_assets.py --draft draft\p1-2022n --session p1-2022n

# 补裁自动识别漏掉的插图（按题号）
& $py tools\fix_figures.py --draft draft\p1-2019n2 --session p1-2019n2 --nums 2,5,11,13,15,16

# 数据层体检（0 个错误才继续；Unicode 风格提示可忽略）
& $py tools\audit_data.py --strict

# 构建网站（含数据校验，有问题会直接报错并指出是哪个 id）
& $py tools\build_site.py

# 浏览器层体检：需要先起服务 + 无头 Chrome（141 个页面约 3 分钟）
& node tools\audit_site.js "http://127.0.0.1:8123"

# 构建 + 本地预览
& $py tools\build_site.py --serve --port 8123

# 打包成 GitHub Pages 发布目录（产物在 publish/）
& $py tools\build_publish.py

# 打包 + 提交 + 推送（首次会提示装 Git；参数填你的仓库地址）
.\发布到GitHub.ps1 -RepoUrl "https://github.com/<用户名>/<仓库名>.git"
```

---

## 四、题目数据格式（`data/questions.json`）

顶层是 `{"version": ..., "source": ..., "questions": [...]}`，每道题：

| 字段 | 说明 |
| --- | --- |
| `id` | 唯一标识，建议 `p1-2023n-q08`（卷别-题号），会变成 `q/p1-2023n-q08.html` |
| `source` | `{session, paper, question, page, marks}`，`session` 是 `taxonomy.json` 里登记的试卷键 |
| `topic` | 知识点 id，必须是 `taxonomy.json` 里存在的（如 `mechanics`、`thermal`） |
| `subtopic` | 更细的考点，显示在题目页上 |
| `syllabus` | IB 大纲编号，如 `"2.3"`，方便按大纲检索 |
| `difficulty` | 1–5 的整数，含义见下表 |
| `type` | `"mcq"`（选择题）或 `"structured"`（P2/P3 大题，用原卷页面图呈现） |
| `stem` | 题干，公式用 `$...$` |
| `figure` | 可选，`{src, alt, caption}`；`src` 指向 `data/figures/` 里的文件名 |
| `options` | `{"A": "...", "B": "...", "C": "...", "D": "..."}`，公式同样用 `$...$` |
| `answer` | `"A"`–`"D"` |
| `explanation` | 解析，中文讲解 + LaTeX 公式 |
| `tags` | 考点标签数组，会参与关键词搜索 |
| `covers` | 本题考查的考点 id 数组（`taxonomy.json` 的 `gaps`），自适应测验用它定位薄弱点 |
| `diagnostics` | `{选项: {gap, why}}`，每个错误选项对应"选错说明缺什么"，答错时展示 |
| `option_mode` | 可选，`"image"` 表示四个选项本身就是一张图（如四个图像/四种电路图） |
| `options_image` | `option_mode="image"` 时使用，`{src, alt, caption}` |

`type: "structured"` 的大题额外字段：

| 字段 | 说明 |
| --- | --- |
| `summary` | 一句话中文概述（卡片与题目页顶部展示，替代长题干） |
| `pages` | 原卷页面图数组 `[{src}]`，一题常常跨 2–4 页 |
| `ms_pages` | 官方评分细则页面图数组 `[{src}]`，点"显示评分细则"才展开 |
| `parts` | `[{label, marks}]`，如 `(a) 2 分`，用于显示小问分值 |
| `option` | P3 的 Option 区块（`A`/`B`/`C`/`D`），显示为徽章 |

难度档定义（`taxonomy.json` 里也有一份，改一处即可全局生效）：

| 档 | 含义 | 典型特征 |
| --- | --- | --- |
| 1 | 基本知识点 | 直接考定义、单位、量纲、图像读数 |
| 2 | 单一公式应用 | 一步套公式，或一次比例换算 |
| 3 | 两步推理 | 需要先求中间量，或图像 + 公式结合 |
| 4 | 多步综合 | 多个关系式联立，或需要构造/消元 |
| 5 | 综合压轴 | Paper 1 极少见，多见于 Paper 2/3 的最后一问 |

---

## 五、扩充到整套题库

1. 把新卷子拆开：`extract_paper.py` → `draft/<卷别>/`
2. 在 `taxonomy.json` 的 `sessions` 里登记这套卷子（`label` 会显示在页面上）
3. 在 `draft/<卷别>/answers.json` 里核对答案（`parse_markscheme.py` 自动出表）
4. 按 `docs/题库制作方案.md` 的第 4 步转录题干/选项/解析，追加进 `data/questions.json`
5. `build_site.py` → 首页、筛选计数、上一题/下一题全部自动更新

数据校验会在构建时报出：重复 id、未知知识点、难度越界、答案不在选项里、插图文件缺失、字段为空。

---

## 六、技术选型与原因

- **PyMuPDF 渲染截题**：试卷是数字排版，图形全是矢量（一份 Paper 1 有两千多个 drawing），
  直接抽文字会把分式、根号打散成多行，公式符号还会变成私有区乱码；
  但**按坐标裁剪渲染成图**就完全保真，而且 `annots=False` 能顺手去掉学生的手写批注。
- **公式人工/AI 转录成 LaTeX，而不是自动识别**：文本层没有可靠的数学结构，自动转换准确率不足以直接上线；
  截图当"底稿"、转录后逐题校对，才能保证公式不出错。
- **静态站 + KaTeX 离线**：没有后端、没有数据库，拷走 `dist/` 就能用；
  公式在浏览器端排版，字体本地打包，断网也能显示。
- **不引入构建框架**：94 道题到 1400 道题，一个 300 行的 Python 生成脚本足够，
  维护成本远低于 Astro/Next 这类方案。

---

## 七、自适应测验（按错题自动出题）

除了"翻题库"，站点还带一个自适应测验页 [dist/quiz.html](dist/quiz.html)：选一个知识点，它按下面的阶梯出题，最后给薄弱点报告。

| 阶段 | 出题 | 全部答对 | 有错 |
| --- | --- | --- | --- |
| 第 1 阶段 | 难度 3 × 3 题 | → 第 2 阶段 | → 补基础（难度 2 × 4 题） |
| 第 2 阶段 | 难度 4 × 2 题 | → 第 3 阶段 | → 巩固（难度 3 × 3 题，按错题考点） |
| 第 3 阶段 | 难度 5 × 1 题 | → 报告：完全掌握 | → 报告：接近掌握 |
| 补基础 | 难度 2 × 4 题 | → 报告：基础已补上 | → 回归基础（难度 1 × 5 题） |
| 回归基础 | 难度 1 × 5 题 | → 报告：基础已补上 | → 报告：需要系统复习 |

两个设计要点：

1. **错题要能定位考点**：每题除 `covers: [考点]` 外，还有 `diagnostics: {选项: {gap, why}}`——写清"选了 B 说明缺什么"。测验按错选项推断薄弱点，再按薄弱点选题。
2. **每个难度都要有存货**：跑通一轮至少需要 D1 ≥ 5、D2 ≥ 4、D3 ≥ 3、D4 ≥ 2、D5 ≥ 1（共 15 题）。2024–2025 新卷加入后**力学**有 78 道选择题（D1 10 / D2 41 / D3 23 / D4 3 / D5 1），是当前唯一可完整跑通的知识点；其它知识点在开始页显示为灰色并提示每题缺口（如热学只缺 D4/D5），补齐后自动开放。

相关文件：

- `src/assets/quiz.js`：状态机与出题逻辑（无框架，纯 JS）
- `tools/check_quiz.js`：无头 Chrome 自检，跑通"全对 / 首轮错 / 难度 4 错 / 全错"四条路径
- `data/batches/*.json` + `tools/merge_questions.py`：分批录入与合并（新增题目不必手改 `questions.json`）

## 八、发布到 GitHub Pages（变成真正的网站）

想挂到 `https://<用户名>.github.io/<仓库名>/`，让手机、平板、教室电脑都能直接打开：

```powershell
# 1) 打包出 publish/（网站产物 + .nojekyll + 404.html + README）
python tools\build_publish.py

# 2) 建好 GitHub 空仓库后，一条命令提交并推送（也可以直接双击 发布到GitHub.ps1）
.\发布到GitHub.ps1 -RepoUrl "https://github.com/<用户名>/<仓库名>.git"
```

然后在仓库 **Settings → Pages** 里选 `Deploy from a branch` → `main` / `/ (root)`，等 1–2 分钟即可。

要点：

- **`publish/` 才是网站**：`dist/` 是本地构建产物，`publish/` 额外带 `.nojekyll`（禁 Jekyll）和子路径安全的 `404.html`。
- **子路径已验证**：把 `publish/` 放在 `http://127.0.0.1:8124/qb/` 下跑过完整浏览器体检，141 页 0 问题，说明换成 GitHub 的 `/<仓库名>/` 子路径也不会坏。
- **没有 Git 也能发**：网页拖拽上传 633 个文件即可，步骤见文档。
- **进阶（自动构建）**：源码进仓库 + GitHub Actions，示例 workflow 在同一份文档里。

完整步骤、常见问题、自定义域名见 [`docs/发布到GitHub-Pages.md`](docs/发布到GitHub-Pages.md)。

> ⚠️ 公开部署 = 对全世界公开传播 IB 官方试题。免费账号的 Pages 不支持私有仓库，
> 请先看清文档里的「版权提醒」，再决定是否公开。

## 九、版权

题目与图像版权归 International Baccalaureate Organization 所有。
本仓库仅供**个人教学、校内练习**使用，请勿公开传播或商用。

## 九、学习路径（Recall Ladder）

把"做题 → 诊断 → 针对练习 → 间隔复习 → 书面反馈"串成一条闭环，页面入口 `dist/learn.html`（首页 hero 的「开始学习路径」）。

**三级分类**：一级 5 个主题（A 空间时间与运动 / B 物质的粒子性 / C 波的行为 / D 场 / E 核物理与量子物理），二级 section，三级 topic。一道题可同时属于多个三级点（`paths` 字段，最多 3 个）。

**一题一档判定**：
- 只考本知识点，从难度 3 开始：3 题诊断 → 全对升到难度 4（2 题）→ 全对升到难度 5（1 题）→ 通关。
- 任一层出错：用错选项对应的 `diagnostics.gap` 定位薄弱点，降到难度 2 出 4 题；仍错再降到难度 1 出 5 题。
- 每答错一题立即显示"诊断：某考点 — 为什么会错"。

**间隔重复**：通过后按 1 → 3 → 7 → 16 → 35 天排下一次复习（等级越高间隔越长），答错回退到 1 天；首页顶部列出"今天该复习"的知识点。

**书面反馈**：结论（完全掌握/接近掌握/需补漏）、分难度正确率表、逐条薄弱考点 + 建议、用时异常提示（20 秒内速错 / 90 秒以上卡壳）、下次复习日期。

**数据与脚本**：
- `data/taxonomy3.json`：五主题三级树 + 旧 gap→三级 映射
- `data/learning.json`：三级点 → 各难度可用题目（供诊断选题）
- `tools/migrate_taxonomy3.py`、`tools/refine_taxonomy3.py`：生成上面两个文件（含关键词规则补归属）
- 验收：`node tools\check_learn.js http://127.0.0.1:8000 pass _shots\learn-pass.png`（另有 `fail` 模式走降档补漏路径）

### 每题计时器与用时分析

- **题目页**：题干下方有一条计时条（`本题用时 0:03 · 建议 ≤ 2:00`），作答或展开答案时自动停表，并给出判定：
  - `快于建议用时`（≤ 建议的 90%）、`接近建议用时`、`超出建议用时 34%`；
  - 同题多次作答会显示**历次平均**（最近 20 次），可与自己的平均对比；
  - 超时后计时条变红并提示"已超出建议用时，注意节奏"；带「重新计时」按钮可重做。
- **建议用时怎么定**：选择题按难度 `D1 45s / D2 75s / D3 2:00 / D4 2:40 / D5 3:30`；结构化大题按 IB 阅卷习惯「1 分 ≈ 1 分钟」，至少 2 分钟。
- **学习路径（Recall Ladder）**：每题卡上实时显示 `本题用时 X:XX / 建议 ≤ Y`，超时标红；训练报告的「用时分析」会列出逐题用时、建议上限与判定，并把**偏慢的考点**汇总成"需要加练"清单。
- 数据存在浏览器 `localStorage`：`qb.times.v1`（题目 → 最近 20 次用时秒数），题目页与学习路径共用同一份记录。

---

## 十、2024–2025 卷扩充记录（608 题）

2026-12 把 `All\` 与 `HL\` 里的 2024–2025 数字版 PDF 全部入库（新增 **469 题**：选择题 320 + 结构化 149）。数据来源与处理方式与早期卷不同：

| 卷别 | 文件 | 类型 | 题数 |
| --- | --- | --- | --- |
| 2024 年 5 月 P1 TZ1/TZ2、2024 年 11 月 P1 | `All\HL202405(1)-TZ1.pdf` 等 | 选择题（文字） | 40 × 3 = 120 |
| 2025 年 5 月 P1A TZ1/TZ2/TZ3、2025 年 11 月 P1A TZ1/TZ3 | `All\HL202505(1A)-TZ*.pdf`、`HL202511(1A)-TZ*.pdf` | 选择题（新纲 1A，文字） | 40 × 5 = 200 |
| 2024 年 5 月 P2 TZ1/TZ2、P3 TZ1/TZ2；2024 年 11 月 P2/P3 | `HL202405(2)/(3)-*.pdf`、`HL202411(2)/(3).pdf` | 结构化（页面图 + 官方 MS 图） | 11+10+20+21+11+21 = 94 |
| 2025 年 5 月 P2 TZ1/TZ2/TZ3；2025 年 11 月 P2 TZ1/TZ3 | `HL202505(2)-TZ*.pdf`、`HL202511(2)-TZ*.pdf` | 结构化 | 9+8+8+8+10 = 43 |
| 2025 年 5 月/11 月 Paper 1B | `HL202505(1B)-TZ*.pdf`、`HL202511(1B)-TZ*.pdf` | 结构化（全必答，每卷 2–3 题） | 3+2+2+3+2 = 12 |

处理要点（与旧卷不同，后续再加卷请照此办理）：

1. **官方答案**：这批 PDF 没有本地 markscheme，答案来自 **ibdocs.re 官方 mark scheme**（`tools/_tmp/keys.json` 缓存；`apply_official_keys.py` 按题号写入 `answer` 并在 `answer_source` 标 `official`；缺 key 时用独立推导并标 `derived`，本题库仅 `p1a-2025m-tz2-q33` 一题为 derived）。
2. **图形题/图像选项**：2024–2025 卷大量题目的图无法可靠自动裁切，转录时统一用**整题页面截图**（`<session>-qNN-full.png`）作图；选项本身是图的题设 `option_mode:"image"` + `options_image`（A–D 选项区截图或整题截图）。旧卷的自动抠图（`extract_paper.py` 的 `-fig*`）在这些卷上常有缺标注、错位问题，不采用。
3. **结构化题（P2/P3/P1B）**：沿用「整题页面图 + 官方评分细则页面图」方案，`build_structured.py --session ... --paper ... --tags ...` 生成；`tags` 为中文关键词（早期批次为英文 slug，`tags` 仅作检索，不做逻辑）。
4. **学习路径索引**：新选择题没有 `paths`，需运行 `& $py tools\rebuild_learning.py`（按 `covers` 映射三级知识点，并补 `taxonomy3.json` 的 `gap_map`：新增 10 个 gap → `relativity-frames/relativity-energy → A.5.x`、`eng-thermo → B.4.1`、`eng-fluids → A.3.2`、`eng-rotation → A.4.2`、`imaging-* → C.3.4`、`astro-stars/astro-cosmology → E.5.1/E.5.2`）。重建后学习路径覆盖 421 道选择题。
5. **数据层体检**：`audit_data.py --strict` 发现并修复 3 处「上标丢失」（`9.4 × 106`、`2.0 × 108 km`、`2.0 × 1030 kg` 等），现为 0 error。`audit_site.js` 已排除 P2/P3/P1B 结构化页的「无选项按钮」误报。

### 已知缺口

- **2026 年扫描件未入库**：`HL\2026-05`、`HL\2026-11` 的 11 份 PDF（`HL202605(1A)/(1B)/(2)/(3)`、`HL202611(1A)/(1B)/(2)/(3)` 等）是学生扫描/拍照版（带手写笔迹、倾斜、部分页缺），无数字文本，当前流水线不适用；若要做，需要先 OCR + 人工校对，或等官方数字版。
- 2025 新纲 1A 全必答（无 Option 选做），旧 `relativity/engineering/imaging/astrophysics` 主题标签沿用旧纲习惯归类（如转动 → engineering/B.1），只影响筛选与学习路径，不影响题面。
- 题库的 `covers`/`diagnostics` 由转录模型生成后经独立推导复核；官方答案与推导一致，但个别解释文字（diagnostics.why）可能存在表述差异。

---

## 十一、考情分析（2019–2025）

基于本库 31 套卷、608 道真题的结构化统计，分析 2019–2025 年 IB Physics HL 的出题变化、趋势与 2026–2027 预测：

- 文档：[`docs/IB物理出题趋势分析2019-2025.md`](docs/IB物理出题趋势分析2019-2025.md)
- 核心结论：2025 新纲三卷制（P1A/P1B/P2）取代旧 P1/P2/P3；Option 内容并入核心（P1A 12%、P2 23%），影像退出；P2 题量 10.7→8.6、题均分 8.4→10.5、D4–5 72%；`show that` 33%→51%（P2 31%→58%）；P1B 承担实验/数据（20 分，每卷必有 1 道不确定度+图题）。

---

## 十二、GitHub 仓库

| 仓库 | 内容 | 可见性 |
| --- | --- | --- |
| [`gujiee/ib-physics-hl`](https://github.com/gujiee/ib-physics-hl) | 构建好的网页题库（`publish/` 内容），GitHub Pages 站点：https://gujiee.github.io/ib-physics-hl/ | 公开 |
| [`gujiee/ib-physics-question-bank`](https://github.com/gujiee/ib-physics-question-bank) | 本目录的**题库源文件**：608 题数据、插图、转录批次、生成脚本、前端源码、文档 | 私有 |

- 本目录 `.gitignore` 排除了可再生的 `dist/`、`publish/`、`_shots/`、`_tmp/`、`.tools/`；`data/`、`draft/`、`src/`、`tools/`、`docs/` 全部入库。
- 更新题库后推送源仓库：

```powershell
cd questionbank
git add -A
git commit -m "新增 2026 年卷"
git push
```

- 更新网站（先重建再推站点仓库）：

```powershell
python tools\build_publish.py
.\发布到GitHub.ps1
```
