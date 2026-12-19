// Cron:  "0 7 * * *"  (09:00 القاهرة) — كلمة النهاردة بوش، مرة واحدة في اليوم لكل جهاز
//        "0 7 * * 5"  (الجمعة 09:00 القاهرة) — رسالة الأسبوع بالإيميل
// يحتاج: npm i web-push  (بتشتغل جوّه الـWorker، مش بتتحمّل في المتصفح)
import webpush from 'web-push';

const WORDS = [
  { ru: 'счёт', ar: 'الحساب', tr: 'سْتشُوتْ', audio: '/audio/w-schyot.mp3', path: '/نطق/schyot' },
  // ... يقرأ من word-of-day-30.json وقت النشر
];

export default {
  async scheduled(event, env, ctx) {
    const kind = event.cron === '0 7 * * 5' ? 'weekly' : 'push';
    if (kind === 'weekly') return sendWeekly(env);
    return sendDailyPush(env);
  },
};

async function sendDailyPush(env) {
  webpush.setVapidDetails(env.MAIL_FROM || 'mailto:hello@yallarussi.com', env.VAPID_PUBLIC_KEY, env.VAPID_PRIVATE_KEY);
  const today = new Date().toISOString().slice(0, 10);
  const rows = await env.DB.prepare(
    "SELECT id, endpoint, p256dh, auth, last_sent_at FROM push_subs WHERE status='active'"
  ).all();
  const word = WORDS[new Date().getUTCDate() % WORDS.length];
  let sent = 0, dropped = 0;
  for (const r of rows.results || []) {
    if (r.last_sent_at && r.last_sent_at.slice(0, 10) === today) continue;   // إشعار واحد في اليوم كحد أقصى
    const payload = JSON.stringify({
      title: `كلمة النهاردة: ${word.ru}`,
      body: `${word.ar} · ${word.tr}`,
      url: word.path,
      tag: 'word-of-day',
    });
    try {
      await webpush.sendNotification({ endpoint: r.endpoint, keys: { p256dh: r.p256dh, auth: r.auth } }, payload);
      await env.DB.prepare('UPDATE push_subs SET last_sent_at=? WHERE id=?').bind(new Date().toISOString(), r.id).run();
      await env.DB.prepare("INSERT INTO sends (kind,target,sent_at,ok) VALUES ('push',?,?,1)").bind(r.endpoint, new Date().toISOString()).run();
      sent++;
    } catch (e) {
      const code = e && e.statusCode;
      if (code === 404 || code === 410) {
        await env.DB.prepare("UPDATE push_subs SET status='off' WHERE id=?").bind(r.id).run();
        dropped++;
      }
    }
  }
  return new Response(`push ${sent} sent, ${dropped} dropped`);
}

async function sendWeekly(env) {
  const rows = await env.DB.prepare("SELECT email, token FROM subscribers WHERE status='confirmed'").all();
  const word = WORDS[new Date().getUTCDate() % WORDS.length];
  let sent = 0;
  for (const r of rows.results || []) {
    const unsub = `${env.SITE_ORIGIN}/api/unsubscribe?t=${r.token}`;
    const html = weeklyHtml(env, word, unsub);
    const res = await fetch('https://api.resend.com/emails', {
      method: 'POST',
      headers: { authorization: `Bearer ${env.RESEND_API_KEY}`, 'content-type': 'application/json' },
      body: JSON.stringify({
        from: env.MAIL_FROM || 'Yalla Russi <hello@yallarussi.com>', to: [r.email],
        subject: `كلمة الأسبوع: ${word.ru} — ${word.ar}`,
        html, text: weeklyText(env, word, unsub),
        headers: { 'List-Unsubscribe': `<${unsub}>`, 'List-Unsubscribe-Post': 'List-Unsubscribe=One-Click' },
      }),
    });
    if (res.ok) sent++;
    await env.DB.prepare("INSERT INTO sends (kind,target,sent_at,ok) VALUES ('weekly',?,?,?)")
      .bind(r.email, new Date().toISOString(), res.ok ? 1 : 0).run();
  }
  return new Response(`weekly ${sent} sent`);
}

const FROM = 'Yalla Russi <hello@yallarussi.com>';
function weeklyHtml(env, w, unsub) {
  return `<div dir="rtl" style="font-family:system-ui,Tahoma,sans-serif;line-height:1.95;color:#16181d;max-width:520px">
  <p style="margin:0 0 6px;font-size:13px;color:#8a8f99">كلمة الأسبوع · يلا روسي</p>
  <p style="margin:0;font-size:30px;font-weight:800;direction:ltr;text-align:right">${w.ru}</p>
  <p style="margin:2px 0 0;font-size:16px;color:#555">${w.tr}</p>
  <p style="margin:10px 0 0;font-size:18px;font-weight:700">${w.ar}</p>
  <p style="margin:14px 0 0"><a href="${env.SITE_ORIGIN}${w.audio}" style="display:inline-block;padding:10px 18px;border-radius:9px;background:#C9451F;color:#fff;text-decoration:none;font-weight:700">اسمعها</a>
  &nbsp;<a href="${env.SITE_ORIGIN}${w.path}" style="color:#B4431F">صفحة الكلمة</a></p>
  <p style="margin:18px 0 0;font-size:15px;color:#333">وأهم حاجة جديدة: <a href="${env.SITE_ORIGIN}/أهم-١٠٠-عبارة-روسية" style="color:#B4431F">أهم ١٠٠ عبارة روسية</a></p>
  <p style="margin:22px 0 0;font-size:12px;color:#8a8f99">وصلتلك الرسالة دي لأنك أكّدت الاشتراك على yallarussi.com. <a href="${unsub}" style="color:#8a8f99">إلغاء الاشتراك</a></p>
</div>`;
}
function weeklyText(env, w, unsub) {
  return `كلمة الأسبوع · يلا روسي\n\n${w.ru}\n${w.tr}\n${w.ar}\n\nاسمعها: ${env.SITE_ORIGIN}${w.audio}\nصفحة الكلمة: ${env.SITE_ORIGIN}${w.path}\n\nوأهم حاجة جديدة: ${env.SITE_ORIGIN}/أهم-١٠٠-عبارة-روسية\n\nإلغاء الاشتراك: ${unsub}`;
}
