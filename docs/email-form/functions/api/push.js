// POST /api/push  { endpoint, keys:{p256dh, auth}, tz }  → register or refresh a device
// POST /api/push  { endpoint, remove:true }              → stop sending to this device
function json(b, s = 200) {
  return new Response(JSON.stringify(b), { status: s, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' } });
}
export async function onRequestPost({ request, env }) {
  let body; try { body = await request.json(); } catch { return json({ ok: false }, 400); }
  const endpoint = String(body.endpoint || '');
  if (!/^https:\/\//.test(endpoint) || endpoint.length > 800) return json({ ok: false }, 400);

  if (body.remove) {
    await env.DB.prepare("UPDATE push_subs SET status='off' WHERE endpoint=?").bind(endpoint).run();
    return json({ ok: true });
  }
  const k = body.keys || {};
  if (!k.p256dh || !k.auth) return json({ ok: false }, 400);
  const tz = Number.isFinite(body.tz) ? Math.max(-720, Math.min(840, Math.round(body.tz))) : 120;
  const now = new Date().toISOString();
  await env.DB.prepare(
    `INSERT INTO push_subs (endpoint, p256dh, auth, tz_offset, status, created_at)
     VALUES (?,?,?,?, 'active', ?)
     ON CONFLICT(endpoint) DO UPDATE SET p256dh=excluded.p256dh, auth=excluded.auth, tz_offset=excluded.tz_offset, status='active'`
  ).bind(endpoint, k.p256dh, k.auth, tz, now).run();
  return json({ ok: true });
}
