"""B261 — the saved language was never applied by the installed launcher.

Bayram, 2026-12-11: "Ingilizceden TUrkceye gectim arayuz degismedi,
Ingilizce kaldi. Almancaya gectim keza ayni, yine ingilizce kaldi."

The diagnosis, in his own log: no "Language: tr" line anywhere during
startup. pyproject.toml points `vs` and `venvstudio` at src.main:main, and
that file -- a partial copy of the repository's main.py -- had no language
line at all. So _current_lang stayed "en" in every pip-installed copy
however the picker was used, tr() answered in English and
get_learn_categories(get_language()) asked for the English tree, with all
629 translated fields of ten languages sitting unused on disk.

This is the fourth time the same shape of bug has been found in this file:
N91 (the UI font), N93 (the Qt message filter), B240 (the cache policy) and
now the language. Hence the tests at the bottom, which are about the
divergence rather than about the language.
"""
import pathlib
import re

import pytest

from src.utils import i18n

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_SRC = _ROOT / "src"


class _Cfg:
    """Just enough ConfigManager for apply_saved_language."""

    def __init__(self, value=None, raises=False):
        self._value = value
        self._raises = raises

    def get(self, key, default=None):
        if self._raises:
            raise RuntimeError("settings.json is unreadable")
        if key != "language":
            return default
        return self._value if self._value is not None else default


class _Log:
    """A logger that records instead of writing.

    The names are deliberately not `info` and `warning`: an attribute that
    shadows the method is exactly the kind of stub that makes a test pass
    for the wrong reason, because apply_saved_language swallows a logger
    that raises.
    """

    def __init__(self):
        self.infos = []
        self.warnings = []

    def info(self, msg):
        self.infos.append(msg)

    def warning(self, msg):
        self.warnings.append(msg)


@pytest.fixture(autouse=True)
def _restore_language():
    """Never leave a language set for the rest of the suite."""
    _before = i18n.get_language()
    yield
    i18n.set_language(_before)


class TestApplySavedLanguage:

    @pytest.mark.parametrize("code", sorted(i18n.TRANSLATIONS))
    def test_it_applies_every_supported_language(self, code):
        assert i18n.apply_saved_language(_Cfg(code)) == code
        assert i18n.get_language() == code

    def test_an_empty_setting_means_english(self):
        assert i18n.apply_saved_language(_Cfg("")) == "en"
        assert i18n.get_language() == "en"

    def test_a_missing_setting_means_english(self):
        assert i18n.apply_saved_language(_Cfg(None)) == "en"

    def test_an_unknown_code_falls_back_rather_than_being_handed_on(self):
        """get_learn_categories would try to import learn_<code>."""
        assert i18n.apply_saved_language(_Cfg("klingon")) == "en"
        assert i18n.get_language() == "en"

    def test_an_unreadable_config_does_not_stop_startup(self):
        assert i18n.apply_saved_language(_Cfg(raises=True)) == "en"

    def test_it_logs_the_language_it_applied(self):
        """The line whose absence from his log identified the bug."""
        _log = _Log()
        i18n.apply_saved_language(_Cfg("tr"), _log)
        assert any("Language: tr" in m for m in _log.infos)

    def test_an_unknown_code_is_logged_as_a_warning(self):
        _log = _Log()
        i18n.apply_saved_language(_Cfg("klingon"), _log)
        assert any("klingon" in m for m in _log.warnings)

    def test_a_broken_logger_does_not_stop_startup(self):
        class _Bad:
            def info(self, *_a):
                raise RuntimeError("no log file")

            def warning(self, *_a):
                raise RuntimeError("no log file")

        assert i18n.apply_saved_language(_Cfg("de"), _Bad()) == "de"
        assert i18n.get_language() == "de"


class TestItReachesTheLearnTree:
    """What he was actually looking at."""

    def test_the_learn_titles_follow_the_saved_language(self):
        from src.gui.learn_content import get_learn_categories
        i18n.apply_saved_language(_Cfg("tr"))
        _tr = get_learn_categories(i18n.get_language())[0]["title"]
        i18n.apply_saved_language(_Cfg("de"))
        _de = get_learn_categories(i18n.get_language())[0]["title"]
        i18n.apply_saved_language(_Cfg("en"))
        _en = get_learn_categories(i18n.get_language())[0]["title"]
        assert _tr != _en and _de != _en and _tr != _de

    def test_tr_follows_it_too(self):
        i18n.apply_saved_language(_Cfg("tr"))
        _tr = i18n.tr("language")
        i18n.apply_saved_language(_Cfg("en"))
        assert _tr != i18n.tr("language")


def _source(rel):
    return (_ROOT / rel).read_text(encoding="utf-8")


LAUNCHERS = ("main.py", "src/main.py")


class TestEveryLauncherAppliesIt:
    """pyproject.toml points `vs` and `venvstudio` at src.main:main, so a
    language line that exists only in the repository's own main.py never
    reached a single pip install."""

    @pytest.mark.parametrize("rel", LAUNCHERS)
    def test_it_calls_the_shared_function(self, rel):
        assert "apply_saved_language" in _source(rel)

    @pytest.mark.parametrize("rel", LAUNCHERS)
    def test_none_of_them_sets_the_language_by_hand(self, rel):
        """Two lines copied into the second launcher is how this file got
        four of these bugs; the point of B261 is that there is one place."""
        assert not re.search(r"^\s*set_language\(", _source(rel), re.M)

    @pytest.mark.parametrize("rel", LAUNCHERS)
    def test_it_is_applied_before_the_window_is_built(self, rel):
        """MainWindow pre-builds Settings and Learn, and every page reads
        tr() while it is being constructed -- so the order is the fix, not
        a detail of it."""
        _s = _source(rel)
        assert "apply_saved_language(" in _s, f"{rel} never applies it"
        _lang = _s.index("apply_saved_language(")
        _win = _s.index("MainWindow()")
        assert _lang < _win

    def test_there_is_no_third_launcher_to_forget(self):
        assert not (_SRC / "src_main.py").exists()
