#!/usr/bin/env bash
# نشر مباشر على Cloudflare Pages ليلا روسي — من غير GitHub Actions.
#
# ليه: ٣١ ديسمبر ٢٠٢٦، دقايق Actions خلصت قبل أول الشهر. الموقع اللي مالهوش مسار
# نشر بديل بيبقى مخطوف: أي عيب يحتاج رجوع يقعد مستني لحد ما الحصة ترجع.
# امتحاناتي عندها السكربت ده من ٣٠ ديسمبر؛ ده نفس الفكرة ليلا روسي.
#
# اللي بيعمله: يتأكد إن الكوميت وصل · يبني staging · يشغّل كل بوابات الريبو
# (بوابة تفشل = مفيش نشر، مش تحذير) · ينشر بمحاولات متباعدة · يتحقق بعد النشر
# من ٣ صفحات + إن اللايف هو الشجرة · ولو التحقق فشل بيرجّع آخر نشر شغّال.
#
# الاستخدام:
#   bash scripts/deploy-direct.sh [--check-only] [--verify URL]...
#
# ⚠️ متستخدموش غير لما الـCI واقف وفيه حاجة محتاجة تنشر.
#
# التوكن: من CLOUDFLARE_API_TOKEN، وإلا من الملف اللي في CLOUDFLARE_TOKEN_FILE.
set -euo pipefail
cd "$(dirname "$0")/.."

ACCOUNT="${CLOUDFLARE_ACCOUNT_ID:-8c551e84b4d76e31e0f0634dee2ad4a7}"
PROJECT="${PAGES_PROJECT:-rossi-lel-shoghl}"
DOMAIN="${PAGES_DOMAIN:-https://yallarussi.com}"
BRANCH="${PAGES_BRANCH:-main}"
TOKEN="${CLOUDFLARE_API_TOKEN:-}"
CHECK_ONLY=0
EXTRA_URLS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --check-only) CHECK_ONLY=1; shift ;;
    --verify) EXTRA_URLS+=("$2"); shift 2 ;;
    *) echo "FAIL: خيار مش معروف: $1"; exit 2 ;;
  esac
done
if [ -z "$TOKEN" ] && [ -n "${CLOUDFLARE_TOKEN_FILE:-}" ] && [ -f "$CLOUDFLARE_TOKEN_FILE" ]; then
  TOKEN="$(cat "$CLOUDFLARE_TOKEN_FILE")"
fi
[ -n "$TOKEN" ] || { echo "FAIL: مفيش توكن كلاودفلير (CLOUDFLARE_API_TOKEN أو CLOUDFLARE_TOKEN_FILE)"; exit 1; }

say() { printf '%s\n' "$*"; }
api() { curl -sS -H "Authorization: Bearer $TOKEN" "https://api.cloudflare.com/client/v4/accounts/$ACCOUNT/pages/projects/$PROJECT$1"; }

# ---------- ٠) الكوميت وصل فعلًا ----------
say "٠) الكوميت"
for i in 1 2 3; do
  if git fetch origin "$BRANCH" --quiet 2>/dev/null; then break; fi
  say "   محاولة fetch $i فشلت — استنى ٥ ثواني"
  sleep 5
done
LOCAL="$(git rev-parse HEAD)"
REMOTE="$(git rev-parse "origin/$BRANCH" 2>/dev/null || echo '')"
[ -n "$REMOTE" ] || { echo "FAIL: مش عارف أقرا origin/$BRANCH"; exit 1; }
[ "$LOCAL" = "$REMOTE" ] || { echo "FAIL: الكوميت المحلي $LOCAL مش على origin/$BRANCH ($REMOTE)"; exit 1; }
say "   $LOCAL — موجود على origin/$BRANCH"

# ---------- ١) المولّدات (نفس ترتيب deploy.yml) ----------
say "١) المولّدات"
python3 scripts/banner.py
python3 scripts/phrase_count.py --check
python3 scripts/fix_sitemap_lastmod.py --apply
python3 scripts/gate_sitemap_lastmod.py
python3 scripts/apply_translit.py --check
python3 scripts/build_sitemaps.py
python3 scripts/check_canonical_sitemap.py .

