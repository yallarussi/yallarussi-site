// POST /api/subscribe  { email, source }
// Stores a pending subscriber and sends the confirmation email through Resend.
// Always answers 200 for a well-formed address: the page must not reveal whether an address is already on the list.

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const CONFIRM_TTL_HOURS = 72;

function json(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' },
  });
}

function token() {
  const b = new Uint8Array(24);
  crypto.getRandomValues(b);
  return [...b].map((x) => x.toString(16).padStart(2, '0')).join('');
}

async function sendConfirm(env, email, tok) {
  const link = `${env.SITE_ORIGIN}/api/confirm?t=${tok}`;
  const html = `
  <div dir="rtl" style="font-family:system-ui,'Segoe UI',Tahoma,sans-serif;line-height:1.9;color:#1a1a1a">
    <p>أهلاً،</p>
    <p>ضغطة واحدة وتكون مشترك: كلمة روسية كل أسبوع، بالنطق والصوت، على إيميلك.</p>
    <p><a href="${link}" style="display:inline-block;padding:12px 20px;border-radius:10px;background:#C9451F;color:#fff;text-decoration:none;font-weight:700">أكّد الاشتراك</a></p>
    <p style="font-size:13px;color:#666">اللينك شغال ٧٢ ساعة. لو مش إنت اللي طلبت ده، متعملش حاجة والإيميل مش هيتسجل.</p>
    <p style="font-size:13px;color:#666">يلا روسي · <a href="${env.SITE_ORIGIN}" style="color:#666">yallarussi.com</a></p>
  </div>`;
  const text = `أهلاً،\n\nضغطة واحدة وتكون مشترك: كلمة روسية كل أسبوع على إيميلك.\n\n${link}\n\nاللينك شغال ٧٢ ساعة. لو مش إنت اللي طلبت، متعملش حاجة.\n\nيلا روسي · yallarussi.com`;
  const r = await fetch('https://api.resend.com/emails', {
    method: 'POST',
    headers: { authorization: `Bearer ${env.RESEND_API_KEY}`, 'content-type': 'application/json' },
    body: JSON.stringify({
      from: env.MAIL_FROM || 'Yalla Russi <hello@yallarussi.com>',
      to: [email],
      subject: 'أكّد اشتراكك في كلمة الأسبوع',
      html,
      text,
      headers: { 'List-Unsubscribe': `<${env.SITE_ORIGIN}/api/unsubscribe?t=${tok}>` },
    }),
  });
  return r.ok;
}

export async function onRequestPost({ request, env }) {
  let body;
  try { body = await request.json(); } catch { return json({ ok: false, error: 'bad_json' }, 400); }
  const email = String(body.email || '').trim().toLowerCase();
  const source = String(body.source || '').slice(0, 120);
  if (!EMAIL_RE.test(email) || email.length > 254) return json({ ok: false, error: 'bad_email' }, 400);

  const now = new Date().toISOString();
  const existing = await env.DB.prepare('SELECT id, token, status FROM subscribers WHERE email = ?').bind(email).first();

  if (existing && existing.status === 'confirmed') return json({ ok: true });

  let tok = existing ? existing.token : token();
  if (existing) {
    await env.DB.prepare("UPDATE subscribers SET status='pending', source=?, created_at=? WHERE id=?")
      .bind(source, now, existing.id).run();
  } else {
    await env.DB.prepare('INSERT INTO subscribers (email, token, status, source, created_at) VALUES (?,?,?,?,?)')
      .bind(email, tok, 'pending', source, now).run();
  }

  const sent = await sendConfirm(env, email, tok);
  return json({ ok: true, mail: sent ? 'sent' : 'failed' });
}
