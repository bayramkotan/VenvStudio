"""VenvStudio — keyboard shortcuts, defined once and editable.

B39. Bayram: "Klavye kisayollari -- duzenlenebilir ve tek yerde gorunur."
Both halves of that sentence were missing. There were four shortcuts, each
written as a string literal next to its own QAction in window_menu.py, none
of them listed anywhere the user could see, and none of them changeable.

The order of work is the one this project keeps relearning: CENTRALISE
FIRST. B22 was three different terminal icons in three files; B235 was the
same conflict rule written twice, the second copy silently winning. A
shortcut table spread across call sites has the same ending -- so the table
is here, the menu reads from it, and the dialog edits it.

Shape of an entry:

    id        stable key for the config file; never shown, never translated
    keys      the default, in Qt's portable notation
    where     which menu it lives in, for the listing
    label     i18n key for the action's own name

A note on macOS: "Ctrl+N" is written once and Qt maps it to Cmd+N there by
itself -- QKeySequence treats Ctrl as the platform's command modifier. The
one place that would need a per-platform string is a shortcut that really
means the control key on a Mac, and there is none.
"""

from src.utils.i18n import tr

DEFAULTS = (
    {"id": "new_env",      "keys": "Ctrl+N",       "where": "file",
     "label": "new_environment"},
    {"id": "new_project",  "keys": "Ctrl+Shift+N", "where": "file",
     "label": "new_project"},
    {"id": "quit",         "keys": "Ctrl+Q",       "where": "file",
     "label": "quit"},
    {"id": "refresh",      "keys": "F5",           "where": "view",
     "label": "refresh"},
    # B39: the four above existed. These are the ones a person reaches for
    # and did not find -- each is wired to a window action that was already
    # there, so they cost nothing but the line.
    {"id": "palette",      "keys": "Ctrl+P",       "where": "view",
     "label": "pal.title"},
    {"id": "settings",     "keys": "Ctrl+,",       "where": "view",
     "label": "settings"},
    {"id": "find_package", "keys": "Ctrl+F",       "where": "view",
     "label": "find_package"},
    {"id": "conflicts",    "keys": "Ctrl+Shift+C", "where": "menu_tools",
     "label": "conflict_manager"},
    {"id": "commands",     "keys": "Ctrl+Shift+H", "where": "menu_tools",
     "label": "view_commands"},
    {"id": "shortcuts",    "keys": "Ctrl+K",       "where": "menu_tools",
     "label": "sc.title"},
)

CONFIG_KEY = "shortcuts"


def _overrides(config) -> dict:
    """{id: keys} the user has changed, from config. Never raises."""
    try:
        data = config.get(CONFIG_KEY, {}) if config else {}
        return {str(k): str(v) for k, v in (data or {}).items() if str(k)}
    except Exception:
        return {}


def key_for(action_id: str, config=None) -> str:
    """The sequence in force for this action: the user's, or the default."""
    _over = _overrides(config)
    if action_id in _over:
        return _over[action_id]
    for row in DEFAULTS:
        if row["id"] == action_id:
            return row["keys"]
    return ""


def apply_to(action, action_id: str, config=None) -> str:
    """Give a QAction its shortcut from the table. Returns what was set.

    The only way a shortcut should ever be set: a literal in a call site is
    a shortcut the dialog cannot show and the user cannot change.
    """
    keys = key_for(action_id, config)
    if keys:
        try:
            action.setShortcut(keys)
        except Exception:
            return ""
    return keys


def rows(config=None) -> list:
    """[(id, menu label, action label, keys, is_default)] for the listing."""
    _over = _overrides(config)
    _out = []
    for row in DEFAULTS:
        _keys = _over.get(row["id"], row["keys"])
        _out.append((row["id"], tr(row["where"]).replace("&", ""),
                     tr(row["label"]).replace("&", ""),
                     _keys, _keys == row["keys"]))
    return _out


def clashes(assignments: dict) -> list:
    """[(keys, [ids])] for sequences handed to more than one action.

    Checked before saving, because Qt does not complain: two actions with
    the same sequence simply means one of them stops working, and which one
    depends on widget focus. A shortcut that works sometimes is worse than
    one that was refused.
    """
    _seen = {}
    for _id, _keys in (assignments or {}).items():
        _k = str(_keys or "").strip()
        if not _k:
            continue
        _seen.setdefault(_k, []).append(_id)
    return [(_k, sorted(_v)) for _k, _v in sorted(_seen.items())
            if len(_v) > 1]


def save(config, assignments: dict) -> bool:
    """Store only what differs from the defaults.

    Writing every shortcut would freeze today's defaults into the config
    file: a later version that improves a default would never reach anyone
    who had opened this dialog once.
    """
    if config is None:
        return False
    _defaults = {r["id"]: r["keys"] for r in DEFAULTS}
    _keep = {}
    for _id, _keys in (assignments or {}).items():
        _k = str(_keys or "").strip()
        if _id in _defaults and _k and _k != _defaults[_id]:
            _keep[_id] = _k
    try:
        config.set(CONFIG_KEY, _keep)
        return True
    except Exception:
        return False