# ---------- ٢) staging من الشجرة (نسخة، مش نقل) ----------
say "٢) staging"
rm -rf dist && mkdir dist
tar -c --exclude=./.git --exclude=./dist --exclude=./docs --exclude=./scripts \
        --exclude=./.github --exclude=./README.md --exclude=./.assetsignore \
        --exclude=./.gitignore . | tar -x -C dist
for p in docs scripts .github README.md .assetsignore .gitignore .git; do
  [ -e "dist/$p" ] && { echo "FAIL: $p دخل staging"; exit 1; }
done
for p in index.html _headers _redirects data/phrases.json sitemap.xml; do
  [ -e "dist/$p" ] || { echo "FAIL: $p مش موجود في staging"; exit 1; }
done
say "   ملفات: $(find dist -type f | wc -l)"

# ---------- ٣) البوابات — أي واحدة تفشل بتوقف النشر ----------
say "٣) البوابات"
GATES=(
  "gate_tree.py"
  "gate_claims.py"
  "check_redirects.py"
  "gate_pages.py dist"
  "check-index.py data/search-index.json --dir dist"
  "check_js_shadow.py dist"
  "check_asset_paths.py dist"
  "gate_seo.py dist"
  "check_word_by_word.py dist"
  "check_audio_refs.py dist"
  "ad-slot.py check dist --key cdc55be282990331532c8097cbfca736"
)
failed=0
for g in "${GATES[@]}"; do
  if out=$(python3 scripts/$g 2>&1); then
    say "   ok   $g"
  else
    say "   FAIL $g :: $(printf '%s' "$out" | tail -1)"
    failed=$((failed+1))
  fi
done
if BUILD_DIR=dist GATE_DIR=scripts/gate-lang-switch NOTES=scripts/gate-lang-switch/notes.json \
   sh scripts/gate-lang-switch/gate-lang-switch.sh >/tmp/gate-lang.log 2>&1; then
  say "   ok   gate-lang-switch"
else
  say "   FAIL gate-lang-switch :: $(tail -1 /tmp/gate-lang.log)"
  failed=$((failed+1))
