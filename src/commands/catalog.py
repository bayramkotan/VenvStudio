"""`vs search`, `vs catalog` and `vs show`: the package catalogue."""

import sys
from src.commands.common import (
    _managers, _pip_manager_for, _print_json)

# Split out of src/cli.py (B17), which imports and re-exports everything here:
# `from src.cli import ...` keeps working and there is one place to look.


def _catalog_rows():
    """[(category, package, description)] over the whole catalogue.

    PACKAGE_CATALOG is {category: {"icon": str, "packages": [{"name",
    "desc"}, ...]}} -- read once here so that three commands do not each
    make their own assumption about the shape and two of them get it
    wrong. The category name carries its own emoji, which is why the
    "icon" key is not used for display.
    """
    from src.utils.constants import PACKAGE_CATALOG
    rows = []
    for category, entry in PACKAGE_CATALOG.items():
        for pkg in (entry or {}).get("packages", []) or []:
            rows.append((category, pkg.get("name", ""),
                         pkg.get("desc", "")))
    return [r for r in rows if r[1]]


def _catalog_counts():
    """{category: package count}, in the catalogue's own order."""
    from src.utils.constants import PACKAGE_CATALOG
    return {category: len((entry or {}).get("packages", []) or [])
            for category, entry in PACKAGE_CATALOG.items()}


def _cmd_search(args) -> int:
    """Search the catalogue by name, description or category.

    Not PyPI: this is the 535-package catalogue the window shows, which
    is curated and has a description per package. `vs show` falls back to
    PyPI for anything outside it.
    """
    query = (args.query or "").strip().lower()
    if not query:
        print("Error: nothing to search for.")
        return 2
    hits = [(c, n, d) for c, n, d in _catalog_rows()
            if query in n.lower() or query in (d or "").lower()
            or query in c.lower()]
    if getattr(args, "json", False):
        return _print_json([{"category": c, "name": n, "description": d}
                            for c, n, d in hits])
    if not hits:
        print(f"Nothing in the catalogue matches '{args.query}'.")
        return 1
    width = max(len(n) for _c, n, _d in hits) + 2
    for category, name, desc in sorted(hits, key=lambda r: (r[1], r[0])):
        print(f"{name:<{width}}{(desc or '')[:60]}")
        print(f"{'':<{width}}{category}")
    print()
    print(f"{len(hits)} match(es).")
    return 0


def _cmd_catalog(args) -> int:
    """Browse the catalogue: categories, or one category's packages."""
    counts = _catalog_counts()
    if args.categories:
        if getattr(args, "json", False):
            return _print_json(counts)
        for category, total in counts.items():
            print(f"{total:>4}  {category}")
        print()
        print(f"{len(counts)} categories, {sum(counts.values())} packages.")
        return 0

    if args.category:
        wanted = args.category.strip().lower()
        rows = [r for r in _catalog_rows() if wanted in r[0].lower()]
        if not rows:
            print(f"No category matches '{args.category}'. "
                  f"Try: vs catalog --categories")
            return 1
        shown = None
        for category, name, desc in rows:
            if category != shown:
                if shown is not None:
                    print()
                print(category)
                shown = category
            print(f"    {name:<24}{(desc or '')[:50]}")
        return 0

    rows = _catalog_rows()
    if getattr(args, "json", False):
        return _print_json([{"category": c, "name": n, "description": d}
                            for c, n, d in rows])
    for category, name, desc in rows:
        print(f"{name:<24}{(desc or '')[:50]}")
    print()
    print(f"{len(rows)} packages. Narrow it down with: "
          f"vs catalog --category NAME")
    return 0


def _cmd_show(args) -> int:
    """What is known about one package: the catalogue, the rules, and
    where it is installed.

    The three answers a person actually wants before installing
    something, in one place -- and the conflict rule is the one the
    window would apply, not a guess.
    """
    name = args.package.strip()
    key = name.lower().replace("_", "-")
    catalog = [(c, n, d) for c, n, d in _catalog_rows()
               if n.lower().replace("_", "-") == key]

    from src.utils.constants import CONFLICT_RULES, CONFLICT_RULES_ALIASES
    rule_key = CONFLICT_RULES_ALIASES.get(key, key)
    rule = CONFLICT_RULES.get(rule_key)

    _config, vm = _managers()
    installed = []
    for info in vm.list_venvs_fast(skip_calc=True):
        try:
            for p in (_pip_manager_for(info).list_packages() or []):
                pname = (p.get("name") if isinstance(p, dict)
                         else getattr(p, "name", ""))
                if (pname or "").lower().replace("_", "-") == key:
                    ver = (p.get("version") if isinstance(p, dict)
                           else getattr(p, "version", "")) or ""
                    installed.append({"env": info.name, "version": ver})
                    break
        except Exception:
            continue

    if getattr(args, "json", False):
        return _print_json({
            "name": name,
            "catalog": [{"category": c, "description": d}
                        for c, _n, d in catalog],
            "rule": rule,
            "installed": installed,
        })

    print(name)
    if catalog:
        for category, _n, desc in catalog:
            print(f"  category     {category}")
            if desc:
                print(f"  description  {desc}")
    else:
        print("  (not in the VenvStudio catalogue)")
    if rule:
        print(f"  rule         {rule.get('category', '')}")
        for field in ("min_python", "max_python", "latest_python"):
            if rule.get(field):
                print(f"  {field:<12} {rule[field]}")
        if rule.get("blocked_envs"):
            print(f"  blocked in   {', '.join(rule['blocked_envs'])}")
        if rule.get("alternative"):
            print(f"  instead use  {rule['alternative']}")
        if rule.get("note"):
            print(f"  note         {rule['note']}")
    if installed:
        print("  installed in")
        for row in installed:
            print(f"      {row['env']:<20}{row['version']}")
    else:
        print("  installed in (none of your environments)")
    return 0
