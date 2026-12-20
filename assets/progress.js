/* ============================================================
   تقدّم المتعلم — كله على الجهاز: localStorage وبس.
   مفيش حساب، مفيش سيرفر، مفيش أي طلب شبكة. لو المستخدم مسح
   بيانات المتصفح، الحالة بتبقى فاضية والموقع بيشتغل عادي.
   ============================================================ */
(function () {
  "use strict";
  var KEY = 'yr.progress.v1';
  var TOTAL = (window.YR_PATH_TOTAL && parseInt(window.YR_PATH_TOTAL, 10)) || 7;

  function read() {
    try {
      var j = JSON.parse(localStorage.getItem(KEY) || '{}');
      if (!j || typeof j !== 'object') j = {};
      j.done = (j.done && typeof j.done === 'object') ? j.done : {};
      j.rev = (j.rev && typeof j.rev === 'object') ? j.rev : {};
      return j;
    } catch (e) { return { done: {}, rev: {} }; }
  }
  function write(st) {
    try { localStorage.setItem(KEY, JSON.stringify(st)); } catch (e) {}
  }

  function markDay(n) {
    var st = read();
    st.done[String(n)] = Date.now();
    write(st);
    return st;
  }
  function isDone(n) { return !!read().done[String(n)]; }
  function doneCount() { return Object.keys(read().done).length; }
  function nextDay() {
    for (var i = 1; i <= TOTAL; i++) if (!isDone(i)) return i;
    return TOTAL;
  }

  /* العبارة الغلط تتحفظ؛ صح مرتين على التوالي تطلع */
  /* مسار الصوت لازم يبقى مطلق: الصفحات على /7-days/day-N، فـ"audio/x.mp3" بيروح ٤٠٤ */
  function absAudio(a) {
    if (!a) return a;
    if (a.charAt(0) === '/' || /^https?:/i.test(a)) return a;
    return '/' + a;
  }

  function record(id, right, info) {
    if (!id) return;
    var st = read();
    var r = st.rev[id] || { w: 0, ok: 0, t: 0 };
    if (info) { if (info.ru) r.ru = info.ru; if (info.ar) r.ar = info.ar; if (info.audio) r.audio = absAudio(info.audio); }
    if (right) { r.ok = (r.ok || 0) + 1; }
    else { r.w = (r.w || 0) + 1; r.ok = 0; }
    r.t = Date.now();
    if (r.ok >= 2) delete st.rev[id];
    else st.rev[id] = r;
    write(st);
  }

  /* تلاتة بس للمراجعة، الأقدم غلط الأول */
  function reviewList(max) {
    var st = read(), out = [];
    Object.keys(st.rev).forEach(function (id) { out.push({ id: id, w: (typeof st.rev[id].w === 'number' ? st.rev[id].w : 1), t: st.rev[id].t || 0 }); });
    out.sort(function (a, b) { return (b.w - a.w) || (a.t - b.t); });
    return out.slice(0, max || 3);
  }

  function el(tag, cls, txt) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (txt != null) e.textContent = txt;
    return e;
  }
  var AR = function (n) { return String(n).replace(/[0-9]/g, function (d) { return '٠١٢٣٤٥٦٧٨٩'[d]; }); };

  /* شريط التقدّم — بيتحط أول حاجة في الرئيسية أو صفحة المسار */
  function renderBar(mount) {
    if (!mount) return;
    var n = doneCount();
    if (!n) return;                       /* من غير تقدّم: سيب «ابدأ اليوم الأول» زي ما هو */
    var nd = nextDay();
    var box = el('div', 'yr-prog');
    var left = el('div');
    var t = el('p', 'yr-prog__t');
    t.textContent = n >= TOTAL ? 'خلّصت المسار كله' : ('إنت في اليوم ' + AR(nd));
    var m = el('p', 'yr-prog__m');
    m.textContent = n >= TOTAL ? ('خلّصت ' + AR(n) + ' من ' + AR(TOTAL)) : ('خلّصت ' + AR(n) + ' من ' + AR(TOTAL) + ' — فاضلك ' + AR(TOTAL - n));
    left.appendChild(t); left.appendChild(m);
    box.appendChild(left);
    var go = el('a', 'yr-prog__go', n >= TOTAL ? 'راجع من الأول' : 'كمّل اليوم ' + AR(nd));
    go.href = '/7-days/day-' + nd;
    box.appendChild(go);
    var bar = el('div', 'yr-prog__bar'), fill = el('div', 'yr-prog__fill');
    fill.style.width = Math.round(100 * n / TOTAL) + '%';
    bar.appendChild(fill); box.appendChild(bar);
    /* الشريط بياخد مكان الزرار الأساسي، مش بيتحط فوقه */
    var cta = mount.querySelector('.path-cta');
    if (cta && cta.tagName === 'A') cta.style.display = 'none';
    mount.insertBefore(box, mount.firstChild);
  }

  /* مراجعة أول اليوم: تلات عبارات من الأيام اللي فاتت */
  function renderReview(mount, phrases) {
    if (!mount) return;
    var list = reviewList(3);
    if (!list.length || !phrases) return;
    var byId = {};
    phrases.forEach(function (p) { if (p && p.id) byId[p.id] = p; });
    var st = read();
    list.forEach(function (x) {
      var s = st.rev[x.id];
      if (s && s.ru) byId[x.id] = { id: x.id, ru: s.ru, ar: s.ar || '', audio: absAudio(s.audio) || null };
    });
    var items = list.filter(function (x) { return byId[x.id]; });
    if (!items.length) return;
    var box = el('div', 'yr-rev');
    box.appendChild(el('p', 'yr-rev__h', 'مراجعة سريعة قبل النهاردة'));
    box.appendChild(el('p', 'yr-rev__s', 'تلات عبارات غلطت فيهم قبل كده — اسمعهم مرة وكمّل.'));
    var ul = el('ul', 'yr-rev__l');
    items.forEach(function (x) {
      var p = byId[x.id];
      var li = el('li', 'yr-rev__i');
      var b = el('button', 'play');
      b.type = 'button';
      b.setAttribute('aria-pressed', 'false');
      b.setAttribute('aria-label', 'اسمع النطق: ' + p.ru);
      if (p.audio) b.setAttribute('data-audio', absAudio(p.audio));
      b.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M8 5.5v13l11-6.5z" fill="currentColor"/></svg>';
      var d = el('div');
      var ru = el('p', 'yr-rev__ru', p.ru); ru.lang = 'ru'; ru.dir = 'ltr';
      d.appendChild(ru);
      if (p.ar) d.appendChild(el('p', 'yr-rev__ar', p.ar));
      li.appendChild(b); li.appendChild(d);
      ul.appendChild(li);
    });
    box.appendChild(ul);
    mount.insertBefore(box, mount.firstChild);
  }

  /* علامة «خلصت» على كارت اليوم في صفحة المسار */
  function markCards() {
    var st = read();
    document.querySelectorAll('a.day-card').forEach(function (a) {
      var m = /day-(\d+)/.exec(a.getAttribute('href') || '');
      if (!m) return;
      if (st.done[m[1]] && !a.querySelector('.yr-done-badge')) {
        var t = a.querySelector('.day-card__t');
        if (t) { var s = el('span', 'yr-done-badge', 'خلصته'); t.appendChild(s); }
      }
    });
  }

  function boot() {
    var page = document.body;
    if (page.hasAttribute('data-day')) {
      var n = parseInt(page.getAttribute('data-day'), 10) || 1;
      var mount = document.getElementById('phrases');
      var phrases = window.YR_DAY_PHRASES || null;
      if (mount && phrases) {
        var withAudio = phrases.map(function (p) { return p; });
        renderReview(mount, withAudio);
      }
      window.addEventListener('yr:daydone', function (e) {
        var d = (e && e.detail) || {};
        if (d.day) markDay(d.day);
      });
      window.addEventListener('yr:answer', function (e) {
        var d = (e && e.detail) || {};
        if (d.id) record(d.id, !!d.right, d);
      });
    }
    /* الشريط: أي صفحة فيها المسار — سواء كلاس .path-hero أو علامة [data-progress] من القالب */
    var mountPoint = document.querySelector('[data-progress]') || document.getElementById('path-hero') || document.querySelector('.path-hero');
    if (page.hasAttribute('data-path') || mountPoint) {
      renderBar(mountPoint);
      markCards();
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();

  window.YRProgress = { read: read, markDay: markDay, isDone: isDone, record: record, nextDay: nextDay, reviewList: reviewList };
})();
