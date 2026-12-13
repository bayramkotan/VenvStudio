"""VenvStudio - Package reference (F226).

MEASURED before this: of the 525 distinct package names VenvStudio offers
across PRESETS and PACKAGE_CATALOG, 434 had no Learn destination at all --
and 99 of those appear on preset cards, where the ones that DO have a topic
are rendered as a book-icon link beside them. Clicking `numpy` taught you
something; clicking `uvicorn` right next to it did nothing, with no hint
that it never would.

This closes that by building a Learn category out of the catalog rather
than by writing 525 essays. Three decisions behind it:

1. **Descriptions are not copied.** Every one of the 518 catalogued
   packages already carries a `desc` written for the Catalog tab. This
   module reads PACKAGE_CATALOG at runtime, so a description edited there
   changes here too and the two can never drift. Only the six packages that
   appear in a preset and in no catalog section are written out below.

2. **Every package links to PyPI, and that link is always right.**
   https://pypi.org/project/<name>/ is derivable from the name, so there is
   no list of hand-typed URLs to rot, and the PyPI page itself carries the
   project's Homepage and Documentation links. DOCS below adds a second,
   direct link for the projects whose documentation site is stable and
   well known -- a convenience, never the only way through.

3. **One topic per catalog section, not per package.** A reader who clicks
   `uvicorn` wants to know what it is and where its documentation lives,
   and seeing it next to the other fifteen Web Development packages is more
   useful than a page of its own. It also keeps the Learn tree readable:
   39 topics rather than 525.
"""

from src.utils.constants import PACKAGE_CATALOG
from src.utils import links  # B278: the addresses, written once

CATEGORY_ID = "package_reference"
CATEGORY_TITLE = "Package Reference"


# Packages a preset installs that no catalog section lists. Written out
# because there is nothing to read them from -- and kept to six by checking
# case-insensitively, which is how `mdanalysis` in a preset was found to be
# `MDAnalysis` in the catalog rather than a missing entry.
EXTRA_PACKAGES = {
    "botocore": ("☁️ Cloud & DevOps",
                 "Low-level core of boto3; the AWS API client it is built on"),
    "discord.py": ("🤖 Automation & Scripting",
                   "Build Discord bots against the Discord API"),
    "flask-cors": ("🌐 Web Development",
                   "Cross-Origin Resource Sharing headers for Flask routes"),
    "pyfolio-reloaded": ("💰 Finance & Quantitative",
                         "Portfolio and risk tear sheets; maintained pyfolio fork"),
    "python-telegram-bot": ("🤖 Automation & Scripting",
                            "Build Telegram bots against the Bot API"),
    "ta-lib": ("💰 Finance & Quantitative",
               "Technical analysis indicators; wraps the TA-Lib C library"),
}


