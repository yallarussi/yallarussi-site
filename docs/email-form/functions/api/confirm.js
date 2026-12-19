// GET /api/confirm?t=TOKEN — marks the subscriber confirmed, then redirects to the thank-you page.
export async function onRequestGet({ request, env }) {
  const t = new URL(request.url).searchParams.get('t') || '';
  if (!/^[0-9a-f]{32,64}$/.test(t)) return Response.redirect(`${env.SITE_ORIGIN}/?sub=bad`, 302);
  const row = await env.DB.prepare('SELECT id, status FROM subscribers WHERE token = ?').bind(t).first();
  if (!row) return Response.redirect(`${env.SITE_ORIGIN}/?sub=bad`, 302);
  if (row.status !== 'confirmed') {
    await env.DB.prepare("UPDATE subscribers SET status='confirmed', confirmed_at=? WHERE id=?")
      .bind(new Date().toISOString(), row.id).run();
  }
  return Response.redirect(`${env.SITE_ORIGIN}/?sub=ok`, 302);
}
