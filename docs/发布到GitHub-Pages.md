# 把题库发布到 GitHub Pages（变成一个真正的网站）

目标：把它挂到 `https://<你的用户名>.github.io/<仓库名>/`，任何设备打开浏览器就能用，
不用带电脑、不用开服务器。

本站是**纯静态站点**（HTML + CSS + JS + 图片 + KaTeX 字体），这正是 GitHub Pages 最擅长的场景：
免费、支持 HTTPS、可以绑自己的域名。下面按"最省事"到"最灵活"给三种做法。

---

## 0. 先准备两样东西（10 分钟，只做一次）

1. **GitHub 账号**：https://github.com/signup （免费）
2. **Git**（命令行工具，用来上传文件）：
   ```powershell
   winget install --id Git.Git -e --source winget
   ```
   装完**关掉并重新打开** PowerShell（新窗口才能识别 `git`）。
   验证：`git --version` 能打印版本号即可。

> 不想装 Git？看下面的 **方式 B：网页上传**。

---

## 1. 生成发布目录（每次更新都要先做）

```powershell
cd "D:\Education\IB Studio\Physic\Test paper\HL test\questionbank"
.\发布到GitHub.ps1
```

这个脚本会：
1. 重新构建站点（`tools/build_site.py`）
2. 打包成 `publish/`（`tools/build_publish.py`）——**这个目录才是要上传的东西**，不是整个项目
3. 依次检查 Git、提交、推送

`publish/` 里除了网站本身，还多了两个 GitHub Pages 专用文件：

| 文件 | 作用 |
| --- | --- |
| `.nojekyll` | 告诉 GitHub 别用 Jekyll 处理，原样发布（缺了它带下划线的资源可能 404） |
| `404.html` | 输错网址时显示的"页面不存在"，会自动跳回站点根目录（项目站点挂在 `/仓库名/` 子路径下也能算对） |

产物约 **19.4 MB / 633 个文件**（KaTeX 字体 2 MB + 原卷页面图）。

---

## 2. 方式 A：脚本 + 命令行推送（推荐）

### 2.1 在 GitHub 上建一个空仓库

网页右上角 **+ → New repository**：

- Repository name：例如 `ib-physics-hl`
- 可见性：**Public**（免费账号的 Pages 只支持公开仓库；见文末"版权提醒"）
- **不要**勾 Add a README / .gitignore / license（否则推送会冲突）
- 点 **Create repository**，复制它给你的地址，形如
  `https://github.com/<用户名>/ib-physics-hl.git`

### 2.2 推送

```powershell
.\发布到GitHub.ps1 -RepoUrl "https://github.com/<用户名>/ib-physics-hl.git"
```

第一次推送会弹出浏览器窗口让你登录 GitHub，授权即可（也可以在弹窗里用
Personal Access Token 当密码）。

### 2.3 开启 Pages（只做一次）

仓库页面 → **Settings → Pages**：

- **Source**：`Deploy from a branch`
- **Branch**：`main`，目录选 `/ (root)`
- 点 **Save**

等 1–2 分钟，访问：

```
https://<用户名>.github.io/<仓库名>/
```

### 2.4 以后更新题库

改完 `data/questions.json` 或加了新卷子后，重新跑一次：

```powershell
.\发布到GitHub.ps1
```

它会自动 commit + push，Pages 会在 1 分钟内刷新。注意：**`publish/` 是构建产物，不要在 GitHub 网页上直接改它**，
下次推送会被覆盖——所有修改都应该改 `data/` 与 `src/`，然后重新打包。

---

## 3. 方式 B：完全不装 Git（网页拖拽上传）

适合只想传一次、或者电脑不让装软件的情况。

