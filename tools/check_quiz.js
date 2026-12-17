// 自适应测验流程自检：走完"全对"与"首轮出错"两条路径，并截图报告页。
// 用法: node check_quiz.js <baseUrl> <mode> <out.png>
//   mode: pass | fail3 | fail4 | failAll
const fs = require("fs");

const [base, mode = "pass", out, snapStage] = process.argv.slice(2);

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

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

(async () => {
  const url = base.replace(/\/$/, "") + "/quiz.html";
  const target = await (
    await fetch("http://127.0.0.1:9222/json/new?" + encodeURIComponent(url), { method: "PUT" })
  ).json();
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener("open", r, { once: true }));
  const send = rpc(ws);

  await send("Page.enable");
  await send("Runtime.enable");
  await send("Emulation.setDeviceMetricsOverride", {
    width: 1280, height: 1000, deviceScaleFactor: 2, mobile: false,
  });
  await send("Page.addScriptToEvaluateOnNewDocument", {
    source: "window.__errors=[];window.addEventListener('error',e=>window.__errors.push(String(e.message)));",
  });
  await send("Page.navigate", { url });
  await sleep(1200);

  const evalJs = async (expression) => {
    const r = await send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.text + " :: " + expression.slice(0, 80));
    return r.result.value;
  };

  const has = (sel) => evalJs(`!!document.querySelector(${JSON.stringify(sel)})`);
  const click = (sel) =>
    evalJs(`(function(){const el=document.querySelector(${JSON.stringify(sel)});if(!el)return 'missing';el.click();return 'ok';})()`);

  await evalJs("document.fonts.ready");
  await sleep(300);

  const started = await click('[data-topic="mechanics"]');
  if (started !== "ok") throw new Error("无法开始力学测验");
  await sleep(400);

  let steps = 0, answered = 0, failDiff = mode === "fail3" ? 3 : mode === "fail4" ? 4 : 0;
  let failAll = mode === "failAll";
  let snapStageDone = false;
  for (; steps < 60; steps++) {
    if (await has('[data-action="restart"]')) break;

    if (await has('[data-action="next-stage"]')) {
      if (snapStage && !snapStageDone) {
        snapStageDone = true;
        await evalJs("document.fonts.ready"); await sleep(250);
        const m = await send("Page.getLayoutMetrics");
        const hh = Math.min(Math.ceil(m.cssContentSize.height), 6000);
        await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: hh, deviceScaleFactor: 2, mobile: false });
        await sleep(250);
        const sh = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true });
        fs.writeFileSync(snapStage, Buffer.from(sh.data, "base64"));
        console.log("saved stage", snapStage);
      }
      await click('[data-action="next-stage"]');
      await sleep(350);
      continue;
    }

    if (await has(".opt")) {
      const plan = await evalJs(`(function(){
        const host=document.querySelector('[data-qid]');
        const q=(window.QB_QUIZ.questions||[]).find(x=>x.id===host.getAttribute('data-qid'));
        if(!q) return null;
        const letters=Object.keys(q.options);
        const wrong=letters.filter(l=>l!==q.answer);
        return {answer:q.answer, wrong:wrong[0]||letters[0], diff:q.difficulty, id:q.id};
      })()`);
      if (!plan) throw new Error("找不到当前题目的答案");
      let pick = plan.answer;
      if (failAll) pick = plan.wrong;
      else if (failDiff && plan.diff === failDiff) { pick = plan.wrong; failDiff = 0; }
      await click('.opt[data-opt="' + pick + '"]');
      await sleep(150);
      const fb = await evalJs(`(document.querySelector('[data-feedback]')||{}).textContent||''`);
      const nxt = await has('[data-action="next"]');
      if (!nxt) throw new Error("下一题按钮未启用");
      await click('[data-action="next"]');
      answered += 1;
      console.log(`  Q${answered} diff=${plan.diff} pick=${pick} ${fb.trim().slice(0, 12)}`);
      await sleep(300);
      continue;
    }

    if (await has('[data-action="next-stage"]')) continue;
    await sleep(250);
  }

  if (!(await has('[data-action="restart"]'))) throw new Error("流程没有走到报告页");

  const report = await evalJs(`(function(){
    return {
      title: document.querySelector('.report h1').textContent.trim(),
      timeline: Array.from(document.querySelectorAll('.timeline li')).map(li=>li.textContent.replace(/\\s+/g,' ').trim()),
      gaps: Array.from(document.querySelectorAll('.gaps li')).map(li=>li.textContent.replace(/\\s+/g,' ').trim()),
      errors: window.__errors || []
    };
  })()`);

  console.log(JSON.stringify({ mode, answered, ...report }, null, 2));

  if (out) {
    await evalJs("document.fonts.ready");
    await sleep(250);
    const metrics = await send("Page.getLayoutMetrics");
    const h = Math.min(Math.ceil(metrics.cssContentSize.height), 6000);
    await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: h, deviceScaleFactor: 2, mobile: false });
    await sleep(250);
    const shot = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true });
    fs.writeFileSync(out, Buffer.from(shot.data, "base64"));
    console.log("saved", out, `1280x${h}`);
  }

  await fetch(`http://127.0.0.1:9222/json/close/${target.id}`);
  ws.close();
})().catch((e) => {
  console.error("FAILED", e.message);
  process.exit(1);
});
