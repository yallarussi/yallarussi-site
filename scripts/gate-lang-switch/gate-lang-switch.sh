#!/bin/sh
# gate:lang-switch
# Fails the build when a page's language switcher does not match its hreflang cluster,
# or when an Arabic page carries a Latin-only sentence.
#
# Runs on BUILT HTML, before deploy. Never on live: a build that fails before publishing is a
# problem; a build that publishes a broken page and reports it afterwards is an outage.
#
#   BUILD_DIR   directory holding the built HTML (default: dist)
#   GATE_DIR    directory holding gate_lang_switch.py and fixtures/ (default: scripts/gate-lang-switch)
set -eu
BUILD_DIR="${BUILD_DIR:-dist}"
GATE_DIR="${GATE_DIR:-scripts/gate-lang-switch}"

echo "[gate:lang-switch] self-test"
python3 "$GATE_DIR/gate_lang_switch.py" --self-test --fixtures "$GATE_DIR/fixtures" || {
  echo "[gate:lang-switch] SELF-TEST FAILED - the gate itself is not working, build stopped"
  exit 1
}

echo "[gate:lang-switch] checking $BUILD_DIR"
NOTES_ARG=""
if [ -n "${NOTES:-}" ]; then NOTES_ARG="--notes $NOTES"; fi

# A page that changed in this deploy must be clean even if its problem is in the baseline; the
# baseline only covers pages nobody touched today. That is what keeps the rule landing on new work
# without stopping every deploy on 300+ declarations that predate it.
BASELINE_ARG=""
if [ -n "${BASELINE:-}" ] && [ -f "${BASELINE}" ]; then BASELINE_ARG="--reciprocal-baseline ${BASELINE}"; fi
CHANGED_FILE=$(mktemp)
if git rev-parse HEAD~1 >/dev/null 2>&1; then
  git -c core.quotepath=false diff --name-only HEAD~1 HEAD -- . | sed 's|^|./|' > "$CHANGED_FILE" || true
fi
if python3 "$GATE_DIR/gate_lang_switch.py" --html-dir "$BUILD_DIR" --also-latin-check $NOTES_ARG $BASELINE_ARG --changed-files "$CHANGED_FILE"; then
  echo "[gate:lang-switch] OK"
else
  echo "[gate:lang-switch] FAILED - deploy stopped. Every line above names the page and what is wrong."
  exit 1
fi