# A direct documentation link for projects whose docs site is stable and
# well known. Anything absent here still gets its PyPI page, which is the
# honest fallback -- a guessed documentation URL that 404s is worse than one
# more click.
DOCS = {
    "numpy": "https://numpy.org/doc/stable/",
    "pandas": "https://pandas.pydata.org/docs/",
    "scipy": "https://docs.scipy.org/doc/scipy/",
    "matplotlib": "https://matplotlib.org/stable/",
    "seaborn": "https://seaborn.pydata.org/",
    "plotly": "https://plotly.com/python/",
    "bokeh": "https://docs.bokeh.org/",
    "altair": "https://altair-viz.github.io/",
    "polars": "https://docs.pola.rs/",
    "duckdb": "https://duckdb.org/docs/",
    "pyarrow": "https://arrow.apache.org/docs/python/",
    "dask": "https://docs.dask.org/",
    "xarray": "https://docs.xarray.dev/",
    "scikit-learn": "https://scikit-learn.org/stable/",
    "scikit-image": "https://scikit-image.org/docs/stable/",
    "statsmodels": "https://www.statsmodels.org/stable/",
    "xgboost": "https://xgboost.readthedocs.io/",
    "lightgbm": "https://lightgbm.readthedocs.io/",
    "catboost": "https://catboost.ai/docs/",
    "torch": "https://pytorch.org/docs/stable/",
    "torchvision": "https://pytorch.org/vision/stable/",
    "torchaudio": "https://pytorch.org/audio/stable/",
    "lightning": "https://lightning.ai/docs/pytorch/stable/",
    "keras": "https://keras.io/",
    "tensorflow": "https://www.tensorflow.org/api_docs",
    "transformers": "https://huggingface.co/docs/transformers/",
    "datasets": "https://huggingface.co/docs/datasets/",
    "tokenizers": "https://huggingface.co/docs/tokenizers/",
    "diffusers": "https://huggingface.co/docs/diffusers/",
    "accelerate": "https://huggingface.co/docs/accelerate/",
    "peft": "https://huggingface.co/docs/peft/",
    "sentence-transformers": "https://www.sbert.net/",
    "spacy": "https://spacy.io/api",
    "nltk": "https://www.nltk.org/",
    "gensim": "https://radimrehurek.com/gensim/",
    "openai": "https://platform.openai.com/docs/api-reference",
    "anthropic": "https://docs.claude.com/en/api/",
    "langchain": "https://python.langchain.com/docs/",
    "llama-index": "https://docs.llamaindex.ai/",
    "chromadb": "https://docs.trychroma.com/",
    "ollama": "https://github.com/ollama/ollama-python",
    "fastapi": "https://fastapi.tiangolo.com/",
    "uvicorn": "https://www.uvicorn.org/",
    "starlette": "https://www.starlette.io/",
    "pydantic": "https://docs.pydantic.dev/",
    "flask": "https://flask.palletsprojects.com/",
    "django": "https://docs.djangoproject.com/",
    "djangorestframework": "https://www.django-rest-framework.org/",
    "jinja2": "https://jinja.palletsprojects.com/",
    "werkzeug": "https://werkzeug.palletsprojects.com/",
    "gunicorn": "https://docs.gunicorn.org/",
    "celery": "https://docs.celeryq.dev/",
    "sqlalchemy": "https://docs.sqlalchemy.org/",
    "alembic": "https://alembic.sqlalchemy.org/",
    "psycopg2-binary": "https://www.psycopg.org/docs/",
    "redis": "https://redis.readthedocs.io/",
    "pymongo": "https://pymongo.readthedocs.io/",
    "requests": "https://requests.readthedocs.io/",
    "httpx": "https://www.python-httpx.org/",
    "aiohttp": "https://docs.aiohttp.org/",
    "beautifulsoup4": "https://www.crummy.com/software/BeautifulSoup/bs4/doc/",
    "scrapy": "https://docs.scrapy.org/",
    "playwright": "https://playwright.dev/python/docs/intro",
    "selenium": "https://www.selenium.dev/documentation/",
    "lxml": "https://lxml.de/",
    "pytest": "https://docs.pytest.org/",
    "hypothesis": "https://hypothesis.readthedocs.io/",
    "ruff": "https://docs.astral.sh/ruff/",
    "mypy": "https://mypy.readthedocs.io/",
    "black": "https://black.readthedocs.io/",
    "pre-commit": "https://pre-commit.com/",
    "tox": "https://tox.wiki/",
    "rich": "https://rich.readthedocs.io/",
    "click": "https://click.palletsprojects.com/",
    "typer": "https://typer.tiangolo.com/",
    "textual": "https://textual.textualize.io/",
    "loguru": "https://loguru.readthedocs.io/",
    "tqdm": "https://tqdm.github.io/",
    "pillow": "https://pillow.readthedocs.io/",
    "opencv-python": "https://docs.opencv.org/",
    "ultralytics": "https://docs.ultralytics.com/",
    "streamlit": "https://docs.streamlit.io/",
    "gradio": "https://www.gradio.app/docs",
    "dash": "https://dash.plotly.com/",
    "panel": "https://panel.holoviz.org/",
    "mlflow": "https://mlflow.org/docs/latest/",
    "prefect": "https://docs.prefect.io/",
    "sympy": "https://docs.sympy.org/",
    "numba": "https://numba.readthedocs.io/",
    "networkx": "https://networkx.org/documentation/stable/",
    "astropy": "https://docs.astropy.org/",
    "biopython": "https://biopython.org/wiki/Documentation",
    "geopandas": "https://geopandas.org/",
    "shapely": "https://shapely.readthedocs.io/",
    "folium": "https://python-visualization.github.io/folium/",
    "pygame": "https://www.pygame.org/docs/",
    "pyside6": "https://doc.qt.io/qtforpython-6/",
    "sphinx": "https://www.sphinx-doc.org/",
    "mkdocs": "https://www.mkdocs.org/",
    "openpyxl": "https://openpyxl.readthedocs.io/",
    "python-dotenv": "https://saurabh-kumar.com/python-dotenv/",
    "boto3": "https://boto3.amazonaws.com/v1/documentation/api/latest/index.html",
}


