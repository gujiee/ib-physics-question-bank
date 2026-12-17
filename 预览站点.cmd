@echo off
chcp 65001 >nul
set PYTHONUTF8=1

rem 优先用项目所在的 Python，找不到就用系统 python
set "PY=C:\Users\Jie\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
if not exist "%PY%" set "PY=python"

pushd "%~dp0"

echo [1/2] 构建站点 ...
"%PY%" tools\build_site.py
if errorlevel 1 (
    echo.
    echo 构建失败，请检查上面的报错信息。
    pause
    exit /b 1
)

echo.
echo [2/2] 启动本地预览：http://127.0.0.1:8123/index.html
echo 关闭窗口或按 Ctrl+C 即可停止。
echo.
"%PY%" tools\build_site.py --serve --port 8123

popd
pause