1. 运行 `.\发布到GitHub.ps1` 生成 `publish/`（脚本发现没装 Git 会提示，并停在这一步——这是正常的）
2. 打开刚建好的空仓库页面
3. 点 **Add file → Upload files**
4. 用资源管理器打开 `publish\`，把**里面的全部内容**（不是 publish 文件夹本身）拖进浏览器网页的虚线框
   - 包含隐藏文件 `.nojekyll` 的话最稳；网页上传对隐藏文件支持不稳定，如果漏了它，
     就到仓库里 Add file → Create new file，文件名填 `.nojekyll`，内容留空，提交即可
5. 底部填提交说明，点 **Commit changes**
6. 同样去 **Settings → Pages** 开启 `main` / `/ (root)`

> 633 个文件用网页拖拽会比较慢（可能几分钟），而且以后每次更新都要重传，所以只建议一次性使用。

---

## 4. 方式 C：源码进仓库 + GitHub Actions 自动构建（进阶）

前两种方式上传的是**构建产物**。如果你希望仓库里存的是"可维护的源项目"
（`data/`、`src/`、`tools/`、`draft/`），让 GitHub 每次提交后自动构建发布，用这个方案：

1. 仓库根目录放整个 `questionbank/` 项目（`.gitignore` 里排除 `dist/`、`publish/`、`draft/*/raw/`）
2. 新建 `.github/workflows/pages.yml`：

```yaml
name: Build and deploy question bank

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Build site
        run: |
          python -m pip install --upgrade pip
          python tools/build_site.py
          cp -r dist _site
          touch _site/.nojekyll
      - uses: actions/configure-pages@v5
      - uses: actions/upload-pages-artifact@v3
        with:
          path: _site
  deploy:
    needs: build
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    runs-on: ubuntu-latest
    steps:
      - id: deployment
        uses: actions/deploy-pages@v4
```

3. 仓库 **Settings → Pages → Source** 选 **GitHub Actions**

优点：改一个 JSON 提交上去就自动上线，不用本地跑脚本。
代价：仓库体积会大很多（原卷页面图、草稿图都进去了，几百 MB），克隆变慢。

---

## 5. 常见问题

| 现象 | 原因 / 解决 |
| --- | --- |
| 打开是 404 | Pages 还没开启 / 分支目录选错 / 刚推送要等 1–2 分钟 / 访问地址缺了仓库名（项目站点必须带 `/仓库名/`） |
| 首页正常，点题目 404 | `publish/` 里少了 `q/` 目录，或上传时只传了 `index.html` |
| 样式丢失、公式变纯文本 | `assets/` 没传上去；或被 Jekyll 处理了（检查 `.nojekyll` 是否存在） |
| 公式显示成红色报错 | 题面 LaTeX 写错。本地跑 `python tools/audit_site.js http://127.0.0.1:8123` 会逐页列出 |
| 中文乱码 | 页面已声明 UTF-8；若用别的工具打包，确认没有转成 GBK |
| 图片裂了 | 本地跑 `python tools/audit_data.py --strict`，会指出哪道题的哪个文件找不到 |
| 手机上排版挤 | 站点已做响应式；实在挤可以把浏览器横屏，或把卡片网格的 `minmax(320px,1fr)` 调大 |

**上线前本地自检（30 秒）**：

```powershell
$env:PYTHONUTF8="1"
& $py tools\audit_data.py --strict     # 数据层：失图 / 公式 / 选项
& $py tools\build_site.py --serve --port 8123
# 另开窗口起无头 Chrome 后：
node tools\audit_site.js "http://127.0.0.1:8123"   # 浏览器层：141 页逐页查
```

本项目在"模拟 GitHub Pages 子路径"（`http://127.0.0.1:8124/qb/`）下跑过同一套检查：
141 个页面 0 个问题，说明相对路径在项目站点子路径下是安全的。

---

## 6. 版权提醒（重要，请先看这段）

题库里的题干、选项、图表、评分细则都来自 **IB 官方试卷**，版权归 International Baccalaureate
Organization 所有。把它放到**公开**的 GitHub Pages 上，等于对全世界公开传播这些内容，
这在多数情况下**超出了"个人教学使用"的范围**。

三种更稳妥的做法：

1. **保持本地使用**（最安全）：只在自己电脑双击 `dist/index.html`，不发布。
2. **私有仓库 + Pages**：GitHub 免费账号的 Pages 不支持私有仓库；GitHub Pro 可以，
   此时站点地址仍可访问但没有索引，风险略低。
3. **公开仓库但只放"自编题"**：把 IB 原题留在本地，仅把自己出的题、或改写到无法识别的题目放上去。

如果只是想让同事/学生在校内外访问，也可以考虑部署到需要登录的平台（如校内网盘、Notion、
飞书文档的网页嵌入），而不是公开的 GitHub Pages。

站点页脚已经标注了版权声明；**公开部署前请自行评估风险，必要时把仓库设为私有或改为只放自编内容。**

---

## 7. 可选：绑自己的域名

1. 在仓库 **Settings → Pages → Custom domain** 填域名（如 `physics.example.com`）
2. 在你的域名服务商处加一条 CNAME 记录指向 `<用户名>.github.io`
3. 勾上 **Enforce HTTPS**（证书几分钟内自动签发）

如果想固定子路径风格（`example.com/qb/`），把站点放在仓库的 `/docs` 目录、
或单独建一个 `qb` 仓库都可以，本站全部用相对路径，换目录不需要改代码。
