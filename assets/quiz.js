/* يلا روسي — «اختبار سريع»: عشرة أسئلة من عبارات الموقع نفسها.
   بيستخدم نفس فهرس البحث المخزّن، ومش بيعمل أي طلب وقت الاختبار. */
(function () {
  'use strict';
  var IDX = '/data/search-index.json';
  /* تدريب اليوم: الصفحة بتحطّ عباراتها بنفسها، فالاختبار يشتغل منها بدل الفهرس — ومحتاجش نت خالص */
  var DAY = (window.YR_DAY_PHRASES && window.YR_DAY_PHRASES.length >= 4) ? window.YR_DAY_PHRASES : null;
  /* وضع السمع: الصوت هو السؤال، والنص الروسي مخفي لحد الإجابة */
  var LISTEN = window.YR_LISTEN === true;
  var AMAP = null, APLAYER = null;
  var KEY = 'yr.quiz.v1';
  var TOTAL = 10;
  /* ترتيب الأقسام من الأسهل للأصعب — الوزن بيقل كل ما نبعد */
  var ORDER = ['الروسية-للتعارف-والمجاملات','الأرقام-والأسعار-بالروسي','الروسية-للاستقبال-في-الفنادق',
    'الروسية-لأخذ-الطلب','الروسية-في-المطعم-كزبون','الروسية-للنوادل-في-شرم-الشيخ',
    'الروسية-في-المطار-والجوازات','الروسية-للتاكسي-والمواصلات','الروسية-للبنك-والفلوس',
    'الروسية-للتسوق','الروسية-للطبيب-والصيدلية','الروسية-للطوارئ-والشرطة','الروسية-لمقابلة-الشغل',
    'الروسية-لما-تحصل-مشكلة','الروسية-للسكن-والإيجار','الروسية-للموبايل-والإنترنت',
    'الروسية-للفيزا-والوصول','الروسية-في-الجامعة','قواعد-الروسي-الأساسية'];
  var data = null, ALL = null, byPage = {}, secTitle = {}, loading = null;
  var qs = [], qi = 0, right = 0, wrongSections = {};

  /* الموقع بيستخدم أرقام عربية-هندية (١٤، ٣٠) — الاختبار يمشي على نفس القاعدة */
  function ar(n) { return String(n).replace(/[0-9]/g, function (d) { return '٠١٢٣٤٥٦٧٨٩'[d]; }); }
  function dec(s) { try { return decodeURIComponent(s); } catch (e) { return s; } }
  function rankOf(path) {
    var p = dec(path).replace(/^\//, '');
    var i = ORDER.indexOf(p);
    if (i >= 0) return i;
    if (p.indexOf('شكوى') === 0) return ORDER.length - 2;
    return ORDER.length - 1;
  }
  function shuffle(a) { for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)); var t = a[i]; a[i] = a[j]; a[j] = t; } return a; }
  function pickWeighted() {
    var pool = [], i, w;
    for (i = 0; i < data.length; i++) {
      w = Math.max(1, Math.round(12 / (rankOf(data[i].page) + 1)));
      for (var k = 0; k < w; k++) pool.push(data[i]);
    }
    return pool[Math.floor(Math.random() * pool.length)];
  }

  function buildQuestions() {
    var out = [], used = {};
    var guard = 0;
    while (out.length < TOTAL && guard++ < 400) {
      var e = pickWeighted();
      if (!e || used[e.ru]) continue;
      var siblings = (byPage[e.page] || []).filter(function (x) { return x.ru !== e.ru && x.ar && x.ar !== e.ar; });
      if (siblings.length < 3) continue;
      used[e.ru] = 1;
      var opts = shuffle(siblings.slice()).slice(0, 3);
      var dir = LISTEN ? 'ru2ar' : (out.length % 2 === 0 ? 'ar2ru' : 'ru2ar');
      var all = shuffle([e].concat(opts));
      out.push({ e: e, dir: dir, options: all, answer: e.ru });
    }
    return out;
  }

  /* ---------- الواجهة ---------- */
  var btn, panel, body, openedOnce = false;
  function build() {
    var host = document.querySelector('.site-header__in') || document.querySelector('header') || document.body;
    var given = document.querySelector('[data-yr-quiz-open]');
    if (!given && window.YR_QUIZ_NO_FAB) { btn = null; }
    else if (given) {
      btn = given;
      btn.addEventListener('click', open);
    } else {
      btn = document.createElement('button');
      btn.type = 'button'; btn.className = 'yr-q-btn';
      btn.setAttribute('aria-label', 'اختبار سريع');
      btn.innerHTML = '<span aria-hidden="true">✓</span><span>اختبار سريع</span>';
      btn.addEventListener('click', open);
      host.appendChild(btn);
    }
    /* الزرار العائم بيتحرّك لوحده؛ الزرار اللي الصفحة حاطّاه بيفضل في مكانه */
    if (!given && btn) {
      var mq = window.matchMedia('(max-width:640px)');
      /* على الموبايل الزرار بينزل جوّه شريط التنقّل السفلي: زرار عايم كان بيغطي
         رقم كارت «اليوم» عند ٣٦٠px. لو الصفحة مالهاش شريط، مفيش زرار عايم. */
      var place = function () {
        var bar = document.querySelector('.tabbar');
        var w = mq.matches ? (bar || document.body) : host;
        if (btn.parentNode !== w) w.appendChild(btn);
        btn.style.display = (mq.matches && !bar) ? 'none' : '';
        /* في الشريط المساحة ضيقة: «اختبار» بدل «اختبار سريع» (aria-label زي ما هو) */
        var lab = btn.querySelector('span:last-child');
        if (lab) lab.textContent = (mq.matches && bar) ? 'اختبار' : 'اختبار سريع';
      };
      place();
      if (mq.addEventListener) mq.addEventListener('change', place); else if (mq.addListener) mq.addListener(place);
    }

    panel = document.createElement('div');
    panel.className = 'yr-q-panel'; panel.hidden = true;
    panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-modal', 'true'); panel.setAttribute('aria-label', 'اختبار سريع');
    panel.innerHTML = '<div class="yr-q-sheet">' +
      '<div class="yr-q-top"><span class="yr-q-count"></span><button type="button" class="yr-q-close" aria-label="إغلاق">✕</button></div>' +
      '<div class="yr-q-body"></div></div>';
    document.body.appendChild(panel);
    body = panel.querySelector('.yr-q-body');
    panel.querySelector('.yr-q-close').addEventListener('click', close);
    panel.addEventListener('click', function (e) { if (e.target === panel) close(); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !panel.hidden) close(); });
  }

  function open() {
    if (!panel) build();
    panel.hidden = false; document.body.classList.add('yr-q-lock');
    if (data) { applySection(); start(); return; }
    body.innerHTML = '<p class="yr-q-note">بيجهّز الأسئلة…</p>';
    if (!loading) loading = load();
  }
  function close() { panel.hidden = true; document.body.classList.remove('yr-q-lock'); if (btn) btn.focus(); }

  function load() {
    if (DAY) {
      data = DAY.map(function (x) { return { id: x.id || null, ar: x.ar, ru: x.ru, tr: x.tr, audio: x.audio || null, page: '__day', url: x.url || '' }; });
      data.forEach(function (e) { (byPage[e.page] = byPage[e.page] || []).push(e); });
      start();
      return;
    }
    var pre = LISTEN && !AMAP
      ? fetch('/data/audio-map.json', { credentials: 'same-origin' }).then(function (r) { return r.ok ? r.json() : {}; }).then(function (m) { AMAP = m || {}; }).catch(function () { AMAP = {}; })
      : Promise.resolve();
    return pre.then(function () { return fetch(IDX, { credentials: 'same-origin' }); })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (j) {
        var pages = j.p || [];
        /* s = [عنوان طويل، عنوان قصير، المسار] — المسار هو العنصر التالت */
        (j.s || []).forEach(function (x, i) { if (pages[i]) secTitle[pages[i]] = x[1] || x[0]; });
        data = j.e.filter(function (e) { return e[0] && e[1]; }).map(function (e) {
          return { id: e[4], ar: e[0], ru: e[1], tr: e[2], page: pages[e[3]], url: pages[e[3]] + '#' + e[4] };
        });
        data.forEach(function (e) { (byPage[e.page] = byPage[e.page] || []).push(e); });
        ALL = data.slice();
        applySection();
        start();
      })
      .catch(function () {
        body.innerHTML = '<p class="yr-q-note">الاختبار محتاج يحمّل الأسئلة مرة واحدة، وإنت مش متصل دلوقتي. ' +
          'جرّب تاني أول ما النت يرجع — وبعد كده هيشتغل من غير نت.</p>';
      });
  }

  /* المكتبة: نفس الاختبار بس مقفول على قسم واحد */
  function applySection() {
    var want = window.YR_SECTION || null;
    if (!ALL) return;
    if (!want) { data = ALL.slice(); }
    else {
      var w = dec(want);
      data = ALL.filter(function (e) { return dec(e.page) === w; });
      if (data.length < 4) data = ALL.slice();     /* قسم صغير أوي: ارجع للكل بدل ما تطلع أسئلة ناقصة */
    }
    byPage = {};
    data.forEach(function (e) { (byPage[e.page] = byPage[e.page] || []).push(e); });
  }

  function start() {
    qs = buildQuestions(); qi = 0; right = 0; wrongSections = {};
    if (!qs.length) { body.innerHTML = '<p class="yr-q-note">مش لاقي عبارات كفاية دلوقتي.</p>'; return; }
    render();
  }

  function render() {
    var q = qs[qi];
    panel.querySelector('.yr-q-count').textContent = 'سؤال ' + ar(qi + 1) + ' من ' + ar(qs.length);
    var prompt;
    if (LISTEN) {
      /* مفيش نص روسي هنا — الصوت هو السؤال */
      prompt = '<p class="yr-q-ask">اسمع العبارة واختار معناها:</p>' +
        '<button type="button" class="yr-q-listen" aria-label="اسمع العبارة تاني">' +
        '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M8 5.5v13l11-6.5z" fill="currentColor"/></svg>' +
        '<span>اسمع تاني</span></button>';
    } else {
      prompt = q.dir === 'ar2ru'
        ? '<p class="yr-q-ask">إيه الروسي بتاع:</p><p class="yr-q-ar" lang="ar">' + esc(q.e.ar) + '</p>'
        : '<p class="yr-q-ask">إيه معنى:</p><p class="yr-q-ru" lang="ru" dir="ltr">' + esc(q.e.ru) + '</p>';
    }
    body.innerHTML = prompt + '<div class="yr-q-opts"></div><div class="yr-q-after"></div>';
    var opts = body.querySelector('.yr-q-opts');
    q.options.forEach(function (o) {
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'yr-q-opt';
      if (q.dir === 'ar2ru') { b.lang = 'ru'; b.dir = 'ltr'; b.textContent = o.ru; }
      else { b.lang = 'ar'; b.textContent = o.ar; }
      b.addEventListener('click', function () { answer(o, b); });
      opts.appendChild(b);
    });
    if (LISTEN) {
      var lp = body.querySelector('.yr-q-listen');
      if (lp) lp.addEventListener('click', function () { playQ(q); });
      playQ(q);
    }
  }

  /* تشغيل صوت العبارة — بيتشغّل لوحده أول ما السؤال يظهر، والإعادة بلا حد */
  function playQ(q) {
    var url = audioFor(q.e);
    if (!url) return;
    try {
      if (!APLAYER) APLAYER = new Audio();
      APLAYER.pause();
      APLAYER.currentTime = 0;
      APLAYER.src = url;
      window.__YR_PLAYER = APLAYER;
      var p = APLAYER.play();
      if (p && p.catch) p.catch(function () {});
    } catch (e) {}
  }
  function audioFor(e) {
    if (e && e.audio) return e.audio.charAt(0) === '/' ? e.audio : '/' + e.audio;
    if (AMAP && e && e.id) return AMAP[e.id] || null;
    return null;
  }

  function answer(picked, el) {
    var q = qs[qi], ok = picked.ru === q.e.ru;
    var all = body.querySelectorAll('.yr-q-opt');
    Array.prototype.forEach.call(all, function (b) { b.disabled = true; });
    el.classList.add(ok ? 'is-right' : 'is-wrong');
    if (!ok) {
      Array.prototype.forEach.call(all, function (b) {
        var t = q.dir === 'ar2ru' ? b.textContent : b.textContent;
        if (t === (q.dir === 'ar2ru' ? q.e.ru : q.e.ar)) b.classList.add('is-right');
      });
      wrongSections[q.e.page] = (wrongSections[q.e.page] || 0) + 1;
    } else right++;
    try {
      window.dispatchEvent(new CustomEvent('yr:answer', { detail: { id: q.e.id || null, right: ok, ru: q.e.ru, ar: q.e.ar, tr: q.e.tr, audio: q.e.audio || null } }));
    } catch (e) {}

    var after = body.querySelector('.yr-q-after');
    after.innerHTML =
      '<div class="yr-q-card">' +
        '<p class="yr-q-card-ru" lang="ru" dir="ltr">' + esc(q.e.ru) + '</p>' +
        (q.e.tr ? '<p class="yr-q-card-tr" lang="ar">' + esc(q.e.tr) + '</p>' : '') +
        '<p class="yr-q-card-ar" lang="ar">' + esc(q.e.ar) + '</p>' +
        '<a class="yr-q-link" href="' + q.e.url + '">افتح العبارة في الدرس</a>' +
      '</div>' +
      '<button type="button" class="yr-q-next">' + (qi + 1 < qs.length ? 'السؤال اللي بعده' : 'شوف النتيجة') + '</button>';
    after.querySelector('.yr-q-next').addEventListener('click', function () { qi++; if (qi < qs.length) render(); else finish(); });
  }

  function finish() {
    var pct = Math.round(100 * right / qs.length);
    var worst = null, n = 0;
    Object.keys(wrongSections).forEach(function (p) { if (wrongSections[p] > n) { n = wrongSections[p]; worst = p; } });
    var line;
    if (right >= 9) line = 'ممتاز. جرّب قسم تاني، أو راجع درس متقدم.';
    else if (right >= 7) line = 'كويس. ';
    else if (right >= 4) line = 'مقبول، ومحتاج مراجعة. ';
    else line = 'لسه في البداية، وده طبيعي. ';
    if (DAY) line = right >= 9 ? 'ممتاز — اليوم ده خلص. ' : (right >= 7 ? 'كويس، ومراجعة سريعة وهيبقى تمام. ' : (right >= 4 ? 'مقبول، وراجع العبارات تاني قبل اليوم اللي بعده. ' : 'لسه في البداية، وده طبيعي — راجع العبارات العشرة تاني. '));
    var sec = worst ? (secTitle[worst] || dec(worst)) : null;
    if (DAY) { worst = window.YR_DAY_LINK || null; sec = window.YR_DAY_TITLE || 'عبارات النهاردة'; }
    var html = '<div class="yr-q-end"><p class="yr-q-score">' + ar(right) + ' من ' + ar(qs.length) + '</p>' +
      '<p class="yr-q-note">' + line + (!DAY && sec ? 'أكتر غلط كان في قسم «' + esc(sec) + '».' : '') + '</p>' +
      (worst ? '<a class="yr-q-link yr-q-link--sec" href="' + worst + '">' + (DAY ? 'راجع عبارات اليوم' : 'راجع قسم «' + esc(sec) + '»') + '</a>' : '') +
      '<button type="button" class="yr-q-next yr-q-again">جرّب تاني</button></div>';
    body.innerHTML = html;
    panel.querySelector('.yr-q-count').textContent = 'النتيجة';
    body.querySelector('.yr-q-again').addEventListener('click', start);
    try { localStorage.setItem(KEY, JSON.stringify({ score: right, total: qs.length, ts: Date.now() })); } catch (e) {}
    if (DAY) {
      try { window.dispatchEvent(new CustomEvent('yr:daydone', { detail: { day: window.YR_DAY_NUM || null, score: right, total: qs.length } })); } catch (e) {}
    }
  }

  function esc(s) { return (s || '').toString().replace(/[&<>"]/g, function (c) { return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]; }); }

  /* المكتبة بتنادي openSection بمسار القسم */
  window.YRQuiz = {
    openSection: function (path) {
      window.YR_SECTION = path || null;
      if (panel && !panel.hidden && data) { applySection(); start(); return; }
      open();
    }
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', build);
  else build();
})();
