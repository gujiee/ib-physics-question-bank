// 浏览器级体检：遍历站点所有页面，检查 KaTeX 渲染错误、失图、未渲染的 $ 公式
// 用法: node audit_site.js [baseUrl] [chromePort]
// 依赖：已启动的 Chrome（--headless=new --remote-debugging-port=9222）与本地服务器
const fs = require("fs");
const path = require("path");

const base = (process.argv[2] || "http://127.0.0.1:8123").replace(/\/$/, "");
const port = process.argv[3] || "9222";
const DIST = path.resolve(__dirname, "..", "dist");

const pages = ["index.html", "quiz.html"].concat(
  fs.readdirSync(path.join(DIST, "q")).filter((f) => f.endsWith(".html")).sort().map((f) => "q/" + f)
);

function rpc(ws) {
  let id = 0;
  const pending = new Map();
  ws.addEventListener("message", (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pending.has(msg.id)) {
      const { resolve, reject } = pending.get(msg.id);
      pending.delete(msg.id);
      msg.error ? reject(new Error(JSON.stringify(msg.error))) : resolve(msg.result);
    }
  });
  return (method, params = {}) =>
    new Promise((resolve, reject) => {
      const mid = ++id;
      pending.set(mid, { resolve, reject });
      ws.send(JSON.stringify({ id: mid, method, params }));
    });
}

const CHECK = `(() => {
  const kerr = [...document.querySelectorAll('.katex-error')].map(e => e.textContent.trim().slice(0, 90));
  const badimg = [...document.images].filter(i => i.complete && i.naturalWidth === 0).map(i => i.getAttribute('src'));
  const pending = [...document.images].filter(i => !i.complete).map(i => i.getAttribute('src'));
  const dollar = [];
  document.querySelectorAll('.qstem, .opt .body, .answer, .card p, .summary').forEach(el => {
    const t = (el.textContent || '').trim();
    if (t.includes('$')) dollar.push(t.slice(0, 70));
  });
  const emptyOpts = document.querySelectorAll('[data-option]').length;
  return { kerr, badimg, pending, dollar, emptyOpts, title: document.title };
})()`;

(async () => {
  const target = await (await fetch(`http://127.0.0.1:${port}/json/new?${encodeURIComponent("about:blank")}`, { method: "PUT" })).json();
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener("open", r, { once: true }));
  const send = rpc(ws);
  await send("Page.enable");
  await send("Runtime.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 900, deviceScaleFactor: 1, mobile: false });

  const problems = [];
  for (const p of pages) {
    const url = `${base}/${p}`;
    await send("Page.navigate", { url });
    // 等页面真正加载完（公网/慢网下固定 600ms 会把"还没解析完"误报成缺按钮）
    for (let i = 0; i < 60; i++) {
      await new Promise((r) => setTimeout(r, 200));
      try {
        const rr = await send("Runtime.evaluate", { expression: "document.readyState", returnByValue: true });
        if (rr.result && rr.result.value === "complete") break;
      } catch (e) { /* ignore */ }
    }
    try {
      await send("Runtime.evaluate", { expression: "document.fonts.ready", awaitPromise: true });
    } catch (e) { /* ignore */ }
    // 懒加载的评分细则图不滚动不会加载，先强制成 eager 再检查
    await send("Runtime.evaluate", {
      expression: `(() => { document.querySelectorAll('img[loading="lazy"]').forEach(i => { i.loading = 'eager'; }); })()`,
    });
    // 等所有图片真正下载完（网络慢时 450ms 不够，会把"还在下载"误报成"未加载"）
    await send("Runtime.evaluate", {
      awaitPromise: true,
      expression: `new Promise(resolve => {
        const imgs = [...document.images].filter(i => !i.complete);
        if (!imgs.length) return resolve(0);
        let left = imgs.length;
        const done = () => { if (--left === 0) resolve(0); };
        imgs.forEach(i => { i.addEventListener('load', done); i.addEventListener('error', done); });
        setTimeout(() => resolve(1), 12000);
      })`,
    });
    await new Promise((r) => setTimeout(r, 150));
    let res = await send("Runtime.evaluate", { expression: CHECK, returnByValue: true });
    let v = res.result.value || {};
    // 选项按钮偶发"还没渲染完"：等 800ms 再复查一次
    if (p.startsWith("q/") && !v.emptyOpts && !p.includes("p2-") && !p.includes("p3-") && !p.includes("p1b-")) {
      await new Promise((r) => setTimeout(r, 800));
      res = await send("Runtime.evaluate", { expression: CHECK, returnByValue: true });
      v = res.result.value || {};
    }
    if ((v.kerr || []).length) problems.push(`${p}: KaTeX 渲染错误 ${v.kerr.length} 处 → ${v.kerr[0]}`);
    if ((v.badimg || []).length) problems.push(`${p}: 失图 ${v.badimg.length} 张 → ${v.badimg.slice(0, 2).join(", ")}`);
    if ((v.pending || []).length) problems.push(`${p}: 图片未加载完 → ${v.pending.slice(0, 2).join(", ")}`);
    if ((v.dollar || []).length) problems.push(`${p}: 残留未渲染公式 $ → ${v.dollar[0]}`);
    if (p.startsWith("q/") && !v.emptyOpts && !p.includes("p2-") && !p.includes("p3-") && !p.includes("p1b-")) {
      // 选择题应该有选项按钮；结构化题（P2/P3/P1B）除外
      problems.push(`${p}: 没有找到选项按钮`);
    }
    process.stdout.write(".");
  }
  console.log("");
  console.log(`检查页面：${pages.length}（首页 + 测验 + ${pages.length - 2} 道题）`);
  if (problems.length) {
    console.log(`发现 ${problems.length} 个问题：`);
    for (const x of problems) console.log("  ✗", x);
    process.exitCode = 1;
  } else {
    console.log("✓ 浏览器级检查通过：无 KaTeX 错误、无失图、无残留 $");
  }
  ws.close();
})();
