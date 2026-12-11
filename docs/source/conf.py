# Configuration file for the Sphinx documentation builder.
#
# Layout and conventions follow docs.skypilot.co (pydata-sphinx-theme,
# MyST markdown sources, sphinx-design components).
#
# Build:  ./docs/build.sh          (one-shot, warnings are errors)
#         ./docs/build.sh --watch  (live-reload via sphinx-autobuild)

import re
from pathlib import Path

# -- Project information -----------------------------------------------------

project = "graph-as-policy"
copyright = "2026, the graph-as-policy authors"
author = "the graph-as-policy authors"

# Single-source the version from pyproject.toml (regex keeps this working on
# Python 3.10, which has no tomllib).
_pyproject = Path(__file__).resolve().parents[2] / "pyproject.toml"
_version_match = re.search(
    r'^version\s*=\s*"([^"]+)"', _pyproject.read_text(), re.MULTILINE
)
version = _version_match.group(1) if _version_match else "0.0.0"
release = version

# -- General configuration ---------------------------------------------------

extensions = [
    "myst_parser",
    "sphinx_design",
    "sphinx_copybutton",
    "sphinx_togglebutton",
    "notfound.extension",
    "sphinx.ext.intersphinx",
]

exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]
templates_path = ["_templates"]

# i18n (sphinx-intl) ----------------------------------------------------------
# Translations live in source/locale/<lang>/LC_MESSAGES/*.po. Build a language
# with `-D language=ja` (docs/build.sh does this into build/html/ja). Sphinx
# compiles the .po files to .mo automatically at build time.
locale_dirs = ["locale/"]
gettext_compact = False   # one .po per source page, easier to translate/review
gettext_uuid = False

# MyST -----------------------------------------------------------------------

myst_enable_extensions = [
    "colon_fence",
    "linkify",
]
# Generate #anchors for h1-h3 so pages can deep-link into each other.
myst_heading_anchors = 3
# Shorthand external link schemes (SkyPilot convention, adapted):
#   <gh-engine:path> -> engine repo file, <gh-skills:path> -> registry repo file
myst_url_schemes = {
    "http": None,
    "https": None,
    "mailto": None,
    "gh-engine": {
        "url": "https://github.com/graph-robots/graph-as-policy/tree/main/{{path}}",
        "title": "{{path}}",
    },
    "gh-skills": {
        "url": "https://github.com/graph-robots/open-robot-skills/tree/main/{{path}}",
        "title": "open-robot-skills/{{path}}",
    },
}

# -- HTML output -------------------------------------------------------------

html_theme = "pydata_sphinx_theme"
html_title = "graph-as-policy documentation"
html_short_title = "GaP"
html_static_path = ["_static"]
html_css_files = ["custom.css"]
html_favicon = "_static/favicon.svg"

html_theme_options = {
    # Site-wide banner: GaP is pre-1.0 and in public beta. Shown on every page.
    "announcement": (
        "🧪 <strong>GaP Beta Code release (1 July 2026)</strong> — under active "
        "development and now in beta testing. Send comments and suggestions to "
        '<a href="mailto:kych@berkeley.edu">kych@berkeley.edu</a>; an updated '
        "version is planned by 1 Aug 2026."
    ),
    "logo": {
        "text": "GaP",
        "alt_text": "GaP — graph-as-policy",
    },
    "show_toc_level": 2,
    "navigation_depth": 4,
    "navbar_align": "left",
    "navbar_center": ["navbar-nav"],
    "navbar_end": ["lang-switcher", "theme-switcher", "navbar-icon-links"],
    "navbar_persistent": ["search-button-field"],
    "secondary_sidebar_items": ["page-toc", "edit-this-page"],
    "use_edit_page_button": True,
    "header_links_before_dropdown": 6,
    "pygments_light_style": "tango",
    "pygments_dark_style": "monokai",
    "footer_start": ["copyright"],
    "footer_center": [],
    "footer_end": [],
    "icon_links": [
        {
            "name": "GitHub",
            "url": "https://github.com/graph-robots/graph-as-policy",
            "icon": "fa-brands fa-github",
        },
    ],
}

html_context = {
    "github_user": "graph-robots",
    "github_repo": "graph-as-policy",
    "github_version": "main",
    "doc_path": "docs/source",
}

# -- Extension options -------------------------------------------------------

# Strip leading "$ " prompts when copying shell blocks.
copybutton_prompt_text = r"\$ "
copybutton_prompt_is_regexp = True

intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
}

# -- Per-language overrides ---------------------------------------------------
# Strings that live in conf.py cannot be translated through the .po catalogs,
# so swap them once the language (`-D language=ja`) is known.

_ANNOUNCEMENT_JA = (
    "🧪 <strong>GaP ベータ版コード公開（2026年7月1日）</strong> — 現在活発に開発中で、"
    "ベータテストの段階です。ご意見・ご提案は "
    '<a href="mailto:kych@berkeley.edu">kych@berkeley.edu</a> までお寄せください。'
    "2026年8月1日までに更新版を公開する予定です。"
    "<br>📝 このサイトは、2026年12月11日時点の公式ドキュメント（原文・英語）を有志が日本語に翻訳した"
    "<strong>非公式の翻訳版</strong>です。内容に相違がある場合は"
    '<a href="https://graph-robots.github.io/graph-as-policy/docs/index.html">原文</a>が優先されます。'
)


def _localize_config(app, config):
    if config.language == "ja":
        config.html_theme_options["announcement"] = _ANNOUNCEMENT_JA
        config.html_title = "graph-as-policy ドキュメント"


def setup(app):
    app.connect("config-inited", _localize_config)
