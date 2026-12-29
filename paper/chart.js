/* Shared chart behaviour for note pages, and the only script a note page loads.
   A note holds its numbers in its own markup; this file adds two things on top:

     data-tip="..."    on a bar's track (.hb .tr) or a unit square (.units i): the words shown on hover, focus or tap.
                       A unit square's title is used when it has no data-tip.
     data-steps="..."  on a bar grid (.hb): a slider over its rows in order, with the words as the slider's label.

   Without this file every figure still reads in full. It reads only what the page holds and writes text, never markup;
   it asks nothing of the network. */
(function () {
  "use strict";
  var doc = document, tip = null, shown = null, dismissed = null;      /* dismissed: the focused track whose tip was closed */
  if (doc.documentElement.getAttribute("data-chart")) return;          /* once a page */
  doc.documentElement.setAttribute("data-chart", "1");

  function el(tag, cls, text) {
    var n = doc.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }
  function each(list, f) { for (var i = 0; i < list.length; i++) f(list[i], i); }
  function words(n) { return (n.textContent || "").replace(/\s+/g, " ").trim(); }
  function mark(t, on) { each(t._row || [t], function (c) { c.classList.toggle("on", on); }); }

  function hide() {
    if (shown) mark(shown, false);
    shown = null;
    if (tip) tip.hidden = true;
  }
  function show(t) {
    var text = t.getAttribute("data-tip");
    if (!text) return;
    if (shown && shown !== t) mark(shown, false);
    if (!tip) {
      tip = el("div", "tip");
      tip.setAttribute("role", "tooltip");
      doc.body.appendChild(tip);
    }
    tip.textContent = text;
    tip.hidden = false;
    shown = t;
    mark(t, true);
    var r = (t._anchor || t).getBoundingClientRect(), w = tip.offsetWidth, h = tip.offsetHeight;
    var x = Math.max(8, Math.min(r.left + r.width / 2 - w / 2, doc.documentElement.clientWidth - w - 8));
    var y = r.top - h - 10;
    if (y < 8) y = r.bottom + 10;
    tip.style.left = Math.round(x + window.pageXOffset) + "px";
    tip.style.top = Math.round(y + window.pageYOffset) + "px";
  }
  function target(e) {
    var n = e.target;
    return n && n.closest ? n.closest("figure.chart [data-tip]") : null;
  }

  /* bar grids: a row is three cells in a flat grid; the whole row answers for the tip on its track */
  each(doc.querySelectorAll("figure.chart .hb"), function (hb) {
    var cells = hb.children;
    if (cells.length % 3) return;                                       /* not label, track, value: leave it alone */
    for (var i = 0; i + 2 < cells.length; i += 3) {
      var row = [cells[i], cells[i + 1], cells[i + 2]], text = row[1].getAttribute("data-tip");
      if (!text) continue;
      each(row, function (c) { c.setAttribute("data-tip", text); c._row = row; c._anchor = row[1]; });
      row[1].tabIndex = 0;
      row[1].setAttribute("role", "img");
      row[1].setAttribute("aria-label", words(row[0]) + ": " + text);
    }
  });

  /* unit squares: the title becomes the tip, so the two never show together */
  each(doc.querySelectorAll("figure.chart .units i"), function (sq) {
    var text = sq.getAttribute("data-tip") || sq.getAttribute("title");
    if (!text) return;
    sq.setAttribute("data-tip", text);
    sq.removeAttribute("title");                                        /* the key under the squares says the same in words */
  });

  function focused() {                                                 /* the track the keyboard is on, if any */
    var a = doc.activeElement;
    return a && a.closest && a.getAttribute("data-tip") && a.closest("figure.chart") ? a : null;
  }
  doc.addEventListener("mouseover", function (e) {
    var t = target(e), f;
    if (t) show(t);
    else if (shown && e.target === (shown._anchor || shown).parentNode) return;        /* the gap between a row's cells */
    else if ((f = focused()) && f !== dismissed) { if (shown !== f) show(f); }         /* the pointer left: back to the focused one */
    else hide();
  });
  function close() { dismissed = focused(); hide(); }                  /* closed on purpose: stays closed until focus moves */
  doc.addEventListener("focusin", function (e) { var t = target(e); dismissed = null; if (t) show(t); else hide(); });
  doc.addEventListener("focusout", hide);
  doc.addEventListener("click", function (e) { var t = target(e); if (t) show(t); else hide(); });
  doc.addEventListener("keydown", function (e) { if (e.key === "Escape" || e.key === "Esc") close(); });
  window.addEventListener("resize", close);

  /* sliders: step through a bar grid's rows in order; rows after the chosen one fade */
  each(doc.querySelectorAll("figure.chart .hb[data-steps]"), function (hb, k) {
    var cells = hb.children, n = Math.floor(cells.length / 3);
    if (n < 2 || cells.length % 3) return;
    var box = el("div", "stepper"), id = "chart-steps-" + k;
    var label = el("label", null, hb.getAttribute("data-steps"));
    var input = el("input"), now = el("p", "now"), big = el("b"), what = el("span");
    label.htmlFor = id;
    input.type = "range"; input.id = id; input.min = "1"; input.max = String(n); input.step = "1"; input.value = String(n);
    now.appendChild(big); now.appendChild(what);
    box.appendChild(label); box.appendChild(input); box.appendChild(now);
    hb.parentNode.insertBefore(box, hb);
    function set() {
      var v = Math.max(1, Math.min(n, parseInt(input.value, 10) || n));
      for (var i = 0; i < n; i++) {
        for (var j = 0; j < 3; j++) {
          cells[i * 3 + j].classList.toggle("later", i >= v);
          cells[i * 3 + j].classList.toggle("now", i === v - 1);
        }
      }
      big.textContent = words(cells[(v - 1) * 3 + 2]);
      what.textContent = words(cells[(v - 1) * 3]);
      input.setAttribute("aria-valuetext", what.textContent + ": " + big.textContent);
    }
    input.addEventListener("input", set);
    input.addEventListener("change", set);
    set();
  });
})();
