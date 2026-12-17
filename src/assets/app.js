/* ==========================================================================
   题库前端脚本
   - 首页：按难度 / 知识点 / 关键词筛选，无需后端
   - 题目页：选择选项 → 立即判定 + 显示解析；答案记在 localStorage 里，刷新不丢
   - 公式统一交给 KaTeX 的 auto-render 处理，支持 $...$、$$...$$、\(...\)
   ========================================================================== */

(function () {
  "use strict";

  /* ---------- 通用：渲染公式 ---------- */

  function renderMath(root) {
    if (typeof window.renderMathInElement !== "function") return;
    try {
      window.renderMathInElement(root || document.body, {
        delimiters: [
          { left: "$$", right: "$$", display: true },
          { left: "$", right: "$", display: false },
          { left: "\\(", right: "\\)", display: false },
          { left: "\\[", right: "\\]", display: true }
        ],
        throwOnError: false,
        ignoredTags: ["script", "noscript", "style", "textarea", "pre", "code"]
      });
    } catch (err) {
      console.warn("KaTeX render failed:", err);
    }
  }

  /* ---------- 首页筛选 ---------- */

  function initIndex() {
    var grid = document.querySelector("[data-grid]");
    if (!grid) return;

    var cards = Array.prototype.slice.call(grid.querySelectorAll("[data-card]"));
    var diffButtons = Array.prototype.slice.call(document.querySelectorAll("[data-filter-difficulty]"));
    var topicButtons = Array.prototype.slice.call(document.querySelectorAll("[data-filter-topic]"));
    var search = document.querySelector("[data-search]");
    var countEl = document.querySelector("[data-count]");
    var resetBtn = document.querySelector("[data-reset]");
    var emptyEl = document.querySelector("[data-empty]");

    var state = { difficulty: "all", topic: "all", q: "" };

    // 预先算好每个筛选项的题数
    var topicCounts = {};
    var diffCounts = {};
    cards.forEach(function (card) {
      var t = card.getAttribute("data-topic");
      var d = card.getAttribute("data-difficulty");
      topicCounts[t] = (topicCounts[t] || 0) + 1;
      diffCounts[d] = (diffCounts[d] || 0) + 1;
    });
    topicButtons.forEach(function (btn) {
      var key = btn.getAttribute("data-filter-topic");
      var n = key === "all" ? cards.length : topicCounts[key] || 0;
      var badge = btn.querySelector(".n");
      if (badge) badge.textContent = n;
    });
    diffButtons.forEach(function (btn) {
      var key = btn.getAttribute("data-filter-difficulty");
      var n = key === "all" ? cards.length : diffCounts[key] || 0;
      var badge = btn.querySelector(".n");
      if (badge) badge.textContent = n;
    });

    function apply() {
      var q = state.q.trim().toLowerCase();
      var shown = 0;
      cards.forEach(function (card) {
        var okTopic = state.topic === "all" || card.getAttribute("data-topic") === state.topic;
        var okDiff = state.difficulty === "all" || card.getAttribute("data-difficulty") === state.difficulty;
        var okQ = !q || (card.getAttribute("data-text") || "").toLowerCase().indexOf(q) !== -1;
        var visible = okTopic && okDiff && okQ;
        card.hidden = !visible;
        if (visible) shown++;
      });

      if (countEl) countEl.textContent = shown;
      if (emptyEl) emptyEl.hidden = shown !== 0;
      var filtered = state.topic !== "all" || state.difficulty !== "all" || q !== "";
      if (resetBtn) resetBtn.hidden = !filtered;

      diffButtons.forEach(function (b) {
        b.setAttribute("aria-pressed", String(b.getAttribute("data-filter-difficulty") === state.difficulty));
      });
      topicButtons.forEach(function (b) {
        b.setAttribute("aria-pressed", String(b.getAttribute("data-filter-topic") === state.topic));
      });
    }

    diffButtons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        state.difficulty = btn.getAttribute("data-filter-difficulty");
        apply();
      });
    });
    topicButtons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        state.topic = btn.getAttribute("data-filter-topic");
        apply();
      });
    });
    if (search) {
      search.addEventListener("input", function () {
        state.q = search.value;
        apply();
      });
    }
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        state = { difficulty: "all", topic: "all", q: "" };
        if (search) search.value = "";
        apply();
      });
    }

    // 支持从 URL 带条件进来，例如 index.html?difficulty=3&topic=waves
    try {
      var params = new URLSearchParams(window.location.search);
      if (params.get("difficulty")) state.difficulty = params.get("difficulty");
      if (params.get("topic")) state.topic = params.get("topic");
      if (params.get("q")) {
        state.q = params.get("q");
        if (search) search.value = state.q;
      }
    } catch (e) { /* 老浏览器忽略 */ }

    apply();
  }

  /* ---------- 题目页答题 ---------- */

  var STORE_KEY = "qb.answers.v1";

  function readStore() {
    try {
      return JSON.parse(window.localStorage.getItem(STORE_KEY) || "{}");
    } catch (e) {
      return {};
    }
  }

  function writeStore(obj) {
    try {
      window.localStorage.setItem(STORE_KEY, JSON.stringify(obj));
    } catch (e) { /* 隐私模式忽略 */ }
  }

  /* ---------- 计时器（每题建议用时 + 历次平均） ---------- */

  var TIMES_KEY = "qb.times.v1";

  function readTimes() {
    try {
      return JSON.parse(localStorage.getItem(TIMES_KEY) || "{}") || {};
    } catch (e) {
      return {};
    }
  }

  function writeTimes(obj) {
    try {
      localStorage.setItem(TIMES_KEY, JSON.stringify(obj));
    } catch (e) {}
  }

  function fmtSec(sec) {
    var m = Math.floor(sec / 60);
    var s = sec % 60;
    return m + ":" + (s < 10 ? "0" : "") + s;
  }

  function initTimer() {
    var box = document.querySelector("[data-timer]");
    if (!box) return;
    var qid = box.getAttribute("data-qid");
    var target = parseInt(box.getAttribute("data-target"), 10) || 120;
    var clock = box.querySelector("[data-clock]");
    var stateEl = box.querySelector("[data-timer-state]");
    var resetBtn = box.querySelector("[data-timer-reset]");
    var modeBox = box.querySelector("[data-timer-mode]");
    var timedOn = false;
    try {
      timedOn = localStorage.getItem("qb.timed") === "1";
    } catch (e) {}
    if (modeBox) modeBox.checked = timedOn;
    if (modeBox) {
      modeBox.addEventListener("change", function () {
        timedOn = modeBox.checked;
        try {
          localStorage.setItem("qb.timed", timedOn ? "1" : "0");
        } catch (e) {}
        box.classList.remove("is-over");
        if (running) stateEl.textContent = "计时中…";
      });
    }
    var start = Date.now();
    var running = true;
    var timerId = null;

    var store = readStore();
    var answeredBefore = !!(store[qid] && /^[ABCD]$/.test(store[qid]));

    function elapsed() {
      return Math.floor((Date.now() - start) / 1000);
    }

    function tick() {
      if (!running) return;
      var sec = elapsed();
      clock.textContent = fmtSec(sec);
      var slow = sec > target * 1.2;
      box.classList.toggle("is-slow", slow);
      if (!timedOn) {
        if (slow) stateEl.textContent = "已超出建议用时，注意节奏";
        return;
      }
      // 限时模式：到点提示，1.5 倍自动收卷
      if (sec >= Math.round(target * 1.5)) {
        box.classList.add("is-over");
        stateEl.textContent = "已超时 1.5 倍，自动显示答案";
        if (running) stop("timeout");
        forceReveal();
        return;
      }
      if (sec >= target) {
        box.classList.add("is-over");
        stateEl.textContent = "已到建议用时（限时模式），请尽快作答";
      } else if (slow) {
        stateEl.textContent = "已超出建议用时，注意节奏";
      }
    }

    function stop(reason) {
      if (!running) return;
      running = false;
      if (timerId) clearInterval(timerId);
      var sec = Math.max(1, elapsed());
      clock.textContent = fmtSec(sec);
      var ratio = sec / target;
      var cls, msg;
      if (ratio <= 0.9) {
        cls = "ok";
        msg = "快于建议用时";
      } else if (ratio <= 1.2) {
        cls = "mid";
        msg = "接近建议用时";
      } else {
        cls = "warn";
        msg = "超出建议用时 " + Math.round((ratio - 1) * 100) + "%";
      }
      var times = readTimes();
      var hist = (times[qid] || []).slice(-19);
      hist.push(sec);
      times[qid] = hist;
      writeTimes(times);
      var sum = hist.reduce(function (a, b) {
        return a + b;
      }, 0);
      var avg = Math.round(sum / hist.length);
      var extra = hist.length > 1 ? "；历次平均 " + fmtSec(avg) + "（" + hist.length + " 次）" : "";
      if (reason === "timeout") {
        msg = "超时自动收卷（" + fmtSec(sec) + " / 建议 ≤ " + fmtSec(target) + "）";
        cls = "warn";
      }
      stateEl.className = "qtimer-state " + cls;
      stateEl.textContent = msg + extra;
      if (ratio > 1.2) box.classList.add("is-slow");
      if (resetBtn) resetBtn.hidden = false;
    }

    document.addEventListener("qb:answered", function (ev) {
      if (ev.detail && ev.detail.qid === qid) stop();
    });

    function forceReveal() {
      var btn = document.querySelector("[data-reveal]");
      if (btn && !btn.hidden) {
        btn.click();
        return true;
      }
      var opt = document.querySelector("[data-option]");
      if (opt) {
        var box2 = document.querySelector("[data-answer-box]");
        if (box2) box2.hidden = false;
        notifyAnswered(qid);
        return true;
      }
      return false;
    }

    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        start = Date.now();
        running = true;
        box.classList.remove("is-slow");
        stateEl.className = "qtimer-state";
        stateEl.textContent = "计时中…";
        clock.textContent = "0:00";
        resetBtn.hidden = true;
        tick();
      });
    }

    if (answeredBefore) {
      running = false;
      clock.textContent = "--:--";
      stateEl.className = "qtimer-state mid";
      stateEl.textContent = "本题之前已作答；要重新计时请点右侧按钮";
      if (resetBtn) resetBtn.hidden = false;
      return;
    }

    timerId = setInterval(tick, 500);
    tick();
  }

  function notifyAnswered(qid) {
    document.dispatchEvent(new CustomEvent("qb:answered", { detail: { qid: qid } }));
  }

  function initQuestion() {
    var main = document.querySelector("[data-question]");
    if (!main) return;

    var id = main.getAttribute("data-question");
    var answer = main.getAttribute("data-answer");
    var opts = Array.prototype.slice.call(main.querySelectorAll("[data-option]"));
    var revealBtn = document.querySelector("[data-reveal]");
    var answerBox = document.querySelector("[data-answer-box]");
    var verdictEl = document.querySelector("[data-verdict]");
    var hintEl = document.querySelector("[data-hint]");

    if (!opts.length) {
      // 结构化大题：没有选项，只需要展开评分细则
      function openAnswer() {
        if (!answerBox) return;
        answerBox.hidden = false;
        if (revealBtn) revealBtn.hidden = true;
        notifyAnswered(id);
        if (hintEl) hintEl.hidden = true;
      }
      if (revealBtn) revealBtn.addEventListener("click", openAnswer);
      document.addEventListener("keydown", function (ev) {
        if (ev.metaKey || ev.ctrlKey || ev.altKey) return;
        var tag = (ev.target && ev.target.tagName) || "";
        if (tag === "INPUT" || tag === "TEXTAREA") return;
        if (ev.key === " " && answerBox && answerBox.hidden) {
          openAnswer();
          ev.preventDefault();
        }
      });
      return;
    }


    var chosen = null;
    var revealed = false;

    function paint() {
      opts.forEach(function (btn) {
        var key = btn.getAttribute("data-option");
        btn.classList.remove("is-selected", "is-correct", "is-wrong");
        if (key === chosen) btn.classList.add("is-selected");
        if (revealed) {
          if (key === answer) btn.classList.add("is-correct");
          else if (key === chosen) btn.classList.add("is-wrong");
          btn.setAttribute("disabled", "disabled");
        } else {
          btn.removeAttribute("disabled");
        }
      });
    }

    function showVerdict() {
      if (!answerBox) return;
      answerBox.hidden = false;
      if (verdictEl) {
        if (!chosen) {
          verdictEl.textContent = "正确答案：" + answer;
          verdictEl.style.color = "";
        } else if (chosen === answer) {
          verdictEl.textContent = "回答正确 — 正确答案：" + answer;
        } else {
          verdictEl.textContent = "回答错误 — 你选了 " + chosen + "，正确答案：" + answer;
        }
      }
      if (revealBtn) revealBtn.hidden = true;
      if (hintEl) hintEl.hidden = true;
    }

    function choose(key) {
      chosen = key;
      revealed = true;
      paint();
      showVerdict();
      var store = readStore();
      store[id] = key;
      writeStore(store);
      notifyAnswered(id);
    }

    opts.forEach(function (btn) {
      btn.addEventListener("click", function () {
        choose(btn.getAttribute("data-option"));
      });
    });

    if (revealBtn) {
      revealBtn.addEventListener("click", function () {
        revealed = true;
        paint();
        showVerdict();
        notifyAnswered(id);
      });
    }

    document.addEventListener("keydown", function (ev) {
      if (ev.metaKey || ev.ctrlKey || ev.altKey) return;
      var tag = (ev.target && ev.target.tagName) || "";
      if (tag === "INPUT" || tag === "TEXTAREA") return;
      var key = ev.key.toUpperCase();
      if (key >= "A" && key <= "D") {
        choose(key);
        ev.preventDefault();
      } else if (key >= "1" && key <= "4" && !revealed) {
        choose("ABCD".charAt(Number(key) - 1));
        ev.preventDefault();
      } else if (key === " " && !revealed) {
        revealed = true;
        paint();
        showVerdict();
        notifyAnswered(id);
        ev.preventDefault();
      }
    });

    // 恢复上次作答
    var store = readStore();
    if (store[id] && /^[ABCD]$/.test(store[id])) {
      chosen = store[id];
      revealed = true;
      paint();
      showVerdict();
    } else {
      paint();
    }
  }

  /* ---------- 启动 ---------- */

  function boot() {
    renderMath(document.body);
    initIndex();
    initQuestion();
    initTimer();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
