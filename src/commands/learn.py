"""`vs learn`: the Learn pages, in the terminal (B19)."""

import re
import sys

from src.commands.common import _print_json


def _language(asked: str) -> str:
    if asked:
        return asked
    try:
        from src.core.config_manager import ConfigManager
        return ConfigManager().get("language", "en") or "en"
    except Exception:
        return "en"


def _fold(text: str) -> str:
    """For matching: no case, no accents, no Turkish dotless i."""
    import unicodedata
    text = text.replace("ı", "i").replace("İ", "i")
    text = unicodedata.normalize("NFKD", text)
    return "".join(c for c in text if not unicodedata.combining(c)).casefold()


def _tree(lang: str):
    """[(category, topic, English title)] in reading order.

    The English titles come along because they are what documentation, search
    engines and other people call a topic, whatever language it is read in.
    """
    from src.gui.learn_content import get_learn_categories
    shown, english = get_learn_categories(lang), get_learn_categories("en")
    by_id = {c["id"]: c for c in english}
    for cat in shown:
        base = by_id.get(cat["id"], cat)["topics"]
        for i, topic in enumerate(cat["topics"]):
            yield cat, topic, (base[i]["title"] if i < len(base) else
                               topic["title"])


def find_topics(query: str, lang: str = "en") -> list:
    """Topics matching `query`: an exact title alone, else every title with
    all its words, else every page whose text has them."""
    rows = list(_tree(lang))
    want = _fold(query).split()
    exact = [r for r in rows
             if _fold(query) in (_fold(r[1]["title"]), _fold(r[2]))]
    if exact:
        return exact[:1]
    titled = [r for r in rows if all(
        w in _fold(r[1]["title"] + " " + r[2]) for w in want)]
    if titled:
        return titled
    return [r for r in rows if all(
        w in _fold(r[1]["title"] + " " + r[1].get("body", ""))
        for w in want)]


def _style(text: str, colour: bool) -> str:
    """The pages' own marks: **bold**, *emphasis*, `code`."""
    bold, code, off = ("\033[1m", "\033[36m", "\033[0m") if colour \
        else ("", "", "")
    text = re.sub(r"\*\*(.+?)\*\*", rf"{bold}\1{off}", text)
    text = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", rf"{bold}\1{off}", text)
    return re.sub(r"`([^`\n]+)`", rf"{code}\1{off}" if colour else r"`\1`",
                  text)


def _wrap(text: str, width: int) -> str:
    import textwrap
    out = []
    for line in text.split("\n"):
        lead = re.match(r"\s*(?:[•\-]\s+|\d+\.\s+)?", line).group(0)
        out.append(textwrap.fill(
            line, width, subsequent_indent=" " * len(lead),
            break_long_words=False, break_on_hyphens=False) if line else "")
    return "\n".join(out)


def render(cat, topic, colour=False, width=80) -> str:
    """One page as text."""
    head = f"{cat['icon']} {topic['title']}"
    parts = [_style(f"**{head}**", colour), "=" * min(width, len(head) + 1),
             "", _style(_wrap(topic.get("body", ""), width), colour)]
    if topic.get("diagram"):
        parts += ["", topic["diagram"]]
    table = topic.get("table")
    if table:
        rows = [[str(c) for c in r] for r in
                ([table["headers"]] + list(table["rows"])
                 if isinstance(table, dict) else table)]
        widths = [max(len(r[i]) for r in rows if i < len(r))
                  for i in range(max(map(len, rows)))]
        parts.append("")
        for n, row in enumerate(rows):
            parts.append("  ".join(
                c.ljust(widths[i]) for i, c in enumerate(row)).rstrip())
            if n == 0:
                parts.append("  ".join("-" * w for w in widths))
    for key, mark in (("tip", "💡"), ("note", "ℹ"), ("warning", "⚠")):
        if topic.get(key):
            parts += ["", _style(_wrap(f"{mark} {topic[key]}", width), colour)]
    if topic.get("snippet"):
        parts += ["", *("    " + line
                        for line in topic["snippet"].split("\n"))]
    if topic.get("packages"):
        parts += ["", "vs install ENV " + " ".join(topic["packages"])]
    if topic.get("links"):
        parts += ["", *(f"{label}: {url}" for label, url in topic["links"])]
    return "\n".join(parts)


def _cmd_learn(args) -> int:
    """List the subjects, list one subject's pages, or print a page."""
    from src.utils.i18n import TRANSLATIONS
    lang = _language(args.lang)
    if lang not in TRANSLATIONS:
        print(f"No such language: {lang}. There are: "
              f"{', '.join(sorted(TRANSLATIONS))}", file=sys.stderr)
        return 2
    query = " ".join(args.topic).strip()

    if not query:
        cats = {}
        for cat, _topic, _english in _tree(lang):
            cats.setdefault(cat["id"], cat)
        if args.json:
            return _print_json([{
                "id": c["id"], "title": c["title"], "topics":
                [t["title"] for t in c["topics"]]} for c in cats.values()])
        width = max(map(len, cats)) + 2
        for cid, cat in cats.items():
            print(f"{cid:<{width}}{len(cat['topics']):>3}  {cat['title']}")
        print("\nvs learn SUBJECT lists its pages; vs learn WORDS finds one.")
        return 0

    subject = [r for r in _tree(lang) if r[0]["id"] == query.lower()]
    found = subject or find_topics(query, lang)
    if not found:
        print(f"Nothing in Learn about '{query}'.")
        return 1
    if args.json:
        return _print_json([{**t, "category": c["id"], "title_en": e}
                            for c, t, e in found])
    if len(found) == 1:
        import shutil
        colour = sys.stdout.isatty()
        if args.code:
            print(found[0][1].get("snippet", ""))
            return 0
        print(render(found[0][0], found[0][1], colour,
                     min(100, shutil.get_terminal_size((80, 24)).columns)))
        return 0
    for cat, topic, _english in found:
        print(f"{cat['id']:<18}{topic['title']}")
    print(f"\n{len(found)} pages. Print one with: vs learn \"TITLE\"")
    return 0
