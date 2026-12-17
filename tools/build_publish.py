"""把 dist/ 打包成可直接推送到 GitHub Pages 的发布目录 publish/。

GitHub Pages（项目站点）的网址形如 https://<用户名>.github.io/<仓库名>/，
站点会挂在子路径下，所以这里做三件事：

1. 复制 dist/ → publish/（先清空，避免旧页面残留）
2. 写 .nojekyll      —— 让 GitHub 不要用 Jekyll 处理，直接原样发布
3. 写 404.html       —— 找不到页面时提供回到首页的入口（子路径下也能正确跳转）

用法：
  python tools/build_publish.py            # 先构建再打包
  python tools/build_publish.py --no-build # 直接打包现有 dist/
"""

import argparse
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
PUBLISH = os.path.join(ROOT, "publish")

NOJEKYLL = ""

NOT_FOUND = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>页面不存在 · IB Physics HL 习题库</title>
<style>
  body{margin:0;min-height:100vh;display:grid;place-items:center;background:#f6f7f9;
       font-family:"Noto Sans SC","PingFang SC","Microsoft YaHei",system-ui,sans-serif;color:#18202b}
  .box{text-align:center;padding:40px 28px;background:#fff;border:1px solid #e4e8ef;border-radius:16px;
       box-shadow:0 10px 30px rgba(16,24,40,.06);max-width:420px}
  h1{font-size:22px;margin:0 0 8px}
  p{color:#5b6473;margin:0 0 20px;font-size:14px}
  a{display:inline-block;padding:10px 18px;border-radius:10px;background:#2f4fd6;color:#fff;
    text-decoration:none;font-size:14px}
  a:hover{background:#243fb0}
</style>
</head>
<body>
  <div class="box">
    <h1>这个页面不存在</h1>
    <p>可能是题目编号输入有误，或者链接已经失效。</p>
    <a id="home" href="./">回到题库首页</a>
  </div>
<script>
  // 项目站点挂在 /<repo>/ 下，404 可能出现在任意深度，统一回到站点根目录
  (function () {
    var parts = location.pathname.split("/").filter(Boolean);
    var root = parts.length > 1 ? "/" + parts[0] + "/" : "/";
    document.getElementById("home").setAttribute("href", root);
  })();
</script>
</body>
</html>
"""

REPO_README = """# IB Physics HL 习题库（网页题库）

在线浏览：https://<你的用户名>.github.io/<仓库名>/

- `index.html`：题库首页（按知识点 / 难度筛选、关键词搜索）
- `quiz.html`：自适应测验（从难度 3 开始，答错按薄弱考点降档补漏）
- `q/`：每题一个页面，共 {count} 个
- `assets/`：样式、脚本、KaTeX（公式离线渲染）

本站是静态站点，纯前端运行，不需要服务器和数据库。题目版权归 International Baccalaureate
Organization 所有，本仓库仅用于个人教学与练习，请勿公开传播。

> 这个目录由 `questionbank/tools/build_publish.py` 生成，请不要在这里手动改文件。
"""


def run_build():
    print("① 构建站点…")
    py = sys.executable
    subprocess.run([py, os.path.join(ROOT, "tools", "build_site.py")], check=True, cwd=ROOT)


def _force_remove(func, path, _exc):
    """Windows 下 .git 里的对象是只读的，删之前先去掉只读属性。"""
    import stat

    os.chmod(path, stat.S_IWRITE)
    func(path)


def clean_publish():
    """清空 publish/，但保留 .git —— 发布目录本身是个 git 仓库，删掉就丢历史了。"""
    if os.path.exists(PUBLISH):
        for name in os.listdir(PUBLISH):
            if name == ".git":
                continue
            path = os.path.join(PUBLISH, name)
            if os.path.isdir(path):
                shutil.rmtree(path, onexc=_force_remove)
            else:
                try:
                    os.remove(path)
                except PermissionError:
                    os.chmod(path, 0o666)
                    os.remove(path)
    else:
        os.makedirs(PUBLISH)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-build", action="store_true", help="不重新构建，直接打包现有 dist/")
    args = ap.parse_args()

    if not os.path.isdir(DIST):
        sys.exit("找不到 dist/，请先运行 tools/build_site.py")
    if not args.no_build:
        run_build()

    print("② 复制 dist/ → publish/ …")
    clean_publish()
    shutil.copytree(DIST, PUBLISH, dirs_exist_ok=True)

    print("③ 写入 GitHub Pages 专用文件…")
    with open(os.path.join(PUBLISH, ".nojekyll"), "w", encoding="utf-8") as f:
        f.write(NOJEKYLL)
    with open(os.path.join(PUBLISH, "404.html"), "w", encoding="utf-8") as f:
        f.write(NOT_FOUND)

    q_count = len([f for f in os.listdir(os.path.join(PUBLISH, "q")) if f.endswith(".html")])
    # 仓库说明优先用 docs/repo-README.md（可自由编辑，支持 {count} 占位符），否则用内置模板
    custom = os.path.join(ROOT, "docs", "repo-README.md")
    template = REPO_README
    if os.path.exists(custom):
        with open(custom, encoding="utf-8") as f:
            template = f.read()
    with open(os.path.join(PUBLISH, "README.md"), "w", encoding="utf-8") as f:
        f.write(template.replace("{count}", str(q_count)))

    total = 0
    files = 0
    for base, dirs, names in os.walk(PUBLISH):
        dirs[:] = [d for d in dirs if d != ".git"]
        for n in names:
            total += os.path.getsize(os.path.join(base, n))
            files += 1
    print("完成：publish/")
    print(f"  {q_count} 个题目页、{files} 个文件、{total / 1024 / 1024:.1f} MB")
    print("  下一步：见 docs/发布到GitHub-Pages.md（或双击 发布到GitHub.ps1）")


if __name__ == "__main__":
    main()
