// This sitemap was retired on 20 Dec 2026: the thirty-three /en/letters/* pages
// it listed now 301 to /en/russian-letter-*. The file is gone from the repo, but
// the edge kept serving a cached copy for seven days, so this function answers the
// URL with 410 Gone until the cache entry expires and afterwards too.
export function onRequest() {
  return new Response('410 Gone\n', {
    status: 410,
    headers: {
      'content-type': 'text/plain; charset=utf-8',
      'cache-control': 'no-store',
      'x-robots-tag': 'noindex'
    }
  });
}
