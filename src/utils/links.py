"""Every address the program can send someone to, written once.

B278. The About dialog's entire body was a single translation key,
`h2_v_h2_p_b_lightweight`, with the GitHub, PyPI and LinkedIn URLs
written inside the HTML -- in all eleven language files. Eleven copies of
each address, and a translator editing the sentence around a link is one
slip away from editing the link.

That is B273 in another costume: an identifier living inside translated
text. The lesson there was `addItem(LABEL, DATA)` -- the second argument
is an identifier and stays English. A URL is the same kind of thing.

So the addresses live here and the translations carry only words. Adding
kotan.tech and venvstudio.com the old way would have been twenty-two more
copies.

No Qt in this module: src/utils has to import on a machine with no
PySide6, because that is how CI runs the tests.
"""

import os
import sys
from urllib.parse import quote as _quote

#: The project itself.
GITHUB_REPO = "https://github.com/bayramkotan/VenvStudio"
GITHUB_ISSUES = "https://github.com/bayramkotan/VenvStudio/issues"
GITHUB_RELEASES = "https://github.com/bayramkotan/VenvStudio/releases"
GITHUB_RELEASES_LATEST = "https://github.com/bayramkotan/VenvStudio/releases/latest"
PYPI_PROJECT = "https://pypi.org/project/venvstudio/"
GITHUB_README_QUICKSTART = GITHUB_REPO + "#-quick-start"

#: The two endpoints `vs update` reads. Two on purpose, not one: see
#: _latest_version in src/cli.py for why a single endpoint is not
#: enough. The host alone is here too, because src/core/updater.py
#: opens its own socket to it.
PYPI_HOST = "pypi.org"
PYPI_HOME = "https://pypi.org"
PYPI_JSON = "https://pypi.org/pypi/venvstudio/json"
PYPI_SIMPLE = "https://pypi.org/simple/venvstudio/"

#: Where the program lives on the web.
VENVSTUDIO_SITE = "https://venvstudio.com"

#: Who makes it.
KOTAN_TECH = "https://kotan.tech"
GITHUB_USER = "https://github.com/bayramkotan"
GITHUB_ORG = "https://github.com/kotan-tech"
LINKEDIN = "https://www.linkedin.com/in/bayramkotan"

#: The links under the About dialog, in two rows: the project, then the
#: people who make it. Two rows on purpose rather than one that wraps --
#: seven links do not fit on one line at this width, and letting them
#: wrap broke "github.com/kotan-tech" across the line in the middle of
#: the word.
#:
#: The labels are not translated. Every one of them is a proper noun or a
#: domain, and B273 is what happens when those get sent to a translator.
ABOUT_LINK_ROWS = (
    (
        ("GitHub", GITHUB_REPO),
        ("PyPI", PYPI_PROJECT),
        ("venvstudio.com", VENVSTUDIO_SITE),
    ),
    (
        ("kotan.tech", KOTAN_TECH),
        ("github.com/bayramkotan", GITHUB_USER),
        ("github.com/kotan-tech", GITHUB_ORG),
        ("LinkedIn", LINKEDIN),
    ),
)

#: Every link in one sequence, for anything that wants them flat.
ABOUT_LINKS = tuple(link for row in ABOUT_LINK_ROWS for link in row)

#: The two marks, each with the address it opens. Shown in the About
#: dialog and in the sidebar footer.
BRANDS = (
    ("venvstudio", "VenvStudio", VENVSTUDIO_SITE),
    ("kotan_tech", "Kotan Tech", KOTAN_TECH),
)

BRAND_SIZES = (48, 128, 256)


def brand_icon(name, size=128):
    """The file for one brand mark, or "" when it is not installed.

    B281. These live NEXT TO THIS FILE, in src/utils/brand/, and that is
    the whole point. v1.6.133 shipped them as data-files under
    sys.prefix/share/venvstudio/brand, copying what the launcher card
    icons do -- and on Bayram's Windows machine the About dialog drew its
    links with no marks beside them and the sidebar strip stayed empty.
    The code was there; the pictures were not.

    sys.prefix is not where every install puts data. A `pip install
    --user` writes to the user base, a different prefix entirely, and the
    interpreter then looks somewhere the files never were. The reasoning
    that put them there was mistaken too: it claimed package-data would
    put them "nowhere at all, which is B132", but B132 was that assets/
    sits inside no package. A path that really is inside one works, which
    is how src/utils/*.json has shipped since B275.

    os.path.dirname(__file__) needs no such luck. It is right for a
    system install, a venv, a --user install and a frozen build alike,
    because the file it points at is the one that was imported.

    sys.prefix is still searched, second, so a machine that installed
    v1.6.133 keeps finding the copy that release left behind.

    Returning "" rather than raising is deliberate -- a missing brand
    mark should cost the picture, not the dialog.
    """
    if size not in BRAND_SIZES:
        size = min(BRAND_SIZES, key=lambda s: (abs(s - size), s))
    filename = "%s_%d.png" % (name, size)

    here = os.path.dirname(os.path.abspath(__file__))
    bases = [
        os.path.join(here, "brand"),
        os.path.join(sys.prefix, "share", "venvstudio", "brand"),
    ]

    for base in bases:
        candidate = os.path.join(base, filename)
        try:
            if os.path.isfile(candidate):
                return candidate
        except OSError:
            continue

    # Any other size of the same mark beats no mark at all.
    for other in sorted(BRAND_SIZES, key=lambda s: -s):
        if other == size:
            continue
        for base in bases:
            candidate = os.path.join(base, "%s_%d.png" % (name, other))
            try:
                if os.path.isfile(candidate):
                    return candidate
            except OSError:
                continue
    return ""


def pypi_project(name):
    """The PyPI page of any package, derived rather than remembered.

    Four places built this f-string by hand, two of them in one file,
    and two of those forgot to quote the name.
    """
    return "https://pypi.org/project/%s/" % _quote(name)


def pypi_json(name):
    """The PyPI JSON endpoint of any package."""
    return "https://pypi.org/pypi/%s/json" % _quote(name)


def short(url):
    """How a URL reads to a person: no scheme, no trailing slash.

    https://pypi.org/project/venvstudio/ -> pypi.org/project/venvstudio
    """
    for scheme in ("https://", "http://"):
        if url.startswith(scheme):
            url = url[len(scheme):]
            break
    return url.rstrip("/")


def anchor(url, label="", color=""):
    """One link as HTML, with the address written exactly once.

    This is what a translation receives as {link}: no .py file under
    src/utils/i18n_data/ carries a URL of its own, because the same
    address in eleven dictionaries is eleven places to fix when it
    moves. The label defaults to the readable form of the address.

    The colour goes on the anchor rather than being left to Qt. A
    QLabel draws rich-text links in the palette's Link blue, a stylesheet
    `a` rule does not reach inside the label, and setting QPalette.Link
    on the label does not take either -- measured: all three left the
    links in a blue almost exactly the value of the dark background,
    present and unreadable.
    """
    style = (" style='color:%s; text-decoration:none'" % color) if color else ""
    return "<a href='%s'%s>%s</a>" % (url, style, label or short(url))


def about_links_html(color="", separator="&nbsp; &middot;&nbsp; ", row=None):
    """One row of links as HTML, or all of them when row is None."""
    source = ABOUT_LINK_ROWS[row] if row is not None else ABOUT_LINKS
    return separator.join(
        anchor(url, label, color) for label, url in source)
