export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.hostname.endsWith('.pages.dev')) {
      return Response.redirect('https://yallarussi.com' + url.pathname + url.search, 301);
    }
    // Repo internals must never be public: the deploy publishes the whole repo
    // root and .assetsignore is not honoured by the Pages upload, so these paths
    // are refused here. scripts/check_site.py fails if any of them answers.
    const PRIVATE = [/^\/docs(\/|$)/, /^\/scripts(\/|$)/, /^\/\.github(\/|$)/,
                     /^\/README\.md$/, /^\/\.assetsignore$/, /^\/\.gitignore$/];
    if (PRIVATE.some(function (re) { return re.test(url.pathname); })) {
      return new Response('Not found', { status: 404, headers: { 'content-type': 'text/plain; charset=utf-8' } });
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
