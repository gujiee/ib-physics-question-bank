// 学习路径（Recall Ladder）功能自检：选知识点 → 走完一轮 → 检查报告字段
// 用法：node tools/check_learn.js <baseUrl> <mode:pass|fail> <out.png>
const fs = require("fs");
const path = require("path");

const [base = "http://127.0.0.1:8123", mode = "pass", out] = process.argv.slice(2);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

(async () => {
  // 优先开一个独立标签页，避免与 audit_site 等并发脚本抢占同一标签
  let page = null;
  try {
    const r = await fetch("http://127.0.0.1:9222/json/new?about:blank", { method: "PUT" });
    page = await r.json();
  } catch (e) { page = null; }
  if (!page || !page.webSocketDebuggerUrl) {
    const list = await (await fetch("http://127.0.0.1:9222/json/list")).json();
    page = list.find((t) => t.type === "page" && t.url === "about:blank") || list.find((t) => t.type === "page");
  }
  if (!page) throw new Error("没有找到可用的 Chrome 页面（先启动 --remote-debugging-port=9222）");
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((r) => (ws.onopen = r));
  let id = 0;
  const pending = new Map();
  ws.onmessage = (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pending.has(msg.id)) {
      pending.get(msg.id)(msg);
      pending.delete(msg.id);
    }
  };
  const send = (method, params) =>
    new Promise((resolve) => {
      const mid = ++id;
      pending.set(mid, resolve);
      ws.send(JSON.stringify({ id: mid, method, params: params || {} }));
    });

  await send("Page.enable");
  await send("Runtime.enable");
  await send("Network.enable");
  await send("Network.setCacheDisabled", { cacheDisabled: true });
  await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 900, deviceScaleFactor: 2, mobile: false });

  const evalJs = async (expr) => {
    const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true });
    return r.result && r.result.result ? r.result.result.value : undefined;
  };
  const click = (sel) =>
    evalJs(`(() => { const e = document.querySelector(${JSON.stringify(sel)}); if (!e) return false; e.click(); return true; })()`);
  const has = async (sel) => !!(await evalJs(`!!document.querySelector(${JSON.stringify(sel)})`));

  await send("Page.navigate", { url: base + "/learn.html" });
  await sleep(600);
  await evalJs("localStorage.removeItem('rl.state.v2')");
  await send("Page.reload");
  await sleep(900);

  let title = "";
  for (let i = 0; i < 40 && !title; i++) {
    title = await evalJs("document.querySelector('.rl-hero h1')?.textContent");
    if (!title) await sleep(200);
  }
  const errors = await evalJs("window.__errors || []");
  if (!title) throw new Error("学习路径首页没有渲染");

  // 选 A 主题 → 第一个 section → 第一个 topic → 开始训练
  await click(".rl-tab");
  await sleep(200);
  await click(".rl-chip");
  await sleep(200);
  const topicId = await evalJs("document.querySelector('.rl-topic-card code')?.textContent");
  await click(".rl-topic-card .btn-primary");
  await sleep(500);

  let guard = 0;
  const answered = [];
  while (guard++ < 40) {
    if (await has(".rl-report h1")) break;
    const qid = await evalJs("document.querySelector('.rl-q')?.getAttribute('data-qid')");
    if (!qid) {
      await sleep(250);
      continue;
    }
    const correct = await evalJs("document.querySelector('.rl-q')?.getAttribute('data-answer')");
    const diff = Number(await evalJs("document.querySelector('.rl-q')?.getAttribute('data-diff')")) || 3;
    const pick = mode === "pass" || mode === "slow" ? correct : ["A", "B", "C", "D"].find((k) => k !== correct);
    if (mode === "slow") {
      // 模拟"做对但超时"：把页面时钟往前拨 1.6 倍建议用时，再作答
      const target = { 1: 45, 2: 75, 3: 120, 4: 160, 5: 210 }[diff] || 120;
      await evalJs(
        "(() => { const o = window.__realNow || Date.now.bind(Date); window.__realNow = o; const off = (window.__off || 0) + " +
          target * 1600 +
          "; window.__off = off; Date.now = () => o() + off; return off; })()"
      );
      await sleep(120);
    }
    await click(`.rl-q .opt[data-k='${pick}']`);
    await sleep(120);
    await click(".rl-q .answer .btn-primary");
    await sleep(200);
    await click(".rl-q .answer .btn-primary");
    answered.push(qid);
    await sleep(250);
  }

  const report = {
    mode,
    topicId,
    answered: answered.length,
    verdict: await evalJs("document.querySelector('.rl-report h1')?.textContent"),
    lead: await evalJs("document.querySelector('.rl-report .rl-lead')?.textContent"),
    advice: await evalJs("Array.from(document.querySelectorAll('.rl-advice li')).map(e => e.textContent)"),
    schedule: await evalJs("document.querySelector('.rl-sched p')?.textContent"),
    rows: await evalJs("Array.from(document.querySelectorAll('.rl-table tr')).map(tr => Array.from(tr.children).map(td => td.textContent).join('|'))"),
    stored: await evalJs("localStorage.getItem('rl.state.v2')"),
    errors
  };

  if (out) {
    const m = await send("Page.getLayoutMetrics");
    const h = Math.min(Math.ceil((m.result || m).cssContentSize.height), 4000);
    await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: h, deviceScaleFactor: 2, mobile: false });
    await sleep(250);
    const shot = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true });
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, Buffer.from(shot.result.data, "base64"));
    console.log("saved", out, "1280x" + h);
  }
  console.log(JSON.stringify(report, null, 2));
  ws.close();
  process.exit(0);
})().catch((e) => {
  console.error("FAILED:", e.message);
  process.exit(1);
});
