// The project's own hostname (rossi-lel-shoghl.pages.dev) served a second, complete copy of the
// site: 200 on every path, indexable, splitting whatever the pages earn between two hostnames.
//
// _redirects cannot do this. Cloudflare Pages documents domain-level redirects as unsupported
// ("Domain-level redirects ❌" in the redirects table), and it is right: a rule written that way
// deploys clean and does nothing. Measured on 2026-12-22 - the rule was live, the host still
// answered 200. So the redirect lives here, where the hostname is actually visible.
//
// Only the exact project host redirects. Preview deployments (<hash>.rossi-lel-shoghl.pages.dev)
// keep working: they are how a deploy is checked before it is promoted.
import NATQ from './natq-map.json';
const CANONICAL = 'https://yallarussi.com';
const PROJECT_HOST = 'rossi-lel-shoghl.pages.dev';

export async function onRequest(context) {
  const url = new URL(context.request.url);
  if (url.hostname === PROJECT_HOST) {
    return Response.redirect(CANONICAL + url.pathname + url.search, 301);
  }
  // ٤٣٨ صفحة نطق اتشالت بقرار ٣٠ ديسمبر: كل واحدة بتتحوّل لصفحة الحرف اللي فيه كلمتها.
  // التحويل في الكود مش في _redirects: الملف ده بيتوقف عن الشغل بعد ~١٠٣ سطر على Pages
  // (مقيس على الدومين، مش من التوثيق)، فـ٤٣٨ سطر فيه كانوا هيتجاهلوا في صمت.
  // /نطق نفسها كانت ٤٠٤: أي لينك قديم كان بيقع على صفحة ميتة.
  // url.pathname بييجي مشفّر (%D9%86%D8%B7%D9%82)، فالمقارنة بالنص العربي لازم تفكّه.
  let decoded = url.pathname;
  try { decoded = decodeURIComponent(url.pathname); } catch (e) { /* مشفّر غلط: نسيبها زي ما هي */ }
  if (decoded === '/نطق' || decoded === '/نطق/') {
    return Response.redirect(CANONICAL + '/كل-الكلمات-الروسية/', 301);
  }
  const natq = NATQ[url.pathname] || NATQ[decoded];
  if (natq) return Response.redirect(natq, 301);
  return context.next();
}