fi
if python3 scripts/gate_bidi.py dist/*.html >/tmp/gate-bidi.log 2>&1; then
  say "   ok   gate_bidi"
else
  say "   FAIL gate_bidi :: $(tail -1 /tmp/gate-bidi.log)"
  failed=$((failed+1))
fi
if python3 scripts/gate_bidi_integrity.py dist/*.html >/tmp/gate-bidi2.log 2>&1; then
  say "   ok   gate_bidi_integrity"
else
  say "   FAIL gate_bidi_integrity :: $(tail -1 /tmp/gate-bidi2.log)"
  failed=$((failed+1))
fi
[ "$failed" -eq 0 ] || { echo "FAIL: $failed بوابة فشلت — مفيش نشر"; exit 1; }

if [ "$CHECK_ONLY" -eq 1 ]; then
  say "check-only: البوابات عدّت، والنشر ماتعملش"
  exit 0
fi

# ---------- ٤) آخر نشر شغّال (لازم للرجوع) ----------
say "٤) آخر نشر شغّال"
PREV="$(api '/deployments?per_page=5' | python3 -c 'import json,sys;d=json.load(sys.stdin);r=[x for x in d.get("result",[]) if x.get("environment")=="production"] or d.get("result",[]);print(r[0]["id"] if r else "")' 2>/dev/null || echo '')"
say "   ${PREV:-مفيش}"

# ---------- ٥) النشر بمحاولات ----------
say "٥) النشر (project=$PROJECT)"
deployed=0
for i in 1 2 3; do
  if CLOUDFLARE_API_TOKEN="$TOKEN" CLOUDFLARE_ACCOUNT_ID="$ACCOUNT" \
     npx --yes wrangler@3 pages deploy dist --project-name "$PROJECT" --branch "$BRANCH" --commit-dirty=true 2>&1 | tail -2; then
    deployed=1; break
  fi
  say "   محاولة $i فشلت — استنى $((i*15)) ثانية"
  sleep $((i*15))
done

# ---------- ٦) التحقق بعد النشر ----------
# المسارات العربية لازم تتبعت مشفّرة، وإلا كلاودفلير بيرد ٤٠٠ (مقيس ٣١ ديسمبر).
mapfile -t VERIFY_URLS < <(DOMAIN="$DOMAIN" python3 -c '
import os, urllib.parse
b = os.environ["DOMAIN"].rstrip("/") + "/"
for p in ("", "كل-الكلمات-الروسية/а", "نطق/adres"):
    print(b + urllib.parse.quote(p))
')
LETTER_URL="$(DOMAIN="$DOMAIN" python3 -c '
import os, urllib.parse
print(os.environ["DOMAIN"].rstrip("/") + "/" + urllib.parse.quote("كل-الكلمات-الروسية/а"))
')"
verify() {
  sleep 8
  for u in "${VERIFY_URLS[@]}" "${EXTRA_URLS[@]:-}"; do
    [ -n "$u" ] || continue
    code=$(curl -sS -L -o /tmp/verify.html -w '%{http_code}' "$u?cb=$RANDOM" || echo 000)
    [ "$code" = "200" ] || { say "   FAIL $u → $code"; return 1; }
    say "   ok   $u → 200"
  done
  curl -sS -L -o /tmp/verify.html "$LETTER_URL?cb=$RANDOM"
  grep -q 'اللفظ مكتوب بالحروف العربية' /tmp/verify.html || { say "   FAIL سطر الاصطلاح مش على صفحة الحرف"; return 1; }
  say "   ok   سطر الاصطلاح موجود"
  if python3 scripts/check_live_tree.py "$DOMAIN" dist 20; then
    say "   ok   اللايف هو الشجرة"
  else
    say "   FAIL اللايف مش الشجرة"; return 1
  fi
  return 0
}

# ---------- ٦ب) كوميت المخرجات المولَّدة (نفس قاعدة الـCI بالحرف) ----------
commit_generated() {
  git -c core.quotePath=false status --porcelain | sed 's/^...//' > /tmp/drift.txt || true
  if [ ! -s /tmp/drift.txt ]; then say "   مفيش انحراف — مفيش كوميت"; return 0; fi
  bad=$(grep -vE '^(sitemap[^/]*\.xml|index\.html)$' /tmp/drift.txt || true)
  if [ -n "$bad" ]; then
    say "   FAIL: الانحراف فيه ملفات مش من المخرجات:"; printf '%s\n' "$bad"; return 1
  fi
  git add sitemap*.xml
  git add index.html 2>/dev/null || true
  staged=$(git -c core.quotePath=false diff --cached --name-only | sort)
  want=$(sort /tmp/drift.txt)
  if [ "$staged" != "$want" ]; then
    say "   FAIL: اللي اتجهّز للكوميت مش هو الانحراف"; return 1
  fi
  git commit -q -m "build: المخرجات المولَّدة (sitemap · banner) [skip ci]"
  for i in 1 2; do
    if git push origin HEAD:main; then say "   اتدفع — الريبو بقى مطابق لللايف"; return 0; fi
    say "   محاولة push $i فشلت — استنى وأعيد"
    git pull --rebase origin main || true
    sleep 10
  done
  say "   FAIL: كوميت المخرجات ماتدفعش بعد محاولتين — الريبو هيفضل ورا اللايف"
  return 1
}

if [ "$deployed" -eq 1 ] && verify; then
  commit_generated || { say "⚠️ الموقع اتنشر، بس الريبو مش مطابق — شوف الرسالة فوق"; exit 1; }
  say "خلص: نُشر $LOCAL واللايف مطابق للشجرة، والريبو مطابق لللايف"
  exit 0
fi

# ---------- ٧) الرجوع ----------
say "⚠️ النشر أو التحقق فشل — برجّع آخر نشر شغّال"
if [ -z "$PREV" ]; then
  echo "FAIL: مفيش نشر سابق أرجعلوا — اللايف محتاج مراجعة بإيد"
  exit 1
fi
resp="$(curl -sS -X POST -H "Authorization: Bearer $TOKEN" \
  "https://api.cloudflare.com/client/v4/accounts/$ACCOUNT/pages/projects/$PROJECT/deployments/$PREV/rollback")"
ok="$(printf '%s' "$resp" | python3 -c 'import json,sys;print(json.load(sys.stdin).get("success"))' 2>/dev/null || echo False)"
if [ "$ok" = "True" ]; then
  say "   رجع للنشر $PREV — تأكد بعد شوية: $DOMAIN/"
  exit 1
fi
echo "FAIL: الرجوع نفسه فشل — اللايف محتاج مراجعة بإيد. الرد: $(printf '%s' "$resp" | head -c 300)"
exit 1
