import typing as t

# Mapping of characters to their HTML entity replacements.
# The order is important: "&" must be replaced first to avoid
# double-escaping entities produced by subsequent replacements.
_ESCAPE_TABLE: dict[str, str] = {
    "&": "&amp;",
    ">": "&gt;",
    "<": "&lt;",
    "'": "&#39;",
    '"': "&quot;",
}

# Named-entity variant using symbolic HTML entity names where available.
_NAMED_ESCAPE_TABLE: dict[str, str] = {
    "&": "&amp;",
    ">": "&gt;",
    "<": "&lt;",
    "'": "&apos;",
    '"': "&quot;",
}

_active_table: dict[str, str] = _ESCAPE_TABLE


def _escape_inner(s: str, /) -> str:
    """Replace HTML-unsafe characters with entity references using the
    active escape table."""
    for char, repl in _active_table.items():
        s = s.replace(char, repl)
    return s


def _escape_inner_with_table(s: str, table: dict[str, str], /) -> str:
    """Replace HTML-unsafe characters using an explicit escape table.

    This is used by the benchmark suite to compare different entity
    styles without mutating global state.
    """
    for char, repl in table.items():
        s = s.replace(char, repl)
    return s


def set_escape_table(table: dict[str, str] | None = None) -> None:
    """Switch the active escape table used by :func:`_escape_inner`.

    Passing ``None`` resets to the default numeric entity table.
    """
    global _active_table

    if table is None:
        _active_table = _ESCAPE_TABLE
    else:
        _active_table = dict(table)


def get_escape_table() -> dict[str, str]:
    """Return a copy of the currently active escape table."""
    return dict(_active_table)
