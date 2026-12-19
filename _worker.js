export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.hostname.endsWith('.pages.dev')) {
      return Response.redirect('https://yallarussi.com' + url.pathname + url.search, 301);
    }
    const res = await env.ASSETS.fetch(request);
    if (res.status === 404) {
      const lang = url.pathname.startsWith('/en/') ? '/en/404.html'
                 : url.pathname.startsWith('/tr/') ? '/tr/404.html'
                 : '/404.html';
      const nf = await env.ASSETS.fetch(new URL(lang, url.origin).toString());
      const body = await nf.text();
      return new Response(body, { status: 404, headers: { 'content-type': 'text/html; charset=utf-8' } });
    }
    return res;
  }
};
