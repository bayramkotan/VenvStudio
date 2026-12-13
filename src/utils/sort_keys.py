"""VenvStudio — turning a formatted cell back into something comparable.

B46. Qt is not imported here on purpose. src/gui/table_sort.py holds the
QTableWidgetItem subclass that uses these, and a subclass of a Qt class
cannot even be IMPORTED where PySide6 is missing -- which is exactly how
the tests run on the CI machine that has no Qt. The decisions about what a
version or a size means have nothing to do with Qt, so they live where they
can be tested.
"""

# A sentinel for "no value", kept apart from 0 and from the empty string:
# a cache of 0 bytes and a cache whose size is unknown are different facts,
# and an em dash is not a small number.
MISSING = object()


def version_key(text):
    """"3.10.2" -> (3, 10, 2). Not a string compare, and not a float.

    A float would make 3.1 and 3.10 the same number, which is how a Python
    column ends up claiming 3.1 is newer than 3.9. A string compare puts
    3.10 before 3.9 for the same reason, one character at a time.
    """
    parts = []
    for chunk in str(text or "").strip().split("."):
        digits = ""
        for ch in chunk:
            if ch.isdigit():
                digits += ch
            else:
                break
        if not digits:
            break
        parts.append(int(digits))
    return tuple(parts) if parts else MISSING


def number_key(text):
    """The digits in the text as one integer, or MISSING.

    Decoration is ignored, so "112 packages" and "112" sort together and an
    em dash sorts nowhere.
    """
    digits = "".join(ch for ch in str(text or "") if ch.isdigit())
    return int(digits) if digits else MISSING


def compare_keys(mine, theirs, fallback_mine="", fallback_theirs="") -> bool:
    """`mine < theirs`, with MISSING always last in ascending order.

    Qt reverses the whole comparison for a descending sort, which puts the
    unknowns first -- acceptable, and far better than mixing them into the
    middle of the real values where nobody notices them.
    """
    if mine is MISSING and theirs is MISSING:
        return str(fallback_mine) < str(fallback_theirs)
    if mine is MISSING:
        return False
    if theirs is MISSING:
        return True
    try:
        return mine < theirs
    except TypeError:
        return str(mine) < str(theirs)
