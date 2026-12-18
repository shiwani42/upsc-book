/* UPSC 2027 Desk: everything the aspirant does on the page.
   All progress lives in this browser only (localStorage), wrapped so the site still works without it. */
(function () {
  "use strict";
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };

  /* ---------- storage ---------- */
  var LS = null;
  try { LS = window.localStorage; LS.setItem("_t", "1"); LS.removeItem("_t"); } catch (e) { LS = null; }
  function get(k, d) { try { var v = LS && LS.getItem("desk:" + k); return v ? JSON.parse(v) : d; } catch (e) { return d; } }
  function put(k, v) { try { LS && LS.setItem("desk:" + k, JSON.stringify(v)); } catch (e) {} }

  var themeSwitch = $(".theme-switch");
  function syncTheme() {
    var choice = document.documentElement.dataset.theme;
    var dark = choice === "dark";
    themeSwitch.title = "Switch to " + (dark ? "light" : "dark") + " mode";
    themeSwitch.setAttribute("aria-label", themeSwitch.title);
    $(".sun", themeSwitch).toggleAttribute("hidden", !dark);
    $(".moon", themeSwitch).toggleAttribute("hidden", dark);
  }
  themeSwitch.onclick = function () {
    var choice = $(".sun", themeSwitch).hasAttribute("hidden") ? "dark" : "light";
    document.documentElement.dataset.theme = choice;
    try { if (LS) LS.setItem("desk:theme", choice); } catch (e) {}
    syncTheme();
  };
  syncTheme();

  var main = $("main.doc");
  var PAGE = main ? main.getAttribute("data-page") : "";
  var KIND = main ? main.getAttribute("data-kind") : "";
  var TITLE = main ? main.getAttribute("data-title") : document.title;

  /* ---------- dates & phase ---------- */
  var today = new Date(); today.setHours(0, 0, 0, 0);
  function daysTo(iso) { var p = iso.split("-"); return Math.round((new Date(+p[0], +p[1] - 1, +p[2]) - today) / 86400000); }
  var countdown = $(".countdown");
  if (countdown) {
    var pre = daysTo("2027-05-23"), days = pre >= 0 ? pre : daysTo("2027-08-20");
    countdown.innerHTML = days < 0 ? "2027 exam dates" :
      "<b>" + days + "</b> " + (days === 1 ? "day" : "days") + " to " + (pre >= 0 ? "Prelims" : "Mains");
    $$("[data-date]").forEach(function (el) {
      el.classList.toggle("past", daysTo(el.dataset.date) < 0);
      el.classList.toggle("next", days >= 0 && daysTo(el.dataset.date) === days);
    });
  }

  var PHASES = [
    { until: "2027-02-02", name: "Foundation phase", when: "until applications close on 2 Feb",
      todo: [["Study one concept-guide section a day", "index.html#concepts"],
             ["Write 2\u20133 Mains answers a week, timed", "mains-gs2-set-a.html"],
             ["Apply for CSE 2027 between 13 Jan and 2 Feb", "https://upsconline.gov.in"]] },
    { until: "2027-05-23", name: "Prelims phase", when: "until Prelims on 23 May",
      todo: [["Sit one full GS Paper I set a week with the timer on", "prelims-gs1-set-a.html"],
             ["Keep CSAT safely above 66.67: one set a fortnight", "prelims-csat-set-a.html"],
             ["Revise current affairs up to April 2027", "index.html#current"]] },
    { until: "2027-08-20", name: "Mains phase", when: "until Mains begins on 20 Aug",
      todo: [["Write one full GS paper a week", "mains-gs1-set-a.html"],
             ["Write one essay every week", "mains-essay-set-a.html"],
             ["Geography optional: one paper a fortnight, maps included", "geo-p2-set-a.html"]] }
  ];
  var phaseBox = $("#phase");
  if (phaseBox) {
    var ph = null;
    for (var i = 0; i < PHASES.length; i++) if (daysTo(PHASES[i].until) >= 0) { ph = PHASES[i]; break; }
    if (ph) {
      phaseBox.innerHTML = '<p class="ph-k">You are in the</p><h2>' + esc(ph.name) + '</h2><p class="ph-w">' + esc(ph.when) + '</p><ul class="todo">' +
        ph.todo.map(function (t, j) {
          var ext = /^https?:/.test(t[1]);
          return '<li><a href="' + esc(t[1]) + '"' + (ext ? ' target="_blank" rel="noopener"' : "") + '><span class="tick" aria-hidden="true">' + (j + 1) + '</span><span>' + esc(t[0]) + '</span></a></li>';
        }).join("") + "</ul>";
    } else {
      phaseBox.innerHTML = '<p class="ph-k">Mains is on</p><h2>All the very best</h2><p class="ph-w">Sleep well, eat well and trust your preparation.</p>';
    }
  }

  /* ---------- reading progress + resume ---------- */
  var bar = $(".progress");
  var readMap = get("read", {});
  function pct() { var d = document.documentElement, m = d.scrollHeight - d.clientHeight; return m > 0 ? Math.min(1, d.scrollTop / m) : 0; }
  if (bar) {
    var saveT = null;
    var tick = function () {
      var p = pct(); bar.style.width = (p * 100) + "%";
      if (PAGE && KIND === "doc") {
        clearTimeout(saveT);
        saveT = setTimeout(function () {
          readMap = get("read", {});
          var prev = readMap[PAGE] || {};
          readMap[PAGE] = { p: p, max: Math.max(prev.max || 0, p), t: TITLE, at: Date.now() };
          put("read", readMap); put("last", { u: PAGE, t: TITLE, at: Date.now() });
        }, 600);
      }
    };
    window.addEventListener("scroll", tick, { passive: true }); tick();
  }
  if (PAGE && (KIND === "doc" || KIND === "prelims" || KIND === "mains")) put("last", { u: PAGE, t: TITLE, at: Date.now(), k: KIND });

  function toast(html, actions) {
    var t = document.createElement("div"); t.className = "toast"; t.setAttribute("role", "status");
    t.innerHTML = '<span class="toast-t">' + html + "</span>";
    (actions || []).forEach(function (a) {
      var b = document.createElement("button"); b.type = "button"; b.className = "btn" + (a.primary ? " primary" : ""); b.textContent = a.label;
      b.addEventListener("click", function () { a.fn && a.fn(); t.remove(); }); t.appendChild(b);
    });
    var x = document.createElement("button"); x.type = "button"; x.className = "toast-x"; x.setAttribute("aria-label", "Dismiss"); x.textContent = "\u00d7";
    x.addEventListener("click", function () { t.remove(); }); t.appendChild(x);
    document.body.appendChild(t);
    return t;
  }
  if (KIND === "doc" && !location.hash) {
    var r = readMap[PAGE];
    if (r && r.p > 0.06 && r.p < 0.95) {
      toast("Continue where you stopped (" + Math.round(r.p * 100) + "% read)?", [{ label: "Continue", primary: true, fn: function () {
        var d = document.documentElement; window.scrollTo({ top: r.p * (d.scrollHeight - d.clientHeight), behavior: "smooth" });
      } }]);
    }
  }

  /* ---------- deep links into a collapsed block (topper answers): open it and bring it into view ---------- */
  function openHash() {
    var id = decodeURIComponent(location.hash.slice(1)), el = id && document.getElementById(id);
    if (!el || el.tagName.toLowerCase() !== "details") return;
    el.open = true; setTimeout(function () { el.scrollIntoView({ block: "start" }); }, 30);
  }
  openHash(); window.addEventListener("hashchange", openHash);

  // Shorten long chapter lists without hiding matches during a search.
  $$(".rail, .toc-mobile").forEach(function (outline) {
    var toc = $(".toc", outline);
    if (!toc) return;
    var controls = document.createElement("div");
    controls.className = "reading-tools";
    controls.innerHTML = '<div><span>Text size</span><button aria-label="Decrease text size">A−</button><button aria-label="Increase text size">A+</button></div>' +
      '<input type="search" placeholder="Find a section" aria-label="Find a section"><small hidden>No sections found</small>';
    toc.before(controls);
    var groups = $$(":scope > ul > li", toc);
    groups.forEach(function (li) {
      var sub = $("ul", li);
      if (!sub) return;
      var expand = document.createElement("button");
      expand.className = "expand";
      expand.setAttribute("aria-label", "Subsections of " + $("a", li).textContent);
      expand.setAttribute("aria-expanded", "false");
      li.prepend(expand);
      expand.onclick = function () {
        expand.setAttribute("aria-expanded", expand.getAttribute("aria-expanded") !== "true");
      };
    });
    $("input", controls).oninput = function (event) {
      var query = event.target.value.trim().toLowerCase();
      groups.forEach(function (li) {
        var match = $("a", li).textContent.toLowerCase().includes(query);
        li.hidden = !li.textContent.toLowerCase().includes(query);
        $$("li", li).forEach(function (child) {
          child.hidden = !match && !child.textContent.toLowerCase().includes(query);
        });
        var expand = $(".expand", li);
        if (expand) expand.setAttribute("aria-expanded", !!query);
      });
      $("small", controls).hidden = groups.some(function (li) { return !li.hidden; });
    };
    toc.addEventListener("click", function (e) {
      if (e.target.closest("a") && outline.tagName === "DETAILS") outline.open = false;
    });
  });
  function changeSize(size) {
    main.style.setProperty("--reading-size", size + "px");
    $$(".reading-tools").forEach(function (controls) {
      $("span", controls).textContent = "Text size · " + size;
      $$("button", controls).forEach(function (b, i) {
        b.disabled = i ? size >= 22 : size <= 15;
        b.onclick = function () {
          var value = size + (i ? 1 : -1);
          put("readingSize", value);
          changeSize(value);
        };
      });
    });
  }
  if (KIND === "doc") changeSize(get("readingSize", 17));

  // Keep self-assessment local to this question and browser.
  $$(".tp-check").forEach(function (list) {
    var key = "checks:" + PAGE + ":" + list.closest(".tp-ans").dataset.answer;
    var checked = get(key, {});
    $$(":scope > li", list).forEach(function (li, i) {
      var label = document.createElement("label"), box = document.createElement("input");
      box.type = "checkbox";
      box.checked = !!checked[i];
      box.onchange = function () { checked[i] = box.checked; put(key, checked); };
      label.append(box);
      var text = document.createElement("span");
      text.append(...li.childNodes);
      label.append(text);
      li.append(label);
    });
  });
  document.addEventListener("click", function (event) {
    var page = event.target.closest(".tp-pg");
    if (!page || event.metaKey || event.ctrlKey || event.shiftKey) return;
    event.preventDefault();
    var pages = $$(".tp-pg", page.parentElement), current = pages.indexOf(page);
    var viewer = document.createElement("dialog");
    viewer.className = "viewer";
    viewer.setAttribute("aria-label", "Handwritten answer");
    viewer.innerHTML = '<header><button aria-label="Previous page">←</button><span aria-live="polite"></span><button aria-label="Next page">→</button><button>Zoom in</button><button aria-label="Close viewer">×</button></header><div><img></div>';
    document.body.append(viewer);
    var buttons = $$("button", viewer), img = $("img", viewer), area = $("div", viewer);
    function show(i) {
      if (i < 0 || i >= pages.length) return;
      current = i;
      img.src = pages[i].href;
      img.alt = $("img", pages[i]).alt;
      $("span", viewer).textContent = (i + 1) + " / " + pages.length;
      area.scrollTo(0, 0);
      buttons[0].disabled = i === 0;
      buttons[1].disabled = i === pages.length - 1;
    }
    buttons[0].onclick = function () { show(current - 1); };
    buttons[1].onclick = function () { show(current + 1); };
    buttons[2].onclick = img.onclick = function () {
      var zoom = area.classList.toggle("zoomed");
      buttons[2].textContent = zoom ? "Fit page" : "Zoom in";
    };
    buttons[3].onclick = function () { viewer.close(); };
    viewer.onkeydown = function (e) {
      if (e.key === "ArrowRight") show(current + 1);
      if (e.key === "ArrowLeft") show(current - 1);
    };
    viewer.onclose = function () { viewer.remove(); page.focus({preventScroll:true}); };
    viewer.showModal();
    show(current);
    buttons[3].focus();
  });

  /* ---------- side-rail highlight ---------- */
  var links = $$(".rail .toc a");
  if (links.length && "IntersectionObserver" in window) {
    var map = {}; links.forEach(function (a) { map[decodeURIComponent(a.hash.slice(1))] = a; });
    var io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting && map[e.target.id]) { links.forEach(function (a) { a.classList.remove("on"); }); var active = map[e.target.id];
        active.classList.add("on");
        var chapter = active.closest(".toc > ul > li");
        if (chapter && chapter.querySelector(".expand") && !$(".rail input").value)
          chapter.querySelector(".expand").setAttribute("aria-expanded", "true"); } }); }, { rootMargin: "-80px 0px -70% 0px" });
    Object.keys(map).forEach(function (id) { var el = document.getElementById(id); if (el) io.observe(el); });
  }

  /* ---------- mark a guide as done ---------- */
  var done = get("done", {});
  var doneBtn = $("[data-done]");
  if (doneBtn) {
    var paintDone = function () {
      var on = !!done[PAGE];
      doneBtn.setAttribute("aria-pressed", on ? "true" : "false");
      doneBtn.textContent = on ? "\u2713 Done" : "Mark as done";
      $(".finish").classList.toggle("is-done", on);
      $(".finish b").textContent = on ? "Nice work. This one is done." : "Finished this page?";
    };
    doneBtn.addEventListener("click", function () { done = get("done", {}); if (done[PAGE]) delete done[PAGE]; else done[PAGE] = Date.now(); put("done", done); paintDone(); });
    paintDone();
  }

  /* ---------- show / hide every reveal ---------- */
  var tog = $("#toggle-all");
  if (tog) {
    var off = tog.textContent;
    tog.addEventListener("click", function () {
      var open = tog.getAttribute("aria-pressed") !== "true";
      $$("details.reveal").forEach(function (d) { d.open = open; });
      tog.setAttribute("aria-pressed", open ? "true" : "false"); tog.textContent = open ? tog.getAttribute("data-on") : off;
    });
  }

  /* ---------- save questions for revision ---------- */
  var saved = get("saved", {});
  function savedCount() { return Object.keys(get("saved", {})).length; }
  function paintSavedCount() { $$("[data-saved-count]").forEach(function (el) { var n = savedCount(); el.textContent = n ? n : ""; el.hidden = !n; }); }
  $$("article.q").forEach(function (q) {
    var b = $(".save", q); if (!b) return;
    var id = PAGE + "#" + q.id;
    var paint = function () { var on = !!saved[id]; b.setAttribute("aria-pressed", on ? "true" : "false"); b.lastChild.textContent = on ? "Saved" : "Save"; };
    b.addEventListener("click", function () {
      saved = get("saved", {});
      if (saved[id]) delete saved[id];
      else {
        var txt = ($(".q-text", q) || q).textContent.replace(/\s+/g, " ").trim();
        var topic = $(".tag", q);
        saved[id] = { u: PAGE + ".html#" + q.id, p: TITLE, n: $(".qn", q).textContent.replace(".", ""), x: txt.slice(0, 220), tp: topic ? topic.textContent : "", at: Date.now() };
      }
      put("saved", saved); paint(); paintSavedCount();
    });
    paint();
  });
  paintSavedCount();

  // Revision runs separately from scored attempts, even when revisiting a paper.
  function review(deck, dailyKey) {
    var dialog = document.createElement("dialog");
    dialog.className = "revision";
    dialog.setAttribute("aria-label", dailyKey ? "Daily question" : "Saved question review");
    dialog.innerHTML = '<header><strong></strong><button aria-label="Close review">×</button></header>' +
      '<section aria-live="polite"></section><footer><button class="btn">Previous</button><a>Open paper</a><button class="btn primary">Next</button></footer>';
    document.body.append(dialog);
    var panel = $("section", dialog), previous = $("footer button", dialog), next = $(".primary", dialog);
    var index = 0, choices = {}, cache = {};
    if (dailyKey) choices[0] = get("daily", {}).day === dailyKey ? get("daily", {}).answer : null;
    function close() { dialog.close(); }
    $("header button", dialog).onclick = close;
    dialog.onclose = function () { dialog.remove(); };
    async function show(position) {
      if (position < 0 || position >= deck.length) return;
      index = position;
      previous.hidden = deck.length === 1;
      previous.disabled = index === 0;
      next.textContent = index + 1 === deck.length ? "Finish" : "Next →";
      $("strong", dialog).textContent = dailyKey ? "Question of the day" : "Review · " + (index + 1) + " of " + deck.length;
      var url = deck[index], parts = url.split("#");
      panel.textContent = "Loading question…";
      panel.scrollTop = 0;
      if (!/^[a-z0-9-]+\.html#q[\w-]+$/i.test(url)) { panel.textContent = "Invalid question link."; return; }
      $("footer a", dialog).href = url;
      try {
        if (!cache[parts[0]]) {
          var response = await fetch(parts[0]);
          if (!response.ok) throw Error();
          cache[parts[0]] = new DOMParser().parseFromString(await response.text(), "text/html");
        }
        if (position !== index || !dialog.open) return;
        var source = cache[parts[0]].getElementById(parts[1]);
        panel.replaceChildren();
        $$(".q-body > :is(.q-text,.opts,.words,.subparts,.reveal)", source).forEach(function (node) {
          panel.append(node.cloneNode(true));
        });
        var feedback = document.createElement("p");
        var reveal = $(".reveal", panel);
        if (reveal) panel.insertBefore(feedback, reveal);
        function choose(answer) {
          var right = answer === source.dataset.ans;
          $$(".opt", panel).forEach(function (option) {
            option.setAttribute("aria-pressed", option.dataset.k === answer);
            option.classList.toggle("key", option.dataset.k === source.dataset.ans);
          });
          feedback.textContent = right ? "Correct!" : "The correct answer is (" + source.dataset.ans + ").";
          feedback.className = right ? "g" : "b";
          if (reveal) reveal.open = true;
          choices[position] = answer;
          if (dailyKey) {
            put("daily", {day:dailyKey, answer:answer});
            $("#daily").textContent = "Review today’s answer →";
          }
        }
        $$(".opt", panel).forEach(function (option) {
          option.onclick = function () { choose(option.dataset.k); };
        });
        if (choices[position]) choose(choices[position]);
      } catch (e) { panel.textContent = "Couldn’t load this question. Try opening the full paper."; }
    }
    previous.onclick = function () { show(index - 1); };
    next.onclick = function () { if (index === deck.length - 1) close(); else show(index + 1); };
    dialog.onkeydown = function (event) {
      if (event.key === "ArrowRight") show(index + 1);
      if (event.key === "ArrowLeft") show(index - 1);
    };
    var start;
    panel.ontouchstart = function (event) { start = event.touches[0]; };
    panel.ontouchend = function (event) {
      if (!start || event.changedTouches.length !== 1) return;
      var end = event.changedTouches[0], dx = end.clientX - start.clientX;
      if (Math.abs(dx) > 70 && Math.abs(dx) > 2 * Math.abs(end.clientY - start.clientY)) show(index + (dx < 0 ? 1 : -1));
      start = null;
    };
    dialog.showModal();
    show(0);
  }

  var daily = $("#daily");
  if (daily) {
    var day = Date.UTC(today.getFullYear(), today.getMonth(), today.getDate()) / 86400000;
    daily.textContent = get("daily", {}).day === day ? "Review today’s answer →" : "Question of the day →";
    daily.onclick = function () {
      var set = day % 2 ? "a" : "b", number = Math.floor(day / 2) % 100 + 1;
      review(["prelims-gs1-set-" + set + ".html#q" + number], day);
    };
  }

  var savedList = $("#saved-list");
  if (savedList) {
    var drawSaved = function () {
      var s = get("saved", {}), ids = Object.keys(s).sort(function (a, b) { return s[b].at - s[a].at; });
      if (!ids.length) {
        savedList.innerHTML = '<div class="empty"><b>Nothing saved yet</b><p>Tap <span class="save-demo">\u2606 Save</span> on any question in a question bank and it will appear here, ready for revision.</p><a class="btn primary" href="prelims-gs1-set-a.html">Open a Prelims set</a></div>';
        return;
      }
      var groups = {};
      ids.forEach(function (id) { var it = s[id]; (groups[it.p] = groups[it.p] || []).push([id, it]); });
      savedList.innerHTML = Object.keys(groups).map(function (p) {
        return '<section class="sv-grp"><h2>' + esc(p) + ' <span class="cnt">' + groups[p].length + '</span></h2><ul class="sv">' + groups[p].map(function (e) {
          var it = e[1];
          return '<li><a href="' + esc(it.u) + '"><span class="sv-n">Q' + esc(it.n) + '</span><span class="sv-x">' + esc(it.x) + (it.x.length >= 220 ? "\u2026" : "") + '</span>' +
            (it.tp ? '<span class="tag">' + esc(it.tp) + "</span>" : "") + '</a><button type="button" class="btn sv-rm" data-id="' + esc(e[0]) + '">Remove</button></li>';
        }).join("") + "</ul></section>";
      }).join("");
      var launch = document.createElement("button");
      launch.className = "btn primary";
      launch.textContent = "Review saved questions (" + ids.length + ")";
      launch.onclick = function () { review(ids.map(function (id) { return s[id].u; })); };
      savedList.prepend(launch);
      $$(".sv-rm", savedList).forEach(function (button) {
        button.onclick = function () {
          var id = button.dataset.id, current = get("saved", {}), removed = current[id];
          delete current[id];
          put("saved", current);
          drawSaved();
          paintSavedCount();
          $$(".toast").forEach(function (t) { t.remove(); });
          var notice = toast("Question removed", [{ label:"Undo", fn:function () {
            var latest = get("saved", {});
            if (removed) latest[id] = removed;
            put("saved", latest);
            drawSaved();
            paintSavedCount();
          }}]);
          setTimeout(function () { notice.remove(); }, 8000);
        };
      });
    };
    drawSaved();
  }

  // Keep a paper-wide index in sync with the existing answer state.
  function questionIndex(questions) {
    var nav = document.createElement("nav");
    nav.className = "question-index";
    nav.setAttribute("aria-label", "Jump to question");
    nav.innerHTML = '<h2>Questions</h2><div></div><p></p>';
    main.after(nav);
    var picker = document.createElement("dialog");
    picker.className = "picker";
    picker.setAttribute("aria-label", "Jump to question");
    picker.innerHTML = '<form method="dialog"><button class="btn">Close</button></form>';
    document.body.append(picker);
    var jump = document.createElement("button");
    jump.className = "btn jump";
    jump.textContent = "Jump to…";
    $(".omr-stat").after(jump);
    jump.onclick = function () {
      picker.append(nav);
      picker.showModal();
    };
    picker.onclose = function () { main.after(nav); };
    nav.onclick = function (event) {
      if (picker.open && event.target.closest("a")) picker.close();
    };
    var grid = $("div", nav);
    var links = questions.map(function (q) {
      var link = document.createElement("a");
      link.href = "#" + q.id;
      link.textContent = $(".qn", q).textContent.replace(/\.$/, "");
      grid.appendChild(link);
      return link;
    });
    return function (answers, graded) {
      $("p", nav).textContent = graded ? "Green is correct. Red is incorrect." :
        "Filled numbers show " + (KIND === "mains" ? "written answers." : "answered questions.");
      questions.forEach(function (q, i) {
        var state = !answers[q.id] ? "unanswered" : !graded ? "answered" :
          q.classList.contains("right") ? "correct" : "incorrect";
        links[i].className = state;
        links[i].setAttribute("aria-label", "Question " + links[i].textContent + ", " + state);
      });
    };
  }

  /* ---------- Prelims answer sheet ---------- */
  var omr = $("#omr");
  if (omr) (function () {
    var key = "omr:" + PAGE, picks = get(key, {});
    var qs = $$("article.q[data-ans]"), n = qs.length, per = parseFloat(omr.getAttribute("data-per")) || 2;
    var updateIndex = questionIndex(qs);
    var paper = omr.getAttribute("data-paper"), checked = false, onlyWrong = false;
    var stat = $("#omr-stat"), chk = $("#omr-check"), clr = $("#omr-reset"), timeEl = $("#omr-time");
    function count() { var d = 0; qs.forEach(function (q) { if (picks[q.id]) d++; }); return d; }
    function idle() {
      var d = count();
      stat.innerHTML = "<b>" + d + "</b> of " + n + " answered" + '<span class="omr-meter"><i style="width:' + (n ? 100 * d / n : 0) + '%"></i></span>';
    }
    function paint() {
      qs.forEach(function (q) { var p = picks[q.id]; $$(".opt", q).forEach(function (o) { o.setAttribute("aria-pressed", o.getAttribute("data-k") === p ? "true" : "false"); }); });
      if (checked) grade(); else { idle(); updateIndex(picks, false); }
    }
    function grade() {
      var r = 0, w = 0, bl = 0;
      qs.forEach(function (q) {
        var a = q.getAttribute("data-ans"), p = picks[q.id], v = $(".verdict", q);
        q.classList.add("checked"); q.classList.remove("right", "wrong", "blank");
        $$(".opt", q).forEach(function (o) { o.classList.toggle("is-key", o.getAttribute("data-k") === a); });
        if (!p) { bl++; q.classList.add("blank"); v.textContent = "Skipped \u00b7 answer (" + a + ")"; }
        else if (p === a) { r++; q.classList.add("right"); v.textContent = "\u2713 Correct"; }
        else { w++; q.classList.add("wrong"); v.textContent = "\u2717 Wrong \u00b7 answer (" + a + ")"; }
      });
      updateIndex(picks, true);
      var score = Math.round((r * per - w * per / 3) * 100) / 100, max = Math.round(n * per);
      var ctx = paper === "CSAT"
        ? (score >= 66.67 ? '<span class="g">Above the 66.67 qualifying mark</span>' : '<span class="b">Below the 66.67 qualifying mark</span>')
        : "General cut-offs: 87.98 (2024) \u00b7 75.41 (2023) \u00b7 88.22 (2022)";
      stat.innerHTML = '<span class="score"><span class="big">' + score + " / " + max + "</span><span><span class=\"g\">" + r + " right</span> \u00b7 <span class=\"b\">" + w + " wrong</span> \u00b7 " + bl + " skipped</span></span><span class=\"ctx\">" + ctx + "</span>";
      if (r + w > 0) {
        var sc = get("scores", {}), prev = sc[PAGE] || { hist: [] };
        var hist = (prev.hist || []).filter(function (x) { return Date.now() - x.at > 60000; });
        hist.push({ s: score, at: Date.now(), a: r + w });
        sc[PAGE] = { best: Math.max(prev.best == null ? -999 : prev.best, score), last: score, max: max, hist: hist.slice(-10), t: TITLE };
        put("scores", sc);
      }
    }
    function uncheck() {
      checked = false; onlyWrong = false; document.body.classList.remove("only-wrong");
      qs.forEach(function (q) { q.classList.remove("checked", "right", "wrong", "blank"); $$(".opt", q).forEach(function (o) { o.classList.remove("is-key"); }); });
      chk.textContent = "Check score"; $("#omr-wrong").hidden = true;
    }
    qs.forEach(function (q) {
      $$(".opt", q).forEach(function (o) {
        o.addEventListener("click", function () {
          var k = o.getAttribute("data-k"); if (picks[q.id] === k) delete picks[q.id]; else picks[q.id] = k;
          put(key, picks); paint();
        });
      });
    });
    chk.addEventListener("click", function () {
      if (checked) { uncheck(); paint(); return; }
      checked = true; grade(); chk.textContent = "Back to answering"; $("#omr-wrong").hidden = false; stopTimer(false);
    });
    $("#omr-wrong").addEventListener("click", function () {
      onlyWrong = !onlyWrong; document.body.classList.toggle("only-wrong", onlyWrong);
      this.setAttribute("aria-pressed", onlyWrong ? "true" : "false"); this.textContent = onlyWrong ? "Show all" : "Only mistakes";
      if (onlyWrong) { var first = $("article.q.wrong, article.q.blank"); if (first) first.scrollIntoView({ block: "start" }); }
    });
    var armed = false;
    clr.addEventListener("click", function () {
      if (!armed && count()) { armed = true; clr.textContent = "Tap again to clear"; setTimeout(function () { armed = false; clr.textContent = "Clear"; }, 2500); return; }
      armed = false; clr.textContent = "Clear"; picks = {}; put(key, picks); uncheck(); paint();
    });

    /* two-hour exam timer */
    var tKey = "timer:" + PAGE, tBtn = $("#timer-btn"), tInt = null;
    function fmt(ms) { var s = Math.max(0, Math.round(ms / 1000)), h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60; return h + ":" + (m < 10 ? "0" : "") + m + ":" + (x < 10 ? "0" : "") + x; }
    function runTimer() {
      var t0 = get(tKey, null); if (!t0) { timeEl.hidden = true; return; }
      var left = t0 + 2 * 3600 * 1000 - Date.now();
      timeEl.hidden = false; timeEl.textContent = left > 0 ? fmt(left) + " left" : "Time's up";
      timeEl.classList.toggle("late", left < 10 * 60 * 1000);
      if (left <= 0) { clearInterval(tInt); tInt = null; }
    }
    function stopTimer(clear) { clearInterval(tInt); tInt = null; if (clear !== false) { put(tKey, null); timeEl.hidden = true; } tBtn.textContent = "Start 2-hour timer"; tBtn.setAttribute("aria-pressed", "false"); }
    function startTimer(fresh) { if (fresh) put(tKey, Date.now()); tBtn.textContent = "Stop timer"; tBtn.setAttribute("aria-pressed", "true"); runTimer(); clearInterval(tInt); tInt = setInterval(runTimer, 1000); }
    tBtn.addEventListener("click", function () { if (get(tKey, null)) stopTimer(); else startTimer(true); });
    var t0 = get(tKey, null);
    if (t0 && Date.now() - t0 < 2 * 3600 * 1000) startTimer(false); else if (t0) put(tKey, null);
    paint();
  })();

  /* ---------- Mains: per-question timer + written tracker ---------- */
  var mainsBar = $("#mains-bar");
  if (mainsBar) (function () {
    var key = "wrote:" + PAGE, wrote = get(key, {}), qs = $$("article.q"), active = null;
    var updateIndex = questionIndex(qs);
    function paint() {
      updateIndex(wrote, false);
      var d = 0;
      qs.forEach(function (q) { var on = !!wrote[q.id]; if (on) d++; var b = $(".wrote", q); if (b) { b.setAttribute("aria-pressed", on ? "true" : "false"); b.textContent = on ? "\u2713 Written" : "Mark written"; } q.classList.toggle("is-written", on); });
      $("#mains-done").textContent = d;
      $("#mains-meter").style.width = (qs.length ? 100 * d / qs.length : 0) + "%";
    }
    qs.forEach(function (q) {
      var b = $(".wrote", q); if (b) b.addEventListener("click", function () {
        if (wrote[q.id]) delete wrote[q.id];
        else {
          wrote[q.id] = Date.now();
          /* Written: the next step is comparing, so open the topper's answer under it. */
          var tp = $("details.topper", q); if (tp && !tp.open) { tp.open = true; tp.classList.add("tp-nudge"); setTimeout(function () { tp.classList.remove("tp-nudge"); }, 1600); }
        }
        put(key, wrote); paint();
      });
      var t = $(".qtimer", q); if (!t) return;
      var label = t.textContent;
      t.addEventListener("click", function () {
        if (active && active.btn === t) { clearInterval(active.int); t.textContent = label; t.classList.remove("running", "late"); active = null; return; }
        if (active) { clearInterval(active.int); active.btn.textContent = active.label; active.btn.classList.remove("running", "late"); }
        var end = Date.now() + parseFloat(t.getAttribute("data-min")) * 60000;
        var step = function () {
          var s = Math.round((end - Date.now()) / 1000);
          if (s <= 0) { t.textContent = "Time's up"; t.classList.add("late"); clearInterval(active.int); return; }
          t.textContent = Math.floor(s / 60) + ":" + ("0" + s % 60).slice(-2) + " \u00b7 stop"; t.classList.toggle("late", s < 60);
        };
        active = { btn: t, label: label, int: setInterval(step, 1000) }; t.classList.add("running"); step();
      });
    });
    paint();
  })();

  /* ---------- search ---------- */
  var IDX = null, loading = null;
  function loadIdx() {
    if (IDX) return Promise.resolve(IDX);
    if (!loading) loading = fetch("assets/search.json").then(function (r) { return r.json(); }).then(function (d) { IDX = d; return d; });
    return loading;
  }
  var dlg = null;
  function buildDlg() {
    dlg = document.createElement("div"); dlg.className = "search"; dlg.hidden = true; dlg.setAttribute("role", "dialog"); dlg.setAttribute("aria-label", "Search");
    dlg.innerHTML = '<div class="search-in"><div class="search-box"><svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>' +
      '<input id="q-search" type="search" autocomplete="off" placeholder="Search topics, questions, articles\u2026" aria-label="Search"><button type="button" class="btn" id="search-close">Close</button></div>' +
      '<div class="search-hint">Try <button type="button">El Ni\u00f1o</button><button type="button">Article 143</button><button type="button">Finance Commission</button><button type="button">Rimland</button></div>' +
      '<ol class="results" id="results"></ol></div>';
    document.body.appendChild(dlg);
    dlg.addEventListener("click", function (e) { if (e.target === dlg) closeSearch(); });
    $("#search-close").addEventListener("click", closeSearch);
    var inp = $("#q-search"), timer = null;
    inp.addEventListener("input", function () { clearTimeout(timer); timer = setTimeout(function () { run(inp.value); }, 120); });
    $$(".search-hint button", dlg).forEach(function (b) { b.addEventListener("click", function () { inp.value = b.textContent; run(inp.value); inp.focus(); }); });
  }
  function norm(s) { return " " + s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, " "); }
  function run(q) {
    var out = $("#results"); q = q.trim();
    if (q.length < 2) { out.innerHTML = ""; return; }
    out.innerHTML = '<li class="r-msg">Searching\u2026</li>';
    loadIdx().then(function (d) {
      var terms = norm(q).split(" ").filter(Boolean), hits = [];
      for (var i = 0; i < d.length; i++) {
        var e = d[i], hay = e._h || (e._h = norm(e.t + " " + e.s + " " + e.b)), ok = true, sc = 0, head = e._s || (e._s = norm(e.s + " " + e.t));
        for (var j = 0; j < terms.length; j++) { var at = hay.indexOf(" " + terms[j]); if (at < 0) { ok = false; break; } sc += head.indexOf(" " + terms[j]) >= 0 ? 10 : 1; }
        if (ok) hits.push([sc + (e.k === "q" ? 0 : 1), e]);
      }
      hits.sort(function (a, b) { return b[0] - a[0]; });
      if (!hits.length) { out.innerHTML = '<li class="r-msg">No matches for \u201c' + esc(q) + '\u201d. Try a shorter word.</li>'; return; }
      var ACC = { a: "[a\u00e0\u00e1\u00e2\u00e4]", e: "[e\u00e8\u00e9\u00ea\u00eb]", i: "[i\u00ec\u00ed\u00ee\u00ef]", o: "[o\u00f2\u00f3\u00f4\u00f6]", u: "[u\u00f9\u00fa\u00fb\u00fc]", n: "[n\u00f1]" };
      var re = new RegExp("(^|[^A-Za-z0-9\u00c0-\u024f])(" + terms.map(function (t) { return t.split("").map(function (c) { return ACC[c] || c.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }).join(""); }).join("|") + ")", "gi");
      function hl(s) { re.lastIndex = 0; return esc(s).replace(re, "$1<mark>$2</mark>"); }
      function snip(b) {
        re.lastIndex = 0; var m = re.exec(b), at = m ? m.index + m[1].length : 0; re.lastIndex = 0;
        var st = Math.max(0, at - 60); return (st ? "\u2026" : "") + b.slice(st, st + 170) + (b.length > st + 170 ? "\u2026" : "");
      }
      out.innerHTML = hits.slice(0, 40).map(function (h) {
        var e = h[1];
        return '<li><a href="' + esc(e.u) + '"><span class="r-p">' + (e.k === "q" ? "Question \u00b7 " : "") + esc(e.t) + '</span><span class="r-s">' + hl(e.s) + '</span><span class="r-b">' + hl(snip(e.b)) + "</span></a></li>";
      }).join("") + (hits.length > 40 ? '<li class="r-msg">' + (hits.length - 40) + " more. Add another word to narrow it down.</li>" : "");
    }).catch(function () { out.innerHTML = '<li class="r-msg">Search could not load. Check your connection and try again.</li>'; });
  }
  function openSearch(prefill) {
    if (!dlg) buildDlg();
    dlg.hidden = false; document.documentElement.classList.add("noscroll");
    var inp = $("#q-search"); if (prefill != null) { inp.value = prefill; run(prefill); } inp.focus(); loadIdx().catch(function () {});
  }
  function closeSearch() { if (dlg) dlg.hidden = true; document.documentElement.classList.remove("noscroll"); }
  $$("[data-search]").forEach(function (b) { b.addEventListener("click", function () { openSearch(); }); });
  document.addEventListener("keydown", function (e) {
    if ($("dialog[open]")) return;
    if (e.key === "Escape" && dlg && !dlg.hidden) closeSearch();
    var tag = (e.target.tagName || "").toLowerCase();
    if ((e.key === "/" && tag !== "input" && tag !== "textarea") || ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k")) { e.preventDefault(); openSearch(); }
  });

  /* ---------- home: continue panel, card status, filters ---------- */
  if (KIND === "home") {
    var scores = get("scores", {}), last = get("last", null), rd = get("read", {}), dn = get("done", {});
    $$(".items a[data-slug]").forEach(function (a) {
      var s = a.getAttribute("data-slug"), m = $(".it-m", a), chip = null;
      if (dn[s]) chip = '<span class="pill ok">\u2713 Done</span>';
      else if (scores[s]) chip = '<span class="pill ok">Best ' + scores[s].best + "/" + scores[s].max + "</span>";
      else { var w = get("wrote:" + s, {}), wn = Object.keys(w).length; if (wn) chip = '<span class="pill ok">' + wn + " written</span>"; else if (rd[s] && rd[s].max > 0.05) chip = '<span class="pill">' + Math.round(rd[s].max * 100) + "% read</span>"; }
      var attempts = get("omr:" + s, {}), answered = Object.keys(attempts).length;
      if (answered && !scores[s]) chip = '<span class="pill">' + answered + ' answered</span>';
      if (chip && m) m.insertAdjacentHTML("afterbegin", chip);
      if (dn[s]) a.classList.add("is-done");
    });
    var cont = $("#continue"), bits = [];
    if (last && last.u && last.k !== "home" && last.k !== "saved") {
      var lr = rd[last.u], resume = "";
      if (last.k === "prelims" || last.k === "mains") {
        var responses = get((last.k === "prelims" ? "omr:" : "wrote:") + last.u, {});
        var firstBlank = 1;
        while (responses["q" + firstBlank]) firstBlank++;
        var paperLink = $$(".papers a").find(function (a) { return a.dataset.slug === last.u; });
        if (paperLink && Object.keys(responses).length && firstBlank <= parseInt($("small", paperLink.parentNode).textContent, 10)) resume = "#q" + firstBlank;
      }
      bits.push('<a class="cont-main" href="' + esc(last.u) + '.html' + resume + '"><span class="cont-k">Pick up where you left off</span><span class="cont-t">' + esc(last.t) + "</span>" +
        (lr && lr.p > 0.03 ? '<span class="omr-meter"><i style="width:' + Math.round(lr.p * 100) + '%"></i></span>' : "") + "</a>");
    }
    var sk = Object.keys(scores).sort(function (a, b) { return (scores[b].hist.slice(-1)[0] || {}).at - (scores[a].hist.slice(-1)[0] || {}).at; });
    if (sk.length) {
      bits.push('<div class="cont-card"><span class="cont-k">Your Prelims scores</span><ul class="scores">' + sk.slice(0, 4).map(function (k) {
        var s = scores[k], hist = s.hist || [];
        var spark = hist.length > 1 ? hist.map(function (h) { return '<i style="height:' + Math.max(8, Math.round(100 * Math.max(0, h.s) / s.max)) + '%"></i>'; }).join("") : "";
        return '<li><a href="' + esc(k) + '.html">' + esc(s.t.replace("Prelims 2027 \u00b7 ", "")) + '</a><span class="spark" aria-hidden="true">' + spark + '</span><b>' + s.last + "</b><small>best " + s.best + "</small></li>";
      }).join("") + "</ul></div>");
    }
    var sc2 = savedCount(), dc = Object.keys(dn).length;
    if (sc2 || dc) bits.push('<div class="cont-card mini"><span class="cont-k">Your progress</span><p><b>' + dc + "</b> " + (dc === 1 ? "page" : "pages") + " done</p><p><a href=\"saved.html\"><b>" + sc2 + "</b> " + (sc2 === 1 ? "question" : "questions") + " saved for revision \u2192</a></p></div>");
    if (cont) {
      if (bits.length) { cont.innerHTML = bits.join(""); cont.hidden = false; }
    }
    var chips = $$(".filters button");
    function filter(value) {
      chips.forEach(function (button) {
        button.setAttribute("aria-pressed", button.dataset.f === value);
      });
      $$(".subject").forEach(function (subject) {
        subject.hidden = !$$("li", subject).some(function (row) {
          return value === "all" || row.dataset.ex.split(" ").includes(value);
        });
      });
      put("filter", value);
    }
    chips.forEach(function (button) {
      button.onclick = function () { filter(button.dataset.f); };
    });
    filter(get("filter", "all"));

    function showSection() {
      if (location.hash === "#top" && main.dataset.section) return;
      var target = document.getElementById(location.hash.slice(1));
      if (!target || !target.matches(".grp")) target = $("#concepts");
      $$(".grp").forEach(function (section) { section.hidden = section !== target; });
      $$(".mainnav [data-section]").forEach(function (link) {
        if (link.dataset.section === target.id) link.setAttribute("aria-current", "page");
        else link.removeAttribute("aria-current");
      });
      $(".filters").hidden = target.id !== "concepts";
      daily.hidden = target.id !== "qb-prelims";
      $(".schedule").hidden = target.id !== "concepts";
      main.dataset.section = target.id;
      var active = $(".mainnav [aria-current]");
      var heading = target.id === "concepts" ? "Study library" : active ? active.textContent : "Reference";
      $(".mast h1").firstChild.nodeValue = heading;
      document.title = heading + " · UPSC Book";
      cont.hidden = target.id !== "concepts" || !bits.length;
      window.scrollTo({top:0, behavior:"instant"});
    }
    $('a[href="#top"]').onclick = function (e) {
      e.preventDefault();
      window.scrollTo({top:0});
    };
    window.addEventListener("hashchange", showSection);
    showSection();
    window.addEventListener("load", showSection, { once: true });
  }
})();
