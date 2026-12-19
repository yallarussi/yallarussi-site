// GET /api/unsubscribe?t=TOKEN — one click, no login, works from every email footer.
const PAGE = (msg) => `<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>إلغاء الاشتراك · يلا روسي</title>
<style>body{background:#0B0E14;color:#F3F5F9;font-family:system-ui,Tahoma,sans-serif;display:grid;place-items:center;min-height:100vh;margin:0;padding:24px;text-align:center}
p{font-size:1.05rem;line-height:1.9;max-width:30rem}a{color:#FF6B3D}</style></head>
<body><div><p>${msg}</p><p><a href="/">رجوع للموقع</a></p></div></body></html>`;

export async function onRequestGet({ request, env }) {
  const t = new URL(request.url).searchParams.get('t') || '';
  if (!/^[0-9a-f]{32,64}$/.test(t)) return new Response(PAGE('اللينك مش صحيح.'), { status: 400, headers: { 'content-type': 'text/html; charset=utf-8' } });
  const row = await env.DB.prepare('SELECT id FROM subscribers WHERE token = ?').bind(t).first();
  if (!row) return new Response(PAGE('اللينك مش موجود.'), { status: 404, headers: { 'content-type': 'text/html; charset=utf-8' } });
  await env.DB.prepare("UPDATE subscribers SET status='unsubscribed', unsub_at=? WHERE id=?")
    .bind(new Date().toISOString(), row.id).run();
  return new Response(PAGE('تم إلغاء الاشتراك. مش هتوصلك رسايل تانية، وإيميلك هيتشال من القايمة.'), {
    status: 200, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' },
  });
}
