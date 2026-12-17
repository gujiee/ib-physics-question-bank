# IB Physics HL 网页题库

纯静态站点（HTML + CSS + JS + KaTeX），不需要服务器和数据库，手机、平板、教室电脑都能直接打开。

> **当前为私有仓库**：GitHub Pages 不向免费账号的私有仓库开放（需公开仓库或 GitHub Pro 才能开启 Pages；其他托管方式见源仓库 [`docs/发布到GitHub-Pages.md`](https://github.com/gujiee/ib-physics-question-bank/blob/main/docs/发布到GitHub-Pages.md)）。
>
> 本地预览：在源仓库 `questionbank/` 中双击 `预览站点.cmd`（或运行 `python tools\serve.py`，默认 http://127.0.0.1:8000）。
>
> 题库源文件（608 题数据、插图、转录批次、脚本、前端源码、文档）在配套私有仓库 `gujiee/ib-physics-question-bank`；本仓库只放构建产物。

## 内容

- **608 道题**，来自 **31 套** IB Physics HL 试卷（2019-11 → 2025-11，含 2024/2025 多时区卷）
  - 选择题 **421 道**（2019–2025 各年 P1 / P1A）：逐题转录为 LaTeX，附逐选项错因诊断
  - 结构化大题 **187 道**（2019–2025 P2 / P3 / P1B）：**原卷页面图 + 官方评分细则（mark scheme）图**，配中文考点小结
- **12 个知识点**（旧纲 8 个核心 + 相对论 / 工程物理 / 医学影像 / 天体物理），难度 1–5 档，可按知识点、难度筛选，关键词搜索
- 每题一个网页，作答后立即判定并展开中文解析；计时器记录每题用时
- `quiz.html`：自适应测验——从难度 3 开始，全对升档（4×2 → 5×1），答错按薄弱考点降档补漏（2×4 → 1×5），最后给出薄弱点报告
- `learn.html`：**Recall Ladder**——三级知识点选择（章节→节→知识点）、诊断式补漏、间隔重复排程（1/3/7/16/35 天）、用时趋势与书面反馈

## 目录

| 路径 | 内容 |
| --- | --- |
| `index.html` | 题库首页（筛选、搜索、卡片列表） |
| `quiz.html` | 自适应测验 |
| `learn.html` | Recall Ladder 诊断与间隔复习 |
| `q/<id>.html` | 单个题目页（608 个） |
| `assets/` | 样式、脚本、KaTeX 0.16.22（离线渲染公式） |
| `404.html` | 子路径安全的 404 页 |
| `.nojekyll` | 关闭 Jekyll 处理 |

## 更新方式

站点由本地项目 `questionbank/`（PDF → 数据 → 构建）生成，本仓库只放构建产物：

```powershell
cd questionbank
python tools\build_publish.py          # 重新生成 publish/
.\发布到GitHub.ps1                      # 提交并推送到本仓库
```

> 当前仓库为私有，GitHub Pages 不会自动发布；如需公网访问，按源仓库 `docs/发布到GitHub-Pages.md` 开启 Pages（公开仓库或 GitHub Pro）或改用其他托管。本地预览：`python tools\serve.py`（http://127.0.0.1:8000）。

## 版权

题目、选项、图表与评分细则版权归 **International Baccalaureate Organization** 所有。本仓库仅供个人教学与练习使用，请勿公开传播。
