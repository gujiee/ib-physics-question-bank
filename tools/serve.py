"""本地预览服务器：比 python -m http.server 更适合改稿——

1) 所有响应加 Cache-Control: no-store，改完刷新就生效，不会被浏览器缓存糊住
   （这是"图明明在、页面上却没有"最常见的原因）；
2) 补上 woff2/woff/ttf/mjs 的 MIME 类型，KaTeX 字体在个别 Windows 浏览器上更稳；
3) 目录访问自动落到 index.html，404 走 404.html。

用法：
    python tools/serve.py            # 默认 8000 端口，服务 dist/
    python tools/serve.py 8080 dist  # 自定义端口与目录
"""

import posixpath
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
DIRECTORY = str((ROOT / (sys.argv[2] if len(sys.argv) > 2 else "dist")).resolve())


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".woff2": "font/woff2",
        ".woff": "font/woff",
        ".ttf": "font/ttf",
        ".mjs": "text/javascript",
        ".webp": "image/webp",
        ".json": "application/json",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()

    def translate_path(self, path):
        path = path.split("?", 1)[0].split("#", 1)[0]
        path = posixpath.normpath(path)
        words = [w for w in path.split("/") if w and w not in (".", "..")]
        target = Path(DIRECTORY)
        for w in words:
            target = target / w
        if target.is_dir():
            target = target / "index.html"
        return str(target)

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


def main():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"服务目录：{DIRECTORY}")
    print(f"打开：http://127.0.0.1:{PORT}/  （Ctrl+C 停止）")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")


if __name__ == "__main__":
    main()
