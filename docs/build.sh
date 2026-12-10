#!/usr/bin/env bash
# Build the docs. Warnings are errors (same policy as SkyPilot's build.sh).
#
#   ./build.sh                 one-shot HTML build into docs/build/html
#   ./build.sh --watch [PORT]  live-reload dev server (sphinx-autobuild)
#   ./build.sh --clean         remove build artifacts
#   ./build.sh --update-po     refresh the Japanese .po files from the sources
#
# The one-shot build writes English to build/html and Japanese (translations
# in source/locale/ja) to build/html/ja.
set -euo pipefail
cd "$(dirname "$0")"

if [[ "${1:-}" == "--clean" ]]; then
  rm -rf build
  echo "Removed docs/build."
  exit 0
fi

if [[ "${1:-}" == "--update-po" ]]; then
  sphinx-build -q -b gettext source build/gettext
  sphinx-intl update -p build/gettext -l ja -d source/locale
  echo "Updated source/locale/ja/LC_MESSAGES/*.po"
  exit 0
fi

if [[ "${1:-}" == "--watch" ]]; then
  PORT="${2:-8000}"
  exec sphinx-autobuild source build/html --port "$PORT" --open-browser
fi

sphinx-build -W --keep-going -b html source build/html
sphinx-build -W --keep-going -b html -D language=ja \
  -d build/doctrees-ja source build/html/ja
echo
echo "Docs built: file://$(pwd)/build/html/index.html"
echo "  日本語版: file://$(pwd)/build/html/ja/index.html"
