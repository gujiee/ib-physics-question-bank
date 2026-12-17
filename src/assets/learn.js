/* Recall Ladder —— 诊断 / 阶梯训练 / 间隔复习 / 书面反馈
 * 数据由 build_site.py 内嵌为 window.RL_DATA（file:// 下不能 fetch JSON）
 */
(function () {
  "use strict";

  var D = window.RL_DATA;
  if (!D) return;

  var STORE_KEY = "rl.state.v2";
  var INTERVALS = [1, 3, 7, 16, 35]; // 天：掌握一级，往后跳一档

  var root = document.getElementById("rl-root");
  var session = null; // 当前会话

  // ---------------------------------------------------------------- 工具
  function el(tag, attrs, kids) {
    var n = document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (k) {
        if (k === "class") n.className = attrs[k];
        else if (k === "html") n.innerHTML = attrs[k];
        else if (k === "text") n.textContent = attrs[k];
        else if (k.slice(0, 2) === "on") n.addEventListener(k.slice(2), attrs[k]);
        else n.setAttribute(k, attrs[k]);
      });
    }
    (kids || []).forEach(function (c) {
      if (c == null) return;
      n.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
    });
    return n;
  }

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  function math(root_) {
    if (window.renderMathInElement) {
      try {
        window.renderMathInElement(root_, {
          delimiters: [
            { left: "$$", right: "$$", display: true },
            { left: "$", right: "$", display: false },
            { left: "\\(", right: "\\)", display: false },
            { left: "\\[", right: "\\]", display: true }
          ],
          throwOnError: false
        });
      } catch (e) {}
    }
  }

  function today() {
    var d = new Date();
    d.setHours(0, 0, 0, 0);
    return d;
  }
  function iso(d) {
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }
  function addDays(base, n) {
    var d = new Date(base.getTime());
    d.setDate(d.getDate() + n);
    return d;
  }
  function daysFromNow(isoStr) {
    var p = isoStr.split("-");
    var d = new Date(+p[0], +p[1] - 1, +p[2]);
    return Math.round((d - today()) / 86400000);
  }

  // ---------------------------------------------------------------- 状态
  function load() {
    try {
      return JSON.parse(localStorage.getItem(STORE_KEY) || "{}");
    } catch (e) {
      return {};
    }
  }
  function save(st) {
    try {
      localStorage.setItem(STORE_KEY, JSON.stringify(st));
    } catch (e) {}
  }
  function topicState(st, tid) {
    if (!st.topics) st.topics = {};
    if (!st.topics[tid]) {
      st.topics[tid] = { level: 0, due: null, attempts: 0, correct: 0, byDiff: {}, last: null };
    }
    return st.topics[tid];
  }

  // ---------------------------------------------------------------- 题源
  function topicQuestions(tid, diff, used) {
    var t = D.topics[tid];
    if (!t) return [];
    var ids = (t.by_difficulty[String(diff)] || []).filter(function (id) {
      return !used[id];
    });
    return ids;
  }

  // 同 section → 同 chapter → 全部，逐级放宽，并标记跨主题补题
  function pickAny(tid, diff, used) {
    var t = D.topics[tid];
    if (!t) return null;
    var pool = topicQuestions(tid, diff, used);
    if (pool.length) return { id: pool[0], exact: true };

    var sameSection = Object.keys(D.topics).filter(function (k) {
      return D.topics[k].section === t.section;
    });
    for (var i = 0; i < sameSection.length; i++) {
      var p = topicQuestions(sameSection[i], diff, used);
      if (p.length) return { id: p[0], exact: false, via: sameSection[i] };
    }
    var sameChapter = Object.keys(D.topics).filter(function (k) {
      return D.topics[k].chapter === t.chapter;
    });
    for (var j = 0; j < sameChapter.length; j++) {
      var p2 = topicQuestions(sameChapter[j], diff, used);
      if (p2.length) return { id: p2[0], exact: false, via: sameChapter[j] };
    }
    // 最后：任意题目的相邻难度
    var all = Object.keys(D.questions);
    for (var k = 0; k < all.length; k++) {
      if (!used[all[k]] && D.questions[all[k]].difficulty === diff) {
        return { id: all[k], exact: false, via: null };
      }
    }
    return null;
  }

  function shuffled(arr) {
    var a = arr.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = a[i];
      a[i] = a[j];
      a[j] = t;
    }
    return a;
  }

  // ---------------------------------------------------------------- 首页
  function renderHome() {
    var st = load();
    root.innerHTML = "";

    var hero = el("section", { class: "rl-hero" }, [
      el("h1", { text: "Recall Ladder" }),
      el("p", {
        class: "rl-lead",
        text: "按知识点诊断 → 阶梯加难 / 降档补漏 → 按遗忘曲线安排复习 → 生成书面反馈。选一个最小知识点开始。"
      })
    ]);
    root.appendChild(hero);

    // 复习提醒
    var due = Object.keys(st.topics || {})
      .filter(function (tid) {
        return D.topics[tid] && st.topics[tid].due && daysFromNow(st.topics[tid].due) <= 0;
      })
      .sort(function (a, b) {
        return st.topics[a].due < st.topics[b].due ? -1 : 1;
      });

    if (due.length) {
      var box = el("section", { class: "rl-due" }, [
        el("h2", { text: "今天该复习（" + due.length + " 个知识点）" })
      ]);
      var list = el("div", { class: "rl-due-list" });
      due.slice(0, 6).forEach(function (tid) {
        var t = D.topics[tid];
        list.appendChild(
          el("div", { class: "rl-due-item" }, [
            el("div", {}, [
              el("b", { text: t.name_zh }),
              el("span", { class: "rl-due-meta", text: " 第 " + st.topics[tid].level + " 级 · 到期 " + st.topics[tid].due })
            ]),
            el("button", {
              class: "btn btn-primary",
              text: "复习",
              onclick: function () {
                startSession(tid, true);
              }
            })
          ])
        );
      });
      box.appendChild(list);
      root.appendChild(box);
    }

    // 三级选择
    var picker = el("section", { class: "rl-picker" }, [el("h2", { text: "选择知识点（三级）" })]);
    var chapBox = el("div", { class: "rl-chapters" });
    var secBox = el("div", { class: "rl-sections" });
    var topBox = el("div", { class: "rl-topics" });
    picker.appendChild(chapBox);
    picker.appendChild(secBox);
    picker.appendChild(topBox);
    root.appendChild(picker);

    var cur = { chapter: null, section: null };

    function renderChapters() {
      chapBox.innerHTML = "";
      D.chapters.forEach(function (c) {
        var count = 0;
        Object.keys(D.topics).forEach(function (tid) {
          if (D.topics[tid].chapter === c.id) count += D.topics[tid].count;
        });
        chapBox.appendChild(
          el(
            "button",
            {
              class: "rl-tab" + (cur.chapter === c.id ? " is-on" : ""),
              onclick: function () {
                cur.chapter = c.id;
                cur.section = null;
                renderChapters();
                renderSections();
                topBox.innerHTML = "";
              }
            },
            [el("b", { text: c.id + ". " + c.name_zh }), el("span", { class: "rl-count", text: count + " 题" })]
          )
        );
      });
    }

    function renderSections() {
      secBox.innerHTML = "";
      if (!cur.chapter) return;
      var ch = D.chapters.filter(function (c) {
        return c.id === cur.chapter;
      })[0];
      ch.sections.forEach(function (s) {
        var count = 0;
        Object.keys(D.topics).forEach(function (tid) {
          var t = D.topics[tid];
          if (t.section === s.id) count += t.count;
        });
        if (!count) return;
        secBox.appendChild(
          el(
            "button",
            {
              class: "rl-chip" + (cur.section === s.id ? " is-on" : ""),
              onclick: function () {
                cur.section = s.id;
                renderSections();
                renderTopics();
              }
            },
            [el("span", { text: s.id + " " + s.name_zh }), el("em", { text: count })]
          )
        );
      });
    }

    function renderTopics() {
      topBox.innerHTML = "";
      if (!cur.section) return;
      Object.keys(D.topics)
        .filter(function (tid) {
          return D.topics[tid].section === cur.section;
        })
        .sort()
        .forEach(function (tid) {
          var t = D.topics[tid];
          var s = topicState(st, tid);
          var status = s.level >= 3 ? "已掌握 " + s.level + " 级" : s.attempts ? "练习中" : "未开始";
          topBox.appendChild(
            el("div", { class: "rl-topic-card" }, [
              el("div", { class: "rl-topic-head" }, [
                el("b", { text: t.name_zh }),
                el("code", { text: t.id })
              ]),
              el("div", { class: "rl-topic-meta", text: t.count + " 题 · " + status + (s.due ? " · 下次 " + s.due : "") }),
              s.slow ? el("div", { class: "rl-topic-slow", text: "⚠ 正确率够但偏慢，建议限时重练" }) : null,
              trendText(tid) ? el("div", { class: "rl-topic-trend", text: trendText(tid) }) : null,
              el("div", { class: "rl-topic-levels" }, [1, 2, 3, 4, 5].map(function (d) {
                var n = (t.by_difficulty[String(d)] || []).length;
                return el("span", { class: "rl-lv" + (n ? "" : " is-zero"), text: "D" + d + ":" + n });
              })),
              el("button", {
                class: "btn btn-primary",
                text: s.attempts ? "继续训练" : "开始训练",
                onclick: function () {
                  startSession(tid, false);
                }
              })
            ])
          );
        });
    }

    renderChapters();
    renderSections();
    math(root);
  }

  // ---------------------------------------------------------------- 训练
  function startSession(tid, isReview) {
    var used = {};
    var s = topicState(load(), tid);
    session = {
      tid: tid,
      isReview: isReview,
      plan: [
        { diff: 3, n: 3, tag: "诊断" },
        { diff: 4, n: 2, tag: "加难" },
        { diff: 5, n: 1, tag: "挑战" }
      ],
      stage: 0,
      qi: 0,
      queue: [],
      log: [],
      used: used,
      startLevel: s.level
    };
    loadStage();
  }

  function loadStage() {
    var st = session;
    var stage = st.plan[st.stage];
    if (!stage) return finishSession();
    st.queue = [];
    st.qi = 0;
    for (var i = 0; i < stage.n; i++) {
      var pick = pickAny(st.tid, stage.diff, st.used);
      if (!pick) break;
      st.used[pick.id] = true;
      st.queue.push({ id: pick.id, exact: pick.exact, via: pick.via });
    }
    if (!st.queue.length) {
      // 该难度没题：跳到下一阶段
      st.stage++;
      return loadStage();
    }
    renderQuestion();
  }

  function renderQuestion() {
    var st = session;
    var stage = st.plan[st.stage];
    var item = st.queue[st.qi];
    var q = D.questions[item.id];
    var t = D.topics[st.tid];
    st.qStart = Date.now();
    st.answered = false;

    root.innerHTML = "";
    var bar = el("div", { class: "rl-bar" }, [
      el("div", {}, [
        el("b", { text: "Recall Ladder" }),
        el("span", { class: "rl-bar-meta", text: " · " + t.name_zh + " · 第 " + (st.stage + 1) + " 阶段（" + stage.tag + " D" + stage.diff + "） · " + (st.qi + 1) + "/" + st.queue.length })
      ]),
      el("button", {
        class: "btn btn-ghost",
        text: "结束本次",
        onclick: function () {
          finishSession();
        }
      })
    ]);
    root.appendChild(bar);

    if (!item.exact) {
      root.appendChild(
        el("p", {
          class: "rl-note",
          text: "该知识点在 D" + stage.diff + " 暂无题，已用" + (item.via ? "同主题相近知识点" : "其它知识点") + "的题补位。"
        })
      );
    }

    var card = el("article", { class: "qmain rl-q", "data-qid": q.id, "data-answer": q.answer, "data-diff": String(q.difficulty) }, [
      el("div", { class: "qmeta" }, [
        el("span", { class: "qid", text: q.id.toUpperCase() }),
        el("span", { class: "qtag", text: "难度 " + q.difficulty }),
        el("span", { class: "rl-clock", text: "本题用时 0:00 / 建议 ≤ " + fmtSec(timeTargetFor(q.difficulty)) })
      ]),
      el("div", { class: "qstem", text: q.stem })
    ]);
    var clockEl = card.querySelector(".rl-clock");
    var clockTimer = setInterval(function () {
      if (st.answered) return;
      var sec = Math.floor((Date.now() - st.qStart) / 1000);
      clockEl.textContent = "本题用时 " + fmtSec(sec) + " / 建议 ≤ " + fmtSec(timeTargetFor(q.difficulty));
      clockEl.className = "rl-clock" + (sec > timeTargetFor(q.difficulty) * 1.2 ? " slow" : "");
    }, 500);
    if (q.figure && q.figure.src) {
      card.appendChild(
        el("figure", { class: "figure" }, [
          el("img", { src: D.base + q.figure.src, alt: q.figure.alt || "" }),
          q.figure.caption ? el("figcaption", { text: q.figure.caption }) : null
        ])
      );
    }

    var opts = el("div", { class: "options" });
    if (q.option_mode === "image" && q.options_image) {
      card.appendChild(el("figure", { class: "figure" }, [el("img", { src: D.base + q.options_image.src, alt: "" })]));
    } else {
      ["A", "B", "C", "D"].forEach(function (k) {
        if (!q.options || !q.options[k]) return;
        opts.appendChild(
          el("button", { class: "opt", "data-k": k }, [
            el("span", { class: "letter", text: k }),
            el("span", { class: "body", text: q.options[k] })
          ])
        );
      });
      card.appendChild(opts);
    }
    card.appendChild(
      el("div", { class: "rl-actions" }, [
        el("button", {
          class: "btn btn-primary",
          text: "显示答案解析",
          onclick: function () {
            revealAnswer(null);
          }
        }),
        el("span", { class: "hint", text: "也可以直接按 A / B / C / D 作答" })
      ])
    );
    var box = el("div", { class: "answer", hidden: "" });
    card.appendChild(box);
    root.appendChild(card);
    math(card);

    var self = this;
    card.querySelectorAll(".opt").forEach(function (b) {
      b.addEventListener("click", function () {
        answer(b.getAttribute("data-k"));
      });
    });
    document.onkeydown = function (e) {
      var k = e.key.toUpperCase();
      if (["A", "B", "C", "D"].indexOf(k) >= 0) answer(k);
      else if (e.code === "Space") {
        e.preventDefault();
        var btn = card.querySelector(".btn-primary");
        if (btn && !btn.disabled) btn.click();
      }
    };

    function answer(k) {
      if (session.answered) return;
      session.answered = true;
      var ok = k === q.answer;
      session.log.push({
        id: q.id,
        diff: q.difficulty,
        chosen: k,
        ok: ok,
        ms: Date.now() - session.qStart,
        exact: item.exact,
        topic: (q.paths && q.paths[0]) || session.tid
      });
      var usedSec = Math.max(1, Math.round((Date.now() - st.qStart) / 1000));
      if (clockTimer) clearInterval(clockTimer);
      clockEl.textContent = "本题用时 " + fmtSec(usedSec) + " / 建议 ≤ " + fmtSec(timeTargetFor(q.difficulty));
      clockEl.className = "rl-clock" + (usedSec > timeTargetFor(q.difficulty) * 1.2 ? " slow" : "");
      saveTime(q.id, usedSec);
      card.querySelectorAll(".opt").forEach(function (b) {
        var bk = b.getAttribute("data-k");
        b.disabled = true;
        if (bk === q.answer) b.classList.add("is-correct");
        if (bk === k && !ok) b.classList.add("is-wrong");
        if (bk === k) b.classList.add("is-selected");
      });
      revealAnswer(k, ok);
    }

    function revealAnswer(k, ok) {
      if (!box.hidden) return;
      box.hidden = false;
      if (clockTimer) clearInterval(clockTimer);
      var diag = k && q.diagnostics ? q.diagnostics[k] : null;
      var head = !k ? "答案与解析" : ok ? "回答正确 — 正确答案：" + q.answer : "回答错误 — 正确答案：" + q.answer + "，你选了 " + k;
      box.className = "answer " + (k ? (ok ? "ok" : "bad") : "");
      box.innerHTML = "";
      box.appendChild(el("h4", { text: head }));
      if (diag && !ok) {
        var gapName = (D.gaps[diag.gap] || {}).name || diag.gap;
        box.appendChild(el("p", { class: "rl-diag", html: "诊断：<b>" + esc(gapName) + "</b> — " + esc(diag.why) }));
      }
      box.appendChild(el("p", { text: q.explanation || "" }));
      var next = el("button", { class: "btn btn-primary", text: session.qi + 1 < session.queue.length ? "下一题" : "完成本阶段" });
      next.addEventListener("click", function () {
        document.onkeydown = null;
        if (session.qi + 1 < session.queue.length) {
          session.qi++;
          renderQuestion();
        } else {
          endStage();
        }
      });
      box.appendChild(next);
      math(box);
    }
  }

  function endStage() {
    var st = session;
    var stage = st.plan[st.stage];
    var mine = st.log.slice(-st.queue.length);
    var wrong = mine.filter(function (r) {
      return !r.ok;
    });
    st.stage++;
    if (wrong.length === 0) {
      if (st.remediated) { st.outcome = "fixed"; return finishSession(); }
      if (st.stage < st.plan.length) return loadStage();
      st.outcome = "mastered";
      return finishSession();
    }
    // 有错：进入补漏（难度 2 ×4，再错 → 难度 1 ×5）
    st.weakTopics = {};
    wrong.forEach(function (r) {
      var q = D.questions[r.id];
      var d = q.diagnostics && q.diagnostics[r.chosen];
      var gap = d && d.gap;
      var tid = gap && D.gapToTopic[gap];
      if (tid && D.topics[tid]) st.weakTopics[tid] = (st.weakTopics[tid] || 0) + 1;
    });
    if (!st.remediated) {
      st.remediated = true;
      st.plan = [
        { diff: 2, n: 4, tag: "降档补漏" },
        { diff: 1, n: 5, tag: "回到基础" }
      ];
      st.stage = 0;
      return loadStage();
    }
    st.outcome = "remediated";
    return finishSession();
  }

  // ---------------------------------------------------------------- 报告
  function finishSession() {
    var st = session;
    if (!st) return;
    document.onkeydown = null;
    var store = load();
    var ts = topicState(store, st.tid);
    var avgMs = st.log.length ? st.log.reduce(function (a, r) {
      return a + (r.ms || 0);
    }, 0) / st.log.length : 0;
    pushTrend(st.tid, Math.max(1, Math.round(avgMs / 1000)), st.log.length);
    var good = st.log.filter(function (r) {
      return r.ok;
    }).length;
    var total = st.log.length;

    // 掌握判定：正确率 + 用时双门槛
    //   正确率门槛：单题答对；本档通过 = 该档正确率 ≥ 80%
    //   用时门槛  ：单题用时 ≤ 建议用时的 1.2 倍算"限时内完成"，本次限时内完成率需 ≥ 70%
    var reachedD5 = st.log.some(function (r) {
      return r.ok && r.diff === 5;
    });
    var allRight = total > 0 && good === total;
    var pct = total ? good / total : 0;
    var onTime = st.log.filter(function (r) {
      return r.ok && (r.ms || 0) <= timeTargetFor(r.diff) * 1200;
    }).length;
    var onTimeRate = total ? onTime / total : 0;
    var overCount = st.log.filter(function (r) {
      return (r.ms || 0) > timeTargetFor(r.diff) * 1200;
    }).length;
    var overRate = total ? overCount / total : 0;
    var slow = overRate > 0.3;

    var lv = allRight && reachedD5 ? 5 : ts.level;
    if (!(allRight && reachedD5)) {
      // 等级 = 本次会话里正确率 ≥80% 的最高难度（没通过 D3 就不会显示成"多步综合"）
      [5, 4, 3, 2, 1].forEach(function (d) {
        var c = ts.byDiff[String(d)];
        if (c && c.n > 0 && c.ok / c.n >= 0.8) {
          lv = Math.max(lv, d);
          return;
        }
      });
      if (!allRight && pct < 0.5) lv = Math.min(lv, 1);
      else if (!allRight) lv = Math.max(1, Math.min(lv, 4));
    }
    // 用时门槛：限时内完成率 < 70% → 等级 -1；< 40% → 再 -1（最低 1 级）
    if (onTimeRate < 0.7) lv = Math.max(1, lv - 1);
    if (onTimeRate < 0.4) lv = Math.max(1, lv - 1);
    ts.level = lv;
    ts.onTimeRate = Math.round(onTimeRate * 100);
    ts.overRate = Math.round(overRate * 100);
    ts.slow = slow;

    ts.attempts += total;
    ts.correct += good;
    st.log.forEach(function (r) {
      var d = String(r.diff);
      ts.byDiff[d] = ts.byDiff[d] || { n: 0, ok: 0 };
      ts.byDiff[d].n++;
      if (r.ok) ts.byDiff[d].ok++;
    });
    ts.last = iso(today());
    var interval = INTERVALS[Math.min(ts.level, INTERVALS.length) - 1] || 1;
    // 用时也参与排程：又错或严重超时 → 明天；答对但偏慢 → 最多 3 天后回练
    var gap;
    if (!allRight || onTimeRate < 0.4) gap = 1;
    else if (slow) gap = Math.min(interval, 3);
    else gap = interval;
    ts.due = iso(addDays(today(), gap));
    save(store);

    renderReport(st, ts, good, total, allRight, reachedD5);
  }

  function adviceFor(st) {
    var lines = [];
    var byDiff = {};
    st.log.forEach(function (r) {
      byDiff[r.diff] = byDiff[r.diff] || { n: 0, bad: 0 };
      byDiff[r.diff].n++;
      if (!r.ok) byDiff[r.diff].bad++;
    });
    var weakGaps = {};
    st.log.forEach(function (r) {
      if (r.ok) return;
      var q = D.questions[r.id];
      var d = q.diagnostics && q.diagnostics[r.chosen];
      if (d && d.gap) {
        weakGaps[d.gap] = weakGaps[d.gap] || { n: 0, why: d.why };
        weakGaps[d.gap].n++;
      }
    });
    Object.keys(weakGaps)
      .sort(function (a, b) {
        return weakGaps[b].n - weakGaps[a].n;
      })
      .slice(0, 3)
      .forEach(function (g) {
        var gname = (D.gaps[g] || {}).name || g;
        lines.push("「" + gname + "」错 " + weakGaps[g].n + " 次：" + (weakGaps[g].why || ""));
      });
    var fast = st.log.filter(function (r) {
      return !r.ok && r.ms < 20000;
    }).length;
    var slow = st.log.filter(function (r) {
      return !r.ok && r.ms > 90000;
    }).length;
    var over = st.log.filter(function (r) {
      return (r.ms || 0) > timeTargetFor(r.diff) * 1200;
    }).length;
    if (over >= 2) {
      lines.push("有 " + over + " 题超出建议用时（1.2 倍以上）：速度是当前瓶颈，建议打开限时模式把本档练到平均用时达标，再往上加难度。");
    }
    if (fast >= 2) lines.push("有多题在 20 秒内就作答并答错，先慢下来读清题干与单位。");
    if (slow >= 2) lines.push("有题目思考超过 90 秒，说明该知识点还没有形成稳定的解题路径，建议先看解析再重做同类题。");
    return lines;
  }

  var TREND_KEY = "rl.trend.v1";

  function loadTrend() {
    try {
      return JSON.parse(localStorage.getItem(TREND_KEY) || "{}") || {};
    } catch (e) {
      return {};
    }
  }

  function saveTrend(obj) {
    try {
      localStorage.setItem(TREND_KEY, JSON.stringify(obj));
    } catch (e) {}
  }

  function pushTrend(tid, avgSec, n) {
    var all = loadTrend();
    var arr = (all[tid] || []).slice(-19);
    arr.push({ d: iso(today()), avg: avgSec, n: n });
    all[tid] = arr;
    saveTrend(all);
  }

  function trendText(tid) {
    var arr = loadTrend()[tid] || [];
    if (arr.length < 2) return "";
    var last = arr.slice(-3);
    var values = last.map(function (x) {
      return fmtSec(x.avg);
    });
    var d0 = last[0].avg;
    var d1 = last[last.length - 1].avg;
    var arrow = d1 < d0 * 0.95 ? "↓ 变快" : d1 > d0 * 1.05 ? "↑ 变慢" : "→ 持平";
    return "近 " + last.length + " 次平均用时：" + values.join(" → ") + "（" + arrow + "）";
  }

  function renderTrend(tid) {
    var raw = loadTrend()[tid] || [];
    // 按日期聚合：同一天练多次只算一天的平均
    var byDate = {};
    raw.forEach(function (x) {
      if (!byDate[x.d]) byDate[x.d] = { d: x.d, sum: 0, n: 0 };
      byDate[x.d].sum += x.avg * (x.n || 1);
      byDate[x.d].n += x.n || 1;
    });
    var arr = Object.keys(byDate)
      .sort()
      .map(function (d) {
        return { d: d, avg: Math.round(byDate[d].sum / byDate[d].n) };
      })
      .slice(-8);

    var wrap = el("section", { class: "rl-trend" }, [el("h3", { text: "用时趋势（每日平均每题用时）" })]);
    if (arr.length < 2) {
      wrap.appendChild(el("p", { class: "hint", text: "再练一次（换个日期更好）就能看到趋势曲线。" }));
      return wrap;
    }
    var w = 520;
    var h = 120;
    var padX = 16;
    var top = 14;
    var bottom = 96;
    var vals = arr.map(function (x) {
      return x.avg;
    });
    var mn = Math.min.apply(null, vals);
    var mx = Math.max.apply(null, vals);
    var span = mx - mn;
    if (span < 4) {
      mn = Math.max(1, mn - 2);
      mx = mx + 2;
      span = mx - mn;
    }
    function px(i) {
      return padX + (i * (w - padX * 2)) / Math.max(1, arr.length - 1);
    }
    function py(v) {
      return bottom - ((v - mn) * (bottom - top)) / span;
    }
    var pts = vals.map(function (v, i) {
      return px(i).toFixed(1) + "," + py(v).toFixed(1);
    }).join(" ");
    var dots = vals.map(function (v, i) {
      return '<circle cx="' + px(i).toFixed(1) + '" cy="' + py(v).toFixed(1) + '" r="3.5" fill="#2f4fd6"></circle>';
    }).join("");
    var grid =
      '<line x1="' + padX + '" y1="' + py(mx) + '" x2="' + (w - padX) + '" y2="' + py(mx) + '" stroke="#e8ecf2"></line>' +
      '<line x1="' + padX + '" y1="' + py(mn) + '" x2="' + (w - padX) + '" y2="' + py(mn) + '" stroke="#e8ecf2"></line>';
    var xlabels =
      '<text x="' + padX + '" y="' + (h - 4) + '" font-size="10" fill="#7a8494">' + arr[0].d.slice(5) + "</text>" +
      '<text x="' + (w - padX) + '" y="' + (h - 4) + '" font-size="10" fill="#7a8494" text-anchor="end">' + arr[arr.length - 1].d.slice(5) + "</text>";
    wrap.appendChild(
      el("div", {
        class: "rl-trend-chart",
        html:
          '<svg viewBox="0 0 ' + w + " " + h + '" preserveAspectRatio="none" role="img" aria-label="平均用时趋势">' +
          grid +
          '<polyline points="' + pts + '" fill="none" stroke="#2f4fd6" stroke-width="2"></polyline>' +
          dots +
          xlabels +
          "</svg>"
      })
    );
    var list = arr
      .slice(-4)
      .map(function (x) {
        return x.d.slice(5) + " " + fmtSec(x.avg);
      })
      .join(" · ");
    wrap.appendChild(el("p", { class: "hint", text: list + "　" + trendText(tid) }));
    return wrap;
  }

  function fmtSec(sec) {
    var m = Math.floor(sec / 60);
    var s = sec % 60;
    return m + ":" + (s < 10 ? "0" : "") + s;
  }

  function timeTargetFor(diff) {
    return { 1: 45, 2: 75, 3: 120, 4: 160, 5: 210 }[diff] || 120;
  }

  function saveTime(qid, sec) {
    try {
      var all = JSON.parse(localStorage.getItem("qb.times.v1") || "{}") || {};
      var hist = (all[qid] || []).slice(-19);
      hist.push(sec);
      all[qid] = hist;
      localStorage.setItem("qb.times.v1", JSON.stringify(all));
    } catch (e) {}
  }

  function judgeCard(st, ts, pct) {
    var onTime = st.log.filter(function (r) {
      return r.ok && (r.ms || 0) <= timeTargetFor(r.diff) * 1200;
    }).length;
    var total = st.log.length || 1;
    var okRate = Math.round(pct || 0);
    var timeRate = Math.round((onTime / total) * 100);
    var avgSec = Math.round(
      st.log.reduce(function (a, r) {
        return a + (r.ms || 0);
      }, 0) / total / 1000
    );
    var avgTarget = Math.round(
      st.log.reduce(function (a, r) {
        return a + timeTargetFor(r.diff);
      }, 0) / total
    );
    var passRate = okRate >= 80;
    var passTime = timeRate >= 70;
    function mark(ok) {
      return el("span", { class: "rl-judge-mark" + (ok ? " ok" : " bad"), text: ok ? "达标" : "未达标" });
    }
    var list = el("ul", { class: "rl-judge-list" }, [
      el("li", {}, [el("b", { text: "正确率 " + okRate + "%" }), mark(passRate), el("span", { class: "hint", text: "（门槛 ≥80%）" })]),
      el("li", {}, [el("b", { text: "限时内完成率 " + timeRate + "%" }), mark(passTime), el("span", { class: "hint", text: "（门槛 ≥70%；单题 ≤ 建议用时的 1.2 倍算限时内）" })]),
      el("li", {}, [el("b", { text: "平均用时 " + fmtSec(avgSec) }), el("span", { class: "hint", text: "（本组建议平均 " + fmtSec(avgTarget) + "）" })]),
      el("li", {}, [el("b", { text: "本次判定：" }), el("span", { text: ts.level + " 级 · " + (passRate && passTime ? "正确率与速度都达标" : !passRate ? "正确率不足，先补对再提速" : "正确率达标但速度不足，等级已下调") })])
    ]);
    return el("section", { class: "rl-judge" }, [el("h3", { text: "判定依据（正确率 + 用时）" }), list]);
  }

  function tsLevelForAdvice() {
    if (!session) return 3;
    var st = load();
    return (topicState(st, session.tid) || {}).level || 3;
  }

  function timeAnalysis(st) {
    var rows = st.log.map(function (r) {
      var tgt = timeTargetFor(r.diff);
      var sec = Math.max(1, Math.round((r.ms || 0) / 1000));
      return { r: r, tgt: tgt, sec: sec, ratio: sec / tgt };
    });
    var slow = rows.filter(function (x) {
      return x.ratio > 1.2;
    });
    var wrap = el("section", { class: "rl-time" }, [el("h3", { text: "用时分析" })]);
    if (!rows.length) {
      wrap.appendChild(el("p", { text: "本次没有记录到作答用时。" }));
      return wrap;
    }
    var totalSec = rows.reduce(function (a, x) {
      return a + x.sec;
    }, 0);
    wrap.appendChild(
      el("p", {
        class: "rl-time-lead",
        text:
          "本次共 " + rows.length + " 题，合计用时 " + fmtSec(totalSec) + "，平均每题 " + fmtSec(Math.round(totalSec / rows.length)) +
          "；其中 " + slow.length + " 题超出建议用时 20% 以上。"
      })
    );
    var table = el("table", { class: "rl-table" }, [
      el("thead", {}, [el("tr", {}, ["难度", "本题用时", "建议上限", "判定"].map(function (h) {
        return el("th", { text: h });
      }))])
    ]);
    var tb = el("tbody");
    rows.forEach(function (x) {
      var verdict = x.ratio > 1.2 ? "偏慢" : x.ratio <= 0.9 ? "偏快" : "正常";
      tb.appendChild(
        el("tr", { class: x.ratio > 1.2 ? "slow" : "" }, [
          el("td", { text: "D" + x.r.diff }),
          el("td", { text: fmtSec(x.sec) }),
          el("td", { text: fmtSec(x.tgt) }),
          el("td", { text: verdict })
        ])
      );
    });
    table.appendChild(tb);
    wrap.appendChild(table);
    var overShare = Math.round((slow.length / rows.length) * 100);
    if (overShare > 40) {
      var target = Math.max(1, (tsLevelForAdvice() || 3) - 1);
      wrap.appendChild(
        el("p", {
          class: "rl-time-advice",
          text: "超时题占比 " + overShare + "%（>40%）：先把难度降到 D" + target + " 用限时模式练熟，再回到本档；否则正确率会被「做不完」拖垮。"
        })
      );
    }
    if (slow.length) {
      var names = {};
      slow.forEach(function (x) {
        var tid = (D.questions[x.r.id].paths || [])[0];
        var nm = (D.topics[tid] || {}).name_zh || tid;
        names[nm] = (names[nm] || 0) + 1;
      });
      wrap.appendChild(
        el("p", {
          class: "rl-time-advice",
          text:
            "需要加练：" +
            Object.keys(names).map(function (k) {
              return k + " ×" + names[k];
            }).join("、") +
            "。建议再走一次 Recall Ladder，并刻意压缩读题时间。"
        })
      );
    }
    return wrap;
  }

  function renderReport(st, ts, good, total, allRight, reachedD5) {
    root.innerHTML = "";
    var t = D.topics[st.tid];
    var pct = total ? Math.round((good / total) * 100) : 0;
    var verdict;
    if (allRight && reachedD5 && !ts.slow) verdict = "完全掌握，可以进入下一知识点";
    else if (allRight && ts.slow) verdict = "做对了，但偏慢：建议同一难度限时重练";
    else if (allRight) verdict = "本档通过，可以挑战更高难度";
    else if (pct >= 60) verdict = "基本掌握，仍需补漏";
    else verdict = "基础不牢，建议从更低难度重练";
    var levelNames = ["未开始", "基础巩固", "单步应用", "两步推理", "多步综合", "综合压轴"];

    root.appendChild(
      el("section", { class: "rl-report" }, [
        el("p", { class: "rl-kicker", text: "训练报告 · " + t.id + " " + t.name_zh }),
        el("h1", { text: verdict }),
        el("p", { class: "rl-lead", text: "本次共 " + total + " 题，答对 " + good + " 题（" + pct + "%）。该知识点当前等级：" + ts.level + " 级（" + levelNames[ts.level] + "），下次复习：" + ts.due + "。" })
      ])
    );

    // 分难度正确率
    var table = el("table", { class: "rl-table" }, [
      el("thead", {}, [el("tr", {}, [el("th", { text: "难度" }), el("th", { text: "题数" }), el("th", { text: "答对" })])])
    ]);
    var tbody = el("tbody");
    [1, 2, 3, 4, 5].forEach(function (d) {
      var c = ts.byDiff[String(d)];
      if (!c || !c.n) return;
      tbody.appendChild(el("tr", {}, [el("td", { text: "D" + d }), el("td", { text: String(c.n) }), el("td", { text: c.ok + " / " + c.n })]));
    });
    table.appendChild(tbody);

    var left = el("div", { class: "rl-col" }, [el("h3", { text: "该知识点累计作答" }), table]);
    var lines = adviceFor(st);
    var right = el("div", { class: "rl-col" }, [el("h3", { text: "书面反馈" })]);
    if (lines.length) {
      var ul = el("ul", { class: "rl-advice" });
      lines.forEach(function (l) {
        ul.appendChild(el("li", { text: l }));
      });
      right.appendChild(ul);
    } else {
      right.appendChild(el("p", { text: "没有发现明显薄弱点，保持这个状态。" }));
    }

    // 复习排程
    var sched = el("div", { class: "rl-sched" }, [el("h3", { text: "复习排程（间隔重复）" })]);
    var base = today();
    var dueMs = Date.parse(ts.due + "T00:00:00");
    var offset = Math.max(1, Math.round((dueMs - base.getTime()) / 86400000));
    var future = INTERVALS.filter(function (x) {
      return x > offset;
    });
    var schedText;
    if (!allRight) {
      schedText = "按遗忘曲线：本次有错题，明天（" + ts.due + "）先回练一次，之后按 1 → 3 → 7 → 16 → 35 天逐步拉开。";
    } else if (ts.slow) {
      schedText =
        "按遗忘曲线：正确率达标但用时超标，安排在 " + ts.due + "（" + offset + " 天后）再练一次，用限时模式把速度压进建议用时；之后按 " +
        (future.length ? future.join(" → ") + " 天" : "最高档") + " 逐步拉开。";
    } else {
      schedText = future.length
        ? "按遗忘曲线：下次复习 " + ts.due + "，之后 " + future.map(function (x) {
            return iso(addDays(base, x));
          }).join(" → ") + "（每次通过跳到下一档；答错回退到 1 天后）。"
        : "按遗忘曲线：已进入最高档，下次复习 " + ts.due + "（35 天后）；答错会回退到 1 天后。";
    }
    sched.appendChild(el("p", { text: schedText }));

    root.appendChild(el("div", { class: "rl-cols" }, [left, right]));
    root.appendChild(judgeCard(st, ts, pct));
    root.appendChild(timeAnalysis(st));
    root.appendChild(renderTrend(st.tid));
    root.appendChild(sched);

    var actions = el("div", { class: "rl-actions" }, [
      ts.slow
        ? el("button", {
            class: "btn btn-primary",
            text: "限时重练本档",
            onclick: function () {
              try {
                localStorage.setItem("qb.timed", "1");
              } catch (e) {}
              startSession(st.tid, false);
            }
          })
        : null,
      el("button", {
        class: "btn btn-primary",
        text: "再练一次",
        onclick: function () {
          startSession(st.tid, false);
        }
      }),
      el("button", {
        class: "btn",
        text: "返回目录",
        onclick: function () {
          session = null;
          renderHome();
        }
      })
    ]);
    root.appendChild(actions);
    math(root);
  }

  // ---------------------------------------------------------------- 启动
  renderHome();
})();
