// 用 CDP 做功能自检：筛选、答题、公式渲染、图片加载
const fs = require("fs");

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

async function openPage(url) {
  const target = await (
    await fetch("http://127.0.0.1:9222/json/new?" + encodeURIComponent(url), { method: "PUT" })
  ).json();
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener("open", r, { once: true }));
  const send = rpc(ws);
  await send("Page.enable");
  await send("Runtime.enable");
  await send("Page.navigate", { url });
  await new Promise((r) => setTimeout(r, 900));
  return { target, ws, send };
}

async function evaluate(send, expression) {
  const res = await send("Runtime.evaluate", {
    expression,
    returnByValue: true,
    awaitPromise: true,
  });
  if (res.exceptionDetails) throw new Error(res.exceptionDetails.text);
  return res.result.value;
}

(async () => {
  const base = "http://127.0.0.1:8123";
  const report = {};

  // ---- 首页筛选 ----
  {
    const { target, ws, send } = await openPage(base + "/index.html");
    report.home = await evaluate(send, `(() => {
      const visible = () => [...document.querySelectorAll('[data-card]')].filter(c => getComputedStyle(c).display !== 'none').length;
      const out = {};
      out.total = document.querySelectorAll('[data-card]').length;
      out.visibleAtStart = visible();
      out.katexOnCards = document.querySelectorAll('.card .katex').length;
      document.querySelector('[data-filter-difficulty="4"]').click();
      out.afterDiff4 = visible();
      document.querySelector('[data-filter-topic="waves"]').click();
      out.afterWavesAnd4 = visible();
      out.countText = document.querySelector('[data-count]').textContent;
      document.querySelector('[data-reset]').click();
      out.afterReset = visible();
      const input = document.querySelector('[data-search]');
      input.value = 'momentum';
      input.dispatchEvent(new Event('input', { bubbles: true }));
      out.afterSearchMomentum = visible();
      out.emptyHidden = document.querySelector('[data-empty]').hidden;
      return out;
    })()`);
    await fetch(`http://127.0.0.1:9222/json/close/${target.id}`);
    ws.close();
  }

  // ---- 题目页：键盘作答 + 解析 + 记忆 ----
  {
    const { target, ws, send } = await openPage(base + "/q/p1-2023n-q07.html");
    report.q07 = await evaluate(send, `(async () => {
      const out = {};
      out.katex = document.querySelectorAll('.katex').length;
      document.dispatchEvent(new KeyboardEvent('keydown', { key: 'C', bubbles: true }));
      out.verdict = document.querySelector('[data-verdict]').textContent;
      out.answerBoxVisible = !document.querySelector('[data-answer-box]').hidden;
      out.correctMarked = !!document.querySelector('.opt.is-correct');
      out.stored = localStorage.getItem('qb.answers.v1');
      out.revealHidden = document.querySelector('[data-reveal]').hidden;
      return out;
    })()`);
    await fetch(`http://127.0.0.1:9222/json/close/${target.id}`);
    ws.close();
  }

  // ---- 题目页：图片加载 ----
  {
    const { target, ws, send } = await openPage(base + "/q/p1-2023n-q08.html");
    report.q08 = await evaluate(send, `(() => {
      const img = document.querySelector('.figure img');
      return { hasFigure: !!img, naturalWidth: img ? img.naturalWidth : 0,
               stylesheets: document.styleSheets.length, bodyBg: getComputedStyle(document.body).backgroundColor };
    })()`);
    await fetch(`http://127.0.0.1:9222/json/close/${target.id}`);
    ws.close();
  }

  console.log(JSON.stringify(report, null, 2));
})().catch((e) => { console.error("FAILED", e.message); process.exit(1); });
