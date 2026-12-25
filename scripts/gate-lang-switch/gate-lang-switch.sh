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

if python3 "$GATE_DIR/gate_lang_switch.py" --html-dir "$BUILD_DIR" --also-latin-check $NOTES_ARG; then
  echo "[gate:lang-switch] OK"
else
  echo "[gate:lang-switch] FAILED - deploy stopped. Every line above names the page and what is wrong."
  exit 1
fi
