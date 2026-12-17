# 把题库发布到 GitHub Pages（一键脚本）
#
# 用法：
#   1) 只打包，不推送：
#        .\发布到GitHub.ps1
#   2) 打包并推送到已创建好的空仓库：
#        .\发布到GitHub.ps1 -RepoUrl "https://github.com/你的用户名/ib-physics-hl.git"
#   3) 自定义提交信息：
#        .\发布到GitHub.ps1 -RepoUrl "..." -Message "新增 2023-11 P2"
#
# 首次使用需要先装 Git（Windows）：
#   winget install --id Git.Git -e --source winget
# 或者从 https://git-scm.com/download/win 下载安装，装完重开 PowerShell。

param(
    [string]$RepoUrl = "",
    [string]$Message = ""
)

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$publish = Join-Path $root "publish"

function Write-Step($text) { Write-Host "`n== $text ==" -ForegroundColor Cyan }
function Write-Ok($text) { Write-Host "   $text" -ForegroundColor Green }
function Write-Warn($text) { Write-Host "   $text" -ForegroundColor Yellow }

# ---------- 1. 找 Python ----------
Write-Step "1/4 打包站点"
$py = $null
$bundled = "C:\Users\$env:USERNAME\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
if (Test-Path $bundled) { $py = $bundled }
elseif (Get-Command python -ErrorAction SilentlyContinue) { $py = "python" }
elseif (Get-Command py -ErrorAction SilentlyContinue) { $py = "py" }

if (-not $py) {
    Write-Warn "找不到 Python。请先安装 Python，或用项目自带的 python.exe。"
    exit 1
}

$env:PYTHONUTF8 = "1"
& $py (Join-Path $root "tools\build_publish.py")
if ($LASTEXITCODE -ne 0) { Write-Warn "打包失败，请检查上面的报错。"; exit 1 }

# ---------- 2. 检查 Git ----------
Write-Step "2/4 检查 Git"
$git = Get-Command git -ErrorAction SilentlyContinue
if (-not $git) {
    Write-Warn "这台电脑还没装 Git，所以还不能推送。"
    Write-Host ""
    Write-Host "   安装（任选一种）：" -ForegroundColor Yellow
    Write-Host "     winget install --id Git.Git -e --source winget"
    Write-Host "     https://git-scm.com/download/win"
    Write-Host ""
    Write-Host "   装完关掉这个窗口，重新运行本脚本。"
    Write-Host ""
    Write-Host "   不想装 Git 也行：把 publish\ 里的全部文件用网页拖到 GitHub 仓库里（见 docs\发布到GitHub-Pages.md 方式 B）。"
    Write-Host ""
    Write-Ok "打包已完成，产物在：$publish"
    exit 0
}
Write-Ok "Git: $((& git --version))"

# ---------- 3. 提交 ----------
Write-Step "3/4 提交到本地仓库"
$hasGit = Test-Path (Join-Path $publish ".git")
Push-Location $publish
try {
    if (-not $hasGit) {
        git init -b main 2>$null
        if ($LASTEXITCODE -ne 0) { git init; git checkout -b main 2>$null }
        Write-Ok "已初始化仓库（分支 main）"
    }

    # 没有全局身份时，只给本仓库设一个占位身份，避免 commit 失败
    $email = (git config user.email) 2>$null
    if (-not $email) {
        git config user.name "IB Question Bank"
        git config user.email "questionbank@local"
        Write-Warn "未设置 Git 身份，已为本仓库设置占位身份（可改成你自己的）："
        Write-Warn '  git config user.name "你的名字" ; git config user.email "you@example.com"'
    }

    git add -A
    $stamp = if ($Message) { $Message } else { "更新题库：" + (Get-Date -Format "yyyy-MM-dd HH:mm") }
    git commit -m $stamp 2>&1 | Out-String | Write-Host
    if ($LASTEXITCODE -ne 0) { Write-Warn "没有新的改动，继续。" }
    Write-Ok "本地提交完成"
}
finally {
    Pop-Location
}

# ---------- 4. 推送 ----------
Write-Step "4/4 推送到 GitHub"
Push-Location $publish
try {
    $remote = (git remote) 2>$null
    if ($RepoUrl) {
        if ($remote -contains "origin") { git remote set-url origin $RepoUrl } else { git remote add origin $RepoUrl }
        Write-Ok "远程仓库：$RepoUrl"
    }

    $remote = (git remote) 2>$null
    if (-not ($remote -contains "origin")) {
        Write-Host ""
        Write-Warn "还没有远程仓库。请先在 GitHub 网页上建一个空仓库，然后任选一种："
        Write-Host ""
        Write-Host "   方式一（推荐）：重新运行本脚本并带上仓库地址" -ForegroundColor Yellow
        Write-Host '     .\发布到GitHub.ps1 -RepoUrl "https://github.com/你的用户名/仓库名.git"'
        Write-Host ""
        Write-Host "   方式二：手动设置远程仓库并推送" -ForegroundColor Yellow
        Write-Host '     cd publish'
        Write-Host '     git remote add origin "https://github.com/你的用户名/仓库名.git"'
        Write-Host '     git push -u origin main'
        Write-Host ""
        Write-Host "   建仓库步骤：GitHub 右上角 + → New repository → 填名字（例：ib-physics-hl）"
        Write-Host "               → 不要勾 Add a README / .gitignore / license → Create repository"
        Write-Host ""
        exit 0
    }

    git push -u origin main
    if ($LASTEXITCODE -ne 0) {
        Write-Warn "推送失败。常见原因："
        Write-Warn "  · 第一次推送需要登录：弹出窗口里用浏览器授权，或用 Personal Access Token 当密码"
        Write-Warn "  · 仓库不是空的：先 git pull --rebase origin main"
        exit 1
    }
    Write-Ok "推送成功"
}
finally {
    Pop-Location
}

Write-Host ""
Write-Step "最后一步（只做一次）：开启 GitHub Pages"
Write-Host "   1. 打开你的仓库 → Settings → Pages"
Write-Host "   2. Source 选 Deploy from a branch"
Write-Host "   3. Branch 选 main，目录选 / (root)，点 Save"
Write-Host "   4. 等 1–2 分钟，访问：https://<你的用户名>.github.io/<仓库名>/"
Write-Host ""
Write-Host "以后更新题库：改完 data/ 后重新运行本脚本即可。" -ForegroundColor Green
