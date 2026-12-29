#!/usr/bin/env python3
"""بعد النشر: اللايف لازم يطابق الشجرة اللي اتنشرت، وكل ملف بتحيل عليه صفحة لايف لازم يكون في الشجرة.

الفحص ده بيمسك الحالة اللي حصلت فعلًا على موقع تاني: حد نشر من كلون قديم، أو من مسار
تاني، فاللايف بقى فيه ملفات مش في الريبو وأرقام إصدار قديمة في الصفحات. المقارنة
بتشيل سكربت Cloudflare اللي بيتحقن في الاستجابة (beacon) لأنه مش من الموقع.

    python3 check_live_tree.py https://yallarussi.com dist [عدد الصفحات]
"""
import sys, re, os, time, urllib.request, urllib.parse, urllib.error

BASE = sys.argv[1].rstrip('/')
DIST = sys.argv[2] if len(sys.argv) > 2 else 'dist'
N = int(sys.argv[3]) if len(sys.argv) > 3 else 20
# UA مش بتاع متصفح: Cloudflare بيحقن سكربت البيكن في استجابة المتصفح، وده مش من الموقع.
UA = {'User-Agent': 'live-tree-check/1.0'}
# سكربت البيكن اللي Cloudflare بيحقنه في الاستجابة (type=module + integrity) مش من
# الموقع؛ سكربت الموقع نفسه (defer + token) جزء من الشجرة ومينفعش يتشال.
CF = re.compile(r'<script[^>]*src="https://static\.cloudflareinsights\.com/beacon\.min\.js/[^"]*"[^>]*>\s*</script>\s*', re.S)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def get_status(url):
    """(status, body) من غير متابعة التحويل.

    ٣٠ ديسمبر: ٤٣٨ صفحة /نطق/ بقت ٣٠١ للميدلوير. urllib كان بيتبع التحويل ويقارن
    صفحة الحرف بملف صفحة النطق، فالفحص كان بيفشل على تحويل شغال صح. التحويل مش
    اختلاف بين اللايف والشجرة — التحويل هو الشجرة.
    """
    try:
        with _OPENER.open(urllib.request.Request(url, headers=UA), timeout=30) as f:
            return f.status, f.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace') if e.fp else ''


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as f:
        return f.read().decode('utf-8', 'replace')


def local(path, page='/'):
    if path.startswith('..') or path.startswith('.'):
        path = urllib.parse.urljoin(page, path)
    p = path.strip('/')
    f = os.path.join(DIST, p, 'index.html') if (p == '' or path.endswith('/')) else os.path.join(DIST, p)
    if not os.path.exists(f) and os.path.exists(f + '.html'):
        f += '.html'
    return f


locs = re.findall(r'<loc>([^<]+)</loc>', get(BASE + '/sitemap.xml'))
step = max(1, len(locs) // N)
sample = locs[::step][:N]
bad, assets, missing_assets = [], set(), []
for u in sample:
    path = urllib.parse.unquote(urllib.parse.urlparse(u).path)
    status, body = get_status(BASE + urllib.parse.quote(path, safe='/') + '?livecheck=1')
    if status in (301, 302, 307, 308):
        continue          # صفحة اتحوّلت بقرار موثّق (natq-map / _redirects) — مش اختلاف
    live = CF.sub('', body)
    f = local(path)
    if not os.path.exists(f):
        bad.append('%s: live page has no file in the tree' % path)
        continue
    # نفس السكربت بيتحقن على الحافة وممكن يكون جوه الصفحة كمان؛ بيتشال من
    # الطرفين، وإلا صفحة فيها سكربت بتبان مختلفة عن نفسها.
    tree = CF.sub('', open(f, encoding='utf-8', errors='replace').read())
    if live != tree:
        for _ in range(3):
            time.sleep(4)
            live = CF.sub('', get(BASE + urllib.parse.quote(path, safe='/') + '?livecheck=1'))
            if live == tree:
                break
    if live != tree:
        bad.append('%s: live page differs from the tree (%d vs %d bytes)' % (path, len(live), len(tree)))
    for a in re.findall(r'(?:src|href)="([^"]*/assets/[^"]+|assets/[^"]+)"', live):
        a = a.split('?')[0]
        assets.add(a)
        if not os.path.exists(local(a, path)):
            missing_assets.append('%s: %s' % (path, a))
print('pages compared: %d | assets referenced: %d | page mismatches: %d | assets missing from the tree: %d'
      % (len(sample), len(assets), len(bad), len(missing_assets)))
for b in (bad + missing_assets)[:20]:
    print('  -', b)
if bad or missing_assets:
    print('FAIL: the live site and the tree disagree')
    sys.exit(1)
print('OK: the live site is the tree, and every asset it asks for exists in it')
