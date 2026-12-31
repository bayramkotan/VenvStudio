#!/usr/bin/env python3
"""The footer of venvstudio.com, written once and generated into every page.

The site had the footer copied into all five HTML files, and the copies had
already drifted into three different versions: index, features and download
agreed, screenshots differed by whitespace, and 404 was missing two of the
four links. The version number was written into all five by hand and had been
stuck at v1.6.115 since that release.

That is the same fault as B278 in the application: one thing written in
several places goes stale in some of them, silently, and nothing notices.
So the footer is defined here once and written into the pages, exactly the
way tools/gen_project_map.py writes the code-structure section into README.md.

    python3 tools/site_footer.py --dir ../venvstudio-web            # write
    python3 tools/site_footer.py --dir ../venvstudio-web --check    # exit 1 if old

The version is read from src/utils/constants.py, so the site cannot disagree
with the program it describes. This file lived in the site's own directory,
where a release could not reach it; the update-site job runs it from here.
"""

import argparse
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PAGES = ("index.html", "features.html", "screenshots.html",
         "download.html", "404.html")

#: Every address the site links to, written once. The same reasoning as
#: src/utils/links.py in the application: an address repeated across five
#: files is five places to edit when it moves.
GITHUB_REPO = "https://github.com/bayramkotan/VenvStudio"
LINKS = (
    ("GitHub", GITHUB_REPO),
    ("PyPI", "https://pypi.org/project/venvstudio/"),
    ("Releases", GITHUB_REPO + "/releases/latest"),
    ("Issues", GITHUB_REPO + "/issues"),
)

#: Who makes it. These sat among the small links at the end of the footer and
#: nobody found them, so they have their own row: label, address as people
#: write it, target. The first one carries the icon.
MAKERS = (
    ("Company", "kotan.tech", "https://kotan.tech"),
    ("Company on GitHub", "github.com/kotan-tech",
     "https://github.com/kotan-tech"),
    ("Author", "bayramkotan.com", "https://bayramkotan.com"),
    ("Author on GitHub", "github.com/bayramkotan",
     "https://github.com/bayramkotan"),
)

#: Every address in the footer leaves the site, so it opens in its own tab.
NEW_TAB = ' target="_blank" rel="noopener"'

MAKER_ICON = "assets/kotan-tech-64.png"

# It said MIT. LICENSE and pyproject.toml say LGPL-3.0-or-later.
COPYRIGHT = "&copy; 2026 Bayram Kotan &middot; LGPL-3.0"

FOOTER_RE = re.compile(r"(?s)<footer\b.*?</footer>")

#: Appended to assets/style.css once, under its own marker so a second run
#: recognises it and leaves the file alone.
CSS_MARK = "/* ── maker mark (build_footer.py) "
CSS_BLOCK = """
/* ── maker mark (build_footer.py) ──────────────────────── */

.site-foot .maker {
  display: inline-flex; align-items: center; gap: .5rem;
  color: var(--subtext); font-weight: 600;
}
.site-foot .maker:hover { color: var(--text); text-decoration: none; }
.site-foot .maker img {
  width: 26px; height: 26px; border-radius: 7px; display: block;
}
.site-foot .makers {
  flex: 1 0 100%; display: grid; gap: 1.4rem;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
}
.site-foot .makers small { display: block; font-weight: 400; }
"""


def version_from_app():
    """The application's version, not a second copy of it."""
    path = os.path.join(ROOT, "src", "utils", "constants.py")
    with open(path, encoding="utf-8") as fh:
        return re.search(r'^APP_VERSION\s*=\s*"([0-9.]+)"', fh.read(),
                         re.M).group(1)


def footer_html(version):
    links = "\n".join(
        '        <a href="%s"%s>%s</a>' % (url, NEW_TAB, label)
        for label, url in LINKS)
    icon = '<img src="%s" alt="" width="26" height="26">' % MAKER_ICON
    makers = "\n".join(
        '        <a class="maker" href="%s"%s>%s<span><small>%s</small>%s'
        '</span></a>' % (url, NEW_TAB, "" if i else icon, label, name)
        for i, (label, name, url) in enumerate(MAKERS))
    return (
        '<footer class="site-foot">\n'
        '    <div class="wrap">\n'
        '      <div class="makers">\n'
        '%s\n'
        '      </div>\n'
        '      <span>%s</span>\n'
        '      <span class="ver">v%s</span>\n'
        '      <nav>\n'
        '%s\n'
        '      </nav>\n'
        '    </div>\n'
        '  </footer>'
        % (makers, COPYRIGHT, version, links))


def patch_page(path, footer):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    if len(FOOTER_RE.findall(text)) != 1:
        return None, "%d footers, expected 1" % len(
            FOOTER_RE.findall(text))
    new = FOOTER_RE.sub(lambda _m: footer, text, count=1)
    return new, ""


def patch_css(path):
    with open(path, encoding="utf-8") as fh:
        css = fh.read()
    if CSS_MARK in css:
        return css, False
    return css.rstrip("\n") + "\n" + CSS_BLOCK, True


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dir", required=True, help="The site's directory")
    ap.add_argument("--check", action="store_true",
                    help="Write nothing; exit 1 if a page is out of date")
    args = ap.parse_args()

    here = args.dir
    version = version_from_app()
    footer = footer_html(version)

    stale, wrote, problems = [], [], []
    for name in PAGES:
        path = os.path.join(here, name)
        if not os.path.isfile(path):
            problems.append("%s: missing" % name)
            continue
        new, err = patch_page(path, footer)
        if err:
            problems.append("%s: %s" % (name, err))
            continue
        with open(path, encoding="utf-8") as fh:
            if fh.read() == new:
                print("  current  %s" % name)
                continue
        if args.check:
            stale.append(name)
            print("  OLD      %s" % name)
            continue
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(new)
        wrote.append(name)
        print("  written  %s" % name)

    css_path = os.path.join(here, "assets", "style.css")
    if os.path.isfile(css_path):
        css, changed = patch_css(css_path)
        if changed and args.check:
            stale.append("assets/style.css")
            print("  OLD      assets/style.css (no maker rule)")
        elif changed:
            with open(css_path, "w", encoding="utf-8", newline="") as fh:
                fh.write(css)
            wrote.append("assets/style.css")
            print("  written  assets/style.css")
        else:
            print("  current  assets/style.css")
    else:
        problems.append("assets/style.css: missing")

    icon = os.path.join(here, MAKER_ICON)
    if not os.path.isfile(icon):
        problems.append("%s: missing" % MAKER_ICON)

    print()
    if problems:
        for p in problems:
            print("  PROBLEM  %s" % p)
        return 1
    if args.check and stale:
        print("  %d file(s) out of date." % len(stale))
        return 1
    print("  v%s, %d links, %d pages"
          % (version, len(LINKS) + len(MAKERS), len(PAGES)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
