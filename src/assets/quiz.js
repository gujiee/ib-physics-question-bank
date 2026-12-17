/* 自适应测验：按"全对就加难度、出错就降难度补漏"的阶梯出题。
   数据由 build_site.py 内嵌在 quiz.html 的 window.QB_QUIZ 里，
   因此 file:// 直接打开也能跑（不依赖 fetch）。 */
(function () {
  "use strict";

  var DATA = window.QB_QUIZ || {};
  var ALL = DATA.questions || [];
  var TOPICS = DATA.topics || [];
  var GAPS = DATA.gaps || {};
  var DIFF_NAME = DATA.diffName || {};

  var STAGES = {
    L3: { diff: 3, n: 3, title: "第 1 阶段 · 难度 3", sub: "两步推理", pass: "L4", fail: "R2", targeted: false },
    L4: { diff: 4, n: 2, title: "第 2 阶段 · 难度 4", sub: "多步综合", pass: "L5", fail: "S4", targeted: false },
    L5: { diff: 5, n: 1, title: "第 3 阶段 · 难度 5", sub: "综合压轴", pass: "END_MASTER", fail: "END_NEAR", targeted: false },
    S4: { diff: 3, n: 3, title: "巩固阶段 · 难度 3", sub: "针对错题补漏", pass: "END_SOLID", fail: "R2", targeted: true },
    R2: { diff: 2, n: 4, title: "补基础 · 难度 2", sub: "按薄弱点选题", pass: "END_FIXED", fail: "R1", targeted: true },
    R1: { diff: 1, n: 5, title: "回归基础 · 难度 1", sub: "按薄弱点选题", pass: "END_FIXED", fail: "END_REVIEW", targeted: true }
  };

  var app = document.getElementById("quiz-app");
  var state = null;

  // ---------------------------------------------------------------- 工具

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  function renderMath(root) {
    if (window.renderMathInElement) {
      window.renderMathInElement(root, {
        delimiters: [
          { left: "$$", right: "$$", display: true },
          { left: "$", right: "$", display: false },
          { left: "\\(", right: "\\)", display: false },
          { left: "\\[", right: "\\]", display: true }
        ],
        throwOnError: false
      });
    }
  }

  function plain(s) {
    return String(s || "")
      .replace(/\$+/g, "")
      .replace(/\\[a-zA-Z]+/g, " ")
      .replace(/[{}\\]/g, " ")
      .replace(/\s+/g, " ")
      .trim();
  }

  function rand() {                       // 可复现的伪随机，保证同一局顺序稳定
    state.seed = (state.seed * 1103515245 + 12345) % 2147483648;
    return state.seed / 2147483648;
  }

  function shuffle(arr) {
    var a = arr.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(rand() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }

  function diffDots(level) {
    var out = '<span class="qdiff">';
    for (var i = 1; i <= 5; i++) out += '<i class="' + (i <= level ? "on" : "") + '"></i>';
    return out + "</span>";
  }

  function topicInfo(id) {
    for (var i = 0; i < TOPICS.length; i++) if (TOPICS[i].id === id) return TOPICS[i];
    return { id: id, name: id, color: "#334155" };
  }

  // ------------------------------------------------------------- 选题

  function pool(topic, diff) {
    return ALL.filter(function (q) {
      return q.topic === topic && q.difficulty === diff && state.used.indexOf(q.id) < 0;
    });
  }

  function weakGaps() {
    return Object.keys(state.weak).sort(function (a, b) { return state.weak[b] - state.weak[a]; });
  }

  function pick(stage) {
    var gaps = stage.targeted ? weakGaps() : [];
    var list = pool(state.topic, stage.diff);

    if (gaps.length) {
      list = list.map(function (q) {
        var hit = 0;
        (q.covers || []).forEach(function (g) { if (gaps.indexOf(g) >= 0) hit += 1; });
        return { q: q, hit: hit };
      }).sort(function (a, b) { return b.hit - a.hit; }).map(function (x) { return x.q; });
    } else {
      list = shuffle(list);
    }

    // 该难度题目不够时，用相邻难度补足，并在界面上说明
    var out = list.slice(0, stage.n);
    var short = stage.n - out.length;
    var filled = 0;
    if (short > 0) {
      [stage.diff - 1, stage.diff + 1, stage.diff - 2, stage.diff + 2].forEach(function (d) {
        if (short <= 0 || d < 1 || d > 5) return;
        shuffle(pool(state.topic, d)).forEach(function (q) {
          if (short <= 0) return;
          out.push(q); state.used.push(q.id); short -= 1; filled += 1;
        });
      });
    }
    return { questions: out, filled: filled };
  }

  function availability(topic) {
    var counts = {};
    for (var d = 1; d <= 5; d++) counts[d] = poolStatic(topic, d);
    return counts;
  }

  function poolStatic(topic, diff) {
    return ALL.filter(function (q) { return q.topic === topic && q.difficulty === diff; }).length;
  }

  // ------------------------------------------------------------- 渲染

  function screenStart() {
    var cards = TOPICS.map(function (t) {
      var counts = availability(t.id);
      var total = 0, need = 10;
      for (var d = 1; d <= 5; d++) total += counts[d];
      var ok = total >= need && counts[1] >= 5 && counts[2] >= 4 && counts[3] >= 3 && counts[4] >= 2 && counts[5] >= 1;
      var seq = [1, 2, 3, 4, 5].map(function (d) { return counts[d] || 0; }).join(" / ");
      var bars = '<span class="lv"><b>D1–D5</b>' + seq + "</span>";
      return (
        '<button class="topic-card' + (ok ? "" : " is-off") + '" data-topic="' + t.id + '"' + (ok ? "" : " disabled") + ">" +
        '<span class="topic-name"><span class="dot" style="background:' + t.color + '"></span>' + esc(t.name) + "</span>" +
        '<span class="topic-counts">' + bars + "</span>" +
        '<span class="topic-note">' + (ok ? "共 " + total + " 题，可开始" : "题目不足（" + total + " 题），补齐后开放") + "</span>" +
        "</button>"
      );
    }).join("");

    app.innerHTML =
      '<section class="quiz-hero">' +
      "<h1>自适应测验</h1>" +
      '<p class="quiz-lead">选一个知识点，系统从<b>难度 3</b> 开始摸底：全对就上调难度，答错就按你出错的考点降档补漏，最后给出一份薄弱点报告。</p>' +
      '<div class="ladder">' +
      '<div class="ladder-row"><span class="ladder-tag">正常路径</span>' +
      '<span class="step">难度 3 · 3 题</span><i>→</i><span class="step">难度 4 · 2 题</span><i>→</i><span class="step">难度 5 · 1 题</span><i>→</i><span class="step end">通关</span></div>' +
      '<div class="ladder-row"><span class="ladder-tag">出错时</span>' +
      '<span class="step down">按错题考点 · 难度 2 · 4 题</span><i>→</i><span class="step down">仍有错 · 难度 1 · 5 题</span><i>→</i><span class="step end">报告</span></div>' +
      "</div>" +
      '<p class="quiz-tip">难度 4 阶段若答错，会先回到难度 3 做 3 道同考点的题；纸面上每题只告诉对错，阶段结束再逐题给解析。</p>' +
      "</section>" +
      '<section class="quiz-pick"><h2>选择知识点</h2><div class="topic-grid">' + cards + "</div></section>";

    app.querySelectorAll(".topic-card").forEach(function (btn) {
      btn.addEventListener("click", function () { startQuiz(btn.getAttribute("data-topic")); });
    });
  }

  function startQuiz(topic) {
    state = {
      topic: topic,
      stageId: "L3",
      stage: null,
      queue: [],
      index: 0,
      answers: [],
      used: [],
      weak: {},
      timeline: [],
      seed: 20260101 + Math.floor(Math.random() * 9999),
      filled: 0
    };
    startStage("L3");
  }

  function startStage(id) {
    var stage = STAGES[id];
    state.stageId = id;
    state.stage = stage;
    var picked = pick(stage);
    state.queue = picked.questions;
    state.filled = picked.filled;
    state.index = 0;
    state.answers = [];
    state.queue.forEach(function (q) { state.used.push(q.id); });
    if (!state.queue.length) { finishQuiz("END_REVIEW", "该难度的题目已经用完了。"); return; }
    screenQuestion();
  }

  // The published image directory is flat. Older datasets retain source paths.
  function quizImage(image, fallback) {
    if (!image || !image.src) return "";
    var name = image.src.split(/[\\/]/).pop();
    var alt = esc(image.alt || fallback).replace(/"/g, "&quot;");
    return '<figure class="figure"><img src="assets/img/' + encodeURIComponent(name) +
      '" alt="' + alt + '">' +
      (image.caption ? "<figcaption>" + esc(image.caption) + "</figcaption>" : "") + "</figure>";
  }

  function optionImage(q) {
    if (q.options_image) return q.options_image;
    // Compatibility with previously published quiz pages without options_image.
    if (["A","B","C","D"].every(function (k) { return !q.options || !q.options[k]; })) {
      return { src: q.id + "-options.png" };
    }
    return null;
  }

  function questionImages(q) {
    return quizImage(q.figure, "题目示意图") + quizImage(optionImage(q), "选项 A、B、C、D");
  }

  function screenQuestion() {
    var q = state.queue[state.index];
    var stage = state.stage;
    var total = state.queue.length;
    var dots = "";
    for (var i = 0; i < total; i++) {
      dots += '<span class="pdot' + (i < state.index ? (state.answers[i].ok ? " ok" : " bad") : i === state.index ? " now" : "") + '"></span>';
    }

    var imageMode = !!optionImage(q);
    var opts = ["A", "B", "C", "D"].map(function (k) {
      return '<button type="button" class="opt" data-opt="' + k + '"><span class="letter">' + k + "</span>" +
        (imageMode ? "" : '<span class="body">' + esc(q.options[k]) + "</span>") + "</button>";
    }).join("");

    app.innerHTML =
      '<div class="quiz-bar">' +
      "<div><b>" + esc(stage.title) + "</b><span class=\"quiz-sub\">" + esc(stage.sub) + " · " + total + " 题</span></div>" +
      '<div class="quiz-dots">' + dots + "</div></div>" +
      (state.filled ? '<p class="quiz-warn">该难度的题不够，已用相邻难度的题补足 ' + state.filled + " 道。</p>" : "") +
      '<article class="qmain quiz-q" data-qid="' + esc(q.id) + '">' +
      '<div class="qmeta"><span class="qnum">第 ' + (state.index + 1) + " / " + total + " 题</span>" +
      '<span class="topic" style="--topic-color:' + topicInfo(q.topic).color + '">' + esc(topicInfo(q.topic).name) + "</span>" +
      '<span class="qsub">' + esc(q.subtopic || "") + "</span></div>" +
      '<p class="qstem">' + esc(q.stem) + "</p>" + questionImages(q) +
      '<div class="options' + (imageMode ? " options-chips" : "") + '">' + opts + "</div>" +
      '<p class="quiz-feedback" data-feedback hidden></p>' +
      "</article>" +
      '<div class="quiz-actions"><button class="btn btn-primary" data-action="next" disabled>下一题</button></div>';

    renderMath(app);

    app.querySelectorAll(".opt").forEach(function (btn) {
      btn.addEventListener("click", function () { choose(btn.getAttribute("data-opt")); });
    });
    app.querySelector('[data-action="next"]').addEventListener("click", nextQuestion);
  }

  function choose(choice) {
    var q = state.queue[state.index];
    if (state.answers[state.index]) return;
    var ok = choice === q.answer;
    var gap = null;
    if (!ok) {
      var d = (q.diagnostics || {})[choice];
      gap = (d && d.gap) || (q.covers || [])[0] || null;
      if (gap) state.weak[gap] = (state.weak[gap] || 0) + 1;
    }
    state.answers[state.index] = { choice: choice, ok: ok, gap: gap };

    app.querySelectorAll(".opt").forEach(function (btn) {
      var k = btn.getAttribute("data-opt");
      btn.classList.add("is-locked");
      if (k === choice) btn.classList.add(ok ? "is-correct" : "is-wrong");
    });
    var fb = app.querySelector("[data-feedback]");
    fb.hidden = false;
    fb.className = "quiz-feedback " + (ok ? "ok" : "bad");
    fb.innerHTML = ok
      ? "✓ 正确"
      : "✗ 答错了 —— 正确答案是 <b>" + esc(q.answer) + "</b>，解析在阶段小结里。";
    var next = app.querySelector('[data-action="next"]');
    next.disabled = false;
    next.focus();
  }

  function nextQuestion() {
    if (state.index + 1 < state.queue.length) {
      state.index += 1;
      screenQuestion();
    } else {
      screenStageSummary();
    }
  }

  function screenStageSummary() {
    var stage = state.stage;
    var okCount = state.answers.filter(function (a) { return a.ok; }).length;
    var all = okCount === state.queue.length;
    state.timeline.push({ id: state.stageId, title: stage.title, ok: okCount, total: state.queue.length });

    var review = state.queue.map(function (q, i) {
      var a = state.answers[i];
      var diag = !a.ok && (q.diagnostics || {})[a.choice];
      return (
        '<details class="review-item ' + (a.ok ? "ok" : "bad") + '"' + (a.ok ? "" : " open") + '>' +
        "<summary>" + (a.ok ? "✓" : "✗") + " 第 " + (i + 1) + " 题 · " + esc(q.subtopic || plain(q.stem).slice(0, 28)) +
        "<span class=\"review-ans\">你的答案 " + esc(a.choice) + " · 正确答案 " + esc(q.answer) + "</span></summary>" +
        '<div class="review-body"><p class="stem-small">' + esc(q.stem) + "</p>" + questionImages(q) +
        '<p class="review-exp"><b>解析：</b>' + esc(q.explanation || "") + "</p>" +
        (diag ? '<p class="review-diag"><b>诊断：</b>' + esc(diag.why || "") + "</p>" : "") +
        "</div></details>"
      );
    }).join("");

    var nextId = all ? stage.pass : stage.fail;
    var finished = nextId.indexOf("END_") === 0;
    var nextLabel = finished ? "查看测验报告" : STAGES[nextId] ? "进入" + STAGES[nextId].title.replace(/^第 \d 阶段 · /, "") + "（" + STAGES[nextId].n + " 题）" : "继续";

    app.innerHTML =
      '<div class="quiz-bar"><div><b>' + esc(stage.title) + "</b><span class=\"quiz-sub\">阶段结束</span></div>" +
      '<div class="quiz-score ' + (all ? "ok" : "bad") + '">' + okCount + " / " + state.queue.length + " 正确</div></div>" +
      '<section class="qmain">' +
      "<h2>" + (all ? "本阶段全部答对" : "本阶段有 " + (state.queue.length - okCount) + " 道答错") + "</h2>" +
      '<p class="quiz-lead">' +
      (all ? "按规则进入下一阶段。" : "系统已按你答错的选项定位考点，下一步会针对这些考点出题。") +
      "</p>" +
      '<div class="review-list">' + review + "</div>" +
      "</section>" +
      '<div class="quiz-actions"><button class="btn btn-primary" data-action="next-stage">' + esc(nextLabel) + "</button></div>";

    renderMath(app);
    app.querySelector('[data-action="next-stage"]').addEventListener("click", function () {
      if (finished) finishQuiz(nextId);
      else startStage(nextId);
    });
  }

  var VERDICTS = {
    END_MASTER: {
      title: "完全掌握",
      text: "难度 3 → 4 → 5 全部一次通过，这个知识点已经达到 HL 高难度要求。"
    },
    END_NEAR: {
      title: "接近掌握",
      text: "难度 3、4 都通过了，只在压轴的难度 5 上失手；这类题通常需要多步建模，建议用解析里的思路再复述一遍。"
    },
    END_SOLID: {
      title: "巩固到位",
      text: "难度 4 出错后，同考点的难度 3 题目已全部做对，说明缺的是一步推理的稳定性，而不是概念本身。"
    },
    END_FIXED: {
      title: "基础已补上",
      text: "按薄弱点降档补漏后全部答对。建议隔 2–3 天重做一次本测验，确认不是短时记忆。"
    },
    END_REVIEW: {
      title: "需要系统复习",
      text: "降到难度 1 仍有错误，说明这个知识点存在概念级漏洞，建议先看下面的考点提示，再做课本例题。"
    }
  };

  function finishQuiz(reason, extraText) {
    var v = VERDICTS[reason] || VERDICTS.END_REVIEW;
    var gaps = weakGaps();
    var gapHtml = gaps.map(function (g) {
      var info = GAPS[g] || { name: g, advice: "" };
      return (
        '<li><b>' + esc(info.name) + "</b>" +
        '<span class="gap-count">错 ' + state.weak[g] + " 次</span>" +
        (info.advice ? '<p class="gap-advice">' + esc(info.advice) + "</p>" : "") +
        "</li>"
      );
    }).join("");
    if (!gapHtml) gapHtml = '<li class="gap-none">没有定位到薄弱点 —— 全部答对了。</li>';

    var timeline = state.timeline.map(function (t) {
      return '<li><span>' + esc(t.title) + "</span><b>" + t.ok + " / " + t.total + "</b></li>";
    }).join("");

    app.innerHTML =
      '<section class="report">' +
      '<p class="report-kicker">测验报告 · ' + esc(topicInfo(state.topic).name) + "</p>" +
      "<h1>" + esc(v.title) + "</h1>" +
      '<p class="quiz-lead">' + esc(v.text) + (extraText ? " " + esc(extraText) : "") + "</p>" +
      '<div class="report-grid">' +
      '<div class="report-col"><h3>阶段记录</h3><ul class="timeline">' + timeline + "</ul></div>" +
      '<div class="report-col"><h3>薄弱考点</h3><ul class="gaps">' + gapHtml + "</ul></div>" +
      "</div>" +
      '<div class="quiz-actions">' +
      '<button class="btn btn-primary" data-action="restart">再测一次</button>' +
      '<a class="btn btn-ghost" href="index.html?topic=' + encodeURIComponent(state.topic) + '">去看这个知识点的题目</a>' +
      "</div></section>";

    renderMath(app);
    app.querySelector('[data-action="restart"]').addEventListener("click", screenStart);
  }

  // ------------------------------------------------------------- 启动

  if (!app) return;
  if (!ALL.length) {
    app.innerHTML = '<p class="quiz-warn">没有可用的题目数据。</p>';
    return;
  }
  screenStart();
})();
