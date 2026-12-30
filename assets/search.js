/* يلا روسي — بحث في كل العبارات والكلمات.
   الفهرس ملف واحد بيتحمّل أول مرة المستخدم يفتح البحث، مش مع الصفحة.
   عربي: بيتظبط زي بحث امتحاناتي (همزات، تاء مربوطة، ياء، تشكيل، تطويل). */
(function () {
  'use strict';
  var IDX = '/data/search-index.json';
  var STOP = ('في من علي على الي إلى مع لا ما هو هي ده دي ان أن إن ال عند كان لو ايه إيه ' +
              'ولا كده كدا ازاي إزاي فيه فيها بيه ليه').split(' ');
  var data = null, secs = [], loading = null, failed = false;

  /* ---------- تطبيع ---------- */
  function normAr(s) {
    return (s || '').toString()
      .replace(/[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]/g, '')
      .replace(/[\u0623\u0625\u0622\u0671]/g, '\u0627')
      .replace(/\u0649/g, '\u064A')
      .replace(/\u0629/g, '\u0647')
      .replace(/\u0624/g, '\u0648')
      .replace(/\u0626/g, '\u064A')
      .replace(/[\u200c\u200d\u200e\u200f]/g, '')
      .replace(/\s+/g, ' ').trim().toLowerCase();
  }
  function normRu(s) {
    return (s || '').toString().toLowerCase()
      .replace(/\u0451/g, '\u0435')
      .replace(/[^\w\u0400-\u04FF\u0621-\u064A ]+/g, ' ')
      .replace(/\s+/g, ' ').trim();
  }
  function tokens(q) { return q.split(' ').filter(Boolean); }

  /* ---------- تنقيط ---------- */
  function field(text, q, isAr) {
    if (!text) return 0;
    var t = isAr ? normAr(text) : normRu(text);
    if (!t) return 0;
    if (t === q) return 120;
    var w = t.split(' ');
    for (var i = 0; i < w.length; i++) {
      if (w[i] === q) return 100;
      if (w[i].indexOf(q) === 0) return 70;
    }
    return t.indexOf(q) >= 0 ? 30 : 0;
  }
  function scoreEntry(e, qs, isArQuery) {
    var total = 0;
    for (var i = 0; i < qs.length; i++) {
      var q = qs[i];
      var s = Math.max(field(e[0], q, true), field(e[1], q, false), field(e[2], q, true));
      if (!s) return 0;
      total += s;
    }
    return total;
  }

  /* ---------- الواجهة ---------- */
  var btn, panel, input, list, hint, opened = false;

  function build() {
    var head = document.querySelector('.site-header__in') || document.querySelector('header') || document.body;
    btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'yr-s-btn';
    btn.setAttribute('aria-label', 'ابحث عن عبارة');
    btn.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true" width="18" height="18"><path fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" d="M10.5 4a6.5 6.5 0 1 1 0 13 6.5 6.5 0 0 1 0-13zM15.5 15.5 20 20"/></svg><span>ابحث</span>';
    btn.addEventListener('click', open);
    head.appendChild(btn);
    /* على الموبايل الزرار بيبقى عايم تحت، ولازم يكون ابن body مباشرة
       عشان أي transform/filter في الهيدر ما يخليش fixed يتحسب جواه. */
    var mq = window.matchMedia('(max-width:640px)');
    function place() {
      var want = mq.matches ? document.body : head;
      if (btn.parentNode !== want) want.appendChild(btn);
    }
    place();
    if (mq.addEventListener) mq.addEventListener('change', place);
    else if (mq.addListener) mq.addListener(place);

    panel = document.createElement('div');
    panel.className = 'yr-s-panel';
    panel.setAttribute('role', 'dialog');
    panel.setAttribute('aria-modal', 'true');
    panel.setAttribute('aria-label', 'بحث في العبارات');
    panel.hidden = true;
    panel.innerHTML =
      '<div class="yr-s-sheet">' +
        '<div class="yr-s-top">' +
          '<div class="yr-s-field">' +
            '<input class="yr-s-input" type="search" autocomplete="off" placeholder="اكتب بالعربي أو بالروسي أو بالنطق…" aria-label="كلمة البحث">' +
            '<button type="button" class="yr-s-clear" aria-label="امسح البحث" hidden>✕</button>' +
          '</div>' +
          '<button type="button" class="yr-s-close" aria-label="إغلاق">✕</button>' +
        '</div>' +
        '<p class="yr-s-hint" aria-live="polite"></p>' +
        '<div class="yr-s-list" role="list"></div>' +
      '</div>';
    document.body.appendChild(panel);
    input = panel.querySelector('.yr-s-input');
    list = panel.querySelector('.yr-s-list');
    hint = panel.querySelector('.yr-s-hint');
    panel.querySelector('.yr-s-close').addEventListener('click', close);
    panel.addEventListener('click', function (e) { if (e.target === panel) close(); });
    var clearBtn = panel.querySelector('.yr-s-clear');
    clearBtn.addEventListener('click', function () { input.value = ''; input.focus(); run(); });
    input.addEventListener('input', function () {
      clearBtn.hidden = !input.value;
      run();
    });
    input.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') close();
      if (e.key === 'Enter') { var a = list.querySelector('a'); if (a) a.click(); }
    });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !panel.hidden) close(); });
  }

  function open() {
    if (!panel) build();
    panel.hidden = false;
    document.body.classList.add('yr-s-lock');
    input.focus();
    if (!data && !loading) load();
    else if (data) run();
  }
  function close() {
    panel.hidden = true;
    document.body.classList.remove('yr-s-lock');
    btn.focus();
  }

  function load() {
    hint.textContent = 'بيحمّل الفهرس…';
    loading = fetch(IDX, { credentials: 'same-origin' })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (j) {
        data = j.e.map(function (e) { return [e[0], e[1], e[2], j.p[e[3]] + '#' + e[4], 'p']; })
          .concat(j.w.map(function (w) {
            var p = (j.np && j.np[w[2]]) || ('/نطق/' + encodeURIComponent(w[2]));
            return ['', w[0], w[1], p, 'w'];
          }));
        secs = (j.s || []).map(function (x) { return [x[0] + ' ' + (x[1] || ''), x[2], x[1] || x[0]]; });
        hint.textContent = '';
        run();
      })
      .catch(function () {
        failed = true; loading = null;
        hint.textContent = '';
        list.innerHTML = '<p class="yr-s-empty">البحث محتاج يحمّل الفهرس مرة واحدة، وإنت مش متصل دلوقتي. ' +
          'العبارات اللي فتحتها قبل كده شغالة من غير نت، وجرّب البحث تاني أول ما النت يرجع.</p>';
      });
  }

  function run() {
    if (!data) return;
    var raw = input.value.trim();
    if (!raw) { list.innerHTML = ''; hint.textContent = 'اكتب كلمة: «فاتورة»، «автобус»، أو «أفتوبوس».'; return; }
    var qs = tokens(normAr(raw));
    /* لو الاستعلام فيه حروف روسية نطبّعه لوحده؛ غير كده نفس التوكنز،
       عشان التشكيل في كلمة عربية ما يتقسّمش لحروف منفصلة. */
    var qsRu = /[\u0400-\u04FF]/.test(raw) ? tokens(normRu(raw)) : qs;
    var out = [], i, e, s, best;
    for (i = 0; i < data.length; i++) {
      e = data[i];
      s = Math.max(scoreEntry(e, qs, true), scoreEntry(e, qsRu, false));
      if (s > 0) out.push([s, e]);
    }
    var single = qs.length === 1 && STOP.indexOf(qs[0]) >= 0;
    /* النتيجة الأعلى أولاً دايماً: الكلمة الكاملة قبل اللي بتبدأ بيها قبل اللي فيها حتة منها.
       والكلمة الشائعة بتتقدم بأقصر العبارات اللي فيها الكلمة كلمة مستقلة. */
    out.sort(function (a, b) {
      return (b[0] - a[0]) || (normAr(a[1][0]).length - normAr(b[1][0]).length);
    });
    var total = out.length;
    out = out.slice(0, 30);
    hint.textContent = total ? (total + ' نتيجة' + (total > 30 ? ' — أول ٣٠' : '') + (single ? ' · كلمة شائعة، دي أقصر العبارات اللي فيها' : ''))
                             : '';
    var secHits = secs.filter(function (x) {
      var t = normAr(x[0]);
      return qs.every(function (q) { return t.indexOf(q) >= 0; });
    }).slice(0, 4);
    if (!out.length) { empty(raw, secHits); return; }
    window.__secHits = secHits;
    list.innerHTML = out.map(function (p) {
      var e = p[1];
      return '<a class="yr-s-row" role="listitem" href="' + e[3] + '">' +
        '<span class="yr-s-ru" lang="ru" dir="ltr">' + esc(e[1]) + '</span>' +
        (e[2] ? '<span class="yr-s-tr" lang="ar">' + esc(e[2]) + '</span>' : '') +
        (e[0] ? '<span class="yr-s-ar" lang="ar">' + esc(e[0]) + '</span>' : '<span class="yr-s-ar" lang="ar">كلمة من قاموس النطق</span>') +
        '</a>';
    }).join('') + (window.__secHits && window.__secHits.length ?
      '<p class="yr-s-hint">أقسام فيها الكلمة:</p>' + window.__secHits.map(function (x) {
        return '<a class="yr-s-row yr-s-row--sec" href="' + x[1] + '"><span class="yr-s-ar" lang="ar">' + esc(x[2]) + '</span><span class="yr-s-tr">افتح القسم</span></a>';
      }).join('') : '');
  }

  function empty(raw, secHits) {
    var q = normAr(raw).slice(0, 2);
    var near = data.filter(function (e) {
      return normAr(e[0]).indexOf(q) === 0 || normRu(e[1]).indexOf(normRu(raw).slice(0, 2)) === 0;
    }).slice(0, 3);
    var html = '<p class="yr-s-empty">مفيش عبارة فيها «' + esc(raw) + '» لحد دلوقتي.</p>';
    if (secHits && secHits.length) {
      html += '<p class="yr-s-hint">بس فيه أقسام كاملة فيها الكلمة:</p>' + secHits.map(function (x) {
        return '<a class="yr-s-row yr-s-row--sec" href="' + x[1] + '"><span class="yr-s-ar" lang="ar">' + esc(x[2]) + '</span><span class="yr-s-tr">افتح القسم</span></a>';
      }).join('');
    }
    if (near.length) {
      html += '<p class="yr-s-hint">قصدت حاجة زي كده؟</p>' + near.map(function (e) {
        return '<a class="yr-s-row" href="' + e[3] + '"><span class="yr-s-ru" lang="ru" dir="ltr">' + esc(e[1]) +
          '</span>' + (e[0] ? '<span class="yr-s-ar" lang="ar">' + esc(e[0]) + '</span>' : '') + '</a>';
      }).join('');
    } else {
      html += '<p class="yr-s-hint">جرّب كلمة أقصر، أو افتح قسم من الأقسام اللي فوق.</p>';
    }
    list.innerHTML = html;
  }

  function esc(s) { return (s || '').toString().replace(/[&<>"]/g, function (c) { return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]; }); }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', build);
  else build();
})();
