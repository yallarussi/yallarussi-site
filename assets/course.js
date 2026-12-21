/* يلا روسي — تسجيل الـservice worker، تثبيت التطبيق، حالة الأوفلاين،
   تقدّم الدروس، وكروت المراجعة. كله محلي في المتصفح، مفيش حساب ولا سيرفر. */
(function () {
  'use strict';
  var KEY = 'yr.course.v1';
  var INTERVALS = [0, 1, 3, 7, 16, 35];      // أيام لكل صندوق
  var DAY = 86400000;

  /* التخزين محلي بس. أي حاجة غلط أو مقفولة أو متمسوحة = كورس نضيف، مش شاشة خطأ. */
  function load() {
    try {
      var raw = JSON.parse(localStorage.getItem(KEY));
      return (raw && typeof raw === 'object' && !Array.isArray(raw)) ? raw : {};
    } catch (e) { return {}; }
  }
  function save(s) { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) {} }
  var S = load();
  /* الشكل الحالي v1. لو الشكل اتغيّر بعدين: هاتّرحّل الحقول القديمة بدل ما نمسحها،
     والمفتاح yr.course.v1 يفضل زي ما هو عشان اللي راجع بعد شهر ما يضيّعش مكانه. */
  if (typeof S.done !== 'object' || !S.done || Array.isArray(S.done)) S.done = {};
  if (typeof S.seen !== 'object' || !S.seen || Array.isArray(S.seen)) S.seen = {};
  if (typeof S.last !== 'object') S.last = null;
  S.v = 1;

  function today() { return Math.floor(Date.now() / DAY); }

  /* مسار الكورس على الموقع: /من-الصفر-إلى-المحادثة والدرس-1 … الدرس-14.
     بنشتقّه من العنوان الحالي بدل ما نفترضه، عشان يشتغل من الفهرس ومن الدرس. */
  function courseBase() {
    var p = location.pathname.replace(/\/+$/, '');
    return p.replace(/\/الدرس-\d+$/, '');
  }
  function lessonUrl(n) { return courseBase() + '/الدرس-' + n; }

  /* ---------- service worker ---------- */
  if ('serviceWorker' in navigator) {
    window.addEventListener('load', function () {
      navigator.serviceWorker.register('/sw.js', { scope: '/', updateViaCache: 'none' }).catch(function () {});
    });
  }

  /* ---------- install prompt + offline state ---------- */
  var bar, barText, barBtn, deferred = null;
  function buildBar() {
    if (bar) return bar;
    bar = document.createElement('div');
    bar.className = 'yr-install-bar';
    bar.setAttribute('role', 'status');
    bar.innerHTML = '<span data-yr-text></span><button type="button" data-yr-install hidden>ثبّت التطبيق</button>';
    /* الشريط تحت، فوق شريط التنقّل: أول حاجة الطالب بيشوفها في الدرس لازم تكون
       الدرس، مش دعوة تركيب التطبيق. */
    document.body.appendChild(bar);
    barText = bar.querySelector('[data-yr-text]');
    barBtn = bar.querySelector('[data-yr-install]');
    barBtn.addEventListener('click', function () {
      if (!deferred) return;
      deferred.prompt();
      deferred.userChoice.then(function () { deferred = null; refresh(); });
    });
    return bar;
  }
  var shown = false;
  function showBar() {
    shown = true;
    document.body.classList.add('has-install-bar');
    refresh();
  }
  function armShow() {
    if (shown) return;
    var t = setTimeout(showBar, 8000);
    var go = function () {
      clearTimeout(t);
      window.removeEventListener('scroll', go);
      window.removeEventListener('pointerdown', go);
      showBar();
    };
    window.addEventListener('scroll', go, { passive: true });
    window.addEventListener('pointerdown', go, { passive: true });
  }
  function refresh() {
    buildBar();
    var off = !navigator.onLine;
    if (off) showBar();
    bar.dataset.show = (off || shown) ? '1' : '0';
    bar.classList.toggle('yr-install-bar--off', off);
    barText.textContent = off
      ? 'إنت من غير نت. الدروس اللي فتحتها قبل كده شغالة، والصوت محفوظ.'
      : 'التطبيق بيشتغل من غير نت بعد أول زيارة.';
    barBtn.hidden = off || !deferred;
  }
  window.addEventListener('online', refresh);
  window.addEventListener('offline', refresh);
  window.addEventListener('beforeinstallprompt', function (e) { e.preventDefault(); deferred = e; refresh(); });
  window.addEventListener('appinstalled', function () { deferred = null; refresh(); });

  /* ---------- lesson page ---------- */
  var body = document.body;
  var lessonNo = parseInt(body.getAttribute('data-lesson') || '0', 10);

  function collectPhrases() {
    var out = [];
    Array.prototype.forEach.call(document.querySelectorAll('li.phrase'), function (li) {
      var ru = li.getAttribute('data-ru'); if (!ru) return;
      out.push({ k: ru, ru: ru, ar: li.getAttribute('data-ar') || '', tr: li.getAttribute('data-tr') || '',
                 a: (li.querySelector('[data-audio]') || {}).getAttribute ? li.querySelector('[data-audio]').getAttribute('data-audio') : '' });
    });
    return out;
  }

  function markSeen(list) {
    var t = today();
    list.forEach(function (p) {
      if (!S.seen[p.k]) S.seen[p.k] = { ru: p.ru, ar: p.ar, tr: p.tr, a: p.a, box: 0, due: t, seen: 0 };
      S.seen[p.k].seen = (S.seen[p.k].seen || 0) + 1;
      S.seen[p.k].ar = p.ar || S.seen[p.k].ar; S.seen[p.k].tr = p.tr || S.seen[p.k].tr;
      S.seen[p.k].a = p.a || S.seen[p.k].a;
    });
    save(S);
  }

  function doneCount() { return Object.keys(S.done).length; }

  function renderLesson() {
    if (!lessonNo) return;
    S.last = { n: lessonNo, ts: Date.now() };
    markSeen(collectPhrases());
    save(S);

    var host = document.querySelector('#lesson-head .box--outcome');
    if (!host) return;
    var box = document.createElement('div');
    box.className = 'yr-progress';
    box.innerHTML = '<div class="yr-progress__track"><div class="yr-progress__fill"></div></div>' +
                    '<span class="yr-progress__txt"></span>' +
                    '<button type="button" class="yr-done"></button>';
    host.parentNode.insertBefore(box, host.nextSibling);
    var fill = box.querySelector('.yr-progress__fill'), txt = box.querySelector('.yr-progress__txt'), btn = box.querySelector('.yr-done');

    function paint() {
      var n = doneCount();
      fill.style.width = Math.round(100 * n / 14) + '%';
      txt.textContent = n ? ('خلصت ' + n + ' من ١٤ درس') : 'دي أول خطوة — علّم الدرس ده لما تخلصه';
      var isDone = !!S.done[lessonNo];
      btn.textContent = isDone ? 'الدرس ده متسجّل إنك خلصته ✓' : 'خلصت الدرس ده';
      btn.dataset.done = isDone ? '1' : '0';
    }
    btn.addEventListener('click', function () {
      if (S.done[lessonNo]) delete S.done[lessonNo]; else S.done[lessonNo] = Date.now();
      save(S); paint();
    });
    paint();
  }

  /* ---------- course index: progress + resume + flashcards ---------- */
  function renderIndex() {
    var host = document.querySelector('#course');
    if (!host || !document.querySelector('#lessons')) return;
    var n = doneCount();
    var box = document.createElement('div');
    box.className = 'box';
    var resume = '';
    var lastNo = (S.last && S.last.n >= 1 && S.last.n <= 14) ? S.last.n : 0;
    if (lastNo) resume = '<p>وقفت عند <b>الدرس ' + lastNo + '</b>. <a href="' + lessonUrl(lastNo) + '">كمّل من هنا</a></p>';
    else resume = '<p>لسه ما بدأتش. <a href="' + lessonUrl(1) + '">ابدأ من الدرس ١</a></p>';
    var nAr = String(n).replace(/[0-9]/g, function (d) { return '٠١٢٣٤٥٦٧٨٩'[+d]; });
    var line = n ? ('خلصت ' + nAr + ' من ١٤ درس') : 'التقدّم بيتسجّل هنا أول ما تخلّص درس';
    box.innerHTML = '<h2>تقدّمك</h2>' +
      '<div class="yr-progress"><div class="yr-progress__track"><div class="yr-progress__fill" style="width:' + Math.round(100 * n / 14) + '%"></div></div>' +
      '<span class="yr-progress__txt">' + line + '</span></div>' + resume;
    host.appendChild(box);

    var due = Object.keys(S.seen).filter(function (k) {
      var c = S.seen[k];
      return c && typeof c === 'object' && c.ru && (c.due || 0) <= today();
    });
    var wrap = document.createElement('section');
    wrap.className = 'section';
    wrap.id = 'review';
    wrap.innerHTML = '<div class="section__head"><span class="section__num" aria-hidden="true">↻</span><h2>راجع اللي شفته</h2></div>' +
      '<p class="section__intro">العبارات اللي عدّت عليك في الدروس بترجع لك قبل ما تتنسي. صح = بتبعد، غلط = بترجع بكره.</p>' +
      '<div class="yr-cards" data-yr-cards></div>';
    document.querySelector('#lessons').parentNode.insertBefore(wrap, document.querySelector('#lessons'));

    var cards = wrap.querySelector('[data-yr-cards]');
    if (!due.length) {
      cards.innerHTML = '<p class="yr-empty">مفيش كروت مستحقة دلوقتي. افتح درس وابدأ، وأول ما يبقى فيه حاجة تراجعها هتلاقيها هنا.</p>';
      return;
    }
    due = due.slice(0, 20);
    var i = 0;
    function card() {
      if (i >= due.length) { cards.innerHTML = '<p class="yr-empty">خلصت كروت النهاردة (' + due.length + '). هرجعلك بكره باللي مستحق.</p>'; return; }
      var k = due[i], p = S.seen[k];
      cards.innerHTML = '<div class="yr-card" data-open="0">' +
        '<p class="yr-card__ru" lang="ru" dir="ltr">' + p.ru + '</p>' +
        '<button type="button" class="yr-done" data-rev>شوف المعنى</button>' +
        '<div class="yr-card__ans"><p>' + (p.ar || '') + '</p><p lang="ar">' + (p.tr || '') + '</p></div>' +
        '<div class="yr-card__acts" hidden><button type="button" data-k="again">مش فاكرها</button><button type="button" data-k="good">فاكرها</button></div>' +
        '</div>';
      var el = cards.firstChild;
      el.querySelector('[data-rev]').addEventListener('click', function () {
        el.dataset.open = '1'; this.hidden = true;
        el.querySelector('.yr-card__acts').hidden = false;
      });
      Array.prototype.forEach.call(el.querySelectorAll('[data-k]'), function (b) {
        b.addEventListener('click', function () {
          var good = b.getAttribute('data-k') === 'good';
          p.box = good ? Math.min((p.box || 0) + 1, 5) : 0;
          p.due = today() + INTERVALS[p.box];
          save(S); i++; card();
        });
      });
    }
    card();
  }

  function boot() { refresh(); armShow(); renderLesson(); renderIndex(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
