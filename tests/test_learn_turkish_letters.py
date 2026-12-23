"""The Turkish Learn pages are written with Turkish letters."""

import re

from src.gui.learn_content import get_learn_categories
from src.utils.i18n_data.learn_tr import LEARN_TEXT

WORD = re.compile(r"[^\W\d_]+")
# Words this text is full of, in the spelling it had before.
ASCII_ONLY = {"icin", "degil", "cok", "dogru", "ogrenme", "kullanin", "calisir",
              "bagimlilik", "kutuphane", "degisken", "sozluk", "ornek", "guclu"}


def _prose():
    for key, text in LEARN_TEXT.items():
        yield key, re.sub(r"`[^`\n]*`", " ", text)


def test_no_word_was_left_without_its_letters():
    left = {(key, w) for key, text in _prose()
            for w in WORD.findall(text) if w.lower() in ASCII_ONLY}
    assert not left


def test_names_and_code_kept_theirs():
    english = {c["id"]: c for c in get_learn_categories("en")}
    for cat in get_learn_categories("tr"):
        for mine, base in zip(cat["topics"], english[cat["id"]]["topics"]):
            for name in ("TensorFlow", "Celery", "Pandas", "Streamlit", "Bokeh",
                         "Dagster", "Redis", "FastAPI", "DuckDB", "Fabric"):
                if name in base["title"]:
                    assert name in mine["title"]
            assert mine.get("snippet") == base.get("snippet")
