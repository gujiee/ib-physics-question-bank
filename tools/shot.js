// 用 Chrome DevTools Protocol 截图（无需 puppeteer）
// 用法: node shot.js <url> <out.png> [clickSelector] [width]
const fs = require("fs");

const [url, out, clickSel, widthArg] = process.argv.slice(2);
const width = Number(widthArg || 1280);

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

(async () => {
  const target = await (
    await fetch("http://127.0.0.1:9222/json/new?" + encodeURIComponent(url), { method: "PUT" })
  ).json();
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener("open", r, { once: true }));
  const send = rpc(ws);

  await send("Page.enable");
await send("Network.enable");
await send("Network.setCacheDisabled", { cacheDisabled: true });
  await send("Runtime.enable");
  await send("Emulation.setDeviceMetricsOverride", {
    width, height: 900, deviceScaleFactor: 2, mobile: false,
  });
  await send("Page.navigate", { url });
  await new Promise((r) => setTimeout(r, 1500));

  if (clickSel) {
    await send("Runtime.evaluate", {
      expression: `(function(){const el=document.querySelector(${JSON.stringify(clickSel)}); if(el){el.click(); return "clicked";} return "not found";})()`,
      returnByValue: true,
    });
    await new Promise((r) => setTimeout(r, 500));
  }

  // 等字体/公式排版完成
  await send("Runtime.evaluate", {
    expression: "document.fonts.ready",
    awaitPromise: true,
  });
  await new Promise((r) => setTimeout(r, 300));

  const metrics = await send("Page.getLayoutMetrics");
  const h = Math.min(Math.ceil(metrics.cssContentSize.height), 6000);
  await send("Emulation.setDeviceMetricsOverride", {
    width, height: h, deviceScaleFactor: 2, mobile: false,
  });
  await new Promise((r) => setTimeout(r, 250));

  const shot = await send("Page.captureScreenshot", {
    format: "png",
    captureBeyondViewport: true,
  });
  fs.writeFileSync(out, Buffer.from(shot.data, "base64"));
  console.log("saved", out, `${width}x${h}`);

  // 收集控制台错误
  const errs = await send("Runtime.evaluate", {
    expression: "window.__errors || null",
    returnByValue: true,
  });
  if (errs.result && errs.result.value) console.log("page errors:", errs.result.value);

  await fetch(`http://127.0.0.1:9222/json/close/${target.id}`);
  ws.close();
})().catch((e) => {
  console.error("FAILED", e.message);
  process.exit(1);
});