def pypi_url(name: str) -> str:
    """Always correct, because it is derived rather than remembered.

    B278: the template itself lives in src/utils/links.py, with every
    other address. This name stays because the page and its tests use it.
    """
    return links.pypi_project(name)


def _sections() -> dict:
    """{section title: [(package, description), ...]}, catalog order kept.

    Catalog order is deliberate: it is the order the Catalog tab shows, and
    a reference that sorts differently from the page it describes makes the
    reader do the mapping.
    """
    _out = {}
    for _section, _blk in PACKAGE_CATALOG.items():
        _rows = [(_p["name"], _p.get("desc", ""))
                 for _p in _blk.get("packages", [])]
        if _rows:
            _out[_section] = _rows

    for _name, (_section, _desc) in EXTRA_PACKAGES.items():
        _out.setdefault(_section, []).append((_name, _desc))

    return _out


def _topic_title(section: str) -> str:
    """The section name without its emoji -- the emoji is the category's."""
    _parts = section.split(" ", 1)
    return (_parts[1] if len(_parts) == 2 and not _parts[0].isalnum()
            else section).strip()


def section_for_package(name: str) -> str:
    """The reference topic title that covers `name`, or "".

    Case-insensitive, because a preset may say `mdanalysis` where the
    catalog says `MDAnalysis` -- which is how that one was found not to be
    a missing entry at all.
    """
    _want = (name or "").lower()
    for _section, _rows in _sections().items():
        for _pkg, _ in _rows:
            if _pkg.lower() == _want:
                return _topic_title(_section)
    return ""


def build_category() -> dict:
    """The Learn category, built fresh from the catalog.

    Marked generated=True: its text is the catalog's own descriptions, which
    are English everywhere else in VenvStudio -- the Catalog tab, the
    install log, PyPI itself. Translating them here alone would put the
    reference out of step with the page it describes, so the translation
    coverage check skips generated categories rather than reporting a debt
    nobody should pay.
    """
    _topics = []
    for _section, _rows in _sections().items():
        _rows = sorted(_rows, key=lambda _r: _r[0].lower())
        _table_rows = []
        for _pkg, _desc in _rows:
            _links = f"[PyPI]({pypi_url(_pkg)})"
            _doc = DOCS.get(_pkg.lower())
            if _doc:
                _links += f" · [Docs]({_doc})"
            _table_rows.append([f"`{_pkg}`", _desc or "—", _links])

        _topics.append({
            "title": _topic_title(_section),
            "body": (
                f"The **{len(_rows)} packages** VenvStudio offers under "
                f"*{_topic_title(_section)}*, with what each one is for.\n\n"
                "Every PyPI link opens the project's own page, which carries "
                "its homepage, documentation and source. Where a project has "
                "a stable documentation site of its own, it is linked "
                "directly as well."
            ),
            "table": {
                "headers": ["Package", "What it is for", "Links"],
                "rows": _table_rows,
            },
            "tip": (
                "Nothing here has to be installed to be read. To try one, "
                "copy its name into Packages → Manual Install, or find it in "
                "Packages → Catalog where the same list is installable."
            ),
            "links": [("\U0001f4e6 PyPI", links.PYPI_HOME)],
        })

    return {
        "id": CATEGORY_ID,
        "icon": "\U0001f4e6",
        "title": CATEGORY_TITLE,
        "desc": "Every package VenvStudio offers, what it does, and where "
                "its documentation lives",
        "color": "#94e2d5",
        "generated": True,
        "topics": _topics,
    }
