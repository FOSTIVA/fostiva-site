/* Optional enhancements only. The site works fully without JavaScript.
   No network request, no storage, no cookie. Everything here is local to the page.
   1 copy buttons   2 screenshot carousel buttons   3 platform hint   4 contents highlight (rail + feature map)
   5 scroll progress for the margin ribbons (5b: ribbon strength by zone)   6 reveal on scroll   7 checkable install steps   8 floating download button */
(function () {
  "use strict";
  var root = document.documentElement;
  var lang = (root.lang || "en").slice(0, 2);
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var labels = { en: ["Copy", "Copied"], fr: ["Copier", "Copié"] };
  var t = labels[lang] || labels.en;
  root.classList.add("js");

  /* 3. platform hint: hides the QR code on Android, shows the iPhone note on iOS */
  var ua = navigator.userAgent || "";
  if (/Android/i.test(ua)) { root.classList.add("is-android"); }
  else if (/iPhone|iPad|iPod/i.test(ua)) { root.classList.add("is-ios"); }

  /* 1. copy buttons */
  if (navigator.clipboard) {
    document.querySelectorAll("[data-copy]").forEach(function (el) {
      var b = document.createElement("button");
      b.type = "button"; b.className = "copy-btn"; b.textContent = t[0];
      b.addEventListener("click", function () {
        navigator.clipboard.writeText(el.textContent.trim()).then(function () {
          b.textContent = t[1];
          setTimeout(function () { b.textContent = t[0]; }, 1800);
        });
      });
      el.insertAdjacentElement("afterend", b);
    });
  }

  /* 2. carousel buttons */
  document.querySelectorAll(".carousel").forEach(function (c) {
    var track = c.querySelector(".track"), controls = c.querySelector(".car-controls");
    if (!track || !controls) { return; }
    var prev = controls.querySelector('[data-dir="-1"]'), next = controls.querySelector('[data-dir="1"]');
    function step() {
      var s = track.querySelector(".slide");
      return s ? s.getBoundingClientRect().width + parseFloat(getComputedStyle(track).columnGap || 0) : track.clientWidth;
    }
    function update() {
      prev.disabled = track.scrollLeft < 4;
      next.disabled = track.scrollLeft + track.clientWidth >= track.scrollWidth - 4;
    }
    [prev, next].forEach(function (b) {
      b.addEventListener("click", function () {
        track.scrollBy({ left: Number(b.dataset.dir) * step(), behavior: reduce ? "auto" : "smooth" });
      });
    });
    track.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    controls.hidden = false; update();

    /* fit: a whole number of phones fills the width; pick the smallest number (= tallest phones) that still fits the screen height */
    var img = track.querySelector("img");
    var ratio = img && img.getAttribute("width") ? img.getAttribute("height") / img.getAttribute("width") : 2.17;
    var count = track.querySelectorAll(".slide").length;
    function fit() {
      var cw = track.clientWidth;
      if (!cw) { return; }
      var cs = getComputedStyle(track), g = parseFloat(cs.columnGap) || 0;
      var head = document.querySelector(".site-header"), rib = document.querySelector(".ribbon-top");
      var spare = (head ? head.offsetHeight : 0) + (rib ? rib.getBoundingClientRect().height : 0)
        + (parseFloat(cs.paddingTop) || 0) + (parseFloat(cs.paddingBottom) || 0) + (parseFloat(getComputedStyle(c).paddingBottom) || 0) + 24;
      var room = window.innerHeight - spare, k = 1, max = Math.max(1, Math.min(4, count));
      for (k = 1; k < max; k++) {
        var w = (cw - (k - 1) * g) / k;
        if (w * ratio + 14 <= room) { break; }
      }
      c.style.setProperty("--k", String(k));
      update();
    }
    fit();
    window.addEventListener("resize", fit);
    if ("ResizeObserver" in window) { new ResizeObserver(fit).observe(c); }
  });

  /* 5b. margin ribbons: full strength in lively blocks, calm behind dense text */
  var lively = Array.prototype.slice.call(document.querySelectorAll(".hero, .mindmap, .band, .tiles, .wave-rule, .next, .principles"));
  if (lively.length) {
    var zoneTick = false;
    var setZone = function () {
      var top = window.innerHeight * 0.3, bottom = window.innerHeight * 0.7, on = false;
      for (var i = 0; i < lively.length && !on; i++) {
        var r = lively[i].getBoundingClientRect();
        on = r.bottom > top && r.top < bottom;
      }
      root.setAttribute("data-zone", on ? "lively" : "text");
      zoneTick = false;
    };
    window.addEventListener("scroll", function () { if (!zoneTick) { zoneTick = true; requestAnimationFrame(setZone); } }, { passive: true });
    window.addEventListener("resize", setZone);
    setZone();
  }

  /* 4. contents + feature map: highlight the section being read */
  var links = document.querySelectorAll(".toc a[href^='#'], .mindmap a[href^='#']");
  if (links.length && "IntersectionObserver" in window) {
    var map = {};
    links.forEach(function (a) {
      var el = document.getElementById(a.getAttribute("href").slice(1));
      if (el) { (map[el.id] = map[el.id] || []).push(a); }
    });
    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting && map[e.target.id]) {
          links.forEach(function (a) { a.removeAttribute("aria-current"); });
          map[e.target.id].forEach(function (a) { a.setAttribute("aria-current", "location"); });
        }
      });
    }, { rootMargin: "-15% 0px -70% 0px" });
    Object.keys(map).forEach(function (id) { spy.observe(document.getElementById(id)); });
  }

  /* 5. scroll progress (0 to 1) drives the ribbons in the margins. One cheap update per frame. */
  if (!reduce) {
    var ticking = false;
    var setP = function () {
      var max = root.scrollHeight - window.innerHeight;
      root.style.setProperty("--p", max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)).toFixed(4) : "0");
      ticking = false;
    };
    window.addEventListener("scroll", function () { if (!ticking) { ticking = true; requestAnimationFrame(setP); } }, { passive: true });
    window.addEventListener("resize", setP);
    setP();
  }

  /* 6. reveal on scroll: only blocks that start below the fold; nothing is hidden for reduced motion or without observer */
  if (!reduce && "IntersectionObserver" in window) {
    var sel = ".feature, .pillars > li, .tiles > li, .steps > li, .release, .band, .next, .faq details, .perms > li";
    var seen = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add("in"); seen.unobserve(e.target); } });
    }, { rootMargin: "0px 0px -8% 0px" });
    document.querySelectorAll(sel).forEach(function (el, i) {
      if (el.getBoundingClientRect().top > window.innerHeight * 0.95) {
        el.classList.add("reveal", "d" + ((i % 4) + 1));
        seen.observe(el);
      }
    });
  }

  /* 7. install steps you can tick off */
  document.querySelectorAll(".steps.checkable").forEach(function (ol) {
    var items = ol.querySelectorAll(":scope > li"), done = 0;
    var box = document.createElement("p");
    box.className = "steps-progress"; box.setAttribute("aria-live", "polite");
    box.innerHTML = '<span class="bar"><i></i></span><span class="txt"></span>';
    ol.parentNode.insertBefore(box, ol);
    var msg = document.createElement("p");
    msg.className = "steps-done"; msg.hidden = true; msg.textContent = ol.dataset.done || "";
    ol.parentNode.insertBefore(msg, ol.nextSibling);
    function paint() {
      box.querySelector(".txt").textContent = done + " / " + items.length + " " + (ol.dataset.progress || "");
      box.querySelector(".bar i").style.setProperty("--done", String(done / items.length));
      msg.hidden = done !== items.length;
    }
    items.forEach(function (li) {
      var b = document.createElement("button");
      b.type = "button"; b.className = "step-check"; b.setAttribute("aria-pressed", "false");
      b.setAttribute("aria-label", (ol.dataset.mark || "Done") + ": " + (li.querySelector("h3") ? li.querySelector("h3").textContent : ""));
      b.addEventListener("click", function () {
        var on = !li.classList.contains("done");
        li.classList.toggle("done", on); b.setAttribute("aria-pressed", String(on));
        done += on ? 1 : -1; paint();
      });
      li.insertBefore(b, li.firstChild);
    });
    paint();
  });

  /* 8. floating download button: after the first screen, never over a download button or the footer, dismissible */
  var cta = document.querySelector(".sticky-cta");
  if (cta && cta.dataset.cta === "1" && "IntersectionObserver" in window) {
    var closed = false, busy = 0, past = false;
    cta.hidden = false;
    var refresh = function () { cta.classList.toggle("show", past && !busy && !closed); };
    cta.querySelector(".cta-close").addEventListener("click", function () { closed = true; refresh(); });
    var guard = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { busy += e.isIntersecting ? 1 : -1; });
      busy = Math.max(0, busy); refresh();
    });
    document.querySelectorAll(".site-footer, .band, .next, .hero .actions, a.btn[download], .release-card").forEach(function (el) { guard.observe(el); });
    window.addEventListener("scroll", function () { past = window.scrollY > window.innerHeight * 0.9; refresh(); }, { passive: true });
  }
})();
