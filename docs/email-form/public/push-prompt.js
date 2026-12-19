/* إشعارات الموقع — بتظهر بعد تفاعل حقيقي، مش أول ثانية.
   محتاجة: <script src="/assets/push-prompt.js" defer></script> + مفتاح VAPID العام في data-vapid. */
(function () {
  'use strict';
  var KEY = document.documentElement.getAttribute('data-vapid') || '';
  var ASKED = 'yr-push-asked', COUNT = 'yr-visits';
  if (!('serviceWorker' in navigator) || !('PushManager' in window) || !KEY) return;
  try { if (localStorage.getItem(ASKED)) return; } catch (e) { return; }

  var engaged = false, playedAudio = false;
  document.addEventListener('click', function (e) {
    if (e.target.closest && e.target.closest('.play')) playedAudio = true;
  }, true);

  function visited() {
    var n = 0; try { n = parseInt(localStorage.getItem(COUNT) || '0', 10) || 0; } catch (e) {}
    n += 1; try { localStorage.setItem(COUNT, String(n)); } catch (e) {}
    return n;
  }
  var visits = visited();

  function b64ToU8(s) {
    s = (s + '='.repeat((4 - s.length % 4) % 4)).replace(/-/g, '+').replace(/_/g, '/');
    var raw = atob(s), out = new Uint8Array(raw.length);
    for (var i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
    return out;
  }

  function banner() {
    var el = document.createElement('div');
    el.className = 'yr-push';
    el.innerHTML = '<span class="yr-push__t">تحب نبعتهالك كلمة النهاردة؟</span>' +
      '<button class="yr-push__go" type="button">موافق</button>' +
      '<button class="yr-push__no" type="button" aria-label="لأ شكراً">مش دلوقتي</button>';
    document.body.appendChild(el);
    el.querySelector('.yr-push__no').onclick = function () { el.remove(); localStorage.setItem(ASKED, 'no'); };
    el.querySelector('.yr-push__go').onclick = function () { ask(el); };
  }

  function ask(el) {
    Notification.requestPermission().then(function (p) {
      localStorage.setItem(ASKED, p);
      el.remove();
      if (p !== 'granted') return;
      navigator.serviceWorker.ready.then(function (reg) {
        reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64ToU8(KEY) })
          .then(function (sub) {
            var j = sub.toJSON();
            return fetch('/api/push', {
              method: 'POST', headers: { 'content-type': 'application/json' },
              body: JSON.stringify({ endpoint: j.endpoint, keys: j.keys, tz: -new Date().getTimezoneOffset() })
            });
          }).catch(function () {});
      });
    });
  }

  function maybe() {
    if (engaged) return;
    engaged = true;
    if (Notification.permission !== 'default') return;
    banner();
  }
  // شرط التفاعل: ٣٠ ثانية على الصفحة، أو زيارتين، أو إنه شغّل صوت
  setTimeout(function () { if (playedAudio || visits >= 2) maybe(); }, 30000);
  var t = setInterval(function () { if (playedAudio) { clearInterval(t); maybe(); } }, 3000);
})();
