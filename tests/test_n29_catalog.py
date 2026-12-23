"""N29 phase 3: the catalogue in ten languages. B304: Learn links in them."""

import re

import pytest

from src.gui.learn_content import get_learn_categories, local_topic_title
from src.gui.package_reference import EXTRA_PACKAGES, section_for_package
from src.utils.constants import PACKAGE_CATALOG
from src.utils.data_files import load_catalog_translations
from src.utils.i18n import TRANSLATIONS, catalog_text

LANGS = [code for code in TRANSLATIONS if code != "en"]
DESCRIPTIONS = {p["desc"] for c in PACKAGE_CATALOG.values() for p in c["packages"]}
SCRIPT = {"ru": "[а-яё]", "ar": "[\u0600-\u06ff]", "ja": "[\u3040-\u30ff\u4e00-\u9fff]",
          "zh": "[\u4e00-\u9fff]", "ko": "[\uac00-\ud7af]"}


@pytest.mark.parametrize("lang", LANGS)
def test_every_description_is_translated_and_none_is_left_over(lang):
    table = load_catalog_translations()[lang]
    assert set(table) == DESCRIPTIONS | {
        d for _section, d in EXTRA_PACKAGES.values()}
    assert all(text.strip() and "|" not in text for text in table.values())
    if lang in SCRIPT:
        assert not [t for t in table.values()
                    if not re.search(SCRIPT[lang], t, re.I)]


@pytest.mark.parametrize("lang", LANGS)
def test_a_row_did_not_slip_by_one(lang):
    """Product names survive translation, so they show a shifted column."""
    table = load_catalog_translations()[lang]
    for word in ("PyTorch", "SQLAlchemy", "Kubernetes", "Raspberry", "Excel",
                 "MongoDB", "Kafka", "Redis", "FFmpeg", "JAX", "TLS"):
        for english, text in table.items():
            if word in english and word != "Raspberry":
                assert word in text, (word, english, text)


def test_a_reworded_description_falls_back_to_english():
    assert catalog_text("Something new", "tr") == "Something new"
    assert catalog_text("Symbolic mathematics", "tr") == "Sembolik matematik"
    assert catalog_text("Symbolic mathematics", "en") == "Symbolic mathematics"


@pytest.mark.parametrize("lang", LANGS)
def test_the_reference_pages_are_in_the_language(lang):
    page = next(c for c in get_learn_categories(lang)
                if c["id"] == "package_reference")
    english = next(c for c in get_learn_categories("en")
                   if c["id"] == "package_reference")
    for mine, base in zip(page["topics"], english["topics"]):
        assert mine["body"] != base["body"] and "{" not in mine["body"]
        assert mine["table"]["headers"][0] != base["table"]["headers"][0]


@pytest.mark.parametrize("lang", LANGS)
def test_b304_a_link_that_names_the_english_title_arrives(lang):
    shown = {t["title"] for c in get_learn_categories(lang) for t in c["topics"]}
    for package in ("uvicorn", "numpy", "MDAnalysis"):
        assert local_topic_title(section_for_package(package), lang) in shown
    assert local_topic_title("Decorators", lang) in shown


def test_b304_a_bookmark_survives_a_change_of_language():
    german = local_topic_title("Decorators", "de")
    assert local_topic_title(german, "tr") == local_topic_title("Decorators", "tr")
    # and the ones saved before the Turkish text had its letters
    assert local_topic_title("Hizli Baslangic Yok", "tr") == "Hizli Baslangic Yok"
    assert local_topic_title("Dekoratorler", "tr") == "Dekoratörler"


@pytest.mark.parametrize("lang", LANGS)
def test_the_learn_tables_are_translated_and_their_code_is_not(lang):
    """None of them ever was: the code that did it expected another shape."""
    english = get_learn_categories("en")
    for cat, base_cat in zip(get_learn_categories(lang), english):
        if cat.get("generated"):
            continue
        for topic, base in zip(cat["topics"], base_cat["topics"]):
            if not base.get("table"):
                continue
            pairs = zip([topic["table"]["headers"]] + topic["table"]["rows"],
                        [base["table"]["headers"]] + base["table"]["rows"])
            changed = 0
            for row, base_row in pairs:
                assert len(row) == len(base_row)
                for cell, original in zip(row, base_row):
                    changed += cell != original
                    code = re.findall(r"`[^`]*`", str(original))
                    assert all(c in str(cell) for c in code), (original, cell)
            assert changed >= 2, base["title"]
