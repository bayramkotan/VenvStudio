"""
learn_page content data — VenvStudio Learn categories/topics.

Auto-split from learn_page.py. This is pure data (no logic); the UI
classes in learn_page.py import LEARN_CATEGORIES from here.
"""

from src.utils import links  # B278: the addresses, written once

LEARN_CATEGORIES = [
    # ═══════════════════════════════════════════════════════════════════════════
    # Quick Start
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "quickstart",
        "icon": "⚡",
        "title": "Quick Start",
        "desc": "Get up and running with VenvStudio in minutes",
        "color": "#f9e2af",
        "topics": [
            {
                "title": "What is a Virtual Environment?",
                "body": (
                    "A **virtual environment** is an isolated Python installation. "
                    "Each project gets its own packages — no conflicts, no mess.\n\n"
                    "Think of it like a *separate room* for each project:\n"
                    "• Room A has `numpy 1.x` for a legacy project\n"
                    "• Room B has `numpy 2.x` for a new project\n"
                    "Both coexist peacefully."
                ),
                "diagram": (
                    "  System Python (your OS)\n"
                    "  │\n"
                    "  ├── 📁 projectA/venv/   ← numpy 1.26, pandas 2.0\n"
                    "  │                         (isolated sandbox)\n"
                    "  │\n"
                    "  ├── 📁 projectB/venv/   ← numpy 2.1, polars 0.20\n"
                    "  │                         (independent sandbox)\n"
                    "  │\n"
                    "  └── 📁 projectC/venv/   ← tensorflow 2.15\n"
                    "                            (no conflicts with A or B)"
                ),
                "tip": (
                    "Use **one virtual environment per project**. Never install "
                    "packages globally with `sudo pip` — that can break system Python."
                ),
                "snippet": "# Create a new environment\npython -m venv myproject\n\n# Activate it (Linux/macOS)\nsource myproject/bin/activate\n\n# Activate it (Windows)\nmyproject\\Scripts\\activate\n\n# Install a package\npip install numpy\n\n# Deactivate\ndeactivate",
                "links": [
                    ("📖 Python Docs", "https://docs.python.org/3/library/venv.html"),
                    ("▶ YouTube", "https://www.youtube.com/results?search_query=python+virtual+environment"),
                ],
            },
            {
                "title": "pip & PyPI Basics",
                "body": (
                    "**pip** is Python's package manager. "
                    "**PyPI** (Python Package Index) hosts **500,000+** packages you can install instantly.\n\n"
                    "Common workflow:\n"
                    "1. Find a package on PyPI (or Google it)\n"
                    "2. Run `pip install packagename`\n"
                    "3. `import packagename` in your Python code"
                ),
                "note": (
                    "pip comes **pre-installed** with Python 3.4+. "
                    "You don't need to install it separately."
                ),
                "snippet": "# Install a package\npip install requests\n\n# Install specific version\npip install requests==2.31.0\n\n# Install from requirements.txt\npip install -r requirements.txt\n\n# List installed packages\npip list\n\n# Show package info\npip show requests\n\n# Uninstall\npip uninstall requests\n\n# Search PyPI at https://pypi.org",
                "links": [
                    ("🌐 PyPI", links.PYPI_HOME),
                    ("📖 pip Docs", "https://pip.pypa.io/en/stable/"),
                ],
            },
            {
                "title": "requirements.txt & Dependency Pinning",
                "body": (
                    "A `requirements.txt` file lists all packages your project needs. "
                    "**Share it with teammates** so everyone has the same setup.\n\n"
                    "**Version operators** let you control update flexibility:"
                ),
                "table": {
                    "headers": ["Operator", "Example", "Meaning"],
                    "rows": [
                        ["`==`",   "`numpy==1.26.0`",  "Exact version only — safest for prod"],
                        ["`>=`",   "`numpy>=1.26`",    "At least this version or newer"],
                        ["`~=`",   "`numpy~=1.26.0`",  "Compatible release (same major.minor)"],
                        ["`!=`",   "`numpy!=1.26.1`",  "Any version except this one"],
                        ["`<`",    "`numpy<2.0`",      "Strictly less than"],
                        ["(none)", "`numpy`",          "Latest — **not recommended** for prod"],
                    ],
                },
                "warning": (
                    "Never commit a `requirements.txt` from a **dirty env** (one with leftover "
                    "experimental packages). Use `pip-tools` or `uv pip compile` for clean lockfiles "
                    "with proper dependency resolution."
                ),
                "snippet": "# Generate requirements.txt from current env\npip freeze > requirements.txt\n\n# Install from requirements.txt\npip install -r requirements.txt\n\n# Example requirements.txt:\nnumpy==1.26.0\npandas>=2.0.0\nrequests~=2.31.0\nflask\n\n# Reproducible install with hashes (supply chain safety)\npip install --require-hashes -r requirements.txt",
                "links": [
                    ("📖 pip freeze", "https://pip.pypa.io/en/stable/cli/pip_freeze/"),
                    ("🔒 pip-tools", "https://github.com/jazzband/pip-tools"),
                ],
            },
            {
                "title": "Python Project Layout",
                "body": (
                    "A clean folder structure saves you headaches later. "
                    "This is the de-facto standard for modern Python packages."
                ),
                "snippet": "myproject/\n├── src/\n│   └── myproject/\n│       ├── __init__.py\n│       ├── core.py\n│       └── cli.py\n├── tests/\n│   └── test_core.py\n├── pyproject.toml      # project metadata + deps\n├── README.md\n├── LICENSE\n├── .gitignore\n└── requirements.txt    # or use pyproject deps\n\n# Install in editable mode for development\npip install -e .",
                "links": [
                    ("📖 packaging.python.org", "https://packaging.python.org/en/latest/tutorials/packaging-projects/"),
                ],
            },
            {
                "title": "Virtual Environments — venv vs uv vs conda",
                "body": (
                    "There are three main ways to create virtual environments in Python. venv is built-in and reliable. uv is 10-100x faster and handles packages too. conda manages non-Python dependencies as well (C libraries, CUDA). For most projects venv or uv is the right choice."
                ),
                "tip": "Quick comparison:\n  venv    built-in, no install needed\n          python -m venv .venv\n\n  uv      fastest, modern, replaces pip+venv\n          uv venv && uv pip install X\n\n  conda   for scientific/ML with C dependencies\n          conda create -n myenv python=3.12",
                "links": [("🌐 venv docs", "https://docs.python.org/3/library/venv.html"), ("🌐 uv docs", "https://docs.astral.sh/uv/"), ("🌐 conda docs", "https://docs.conda.io")],
            },
            {
                "title": "VenvStudio CLI — Manage Environments from the Terminal",
                "body": (
                    "VenvStudio isn't just a GUI — the core actions work headless too, "
                    "handy over SSH, in scripts, or when you just want one quick thing "
                    "done. Installing with pip gives you two names for the same tool: "
                    "**`vs`** to type and **`venvstudio`** to read — use whichever you "
                    "like. Every subcommand also works in **any environment type** "
                    "(venv, uv, poetry, conda, hatch, pdm, pixi) — VenvStudio detects "
                    "the environment's real type automatically and runs the matching "
                    "backend (`pip`, `uv pip`, etc.) underneath, so you never have to "
                    "remember which tool a given environment actually uses."
                ),
                "diagram": (
                    "  vs create ml -t uv        →  creates a uv-backed env\n"
                    "  vs create api -t poetry   →  creates a poetry-backed env\n"
                    "  vs create sci -t conda    →  creates a conda-backed env\n"
                    "         │\n"
                    "         ▼\n"
                    "  vs install <env> numpy    →  same command, ANY env type —\n"
                    "                                VenvStudio picks pip/uv/conda\n"
                    "                                for you automatically"
                ),
                "tip": (
                    "`vs preset install <name> <env>` installs an entire curated "
                    "bundle (see Presets in the app) with one command — no need to "
                    "type out every package by hand. Preset names can be typed as a "
                    "slug (lowercase, hyphens) or a fragment of the real name — "
                    "`vs preset list` shows both."
                ),
                "snippet": (
                    "# ── Environments ──────────────────────────────────────\n"
                    "vs list                                # show every environment\n"
                    "vs create ml                            # plain venv (default)\n"
                    "vs create ml -t uv                      # uv-backed env\n"
                    "vs create api -t poetry                 # poetry-backed env\n"
                    "vs create sci -t conda --python 3.12    # conda env, pinned Python\n"
                    "vs create web -t hatch                  # hatch-backed env\n"
                    "vs create proj -t pdm                   # pdm-backed env\n"
                    "vs create fast -t pixi                  # pixi-backed env\n"
                    "vs create ml2 --python /usr/bin/python3.12   # custom interpreter\n"
                    "vs delete ml                            # asks for confirmation first\n"
                    "vs delete ml -y                         # skip the confirmation\n"
                    "\n"
                    "# ── Packages (works the same in any of the env types above) ──\n"
                    "vs packages ml                          # list installed packages\n"
                    "vs install ml numpy pandas               # install packages\n"
                    "vs install ml \"numpy==1.26\"              # pin an exact version\n"
                    "vs uninstall ml pandas                  # remove a package\n"
                    "\n"
                    "# ── Presets — install/remove a whole curated bundle at once ──\n"
                    "vs preset list                          # show every preset + packages\n"
                    "vs preset install data-science-starter ml   # numpy+pandas+matplotlib+...\n"
                    "vs preset install llm-app-starter ml        # openai+langchain+chromadb+...\n"
                    "vs preset remove data-science-starter ml    # uninstall that preset's packages\n"
                    "\n"
                    "# ── Misc ──────────────────────────────────────────────\n"
                    "vs version                              # show VenvStudio's version\n"
                    "vs --help                                # full command reference\n"
                    "vs --create NAME                        # --<command> also works"
                ),
                "links": [("🌐 README — CLI reference", links.GITHUB_README_QUICKSTART)],
            },
            {
                "title": "pyproject.toml — Modern Project Config",
                "body": (
                    "pyproject.toml is the single config file for modern Python projects. It replaces setup.py, setup.cfg, and requirements.txt in one clean file. It defines project name, version, dependencies, build system, and tool settings (ruff, mypy, pytest)."
                ),
                "snippet": "[project]\nname = \"myapp\"\nversion = \"0.1.0\"\nrequires-python = \">=3.11\"\ndependencies = [\n    \"requests>=2.31\",\n    \"pandas>=2.0\",\n]\n\n[project.optional-dependencies]\ndev = [\"pytest\", \"ruff\", \"mypy\"]\n\n[tool.ruff]\nline-length = 88\n\n[tool.pytest.ini_options]\ntestpaths = [\"tests\"]",
                "links": [("📖 PEP 518", "https://peps.python.org/pep-0518/"), ("📖 pypa.io guide", "https://packaging.python.org/en/latest/guides/writing-pyproject-toml/")],
            },
            {
                "title": "Debugging Python — pdb & breakpoint()",
                "body": (
                    "Python has a built-in debugger. Add `breakpoint()` anywhere in your code — execution stops there and you get an interactive console. Inspect variables, step through code line by line, and find bugs fast. No IDE required."
                ),
                "tip": "pdb commands:\n  n        next line\n  s        step into function\n  c        continue to next breakpoint\n  p x      print variable x\n  pp x     pretty-print x\n  l        list surrounding code\n  q        quit debugger\n\nIn Python 3.7+: just add breakpoint() anywhere",
                "snippet": "def calculate(data):\n    total = 0\n    for item in data:\n        breakpoint()  # execution pauses here\n        total += item['value']\n    return total\n\n# Run normally: python script.py\n# Debugger opens automatically at breakpoint()",
                "links": [("📖 pdb docs", "https://docs.python.org/3/library/pdb.html")],
            },
            {
                "title": "Git Basics for Python Projects",
                "body": (
                    "Every Python project should be version-controlled with Git. A good .gitignore keeps __pycache__, .venv, and .env out of your repository. Commit often with clear messages — git history is your undo button."
                ),
                "tip": "Essential .gitignore entries:\n  __pycache__/\n  *.pyc\n  .venv/\n  .env\n  *.egg-info/\n  dist/\n  .pytest_cache/\n\nUseful git commands:\n  git init && git add . && git commit -m 'init'\n  git log --oneline\n  git diff HEAD~1\n  git stash / git stash pop",
                "links": [("🌐 git-scm.com", "https://git-scm.com/doc"), ("🌐 gitignore.io", "https://www.toptal.com/developers/gitignore")],
            },
        ],
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # Python Temelleri
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "python_basics",
        "icon": "🐍",
        "title": "Python Basics",
        "desc": "Variables, types, control flow, functions, classes — the fundamentals",
        "color": "#a6e3a1",
        "topics": [
            {
                "title": "Variables & Data Types",
                "body": (
                    "Python has **dynamic typing**: the type of a variable is determined at runtime. "
                    "You don't declare types — just assign.\n\n"
                    "Every built-in type is either **mutable** (can change in place) or **immutable** "
                    "(creates a new object on change). This distinction matters for performance and correctness."
                ),
                "table": {
                    "headers": ["Type", "Category", "Example", "Mutable?"],
                    "rows": [
                        ["`int`",   "Number",     "`42`, `10**100`",             "— (immutable)"],
                        ["`float`", "Number",     "`3.14`, `1.5e-10`",           "— (immutable)"],
                        ["`str`",   "Text",       "`\"hello\"`, `f'{name}'`",     "— (immutable)"],
                        ["`bool`",  "Boolean",    "`True`, `False`",             "— (immutable)"],
                        ["`tuple`", "Sequence",   "`(1, 2, 3)`",                  "— (immutable)"],
                        ["`list`",  "Sequence",   "`[1, 2, 3]`",                  "✓ mutable"],
                        ["`dict`",  "Mapping",    "`{'a': 1}`",                   "✓ mutable"],
                        ["`set`",   "Collection", "`{1, 2, 3}`",                  "✓ mutable"],
                        ["`None`",  "Singleton",  "`None`",                       "— (immutable)"],
                    ],
                },
                "diagram": (
                    "  a = [1, 2, 3]        ← list at memory address 0x100\n"
                    "  b = a                ← b points to the SAME list\n"
                    "  a.append(4)          ← mutates the shared list\n"
                    "  print(b)             ← [1, 2, 3, 4]  ← both see the change!\n"
                    "\n"
                    "  x = 10               ← int at 0x200\n"
                    "  y = x                ← y points to 0x200 too\n"
                    "  x = x + 1            ← x points to a NEW int 0x204\n"
                    "  print(y)             ← 10  ← y unchanged (int is immutable)"
                ),
                "snippet": "# Numbers\nx = 42\npi = 3.14159\nbig = 10 ** 100  # unbounded ints\n\n# Strings\nname = \"Ada\"\nmsg = f\"Hello, {name}!\"    # f-string\nmulti = \"\"\"multi\nline\"\"\"\n\n# Collections\nfruits = [\"apple\", \"banana\"]       # list — mutable\ncoords = (3, 4)                     # tuple — immutable\nperson = {\"name\": \"Ada\", \"age\": 36} # dict\nunique = {1, 2, 3, 2}               # set → {1, 2, 3}\n\n# Type check\nprint(type(x))           # <class 'int'>\nprint(isinstance(x, int)) # True",
                "tip": (
                    "Use **f-strings** for all string formatting — they're faster and more readable "
                    "than `%` or `.format()`."
                ),
                "warning": (
                    "When you pass a mutable object (list, dict) to a function, the function can "
                    "**modify the original**. Pass a copy with `list(x)` or `dict(x)` if you don't want that."
                ),
                "links": [
                    ("📖 Python Docs", "https://docs.python.org/3/tutorial/introduction.html"),
                    ("📖 Data Types", "https://docs.python.org/3/library/stdtypes.html"),
                ],
            },
            {
                "title": "Control Flow: if / for / while",
                "body": (
                    "Python uses **indentation** (4 spaces by convention) instead of braces "
                    "to delimit blocks. No semicolons needed at line ends."
                ),
                "snippet": "# if / elif / else\nage = 18\nif age < 13:\n    tier = \"child\"\nelif age < 20:\n    tier = \"teen\"\nelse:\n    tier = \"adult\"\n\n# for with range\nfor i in range(5):       # 0, 1, 2, 3, 4\n    print(i)\n\n# for over a collection\nfor fruit in [\"apple\", \"banana\"]:\n    print(fruit)\n\n# enumerate — index + value\nfor idx, fruit in enumerate([\"a\", \"b\"]):\n    print(idx, fruit)\n\n# while\nn = 10\nwhile n > 0:\n    n -= 1\n\n# match (Python 3.10+)\nmatch status:\n    case 200: print(\"OK\")\n    case 404: print(\"Not Found\")\n    case _:   print(\"Unknown\")",
                "note": (
                    "Use `for item in iterable:` instead of C-style `for i in range(len(items))`. "
                    "It's idiomatic and avoids off-by-one errors."
                ),
                "table": {
                    "headers": ["Statement", "When to use", "Example"],
                    "rows": [
                        ["`if/elif/else`", "Branching on conditions",   "Role lookup, validation"],
                        ["`for x in ...`", "Iterate over known items",  "List, dict, file lines"],
                        ["`while`",        "Loop until condition false","Game loop, retry logic"],
                        ["`match/case`",   "Pattern match (3.10+)",     "Parsing, state machines"],
                        ["`break`",        "Exit loop early",           "Found target in search"],
                        ["`continue`",     "Skip to next iteration",    "Filter bad rows in loop"],
                        ["`else` on loop", "Runs if loop didn't break", "Flag 'not found' case"],
                    ],
                },
                "tip": (
                    "Python loops have an **unusual `else` clause** that runs when the loop "
                    "completes without `break`. Perfect for search patterns: "
                    "`for x in items: if match: break; else: print('not found')`."
                ),
                "links": [
                    ("📖 Control Flow", "https://docs.python.org/3/tutorial/controlflow.html"),
                    ("📖 match statement", "https://peps.python.org/pep-0636/"),
                ],
            },
            {
                "title": "Functions & Arguments",
                "body": (
                    "Functions are **first-class objects** — you can pass them around, return them, "
                    "store them in variables. Arguments support **defaults**, `*args`, `**kwargs`."
                ),
                "table": {
                    "headers": ["Argument kind", "Syntax", "Example call"],
                    "rows": [
                        ["Positional",       "`def f(a, b):`",            "`f(1, 2)`"],
                        ["Default",          "`def f(a, b=10):`",         "`f(1)` → b=10"],
                        ["Keyword-only",     "`def f(*, a, b):`",         "`f(a=1, b=2)`"],
                        ["Positional-only",  "`def f(a, b, /):`",         "`f(1, 2)` (can't use names)"],
                        ["Variadic args",    "`def f(*nums):`",           "`f(1, 2, 3)` → nums=(1,2,3)"],
                        ["Variadic kwargs",  "`def f(**opts):`",          "`f(a=1)` → opts={'a':1}"],
                        ["Type-hinted",      "`def f(x: int) -> str:`",   "Static check with mypy"],
                    ],
                },
                "snippet": "# Basic function\ndef greet(name: str) -> str:\n    return f\"Hello, {name}!\"\n\n# Default arguments\ndef greet(name: str = \"world\") -> str:\n    return f\"Hello, {name}!\"\n\n# Keyword args\nprint(greet(name=\"Ada\"))\n\n# Variable arguments\ndef sum_all(*numbers):\n    return sum(numbers)\nsum_all(1, 2, 3, 4)  # 10\n\n# Keyword variadic\ndef make_dict(**kwargs):\n    return kwargs\nmake_dict(a=1, b=2)  # {'a': 1, 'b': 2}\n\n# Lambda (anonymous)\nsquare = lambda x: x ** 2\n\n# Type hints (recommended)\ndef add(a: int, b: int) -> int:\n    return a + b",
                "warning": (
                    "**Never use mutable default arguments** like `def foo(items=[])`. "
                    "The default is created ONCE and reused across calls. Use `None` and `items = []` inside."
                ),
                "note": (
                    "Functions can be **nested** (closures capture outer variables) and returned "
                    "as values — the foundation for decorators, callbacks, and functional patterns."
                ),
                "links": [
                    ("📖 Functions", "https://docs.python.org/3/tutorial/controlflow.html#defining-functions"),
                    ("📖 PEP 570", "https://peps.python.org/pep-0570/"),
                ],
            },
            {
                "title": "Classes & Objects (OOP)",
                "body": (
                    "Python supports **object-oriented programming** with classes. `self` refers to "
                    "the instance; `cls` refers to the class. Constructor is `__init__`."
                ),
                "diagram": (
                    "       ┌────────────────┐\n"
                    "       │    Animal      │  ← base class\n"
                    "       │  kingdom       │    class variable (shared)\n"
                    "       │  __init__      │    constructor\n"
                    "       │  speak()       │    method\n"
                    "       └───────┬────────┘\n"
                    "               │ inherits from\n"
                    "       ┌───────┴────────┐\n"
                    "       │                │\n"
                    "  ┌─────┴────┐   ┌──────┴─────┐\n"
                    "  │   Dog    │   │   Cat      │   ← subclasses override speak()\n"
                    "  │ speak()  │   │  speak()   │\n"
                    "  └──────────┘   └────────────┘"
                ),
                "snippet": "class Animal:\n    \"\"\"Base class for animals.\"\"\"\n\n    # Class variable (shared)\n    kingdom = \"Animalia\"\n\n    def __init__(self, name: str, age: int):\n        # Instance variables\n        self.name = name\n        self.age = age\n\n    def speak(self) -> str:\n        return \"...\"\n\n    def __repr__(self) -> str:\n        return f\"{type(self).__name__}({self.name!r}, {self.age})\"\n\n\nclass Dog(Animal):\n    def speak(self) -> str:\n        return \"Woof!\"\n\n\nclass Cat(Animal):\n    def speak(self) -> str:\n        return \"Meow!\"\n\n\nrex = Dog(\"Rex\", 5)\nprint(rex)              # Dog('Rex', 5)\nprint(rex.speak())       # Woof!\nprint(isinstance(rex, Animal))  # True",
                "table": {
                    "headers": ["Dunder method", "Triggered by", "Purpose"],
                    "rows": [
                        ["`__init__`",  "`Obj(...)` construction", "Initialize instance"],
                        ["`__repr__`",  "`repr(obj)`, debug print", "Unambiguous dev repr"],
                        ["`__str__`",   "`str(obj)`, `print(obj)`", "User-friendly text"],
                        ["`__eq__`",    "`a == b`",                  "Equality comparison"],
                        ["`__hash__`",  "`hash(obj)`, set/dict keys", "Hashability"],
                        ["`__len__`",   "`len(obj)`",                "Length/count"],
                        ["`__iter__`",  "`for x in obj`",            "Iteration protocol"],
                        ["`__call__`",  "`obj()`",                   "Make instance callable"],
                        ["`__enter__` / `__exit__`", "`with obj:`",  "Context manager"],
                    ],
                },
                "tip": (
                    "Use `@dataclass` for data-heavy classes — auto-generates `__init__`, "
                    "`__repr__`, `__eq__` for you. See next topic."
                ),
                "links": [
                    ("📖 Classes", "https://docs.python.org/3/tutorial/classes.html"),
                    ("📖 Data model", "https://docs.python.org/3/reference/datamodel.html"),
                ],
            },
            {
                "title": "Dataclasses",
                "body": (
                    "`@dataclass` decorator auto-generates boilerplate for **data-carrier** classes. "
                    "Much cleaner than writing `__init__`, `__repr__`, `__eq__` manually.\n\n"
                    "Available since Python 3.7 (`dataclasses` module) — no external dependencies needed."
                ),
                "table": {
                    "headers": ["Decorator arg", "What it does", "When to use"],
                    "rows": [
                        ["`frozen=True`",       "Immutable — no attribute changes after init", "Dict keys, set members, value objects"],
                        ["`order=True`",        "Auto `<`, `<=`, `>`, `>=` from field order",  "Sortable records"],
                        ["`slots=True`",        "Use `__slots__` — faster, less memory (3.10+)", "Many instances"],
                        ["`kw_only=True`",      "All fields keyword-only (3.10+)",             "Avoid positional confusion"],
                        ["`eq=False`",          "Don't generate `__eq__`",                     "Use reference equality"],
                    ],
                },
                "snippet": "from dataclasses import dataclass, field\nfrom typing import List\n\n@dataclass\nclass Point:\n    x: float\n    y: float\n    label: str = \"origin\"\n\np = Point(1.0, 2.0)\nprint(p)  # Point(x=1.0, y=2.0, label='origin')\n\n# Mutable defaults need field(default_factory=...)\n@dataclass\nclass Config:\n    name: str\n    tags: List[str] = field(default_factory=list)\n\n# Frozen (immutable) dataclass\n@dataclass(frozen=True)\nclass Coord:\n    x: int\n    y: int\n\n# Can now use as dict key / in set\npoints = {Coord(0, 0), Coord(1, 1)}",
                "tip": (
                    "For **validation** + serialization, use **Pydantic** instead — stricter type checks, "
                    "JSON/dict conversion, and FastAPI integration. Dataclasses stay in stdlib for simple cases."
                ),
                "warning": (
                    "For mutable default values (`list`, `dict`, `set`), use `field(default_factory=list)` — "
                    "**not** `= []`. Direct mutable defaults raise ValueError in dataclasses."
                ),
                "packages": ["pydantic"],
                "links": [
                    ("📖 dataclasses", "https://docs.python.org/3/library/dataclasses.html"),
                    ("🔥 Pydantic", "https://docs.pydantic.dev/"),
                ],
            },
            {
                "title": "Exception Handling",
                "body": (
                    "Use `try`/`except`/`else`/`finally` to handle errors gracefully. "
                    "Python has a rich exception hierarchy — **catch specifically**, not broadly."
                ),
                "diagram": (
                    "  BaseException\n"
                    "  ├── SystemExit         ← sys.exit()\n"
                    "  ├── KeyboardInterrupt  ← Ctrl+C\n"
                    "  └── Exception          ← catch-all for regular errors\n"
                    "      ├── ArithmeticError\n"
                    "      │   ├── ZeroDivisionError\n"
                    "      │   └── OverflowError\n"
                    "      ├── LookupError\n"
                    "      │   ├── IndexError    ← list[99] out of range\n"
                    "      │   └── KeyError      ← dict['nope'] not found\n"
                    "      ├── OSError           ← file, socket, permission errors\n"
                    "      ├── TypeError         ← wrong type used\n"
                    "      ├── ValueError        ← right type, wrong value\n"
                    "      └── ...many more"
                ),
                "snippet": "# Basic try/except\ntry:\n    result = 10 / 0\nexcept ZeroDivisionError as e:\n    print(f\"Math error: {e}\")\n\n# Multiple exceptions\ntry:\n    data = json.loads(user_input)\nexcept (json.JSONDecodeError, TypeError) as e:\n    print(f\"Bad input: {e}\")\n\n# finally always runs\ntry:\n    f = open(\"data.txt\")\n    data = f.read()\nfinally:\n    f.close()\n\n# Better: context manager\nwith open(\"data.txt\") as f:\n    data = f.read()\n# auto-closed, even on exception\n\n# Custom exception\nclass ValidationError(Exception):\n    pass\n\nraise ValidationError(\"Invalid email format\")",
                "warning": (
                    "**Never use bare `except:`** — it catches `KeyboardInterrupt` and `SystemExit`, "
                    "hiding real bugs. Always specify the exception type, or use `except Exception:` "
                    "for a catch-all that still lets Ctrl+C work."
                ),
                "tip": (
                    "Use `except ... as e:` and `logging.exception(e)` to capture full tracebacks — "
                    "never silently swallow exceptions in production code."
                ),
                "links": [
                    ("📖 Errors", "https://docs.python.org/3/tutorial/errors.html"),
                    ("📖 Exception hierarchy", "https://docs.python.org/3/library/exceptions.html"),
                ],
            },
            {
                "title": "List / Dict / Set Comprehensions",
                "body": (
                    "Comprehensions are **concise, readable** ways to transform collections. "
                    "Much faster than equivalent `for` loops (runs at C speed internally)."
                ),
                "table": {
                    "headers": ["Type", "Syntax", "Returns"],
                    "rows": [
                        ["List",      "`[expr for x in iter]`",           "`list`"],
                        ["Dict",      "`{k: v for x in iter}`",            "`dict`"],
                        ["Set",       "`{expr for x in iter}`",            "`set`"],
                        ["Generator", "`(expr for x in iter)`",            "`generator` (lazy)"],
                        ["Filtered",  "`[expr for x in iter if cond]`",    "filtered collection"],
                        ["Nested",    "`[[expr for y in a] for x in b]`",  "2D list (etc.)"],
                    ],
                },
                "snippet": "# List comprehension\nsquares = [x ** 2 for x in range(10)]\n# [0, 1, 4, 9, 16, 25, 36, 49, 64, 81]\n\n# With filter\nevens = [x for x in range(20) if x % 2 == 0]\n\n# Nested\nmatrix = [[i * j for j in range(5)] for i in range(5)]\n\n# Dict comprehension\nsquared = {x: x ** 2 for x in range(5)}\n# {0: 0, 1: 1, 2: 4, 3: 9, 4: 16}\n\n# Set comprehension\nunique_lens = {len(word) for word in [\"hi\", \"bye\", \"yo\"]}\n# {2, 3}\n\n# Generator expression (lazy, memory-efficient)\ntotal = sum(x ** 2 for x in range(1_000_000))",
                "tip": (
                    "Prefer **generator expressions** `(x for x in ...)` over list comprehensions "
                    "when you just iterate once — saves memory for large data."
                ),
                "warning": (
                    "**Don't nest more than 2 comprehensions** — readability drops fast. "
                    "Use a regular `for` loop with descriptive variable names instead."
                ),
                "links": [
                    ("📖 Comprehensions", "https://docs.python.org/3/tutorial/datastructures.html#list-comprehensions"),
                    ("📖 PEP 274 (Dict)", "https://peps.python.org/pep-0274/"),
                ],
            },
            {
                "title": "Decorators",
                "body": (
                    "Decorators **wrap a function** to add behavior without modifying its code. "
                    "Syntax sugar for `func = decorator(func)`.\n\n"
                    "Common uses: **logging, timing, caching, authentication, retry logic, rate limiting.**"
                ),
                "diagram": (
                    "  @timer                       ┌────────────────────┐\n"
                    "  def slow():       ═══>       │  wrapper(*args)    │\n"
                    "      time.sleep(1)             │   start = now()   │\n"
                    "                                │   result = slow()  │  ← original function\n"
                    "  # equivalent to:              │   log(now()-start) │\n"
                    "  slow = timer(slow)           │   return result   │\n"
                    "                                └────────────────────┘"
                ),
                "snippet": "import functools\nimport time\n\ndef timer(func):\n    @functools.wraps(func)\n    def wrapper(*args, **kwargs):\n        start = time.perf_counter()\n        result = func(*args, **kwargs)\n        elapsed = time.perf_counter() - start\n        print(f\"{func.__name__}: {elapsed:.3f}s\")\n        return result\n    return wrapper\n\n@timer\ndef slow():\n    time.sleep(1)\n    return 42\n\nslow()  # slow: 1.001s → 42\n\n# Built-in @functools.lru_cache — memoization\n@functools.lru_cache(maxsize=128)\ndef fib(n: int) -> int:\n    if n < 2: return n\n    return fib(n-1) + fib(n-2)\n\nfib(100)  # instant (would be slow without cache)",
                "table": {
                    "headers": ["Decorator", "From", "What it does"],
                    "rows": [
                        ["`@property`",            "builtin",              "Method as attribute"],
                        ["`@staticmethod`",        "builtin",              "Method without `self`/`cls`"],
                        ["`@classmethod`",         "builtin",              "Method receiving `cls`"],
                        ["`@functools.lru_cache`", "`functools`",          "Memoize (cache results)"],
                        ["`@functools.wraps`",     "`functools`",          "Preserve name/docstring in wrappers"],
                        ["`@dataclass`",           "`dataclasses`",        "Auto-gen class boilerplate"],
                        ["`@contextmanager`",      "`contextlib`",         "Convert generator to context manager"],
                        ["`@pytest.fixture`",      "`pytest`",             "Provide test setup/teardown"],
                    ],
                },
                "tip": (
                    "Always use `@functools.wraps(func)` inside your wrapper — it preserves the "
                    "original function's name, docstring, and signature (critical for debugging and IDEs)."
                ),
                "links": [
                    ("📖 Decorators", "https://peps.python.org/pep-0318/"),
                    ("📖 functools", "https://docs.python.org/3/library/functools.html"),
                ],
            },
            {
                "title": "Generators & Iterators",
                "body": (
                    "Generators produce values **lazily** using `yield`. Iterating over a "
                    "generator doesn't load all values into memory — perfect for **huge datasets, "
                    "infinite sequences, and streaming pipelines**."
                ),
                "snippet": "# Generator function\ndef count_up_to(n):\n    i = 0\n    while i < n:\n        yield i\n        i += 1\n\nfor x in count_up_to(5):\n    print(x)  # 0, 1, 2, 3, 4\n\n# Read a huge log file line-by-line (O(1) memory)\ndef read_log(path):\n    with open(path) as f:\n        for line in f:\n            if \"ERROR\" in line:\n                yield line\n\n# Consume\nerrors = list(read_log(\"app.log\"))\n\n# Infinite generator\ndef fibonacci():\n    a, b = 0, 1\n    while True:\n        yield a\n        a, b = b, a + b\n\nimport itertools\nfirst_10 = list(itertools.islice(fibonacci(), 10))",
                "table": {
                    "headers": ["itertools function", "What it does", "Example"],
                    "rows": [
                        ["`chain(*iterables)`",    "Link iterables end-to-end", "`chain([1,2], [3,4])` → 1,2,3,4"],
                        ["`islice(it, stop)`",     "Slice any iterable lazily", "First 10 of infinite seq"],
                        ["`groupby(it, key)`",     "Group consecutive items",   "`groupby(sorted_data, key)`"],
                        ["`product(*iters)`",      "Cartesian product",         "All combinations"],
                        ["`combinations(it, r)`",  "All r-length picks",        "lottery numbers"],
                        ["`permutations(it, r)`",  "All orderings",             "anagrams"],
                        ["`takewhile(pred, it)`",  "Take until predicate False", "until first negative"],
                        ["`accumulate(it)`",       "Running sum/product",       "cumulative sums"],
                    ],
                },
                "tip": (
                    "Chain generators for **data pipelines**: "
                    "`squared = (x*x for x in read_log())` — each step streams, no intermediate lists."
                ),
                "warning": (
                    "Generators are **single-use** — once exhausted, they're empty. "
                    "Call the generator function again to get a fresh iterator, or use `itertools.tee()`."
                ),
                "links": [
                    ("📖 Generators", "https://docs.python.org/3/howto/functional.html#generators"),
                    ("📖 itertools", "https://docs.python.org/3/library/itertools.html"),
                ],
            },
            {
                "title": "Type Hints & typing",
                "body": (
                    "Type hints make code **self-documenting** and enable static checkers like **mypy** "
                    "to catch bugs before runtime. Hints have **zero runtime cost** — they're just annotations."
                ),
                "table": {
                    "headers": ["Old (3.8-)", "Modern (3.9+/3.10+)", "Meaning"],
                    "rows": [
                        ["`List[int]`",           "`list[int]`",            "List of ints (3.9+)"],
                        ["`Dict[str, int]`",      "`dict[str, int]`",       "str→int mapping (3.9+)"],
                        ["`Tuple[int, str]`",     "`tuple[int, str]`",      "Fixed-shape tuple (3.9+)"],
                        ["`Optional[int]`",       "`int | None`",           "Int or None (3.10+)"],
                        ["`Union[int, str]`",     "`int \\| str`",          "Int or str (3.10+)"],
                        ["`Callable[[int], str]`","`Callable[[int], str]`", "Function taking int, returning str"],
                        ["`TypeVar('T')`",        "`def f[T](x: T) -> T`",  "Generic (3.12+)"],
                    ],
                },
                "snippet": "from typing import List, Dict, Optional, Union, Callable, Tuple\nfrom pathlib import Path\n\n# Basic hints\ndef greet(name: str, times: int = 1) -> str:\n    return f\"Hello {name}\\n\" * times\n\n# Collections\ndef parse(nums: List[int]) -> Dict[str, int]:\n    return {\"sum\": sum(nums), \"count\": len(nums)}\n\n# Optional = Union[X, None]\ndef find_user(uid: int) -> Optional[dict]:\n    ...\n\n# Modern syntax (Python 3.10+)\ndef find_user(uid: int) -> dict | None:\n    ...\n\n# Callable\ndef apply(fn: Callable[[int], int], x: int) -> int:\n    return fn(x)\n\n# Tuple with fixed types\ndef min_max(nums: List[int]) -> Tuple[int, int]:\n    return min(nums), max(nums)",
                "tip": (
                    "Add `from __future__ import annotations` at the top of older Python files — "
                    "lets you use modern `list[int]` / `int | None` syntax everywhere, regardless of Python version."
                ),
                "note": (
                    "`mypy`, `pyright`, and `ruff` all check type hints. Use **strict mode** for new code "
                    "and gradually tighten as you gain confidence. IDEs (VS Code, PyCharm) use these for autocomplete."
                ),
                "packages": ["mypy"],
                "links": [
                    ("📖 typing", "https://docs.python.org/3/library/typing.html"),
                    ("🔍 mypy", "https://mypy.readthedocs.io/"),
                    ("🧪 pyright", "https://github.com/microsoft/pyright"),
                ],
            },
            {
                "title": "Modules & Packages",
                "body": (
                    "A **module** is a `.py` file. A **package** is a directory with `__init__.py` "
                    "(or PEP 420 namespace). Imports let you reuse code across files."
                ),
                "diagram": (
                    "  my_package/\n"
                    "  ├── __init__.py        ← marks directory as package\n"
                    "  ├── main.py\n"
                    "  ├── utils.py\n"
                    "  └── submodule/\n"
                    "      ├── __init__.py\n"
                    "      └── helpers.py\n"
                    "\n"
                    "  # From main.py:\n"
                    "  from .utils import clean\n"
                    "  from .submodule.helpers import fetch"
                ),
                "snippet": "# Import a module\nimport math\nprint(math.pi)\n\n# Import specific name\nfrom math import pi, sqrt\n\n# Alias\nimport numpy as np\n\n# Relative import (inside a package)\nfrom .utils import clean\nfrom ..common import config\n\n# Guarded main block\nif __name__ == \"__main__\":\n    # Only runs when file is executed directly,\n    # NOT when imported\n    main()",
                "table": {
                    "headers": ["Import form", "Example", "When to use"],
                    "rows": [
                        ["Module",          "`import math`",                "Few calls — `math.sqrt(x)` is explicit"],
                        ["Specific name",   "`from math import sqrt`",      "Many calls to same few names"],
                        ["Alias",           "`import numpy as np`",         "Standard community conventions (np, pd, plt)"],
                        ["All names",       "`from math import *`",         "❌ Avoid — pollutes namespace"],
                        ["Relative",        "`from .utils import clean`",   "Inside a package"],
                        ["Deferred",        "inside function body",         "Break circular imports, reduce startup time"],
                    ],
                },
                "note": (
                    "The `if __name__ == \"__main__\":` idiom lets a file work both as a "
                    "**standalone script** AND as an **importable module**. Essential for library code."
                ),
                "warning": (
                    "**Never use `from x import *`** in production code — it pollutes your namespace, "
                    "breaks IDE autocomplete, and makes `grep`ing for usage impossible."
                ),
                "links": [
                    ("📖 Modules", "https://docs.python.org/3/tutorial/modules.html"),
                    ("📖 PEP 328 relative imports", "https://peps.python.org/pep-0328/"),
                ],
            },
            {
                "title": "async / await (asyncio)",
                "body": (
                    "`async`/`await` enables **concurrent I/O** without threads. Perfect for network "
                    "requests, web servers, database queries — **anything that waits a lot**.\n\n"
                    "Async is about **concurrency**, not parallelism: one event loop juggles many "
                    "coroutines, switching between them whenever one awaits."
                ),
                "table": {
                    "headers": ["Workload", "Use async?", "Why"],
                    "rows": [
                        ["HTTP requests to many URLs",  "✅ Yes",             "Waiting on network — async excels"],
                        ["Read 1000s of files",         "⚠ Sometimes",       "Depends on OS — `aiofiles` can help"],
                        ["Database queries",             "✅ Yes",             "asyncpg/SQLAlchemy async — huge wins"],
                        ["Web server handlers",          "✅ Yes",             "FastAPI/Starlette scale to thousands"],
                        ["CPU-intensive math",           "❌ No",              "Use `multiprocessing` or `threading`"],
                        ["Simple scripts",               "❌ No",              "Overhead not worth it — stay sync"],
                    ],
                },
                "snippet": "import asyncio\nimport aiohttp  # pip install aiohttp\n\nasync def fetch(session, url):\n    async with session.get(url) as resp:\n        return await resp.text()\n\nasync def main():\n    async with aiohttp.ClientSession() as session:\n        urls = [\n            \"https://python.org\",\n            \"https://pypi.org\",\n            \"https://github.com\",\n        ]\n        # Concurrent fetches\n        results = await asyncio.gather(\n            *(fetch(session, u) for u in urls)\n        )\n        for url, html in zip(urls, results):\n            print(f\"{url}: {len(html)} bytes\")\n\nasyncio.run(main())",
                "tip": (
                    "Use `asyncio.gather()` to run coroutines **concurrently**. "
                    "Awaiting one-by-one runs sequentially — defeats the point."
                ),
                "warning": (
                    "**Never mix blocking calls** (`requests.get`, `time.sleep`) inside async code — "
                    "they freeze the event loop. Use `aiohttp`/`httpx`, `asyncio.sleep` etc."
                ),
                "packages": ["aiohttp", "httpx"],
                "links": [
                    ("📖 asyncio", "https://docs.python.org/3/library/asyncio.html"),
                    ("🚀 httpx", "https://www.python-httpx.org/"),
                ],
            },
        ],
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # İstatistik & Matematik (Data Science Foundations)
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "stats_math",
        "icon": "📐",
        "title": "Statistics & Math",
        "desc": "Probability, distributions, linear algebra, calculus — DS foundations",
        "color": "#fab387",
        "topics": [
            {
                "title": "Descriptive Statistics",
                "body": (
                    "Summarize data with **central tendency** (mean, median, mode) and "
                    "**dispersion** (variance, std deviation, IQR). These are the building "
                    "blocks of all data analysis."
                ),
                "snippet": "import numpy as np\nimport statistics\n\ndata = [23, 45, 67, 12, 89, 34, 56, 78, 90, 11]\n\n# Central tendency\nmean   = np.mean(data)      # 50.5\nmedian = np.median(data)    # 50.5\nmode   = statistics.mode([1,2,2,3,4])  # 2\n\n# Dispersion\nvariance = np.var(data, ddof=1)   # sample variance\nstd      = np.std(data, ddof=1)   # sample std\niqr      = np.percentile(data, 75) - np.percentile(data, 25)\n\n# Quartiles\nq1, q2, q3 = np.percentile(data, [25, 50, 75])\n\n# Full summary\nimport pandas as pd\npd.Series(data).describe()\n# count, mean, std, min, 25%, 50%, 75%, max",
                "table": {
                    "headers": ["Metric", "When to use", "Robust to outliers?"],
                    "rows": [
                        ["Mean",      "Symmetric data",             "❌ No"],
                        ["Median",    "Skewed data, outliers",       "✅ Yes"],
                        ["Mode",      "Categorical, most-frequent",  "✅ Yes"],
                        ["Std dev",   "Symmetric data",             "❌ No"],
                        ["IQR",       "Skewed data, outliers",       "✅ Yes"],
                    ],
                },
                "packages": ["numpy", "pandas"],
                "links": [
                    ("📖 NumPy stats", "https://numpy.org/doc/stable/reference/routines.statistics.html"),
                ],
            },
            {
                "title": "Probability Distributions",
                "body": (
                    "Distributions model how data is spread. **Normal** (Gaussian), **Poisson**, "
                    "**Binomial**, **Exponential** cover most real-world cases. Use `scipy.stats`."
                ),
                "snippet": "from scipy import stats\nimport numpy as np\nimport matplotlib.pyplot as plt\n\n# Normal distribution: N(μ=0, σ=1)\nx = np.linspace(-4, 4, 200)\npdf = stats.norm.pdf(x, loc=0, scale=1)\n\nplt.plot(x, pdf)\nplt.title(\"Standard Normal PDF\")\nplt.xlabel(\"z\")\nplt.ylabel(\"density\")\nplt.show()\n\n# Sample from distributions\nnormal_samples  = stats.norm.rvs(loc=10, scale=2, size=1000)\nuniform_samples = stats.uniform.rvs(0, 1, size=1000)\npoisson_samples = stats.poisson.rvs(mu=5, size=1000)\n\n# Probability (P(X <= x))\nstats.norm.cdf(1.96)    # 0.975 (two-tailed critical value)\n\n# Inverse CDF (quantile function)\nstats.norm.ppf(0.95)    # 1.645",
                "table": {
                    "headers": ["Distribution", "Models", "Parameters"],
                    "rows": [
                        ["Normal",      "Heights, IQ scores, measurement error", "μ (mean), σ (std)"],
                        ["Binomial",    "# successes in N trials",                "n, p"],
                        ["Poisson",     "Count of events per interval",           "λ (rate)"],
                        ["Exponential", "Time between events",                    "λ (rate)"],
                        ["Uniform",     "Equal probability in [a, b]",            "a, b"],
                        ["Beta",        "Probabilities, proportions",             "α, β"],
                    ],
                },
                "packages": ["scipy", "matplotlib"],
                "links": [
                    ("📖 scipy.stats", "https://docs.scipy.org/doc/scipy/reference/stats.html"),
                ],
            },
            {
                "title": "Hypothesis Testing",
                "body": (
                    "Hypothesis tests answer: **\"is this effect real or just chance?\"** "
                    "Standard flow:\n"
                    "1. Null hypothesis `H₀` (no effect)\n"
                    "2. Alternative `H₁` (effect exists)\n"
                    "3. Compute test statistic\n"
                    "4. Get p-value — if `p < α` (usually 0.05), reject `H₀`"
                ),
                "snippet": "from scipy import stats\nimport numpy as np\n\n# ── t-test: are two group means different? ──\ngroup_a = np.random.normal(100, 15, 50)  # IQ test group A\ngroup_b = np.random.normal(105, 15, 50)  # group B\n\nt_stat, p_value = stats.ttest_ind(group_a, group_b)\nprint(f\"t = {t_stat:.3f}, p = {p_value:.4f}\")\nif p_value < 0.05:\n    print(\"Groups are significantly different\")\n\n# ── Chi-squared: categorical independence ──\nobserved = [[50, 30], [20, 60]]  # e.g. gender × preference\nchi2, p, dof, expected = stats.chi2_contingency(observed)\n\n# ── ANOVA: compare 3+ group means ──\nf_stat, p = stats.f_oneway(group_a, group_b, group_c)\n\n# ── Shapiro-Wilk: is data normal? ──\nstat, p = stats.shapiro(group_a)  # p > 0.05 → normal",
                "warning": (
                    "`p < 0.05` does **not** mean a result is practically important. "
                    "With huge samples, trivial effects get tiny p-values. Always report "
                    "**effect size** (Cohen's d, η²) alongside p-values."
                ),
                "packages": ["scipy"],
                "links": [
                    ("📖 scipy.stats tests", "https://docs.scipy.org/doc/scipy/reference/stats.html#statistical-tests"),
                ],
            },
            {
                "title": "Linear Algebra with NumPy",
                "body": (
                    "ML, graphics, simulations — all built on matrices and vectors. "
                    "`numpy.linalg` gives you the essentials."
                ),
                "snippet": "import numpy as np\n\n# Vectors and matrices\nv = np.array([1, 2, 3])\nM = np.array([[1, 2], [3, 4]])\n\n# Basic ops\nM.T                  # transpose\nM @ M                # matrix multiply (Python 3.5+ @ operator)\nnp.linalg.inv(M)     # inverse\nnp.linalg.det(M)     # determinant → -2.0\nnp.trace(M)          # trace → 5\n\n# Dot product\nnp.dot(v, v)         # 14\nv @ v                # same — 14\n\n# Eigenvalues / eigenvectors\neigvals, eigvecs = np.linalg.eig(M)\n\n# Solve Ax = b\nA = np.array([[1, 2], [3, 4]])\nb = np.array([5, 11])\nx = np.linalg.solve(A, b)   # [-1. , 3.]\n\n# SVD — foundation of PCA, recommenders\nU, s, Vt = np.linalg.svd(M)\n\n# Norms\nnp.linalg.norm(v)        # L2 norm\nnp.linalg.norm(v, ord=1) # L1 norm",
                "tip": (
                    "NumPy broadcasts scalars and compatible shapes — no explicit loops needed. "
                    "**Avoid Python for-loops over NumPy arrays** — they're 100× slower."
                ),
                "packages": ["numpy"],
                "links": [
                    ("📖 numpy.linalg", "https://numpy.org/doc/stable/reference/routines.linalg.html"),
                ],
            },
            {
                "title": "Calculus with SymPy",
                "body": (
                    "**SymPy** does symbolic math — exact derivatives, integrals, limits. "
                    "Unlike NumPy (numeric), SymPy returns formulas."
                ),
                "snippet": "import sympy as sp\n\n# Symbols\nx, y = sp.symbols('x y')\n\n# Define a function\nf = x**3 - 2*x**2 + x - 1\n\n# Derivative\nf_prime = sp.diff(f, x)\n# 3x² - 4x + 1\n\n# Integral\nF = sp.integrate(f, x)\n# x⁴/4 - 2x³/3 + x²/2 - x\n\n# Definite integral\nsp.integrate(f, (x, 0, 2))    # -2/3\n\n# Limit\nsp.limit(sp.sin(x)/x, x, 0)   # 1\n\n# Solve equations\nsp.solve(f, x)                # roots of x³-2x²+x-1=0\nsp.solve([x + y - 5, x - y - 1], [x, y])  # {x: 3, y: 2}\n\n# Taylor series\nsp.series(sp.cos(x), x, 0, 6)\n# 1 - x²/2 + x⁴/24 + O(x⁶)\n\n# Pretty print\nsp.pprint(f_prime)",
                "packages": ["sympy"],
                "links": [
                    ("📖 SymPy", "https://docs.sympy.org/"),
                ],
            },
            {
                "title": "Bayes' Theorem & Bayesian Thinking",
                "body": (
                    "Bayes' theorem updates beliefs with evidence:\n\n"
                    "**P(A|B) = P(B|A) × P(A) / P(B)**\n\n"
                    "Read as: *posterior ∝ likelihood × prior*. Core to spam filters, "
                    "medical diagnosis, A/B testing, and Bayesian ML."
                ),
                "snippet": "# Example: disease test problem\n# Disease has 1% prevalence\n# Test: 95% sensitivity, 90% specificity\n# You test positive. What's the probability you have it?\n\nprior            = 0.01        # P(disease)\nsensitivity      = 0.95        # P(positive | disease)\nfalse_positive   = 0.10        # P(positive | no disease)\n\n# Total probability of positive test\np_positive = (\n    sensitivity * prior\n    + false_positive * (1 - prior)\n)\n\n# Bayes' theorem\nposterior = sensitivity * prior / p_positive\nprint(f\"P(disease | positive) = {posterior:.1%}\")\n# Result: ~8.8%, not 95% — counterintuitive!\n\n# Library: pymc for Bayesian modeling\n# pip install pymc\nimport pymc as pm\nwith pm.Model():\n    p = pm.Beta('p', alpha=1, beta=1)  # uniform prior\n    obs = pm.Binomial('obs', n=100, p=p, observed=60)\n    trace = pm.sample(1000)",
                "note": (
                    "The 'disease test paradox': even with a 95% accurate test, testing positive "
                    "for a rare disease often means you probably DON'T have it. Always consider the prior."
                ),
                "packages": ["pymc"],
                "links": [
                    ("📖 PyMC", "https://www.pymc.io/"),
                    ("📺 3Blue1Brown", "https://www.youtube.com/watch?v=HZGCoVF3YvM"),
                ],
            },
            {
                "title": "Linear Regression (OLS)",
                "body": (
                    "**Linear regression** fits `y = β₀ + β₁x + ε` to data. Foundation of "
                    "predictive modeling and econometrics. Three ways in Python:"
                ),
                "snippet": "import numpy as np\nimport pandas as pd\n\n# ── Option 1: NumPy from scratch ──\nx = np.array([1, 2, 3, 4, 5])\ny = np.array([2.1, 3.9, 6.1, 8.0, 10.2])\n\nslope, intercept = np.polyfit(x, y, deg=1)\nprint(f\"y = {slope:.2f}x + {intercept:.2f}\")\n\n# ── Option 2: scikit-learn ──\nfrom sklearn.linear_model import LinearRegression\nX = x.reshape(-1, 1)\nmodel = LinearRegression().fit(X, y)\nprint(f\"slope={model.coef_[0]:.3f}, intercept={model.intercept_:.3f}\")\nprint(f\"R² = {model.score(X, y):.4f}\")\n\n# ── Option 3: statsmodels (best for inference) ──\nimport statsmodels.api as sm\nX_sm = sm.add_constant(x)   # add intercept column\nresult = sm.OLS(y, X_sm).fit()\nprint(result.summary())     # full stats, p-values, CIs",
                "tip": (
                    "Use **statsmodels** when you need p-values, confidence intervals, and "
                    "diagnostics. Use **sklearn** when you need prediction in an ML pipeline."
                ),
                "packages": ["scikit-learn", "statsmodels"],
                "links": [
                    ("📖 statsmodels", "https://www.statsmodels.org/"),
                    ("📖 sklearn linear", "https://scikit-learn.org/stable/modules/linear_model.html"),
                ],
            },
            {
                "title": "PCA — Principal Component Analysis",
                "body": (
                    "PCA reduces high-dimensional data to a few components that capture the most "
                    "variance. Used for **visualization, compression, denoising**."
                ),
                "snippet": "import numpy as np\nfrom sklearn.decomposition import PCA\nfrom sklearn.datasets import load_iris\nimport matplotlib.pyplot as plt\n\n# Iris: 4D → 2D\niris = load_iris()\nX, y = iris.data, iris.target\n\npca = PCA(n_components=2)\nX_2d = pca.fit_transform(X)\n\nprint(f\"Explained variance: {pca.explained_variance_ratio_}\")\n# e.g. [0.729, 0.229] — first 2 components cover 95.8%\n\n# Plot\nfor cls in range(3):\n    mask = y == cls\n    plt.scatter(X_2d[mask, 0], X_2d[mask, 1],\n                label=iris.target_names[cls])\nplt.xlabel('PC1')\nplt.ylabel('PC2')\nplt.legend()\nplt.show()\n\n# Key: components are orthogonal, ordered by variance\nprint(pca.components_)   # 2×4 matrix of loadings",
                "warning": (
                    "**Always standardize** features before PCA if they have different units "
                    "(age in years vs. income in $). Use `StandardScaler` first."
                ),
                "packages": ["scikit-learn", "matplotlib"],
                "links": [
                    ("📖 sklearn PCA", "https://scikit-learn.org/stable/modules/generated/sklearn.decomposition.PCA.html"),
                ],
            },
            {
                "title": "Monte Carlo Simulation",
                "body": (
                    "**Monte Carlo** estimates results via random sampling. Powerful for integrals, "
                    "risk analysis, physics simulations, option pricing, game AI."
                ),
                "snippet": "import numpy as np\n\n# ── Estimate π using random points in a unit square ──\nN = 1_000_000\nx = np.random.uniform(-1, 1, N)\ny = np.random.uniform(-1, 1, N)\n\ninside_circle = (x**2 + y**2) <= 1\npi_est = 4 * inside_circle.mean()\nprint(f\"π ≈ {pi_est:.5f}\")   # ~3.14159\n\n# ── Option pricing (Black-Scholes via MC) ──\nS0 = 100     # spot price\nK  = 105     # strike\nT  = 1       # years\nr  = 0.05    # risk-free rate\nsigma = 0.2  # volatility\n\nN = 100_000\nZ = np.random.standard_normal(N)\nST = S0 * np.exp((r - 0.5 * sigma**2) * T + sigma * np.sqrt(T) * Z)\npayoff = np.maximum(ST - K, 0)\ncall_price = np.exp(-r * T) * payoff.mean()\nprint(f\"Call option price ≈ ${call_price:.2f}\")\n\n# ── Confidence interval of the estimate ──\nstd_err = payoff.std() / np.sqrt(N)\nprint(f\"95% CI: ±{1.96 * std_err:.3f}\")",
                "tip": (
                    "Monte Carlo error decreases as `1/√N`. To halve the error, you need **4×** more samples. "
                    "Use **variance reduction** (antithetic variates, control variates) for faster convergence."
                ),
                "packages": ["numpy"],
                "links": [
                    ("📖 NumPy random", "https://numpy.org/doc/stable/reference/random/index.html"),
                ],
            },
            {
                "title": "Optimization (scipy.optimize)",
                "body": (
                    "Find minimum/maximum of a function — critical for ML (loss), "
                    "engineering (design), operations (cost)."
                ),
                "snippet": "from scipy import optimize\nimport numpy as np\n\n# ── Minimize a scalar function ──\ndef f(x):\n    return (x - 2)**2 + 3\n\nresult = optimize.minimize(f, x0=0)\nprint(result.x)    # [2.] — minimum at x=2\nprint(result.fun)  # 3.0 — min value\n\n# ── Multivariate: Rosenbrock banana function ──\ndef rosenbrock(x):\n    return sum(100 * (x[1:] - x[:-1]**2)**2 + (1 - x[:-1])**2)\n\nres = optimize.minimize(rosenbrock, x0=[0, 0, 0],\n                         method='Nelder-Mead')\nprint(res.x)     # [1., 1., 1.]\n\n# ── Find a root (where f(x)=0) ──\nroot = optimize.brentq(lambda x: x**2 - 2, 0, 2)\nprint(root)      # √2 ≈ 1.41421\n\n# ── Curve fitting ──\ndef model(x, a, b):\n    return a * np.exp(-b * x)\n\nxdata = np.linspace(0, 4, 50)\nydata = 2.5 * np.exp(-0.8 * xdata) + 0.2 * np.random.randn(50)\nparams, _ = optimize.curve_fit(model, xdata, ydata)\nprint(f\"Fitted: a={params[0]:.3f}, b={params[1]:.3f}\")",
                "packages": ["scipy"],
                "links": [
                    ("📖 scipy.optimize", "https://docs.scipy.org/doc/scipy/reference/optimize.html"),
                ],
            },
        ],
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # Scientific Computing
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "scientific",
        "icon": "🔬",
        "title": "Scientific Computing",
        "desc": "NumPy, SciPy, SymPy — the foundation of Python science",
        "color": "#89dceb",
        "topics": [
            {
                "title": "NumPy — Fast N-Dimensional Arrays",
                "body": (
                    "NumPy is the bedrock of scientific Python. Vectorized operations "
                    "run at C speed — no Python loops needed."
                ),
                "snippet": "import numpy as np\n\n# Create arrays\na = np.array([1, 2, 3, 4, 5])\nb = np.linspace(0, 2*np.pi, 100)\ngrid = np.meshgrid(np.arange(5), np.arange(5))\n\n# Vectorized ops (no loops!)\ny = np.sin(b) * np.exp(-b/5)\n\n# Linear algebra\nA = np.random.randn(3, 3)\neigvals, eigvecs = np.linalg.eig(A)\nprint(f\"Eigenvalues: {eigvals}\")\n\n# Broadcasting\nrow = np.array([1, 2, 3])\ncol = np.array([[10], [20], [30]])\nmatrix = row + col  # 3x3 matrix",
                "packages": ["numpy"],
                "links": [
                    ("🌐 numpy.org", "https://numpy.org"),
                    ("📖 NumPy Docs", "https://numpy.org/doc/stable/"),
                ],
            },
            {
                "title": "SciPy — Scientific Algorithms",
                "body": (
                    "SciPy builds on NumPy with optimization, integration, interpolation, "
                    "signal processing, sparse matrices, and much more."
                ),
                "snippet": "from scipy import integrate, optimize, signal\nimport numpy as np\n\n# Numerical integration\nresult, error = integrate.quad(lambda x: np.exp(-x**2), 0, np.inf)\nprint(f\"∫ e^(-x²) dx = {result:.6f}\")  # sqrt(pi)/2\n\n# Root finding\nroot = optimize.brentq(lambda x: x**3 - 2*x - 5, 1, 3)\nprint(f\"Root of x³-2x-5: {root:.6f}\")\n\n# ODE: simple harmonic oscillator\ndef oscillator(t, y, omega=1.0):\n    return [y[1], -omega**2 * y[0]]\n\nt = np.linspace(0, 10, 100)\nsol = integrate.solve_ivp(oscillator, [0, 10], [1, 0], t_eval=t)",
                "packages": ["scipy", "numpy"],
                "links": [
                    ("🌐 scipy.org", "https://scipy.org"),
                    ("📖 SciPy Docs", "https://docs.scipy.org/doc/scipy/"),
                ],
            },
            {
                "title": "SymPy — Symbolic Mathematics",
                "body": (
                    "Do algebra and calculus symbolically, like Mathematica. "
                    "Great for physics derivations, equation solving, and code generation."
                ),
                "snippet": "import sympy as sp\n\n# Define symbols\nx, y, t = sp.symbols('x y t')\n\n# Differentiate\nf = sp.sin(x) * sp.exp(-x**2)\nprint(sp.diff(f, x))\n\n# Integrate symbolically\nprint(sp.integrate(sp.cos(x)**2, x))\n\n# Solve equations\nsolutions = sp.solve(x**2 - 2*x - 3, x)\nprint(solutions)  # [-1, 3]\n\n# Taylor series\nseries = sp.series(sp.exp(x), x, 0, 6)\nprint(series)\n\n# LaTeX output (for papers/reports)\nprint(sp.latex(sp.integrate(sp.sin(x)/x, x)))",
                "packages": ["sympy"],
                "links": [
                    ("🌐 sympy.org", "https://sympy.org"),
                ],
            },
            {
                "title": "JAX — Autodiff + GPU/TPU",
                "body": (
                    "NumPy-compatible API with automatic differentiation and "
                    "JIT compilation to GPU/TPU. A favorite for modern ML research."
                ),
                "snippet": "import jax\nimport jax.numpy as jnp\nfrom jax import grad, jit, vmap\n\n# Automatic differentiation\ndef loss(w, x, y):\n    return jnp.mean((jnp.dot(x, w) - y) ** 2)\n\ngrad_loss = grad(loss)\n\n# JIT compile\n@jit\ndef update(w, x, y, lr=0.01):\n    return w - lr * grad_loss(w, x, y)\n\n# Vectorized mapping (no loops)\nbatched_fn = vmap(lambda x: jnp.sin(x) ** 2)\nresult = batched_fn(jnp.linspace(0, jnp.pi, 100))",
                "packages": ["jax", "jaxlib"],
                "links": [
                    ("🌐 jax.readthedocs.io", "https://jax.readthedocs.io"),
                ],
            },
            {
                "title": "Numba — JIT Compilation for Python",
                "body": (
                    "Numba compiles Python functions to machine code at runtime using LLVM. Add the `@jit` decorator and slow loops become as fast as C. No C extension writing required. Supports NumPy arrays natively."
                ),
                "tip": "@nb.jit(nopython=True)   compile to native code\n@nb.jit(parallel=True)   auto-parallelize loops\n@nb.cuda.jit             run on GPU\n\nBest for: numerical loops, array math\nNot for: string manipulation, I/O, pandas",
                "snippet": "import numba as nb\nimport numpy as np\nimport time\n\n@nb.jit(nopython=True)\ndef sum_squares_fast(arr):\n    total = 0.0\n    for x in arr:\n        total += x * x\n    return total\n\narr = np.random.randn(10_000_000)\n\n# Pure Python: ~3s, Numba: ~0.03s\nt0 = time.time()\nresult = sum_squares_fast(arr)  # first call compiles\nresult = sum_squares_fast(arr)  # second call: fast\nprint(f'Result: {result:.2f}, Time: {time.time()-t0:.3f}s')",
                "packages": ["numba"],
                "links": [("🌐 numba.pydata.org", "https://numba.pydata.org")],
            },
            {
                "title": "Xarray — Labeled N-Dimensional Arrays",
                "body": (
                    "Xarray adds labels (coordinates and dimensions) to NumPy arrays. Instead of arr[0, 3, :] you write arr.sel(time='2020-01', lat=45.0). Essential for climate data, satellite imagery, and any multi-dimensional scientific dataset."
                ),
                "tip": "Xarray vs NumPy:\n  NumPy:  temp[0, 3, :]          cryptic indices\n  Xarray: ds.temp.sel(time='2020-01', lat=45)  clear!\n\nKey operations:\n  ds.sel(lat=slice(30, 60))   range selection\n  ds.mean(dim='time')         reduce along axis\n  ds.resample(time='1Y')      time resampling\n  ds.to_dataframe()           convert to pandas",
                "packages": ["xarray", "numpy"],
                "links": [("🌐 xarray.dev", "https://docs.xarray.dev")],
            },
            {
                "title": "NetworkX — Graph & Network Analysis",
                "body": (
                    "NetworkX creates and analyzes graphs: social networks, dependency trees, road maps, molecule structures. Compute shortest paths, centrality, clustering, and community detection. Visualize with matplotlib."
                ),
                "snippet": "import networkx as nx\nimport matplotlib.pyplot as plt\n\nG = nx.Graph()\nG.add_edges_from([\n    ('Alice', 'Bob'), ('Alice', 'Charlie'),\n    ('Bob', 'Diana'), ('Charlie', 'Diana'),\n    ('Diana', 'Eve'),\n])\n\nprint('Nodes:', G.number_of_nodes())\nprint('Edges:', G.number_of_edges())\nprint('Shortest path Alice->Eve:', nx.shortest_path(G, 'Alice', 'Eve'))\nprint('Centrality:', nx.betweenness_centrality(G))\n\nnx.draw(G, with_labels=True, node_color='lightblue',\n        node_size=1500, font_size=10)\nplt.show()",
                "packages": ["networkx", "matplotlib"],
                "links": [("🌐 networkx.org", "https://networkx.org")],
            },
            {
                "title": "Dask — Parallel Computing at Scale",
                "body": (
                    "Dask scales Python computations beyond single-machine RAM. It mirrors the pandas and NumPy APIs, so your existing code works with minimal changes. Dask splits large datasets into chunks and processes them in parallel."
                ),
                "tip": "Dask vs pandas:\n  import pandas as pd        ->  import dask.dataframe as dd\n  df = pd.read_csv(file)     ->  df = dd.read_csv('data/*.csv')\n  df.groupby('x').mean()     ->  same! (lazy)\n  # just add .compute()          df.groupby('x').mean().compute()\n\nWhen to use Dask:\n  - DataFrame doesn't fit in RAM\n  - Processing many files in parallel\n  - Scaling NumPy to clusters",
                "packages": ["dask"],
                "links": [("🌐 dask.org", "https://www.dask.org")],
            },
        ],
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # Physics & Simulations
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "physics",
        "icon": "🪐",
        "title": "Physics & Simulations",
        "desc": "N-body, oscillators, fluid dynamics, and more",
        "color": "#b4befe",
        "topics": [
            {
                "title": "Projectile Motion with Air Drag",
                "body": (
                    "Classical mechanics with a realistic twist. The drag force "
                    "makes the trajectory non-parabolic — solve numerically with SciPy."
                ),
                "snippet": "import numpy as np\nfrom scipy.integrate import solve_ivp\n\ndef projectile(t, state, k=0.05, g=9.81):\n    x, y, vx, vy = state\n    v = np.hypot(vx, vy)\n    # Quadratic drag: F = -k * v * velocity_vector\n    ax = -k * v * vx\n    ay = -k * v * vy - g\n    return [vx, vy, ax, ay]\n\n# Initial: 50 m/s at 45°\nv0 = 50.0\nangle = np.pi / 4\nstate0 = [0, 0, v0*np.cos(angle), v0*np.sin(angle)]\n\nsol = solve_ivp(\n    projectile, [0, 15], state0,\n    dense_output=True,\n    events=lambda t, s: s[1],  # stop when y=0\n    max_step=0.01,\n)\nprint(f\"Range: {sol.y[0, -1]:.1f} m, flight time: {sol.t[-1]:.2f} s\")",
                "packages": ["scipy", "numpy"],
                "links": [
                    ("📖 SciPy ODEs", "https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html"),
                ],
            },
            {
                "title": "N-Body Gravity Simulation",
                "body": (
                    "Newton's law of gravitation applied to multiple bodies. "
                    "Naive O(N²) algorithm — use Barnes-Hut for large N (DarkFlow-style)."
                ),
                "snippet": "import numpy as np\n\ndef nbody_step(positions, velocities, masses, dt, G=6.674e-11):\n    N = len(masses)\n    accelerations = np.zeros_like(positions)\n    for i in range(N):\n        for j in range(N):\n            if i == j:\n                continue\n            r = positions[j] - positions[i]\n            dist = np.linalg.norm(r) + 1e-10  # softening\n            accelerations[i] += G * masses[j] * r / dist**3\n    velocities += accelerations * dt\n    positions += velocities * dt\n    return positions, velocities\n\n# Earth–Moon system\nmasses = np.array([5.97e24, 7.35e22])\npos = np.array([[0, 0, 0], [3.84e8, 0, 0]], dtype=float)\nvel = np.array([[0, 0, 0], [0, 1022, 0]], dtype=float)  # Moon orbital v\n\nfor step in range(1000):\n    pos, vel = nbody_step(pos, vel, masses, dt=3600)  # 1 hour steps\nprint(f\"Moon position after ~42 days: {pos[1]} m\")",
                "packages": ["numpy"],
                "links": [
                    ("📖 Barnes-Hut", "https://en.wikipedia.org/wiki/Barnes%E2%80%93Hut_simulation"),
                ],
            },
            {
                "title": "Damped Harmonic Oscillator",
                "body": (
                    "The spring-mass-damper: d²x/dt² + 2ζω₀·dx/dt + ω₀²·x = 0\n\n"
                    "ζ < 1 → underdamped (oscillates)\n"
                    "ζ = 1 → critically damped (fastest return to equilibrium)\n"
                    "ζ > 1 → overdamped (slow approach, no oscillation)"
                ),
                "snippet": "import numpy as np\nfrom scipy.integrate import odeint\n\ndef oscillator(state, t, omega0=2*np.pi, zeta=0.1):\n    x, v = state\n    return [v, -2*zeta*omega0*v - omega0**2 * x]\n\nt = np.linspace(0, 10, 1000)\n\n# Compare three damping regimes\nfor zeta, label in [(0.1, 'Underdamped'), (1.0, 'Critical'), (2.0, 'Overdamped')]:\n    sol = odeint(oscillator, [1.0, 0.0], t, args=(2*np.pi, zeta))\n    print(f\"{label:15s} — x(t=5) = {sol[500, 0]:+.4f}\")",
                "packages": ["scipy", "numpy"],
                "links": [("📖 scipy.integrate", "https://docs.scipy.org/doc/scipy/reference/integrate.html")],
            },
            {
                "title": "Diagonal Lattice Theorem",
                "body": (
                    "Number of unique cells crossed by a line from (0,0) to (m,n) "
                    "on an integer grid equals f(m,n) = m + n − gcd(m,n).\n\n"
                    "Beautiful bridge between geometry and number theory."
                ),
                "snippet": "from math import gcd\n\ndef cells_crossed(m: int, n: int) -> int:\n    \"\"\"Diagonal Lattice Theorem: f(m, n) = m + n - gcd(m, n)\"\"\"\n    return m + n - gcd(m, n)\n\nfor m, n in [(3, 2), (4, 4), (12, 8), (100, 37)]:\n    print(f\"f({m:3d}, {n:3d}) = {cells_crossed(m, n):4d}\")\n\n# Verify empirically: count unique unit squares\ndef verify(m, n):\n    crossed = set()\n    for i in range(1000):\n        t = i / 1000\n        x, y = t * m, t * n\n        crossed.add((int(x), int(y)))\n    return len(crossed)",
                "links": [
                    ("🌐 bayramkotan.com", "https://bayramkotan.com"),
                ],
            },
            {
                "title": "Monte Carlo Integration",
                "body": (
                    "Estimate integrals by random sampling. Converges as O(1/√N) "
                    "regardless of dimension — the curse of dimensionality is lifted."
                ),
                "snippet": "import numpy as np\n\n# Estimate π by sampling points in unit square\ndef estimate_pi(n_samples=1_000_000):\n    pts = np.random.rand(n_samples, 2)\n    inside = np.sum(np.sum(pts**2, axis=1) <= 1.0)\n    return 4 * inside / n_samples\n\nprint(f\"π ≈ {estimate_pi():.5f} (true: {np.pi:.5f})\")\n\n# Integrate f(x,y) = sin(x) * cos(y) over [0, π]²\ndef mc_integral(f, bounds, n=100_000):\n    d = len(bounds)\n    samples = np.random.rand(n, d)\n    for i, (lo, hi) in enumerate(bounds):\n        samples[:, i] = samples[:, i] * (hi - lo) + lo\n    volume = np.prod([hi - lo for lo, hi in bounds])\n    return volume * np.mean([f(*s) for s in samples])\n\nresult = mc_integral(\n    lambda x, y: np.sin(x) * np.cos(y),\n    [(0, np.pi), (0, np.pi)]\n)\nprint(f\"Integral ≈ {result:.4f} (true: 0)\")",
                "packages": ["numpy"],
                "links": [("📖 Wikipedia — Monte Carlo", "https://en.wikipedia.org/wiki/Monte_Carlo_integration")],
            },
            {
                "title": "Ordinary Differential Equations with SciPy",
                "body": (
                    "Most physical systems are described by ODEs: springs, pendulums, population dynamics, chemical reactions. scipy.integrate.solve_ivp solves them numerically."
                ),
                "snippet": "import numpy as np\nimport matplotlib.pyplot as plt\nfrom scipy.integrate import solve_ivp\n\n# Damped pendulum: d2theta/dt2 = -b*dtheta/dt - (g/L)*sin(theta)\ndef pendulum(t, y, b=0.5, g=9.81, L=1.0):\n    theta, omega = y\n    return [omega, -b*omega - (g/L)*np.sin(theta)]\n\nsol = solve_ivp(pendulum, [0, 20], [np.pi/4, 0],\n                t_eval=np.linspace(0, 20, 1000), method='RK45')\n\nplt.plot(sol.t, np.degrees(sol.y[0]))\nplt.xlabel('Time (s)'); plt.ylabel('Angle (deg)')\nplt.title('Damped Pendulum')\nplt.show()",
                "packages": ["scipy", "matplotlib"],
                "links": [("📖 solve_ivp docs", "https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html")],
            },
            {
                "title": "Monte Carlo Methods",
                "body": (
                    "Monte Carlo uses random sampling to solve problems that are deterministic in principle. Estimate pi, compute integrals, price financial options, simulate physical systems. The more samples, the better the estimate."
                ),
                "snippet": "import numpy as np\nimport matplotlib.pyplot as plt\n\n# Estimate pi: throw random darts at a unit square\nnp.random.seed(42)\nsamples = [1000, 10000, 100000, 1000000]\n\nfor n in samples:\n    x = np.random.uniform(-1, 1, n)\n    y = np.random.uniform(-1, 1, n)\n    inside = (x**2 + y**2) <= 1\n    pi_est = 4 * inside.sum() / n\n    print(f'n={n:>8,}: pi ~ {pi_est:.6f} (error: {abs(pi_est - np.pi):.6f})')\n\n# Visualize last run\nfig, ax = plt.subplots(figsize=(6,6))\nax.scatter(x[:5000], y[:5000], c=inside[:5000], s=0.5, cmap='RdYlGn')\ncircle = plt.Circle((0,0), 1, fill=False, color='blue')\nax.add_patch(circle); ax.set_aspect('equal')\nplt.title(f'Monte Carlo pi estimation: {pi_est:.4f}')\nplt.show()",
                "packages": ["numpy", "matplotlib"],
                "links": [("📖 Wikipedia — Monte Carlo method", "https://en.wikipedia.org/wiki/Monte_Carlo_method")],
            },
            {
                "title": "Fourier Transform & Signal Analysis",
                "body": (
                    "The Fourier transform decomposes any signal into its frequency components. Essential for audio processing, image filtering, vibration analysis, and communications. NumPy's FFT is fast and easy to use."
                ),
                "snippet": "import numpy as np\nimport matplotlib.pyplot as plt\n\n# Composite signal: 5 Hz + 12 Hz + noise\nfs = 1000   # sample rate\nt = np.linspace(0, 1, fs)\nsignal = (2.0 * np.sin(2*np.pi*5*t) +\n          0.5 * np.sin(2*np.pi*12*t) +\n          np.random.normal(0, 0.3, fs))\n\n# FFT\nfreqs = np.fft.rfftfreq(len(t), 1/fs)\nspectrum = np.abs(np.fft.rfft(signal))\n\nfig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10,6))\nax1.plot(t[:200], signal[:200]); ax1.set_title('Time Domain')\nax2.plot(freqs[:100], spectrum[:100]); ax2.set_title('Frequency Domain')\nax2.axvline(5,  color='r', ls='--', label='5 Hz')\nax2.axvline(12, color='g', ls='--', label='12 Hz')\nax2.legend(); plt.tight_layout(); plt.show()",
                "packages": ["numpy", "matplotlib"],
                "links": [("📖 numpy.fft docs", "https://numpy.org/doc/stable/reference/routines.fft.html"), ("📖 scipy.signal", "https://docs.scipy.org/doc/scipy/reference/signal.html")],
            },
        ],
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # ML / Deep Learning
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "ml",
        "icon": "🤖",
        "title": "ML / Deep Learning",
        "desc": "Machine learning, neural networks, and AI tools",
        "color": "#cba6f7",
        "topics": [
            {
                "title": "scikit-learn — Classical ML",
                "body": (
                    "Classification, regression, clustering, and more — all with a consistent API. "
                    "The default choice for tabular data."
                ),
                "snippet": "from sklearn.datasets import load_iris\nfrom sklearn.model_selection import train_test_split, cross_val_score\nfrom sklearn.ensemble import RandomForestClassifier\nfrom sklearn.metrics import classification_report\n\n# Load data\nX, y = load_iris(return_X_y=True)\nX_train, X_test, y_train, y_test = train_test_split(\n    X, y, test_size=0.2, random_state=42\n)\n\n# Train\nmodel = RandomForestClassifier(n_estimators=100, random_state=42)\nmodel.fit(X_train, y_train)\n\n# Cross-validation (more robust than single split)\ncv_scores = cross_val_score(model, X, y, cv=5)\nprint(f\"CV accuracy: {cv_scores.mean():.3f} ± {cv_scores.std():.3f}\")\n\n# Full classification report\nprint(classification_report(y_test, model.predict(X_test)))",
                "packages": ["scikit-learn", "numpy", "pandas"],
                "links": [
                    ("🌐 scikit-learn.org", "https://scikit-learn.org"),
                    ("▶ YouTube", "https://www.youtube.com/results?search_query=scikit-learn+tutorial"),
                ],
            },
            {
                "title": "PyTorch — Deep Learning",
                "body": (
                    "The most popular deep learning framework. Dynamic graphs, "
                    "eager execution, GPU acceleration out of the box."
                ),
                "snippet": "import torch\nimport torch.nn as nn\nimport torch.nn.functional as F\n\n# Simple neural network\nclass Net(nn.Module):\n    def __init__(self):\n        super().__init__()\n        self.conv1 = nn.Conv2d(1, 32, 3)\n        self.conv2 = nn.Conv2d(32, 64, 3)\n        self.fc1 = nn.Linear(9216, 128)\n        self.fc2 = nn.Linear(128, 10)\n        self.dropout = nn.Dropout(0.25)\n\n    def forward(self, x):\n        x = F.relu(self.conv1(x))\n        x = F.max_pool2d(F.relu(self.conv2(x)), 2)\n        x = torch.flatten(x, 1)\n        x = F.relu(self.fc1(self.dropout(x)))\n        return self.fc2(x)\n\nmodel = Net()\nprint(model)\nprint(f\"Parameters: {sum(p.numel() for p in model.parameters()):,}\")\n\n# GPU if available\ndevice = torch.device('cuda' if torch.cuda.is_available() else 'cpu')\nmodel = model.to(device)\nprint(f\"Running on: {device}\")",
                "packages": ["torch", "torchvision"],
                "links": [
                    ("🌐 pytorch.org", "https://pytorch.org"),
                    ("📖 Tutorials", "https://pytorch.org/tutorials/"),
                ],
            },
            {
                "title": "Hugging Face Transformers",
                "body": (
                    "State-of-the-art NLP and beyond. Use pre-trained models for "
                    "sentiment analysis, translation, summarization, image classification — "
                    "all in 3 lines of code."
                ),
                "snippet": "from transformers import pipeline\n\n# Sentiment analysis\nclf = pipeline('sentiment-analysis')\nprint(clf('VenvStudio makes Python environments fun!'))\n\n# Text generation\ngen = pipeline('text-generation', model='gpt2')\nprint(gen('The future of Python is', max_length=30)[0]['generated_text'])\n\n# Translation\ntr = pipeline('translation_en_to_fr')\nprint(tr('Machine learning is amazing'))\n\n# Zero-shot classification (no training needed!)\nclf = pipeline('zero-shot-classification')\nresult = clf(\n    'I love physics simulations in Python',\n    candidate_labels=['science', 'cooking', 'sports']\n)\nprint(result['labels'][0])",
                "packages": ["transformers", "torch"],
                "links": [
                    ("🌐 huggingface.co", "https://huggingface.co"),
                ],
            },
            {
                "title": "LangChain + LLM Apps",
                "body": (
                    "Build apps powered by large language models. Chain prompts, "
                    "retrieve documents, query databases — all declaratively."
                ),
                "snippet": "# pip install langchain langchain-openai\n\nfrom langchain_openai import ChatOpenAI\nfrom langchain.prompts import ChatPromptTemplate\nfrom langchain.schema.output_parser import StrOutputParser\n\n# Simple chain\nprompt = ChatPromptTemplate.from_template(\n    'Explain {topic} like I am {age} years old.'\n)\nmodel = ChatOpenAI(model='gpt-4', temperature=0.7)\nparser = StrOutputParser()\n\nchain = prompt | model | parser\n\nresult = chain.invoke({'topic': 'quantum entanglement', 'age': 10})\nprint(result)",
                "packages": ["langchain", "langchain-openai"],
                "links": [
                    ("🌐 langchain.com", "https://www.langchain.com"),
                ],
            },
            {
                "title": "Scikit-learn — Classical ML",
                "body": (
                    "scikit-learn is the go-to library for classical machine learning. "
                    "Consistent API: fit/predict/score for every model. "
                    "Decision trees, SVMs, random forests, k-means, and more."
                ),
                "snippet": "from sklearn.datasets import load_iris\nfrom sklearn.model_selection import train_test_split\nfrom sklearn.ensemble import RandomForestClassifier\nfrom sklearn.metrics import classification_report, confusion_matrix\nimport numpy as np\n\n# Load built-in dataset\niris = load_iris()\nX, y = iris.data, iris.target\nX_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)\n\n# Train Random Forest\nrf = RandomForestClassifier(n_estimators=100, random_state=42)\nrf.fit(X_train, y_train)\n\n# Evaluate\ny_pred = rf.predict(X_test)\nprint(classification_report(y_test, y_pred, target_names=iris.target_names))\n\n# Feature importance\nfor name, imp in zip(iris.feature_names, rf.feature_importances_):\n    print(f'{name:25s}: {imp:.3f}')",
                "packages": ["scikit-learn"],
                "links": [("🌐 scikit-learn.org", "https://scikit-learn.org")],
            },
            {
                "title": "Neural Networks from Scratch",
                "body": (
                    "Build a 2-layer neural network with just NumPy. "
                    "Forward pass, backpropagation, gradient descent — "
                    "understanding these fundamentals makes framework docs click."
                ),
                "snippet": "import numpy as np\n\ndef sigmoid(z): return 1 / (1 + np.exp(-z))\ndef sigmoid_grad(a): return a * (1 - a)\n\nnp.random.seed(42)\n# XOR dataset\nX = np.array([[0,0],[0,1],[1,0],[1,1]], dtype=float)\ny = np.array([[0],[1],[1],[0]], dtype=float)\n\n# Weights\nW1 = np.random.randn(2, 4) * 0.5\nb1 = np.zeros((1, 4))\nW2 = np.random.randn(4, 1) * 0.5\nb2 = np.zeros((1, 1))\n\nlr = 0.5\nfor epoch in range(5000):\n    # Forward\n    z1 = X @ W1 + b1\n    a1 = sigmoid(z1)\n    z2 = a1 @ W2 + b2\n    a2 = sigmoid(z2)\n\n    # Loss (MSE)\n    loss = np.mean((a2 - y)**2)\n\n    # Backward\n    d2 = 2*(a2-y) * sigmoid_grad(a2)\n    d1 = (d2 @ W2.T) * sigmoid_grad(a1)\n    W2 -= lr * a1.T @ d2; b2 -= lr * d2.mean(0)\n    W1 -= lr * X.T  @ d1; b1 -= lr * d1.mean(0)\n\n    if epoch % 1000 == 0:\n        print(f'Epoch {epoch:5d}  loss={loss:.6f}')\n\nprint('\\nPredictions:', a2.round(2).T)",
                "packages": ["numpy"],
                "links": [("🎮 TensorFlow Playground — train one in the browser", "https://playground.tensorflow.org"), ("📖 3Blue1Brown — Neural Networks", "https://www.youtube.com/playlist?list=PLZHQObOWTQDNU6R1_67000Dx_ZCJB-3pi")],
            },
            {
                "title": "PyTorch — Tensors & Autograd",
                "body": (
                    "PyTorch is the most popular deep learning framework in research. "
                    "Dynamic computation graphs, intuitive debugging, and a rich ecosystem. "
                    "Autograd computes gradients automatically."
                ),
                "snippet": "import torch\nimport torch.nn as nn\n\n# Tensors\nx = torch.tensor([[1., 2.], [3., 4.]], requires_grad=True)\ny = (x ** 2).sum()\ny.backward()              # compute gradients\nprint('Gradient:', x.grad) # dy/dx = 2x\n\n# Simple linear regression with autograd\ntorch.manual_seed(0)\nX = torch.randn(100, 1)\ny = 3 * X + 2 + 0.1 * torch.randn(100, 1)\n\nmodel = nn.Linear(1, 1)\noptimizer = torch.optim.SGD(model.parameters(), lr=0.1)\nloss_fn = nn.MSELoss()\n\nfor epoch in range(200):\n    pred = model(X)\n    loss = loss_fn(pred, y)\n    optimizer.zero_grad()\n    loss.backward()\n    optimizer.step()\n\nw, b = model.weight.item(), model.bias.item()\nprint(f'Learned: y = {w:.3f}x + {b:.3f}  (true: 3x + 2)')",
                "packages": ["torch"],
                "links": [("🔍 Netron — inspect a saved model", "https://netron.app"), ("🌐 pytorch.org", "https://pytorch.org")],
            },
            {
                "title": "Data Preprocessing Pipeline",
                "body": (
                    "Raw data is messy. sklearn's Pipeline chains preprocessing steps "
                    "and a model into one object — preventing data leakage and simplifying "
                    "cross-validation."
                ),
                "snippet": "from sklearn.pipeline import Pipeline\nfrom sklearn.preprocessing import StandardScaler, OneHotEncoder\nfrom sklearn.compose import ColumnTransformer\nfrom sklearn.ensemble import GradientBoostingClassifier\nfrom sklearn.datasets import fetch_openml\nfrom sklearn.model_selection import cross_val_score\nimport numpy as np\n\n# Titanic dataset\n# data = fetch_openml('titanic', version=1, as_frame=True)\n# Simulate similar structure\nnp.random.seed(42)\nn = 500\nX_num = np.random.randn(n, 2)\nX_cat = np.random.choice(['A','B','C'], size=(n, 1))\nimport pandas as pd\nX = pd.DataFrame(np.hstack([X_num, X_cat]), columns=['age','fare','class'])\nX['age'] = X['age'].astype(float); X['fare'] = X['fare'].astype(float)\ny = (X['age'] + X['fare'] > 0).astype(int)\n\nnumeric = Pipeline([('scaler', StandardScaler())])\ncategorical = Pipeline([('ohe', OneHotEncoder(handle_unknown='ignore'))])\npreprocessor = ColumnTransformer([\n    ('num', numeric, ['age','fare']),\n    ('cat', categorical, ['class']),\n])\npipeline = Pipeline([('prep', preprocessor), ('clf', GradientBoostingClassifier())])\nscores = cross_val_score(pipeline, X, y, cv=5)\nprint(f'CV accuracy: {scores.mean():.3f} ± {scores.std():.3f}')",
                "packages": ["scikit-learn", "pandas"],
                "links": [("📖 sklearn Pipeline", "https://scikit-learn.org/stable/modules/generated/sklearn.pipeline.Pipeline.html")],
            },
            {
                "title": "Model Evaluation & Hyperparameter Tuning",
                "body": (
                    "Never trust a single train/test split. "
                    "k-Fold cross-validation and GridSearchCV/RandomizedSearchCV "
                    "find the best hyperparameters without overfitting to the test set."
                ),
                "snippet": "from sklearn.datasets import load_breast_cancer\nfrom sklearn.model_selection import GridSearchCV, StratifiedKFold\nfrom sklearn.svm import SVC\nfrom sklearn.preprocessing import StandardScaler\nfrom sklearn.pipeline import Pipeline\n\nX, y = load_breast_cancer(return_X_y=True)\n\npipe = Pipeline([\n    ('scaler', StandardScaler()),\n    ('svc', SVC(probability=True)),\n])\n\nparam_grid = {\n    'svc__C': [0.1, 1, 10],\n    'svc__gamma': ['scale', 'auto'],\n    'svc__kernel': ['rbf', 'linear'],\n}\n\ncv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)\ngrid = GridSearchCV(pipe, param_grid, cv=cv, scoring='roc_auc', n_jobs=-1, verbose=1)\ngrid.fit(X, y)\n\nprint(f'Best AUC: {grid.best_score_:.4f}')\nprint(f'Best params: {grid.best_params_}')",
                "packages": ["scikit-learn"],
                "links": [("📖 sklearn GridSearchCV", "https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GridSearchCV.html")],
            },
            {
                "title": "Model Serialization & Deployment",
                "body": (
                    "Trained models must be saved and served. "
                    "joblib for sklearn models, torch.save for PyTorch, "
                    "ONNX for cross-framework export. FastAPI makes a simple inference server."
                ),
                "snippet": "import joblib\nfrom sklearn.ensemble import RandomForestClassifier\nfrom sklearn.datasets import load_iris\nimport numpy as np\n\n# Train\nX, y = load_iris(return_X_y=True)\nmodel = RandomForestClassifier(n_estimators=50, random_state=42)\nmodel.fit(X, y)\n\n# Save\njoblib.dump(model, '/tmp/iris_rf.joblib')\nprint('Model saved.')\n\n# Load and predict\nloaded = joblib.load('/tmp/iris_rf.joblib')\nsample = np.array([[5.1, 3.5, 1.4, 0.2]])\nprob = loaded.predict_proba(sample)[0]\nnames = load_iris().target_names\nprint('Prediction probabilities:')\nfor name, p in zip(names, prob):\n    print(f'  {name}: {p:.3f}')\n\n# FastAPI serving example:\n# from fastapi import FastAPI\n# app = FastAPI()\n# @app.post('/predict')\n# def predict(features: list[float]):\n#     return {'class': names[loaded.predict([features])[0]]}'",
                "packages": ["scikit-learn", "joblib"],
                "links": [("🔍 Netron — open a .pt / .onnx file", "https://netron.app"), ("🌐 fastapi.tiangolo.com", "https://fastapi.tiangolo.com")],
            },
            {
                "title": "Linear & Logistic Regression",
                "body": (
                    "Linear regression predicts a continuous output as a weighted sum of inputs. Logistic regression extends this to binary classification via the sigmoid function. Both are trained with gradient descent. These are the mathematical foundation of all neural networks — a deep network is simply stacked logistic regression units with non-linearities."
                ),
                "diagram": "  Linear Regression\n  y_hat = w_1*x_1 + w_2*x_2 + ... + w_n*x_n + b  =  W^T x + b\n\n  Loss:     MSE  = (1/n) * sum( (y_hat - y)^2 )\n  Gradient: dL/dW = (2/n) * X^T * (y_hat - y)\n  Update:   W <- W - lr * dL/dW\n\n  ─────────────────────────────────────────────────────────\n\n  Logistic Regression  (Binary Classification)\n\n  z     = W^T x + b\n  p     = sigmoid(z) = 1 / (1 + e^{-z})\n  y_hat = 1  if p >= 0.5  else  0\n\n  Sigmoid curve:\n  1.0 |              _________\n  0.5 |           __/\n  0.0 |__________/\n       -6  -4  -2   0   2   4   6\n\n  Loss:  BCE = -[ y*log(p) + (1-y)*log(1-p) ]\n\n  Multiclass -> Softmax:\n  p_i = exp(z_i) / sum_j( exp(z_j) )    (sums to 1)",
                "tip": "Regularization:\n  L2 (Ridge):  loss += lambda * sum(w^2)   -> shrinks weights\n  L1 (Lasso):  loss += lambda * sum(|w|)   -> sparse weights\n  ElasticNet:  L1 + L2 combined\n\nsklearn parameters:\n  penalty='l2'      C=1.0 (inverse regularization strength)\n  solver='lbfgs'    for multiclass\n  max_iter=1000     increase if not converged",
                "snippet": "from sklearn.linear_model import LinearRegression, LogisticRegression\nfrom sklearn.datasets import make_classification\nfrom sklearn.model_selection import train_test_split\nfrom sklearn.preprocessing import StandardScaler\nfrom sklearn.metrics import classification_report\n\nX, y = make_classification(n_samples=1000, n_features=20, random_state=42)\nX_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2)\n\nscaler = StandardScaler()\nX_train = scaler.fit_transform(X_train)\nX_test  = scaler.transform(X_test)\n\nclf = LogisticRegression(C=1.0, max_iter=1000, penalty='l2')\nclf.fit(X_train, y_train)\nprint(classification_report(y_test, clf.predict(X_test)))\n\n# Coefficients — which features matter most?\nimport numpy as np\ntop = np.argsort(np.abs(clf.coef_[0]))[::-1][:5]\nprint('Top 5 features:', top)",
                "packages": ["scikit-learn"],
                "links": [("📖 sklearn LogisticRegression", "https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html"), ("📖 CS229 Lecture Notes", "https://cs229.stanford.edu/notes2022fall/main_notes.pdf")],
            },
            {
                "title": "SVM — Support Vector Machines",
                "body": (
                    "SVM finds the hyperplane that maximises the margin between classes. Only the points closest to the boundary — the support vectors — determine the hyperplane. The kernel trick implicitly maps data to higher (even infinite) dimensions, letting SVMs learn non-linear boundaries without ever computing in high-dimensional space. SVMs excel on small datasets and high-dimensional sparse data (text, genomics)."
                ),
                "diagram": "  SVM — Maximum Margin Classifier\n\n        o             x\n     o     o       x     x\n        o   [SV]  [SV]  x\n             |  MARGIN  |\n  ───────────┼──────────┼───────────\n           -w/||w||  HYPERPLANE  +w/||w||\n\n  Objective:   max  2/||w||   (maximise margin)\n  Subject to:  y_i (w^T x_i + b) >= 1   for all i\n\n  Soft margin (C parameter):\n  min  (1/2)||w||^2 + C * sum(xi_i)\n  C large -> small margin, fewer errors (overfit)\n  C small -> large margin, more errors (underfit)\n\n  Kernel Trick  K(x, z) = phi(x)^T phi(z):\n  Linear:  K(x,z) = x^T z\n  RBF:     K(x,z) = exp(-gamma ||x-z||^2)    <- most common\n  Poly:    K(x,z) = (gamma x^T z + r)^d\n  Sigmoid: K(x,z) = tanh(gamma x^T z + r)\n\n  RBF maps data to INFINITE-dimensional space!\n  gamma controls 'reach': low=far, high=close/overfit",
                "tip": "Tuning SVM:\n  Always StandardScaler first — SVM is not scale-invariant\n  Grid search: C in [0.01, 0.1, 1, 10, 100]\n              gamma in ['scale', 'auto', 0.001, 0.01]\n\nWhen to use SVM:\n  + Small/medium dataset (< 100k samples)\n  + High-dimensional: text, gene expression\n  + Clear margin of separation expected\n  - Slow on large datasets (O(n^2) to O(n^3))\n  - Probability calibration needed (use CalibratedClassifierCV)",
                "snippet": "from sklearn.svm import SVC\nfrom sklearn.pipeline import Pipeline\nfrom sklearn.preprocessing import StandardScaler\nfrom sklearn.model_selection import GridSearchCV\nfrom sklearn.datasets import make_moons\n\nX, y = make_moons(n_samples=500, noise=0.2, random_state=42)\n\npipe = Pipeline([\n    ('scaler', StandardScaler()),\n    ('svm',    SVC(kernel='rbf', probability=True))\n])\n\nparam_grid = {'svm__C': [0.1, 1, 10], 'svm__gamma': ['scale', 0.01, 0.1]}\ngs = GridSearchCV(pipe, param_grid, cv=5, scoring='accuracy', n_jobs=-1)\ngs.fit(X, y)\nprint('Best params:', gs.best_params_)\nprint('Best CV accuracy:', gs.best_score_)",
                "packages": ["scikit-learn"],
                "links": [("📖 sklearn SVM guide", "https://scikit-learn.org/stable/modules/svm.html"), ("📖 Visual SVM demo", "https://cs.stanford.edu/people/karpathy/svmjs/demo/")],
            },
            {
                "title": "Decision Tree & Random Forest",
                "body": (
                    "A Decision Tree partitions feature space with axis-aligned splits, choosing at each node the split that maximises information gain (or minimises Gini impurity). Random Forest is an ensemble of many decorrelated trees trained on bootstrap samples, each considering a random subset of features — averaging their predictions reduces variance dramatically."
                ),
                "diagram": "  Decision Tree — How splits work\n\n  Data: predict if patient has disease\n\n                   [Age > 50?]\n                   /          \\\n               YES              NO\n          [Glucose > 140?]    [BMI > 30?]\n           /       \\           /       \\\n        YES         NO       YES         NO\n      DISEASE     HEALTHY  DISEASE     HEALTHY\n\n  Split criteria:\n  Gini impurity:   G = 1 - sum(p_k^2)\n  Entropy:         H = -sum(p_k * log2(p_k))\n  Gain = G(parent) - weighted_avg(G(children))\n\n  ─────────────────────────────────────────\n\n  Random Forest = Bootstrap + Feature Subset\n\n  Dataset D\n  ┌──────────────────────────────────┐\n  │  Bootstrap  Bootstrap  Bootstrap  │\n  │  sample 1   sample 2   sample N  │\n  │     |           |          |     │\n  │  Tree 1      Tree 2     Tree N   │\n  │  (sqrt(F)    (sqrt(F)   features)│\n  └────────────────┬─────────────────┘\n                   │\n            Majority Vote\n           (or average prob)",
                "tip": "Random Forest hyperparameters:\n  n_estimators:   100-500 (more = better, diminishing returns)\n  max_depth:      None (fully grown) or 10-30\n  max_features:   'sqrt' for classification, 'log2' or 1/3 for regression\n  min_samples_leaf: 1-5 (higher = smoother, less overfit)\n\nFeature importance:\n  rf.feature_importances_  (mean decrease in impurity)\n  Use permutation_importance for more reliable estimates\n\nGradient Boosting (XGBoost/LightGBM) usually beats RF\nbut RF is faster to tune and more robust.",
                "snippet": "from sklearn.ensemble import RandomForestClassifier\nfrom sklearn.datasets import load_breast_cancer\nfrom sklearn.model_selection import train_test_split\nfrom sklearn.metrics import classification_report\nimport pandas as pd\n\ndata = load_breast_cancer()\nX_train, X_test, y_train, y_test = train_test_split(\n    data.data, data.target, test_size=0.2, random_state=42)\n\nrf = RandomForestClassifier(\n    n_estimators=200, max_depth=None,\n    max_features='sqrt', n_jobs=-1, random_state=42\n)\nrf.fit(X_train, y_train)\nprint(classification_report(y_test, rf.predict(X_test)))\n\n# Feature importance\nimp = pd.Series(rf.feature_importances_, index=data.feature_names)\nprint(imp.sort_values(ascending=False).head(10))",
                "packages": ["scikit-learn", "xgboost"],
                "links": [("📖 sklearn RandomForest", "https://scikit-learn.org/stable/modules/ensemble.html"), ("📖 StatQuest Decision Trees", "https://www.youtube.com/watch?v=7VeUPuFGJHk")],
            },
            {
                "title": "Backpropagation — Chain Rule Deep Dive",
                "body": (
                    "Backpropagation computes the gradient of the loss with respect to every weight by applying the chain rule layer-by-layer from output to input. Forward pass: compute activations and cache them. Backward pass: propagate the 'error signal' (delta) backwards, multiplying by the local gradient at each step. The optimizer then uses these gradients to update weights."
                ),
                "diagram": "  2-Layer Network — Forward & Backward\n\n  FORWARD PASS:\n  x --> z1 = W1*x + b1 --> a1 = ReLU(z1)\n     --> z2 = W2*a1 + b2 --> a2 = sigmoid(z2)\n     --> L  = BCE(a2, y)\n\n  BACKWARD PASS (chain rule):\n  dL/da2  = -(y/a2) + (1-y)/(1-a2)\n  dL/dz2  = dL/da2 * a2*(1-a2)        (sigmoid')\n  dL/dW2  = dL/dz2 * a1^T\n  dL/db2  = dL/dz2\n  dL/da1  = W2^T * dL/dz2\n  dL/dz1  = dL/da1 * (z1 > 0)         (ReLU')\n  dL/dW1  = dL/dz1 * x^T\n  dL/db1  = dL/dz1\n\n  Activation derivatives:\n  ReLU:    f'(x) = 1 if x>0 else 0\n  Sigmoid: f'(x) = f(x)*(1-f(x))   max = 0.25\n  tanh:    f'(x) = 1 - tanh^2(x)   max = 1.0\n  GELU:    approx 0.5*(1 + tanh(0.797*(x+0.044*x^3)))\n\n  Vanishing gradient:\n  sigmoid' <= 0.25 -> 10 layers: 0.25^10 ~ 10^{-6}\n  Solution: ReLU, BatchNorm, ResNet skip connections",
                "snippet": "import torch\nimport torch.nn as nn\n\n# PyTorch computes backprop automatically via autograd\nclass Net(nn.Module):\n    def __init__(self):\n        super().__init__()\n        self.net = nn.Sequential(\n            nn.Linear(784, 256), nn.ReLU(), nn.Dropout(0.3),\n            nn.Linear(256, 128), nn.ReLU(), nn.Dropout(0.3),\n            nn.Linear(128, 10)\n        )\n    def forward(self, x):\n        return self.net(x)\n\nmodel = Net()\noptimizer = torch.optim.Adam(model.parameters(), lr=1e-3)\ncriterion = nn.CrossEntropyLoss()\n\nx = torch.randn(64, 784)\ny = torch.randint(0, 10, (64,))\n\noptimizer.zero_grad()      # 1. clear old gradients\nlogits = model(x)          # 2. forward pass\nloss = criterion(logits, y)# 3. compute loss\nloss.backward()            # 4. backprop (fills .grad)\noptimizer.step()           # 5. update weights\n\n# Inspect gradients\nfor name, p in model.named_parameters():\n    if p.grad is not None:\n        print(f'{name}: grad norm = {p.grad.norm():.4f}')",
                "packages": ["torch"],
                "links": [("📝 colah — Calculus on Computational Graphs", "https://colah.github.io/posts/2015-08-Backprop/"), ("📖 CS231n Backprop notes", "https://cs231n.github.io/optimization-2/"), ("📖 Andrej Karpathy micrograd", "https://github.com/karpathy/micrograd")],
            },
            {
                "title": "CNN — Convolutional Neural Networks",
                "body": (
                    "CNNs exploit spatial structure via parameter sharing and local connectivity. A convolutional layer applies learned filters across the input, detecting edges, textures, and increasingly complex patterns in deeper layers. BatchNorm stabilises training; MaxPool reduces spatial dimensions; Skip connections (ResNet) allow training 100+ layer networks. CNNs dominate image classification, detection, and segmentation."
                ),
                "diagram": "  CNN Architecture (input 32x32 RGB image)\n\n  Input     32x32x3\n     |\n  Conv2D(32, 3x3) + BN + ReLU  ->  32x32x32\n  MaxPool(2x2)                 ->  16x16x32\n     |\n  Conv2D(64, 3x3) + BN + ReLU  ->  16x16x64\n  MaxPool(2x2)                 ->   8x8x64\n     |\n  Conv2D(128,3x3) + BN + ReLU  ->   8x8x128\n  GlobalAvgPool                ->   128\n     |\n  Dense(256) + ReLU + Dropout(0.5)\n  Dense(10)  + Softmax         ->  10 classes\n\n  Convolution (feature map computation):\n  Input patch      Filter          \n  [1  2  3]       [1  0]       \n  [4  5  6]  (*)  [0  1]  =  dot product = scalar\n  [7  8  9]                   (slid over entire input)\n\n  Parameter sharing:  one 3x3 filter = 9 weights for ALL positions\n  vs FC on 32x32:    1024 * 1024 = 1M weights!\n\n  ResNet Skip Connection:\n  x --> Conv --> BN --> ReLU --> Conv --> BN\n  |____________________________________________> (+) --> ReLU\n  Allows gradient to flow directly: solves vanishing gradient",
                "tip": "Architecture cheat sheet:\n  LeNet-5:    5 layers, MNIST (1998)\n  AlexNet:    8 layers, ImageNet winner 2012\n  VGG-16:     16 layers, 3x3 convs only\n  ResNet-50:  50 layers, skip connections\n  EfficientNet: compound scaling, best accuracy/FLOP\n\nTransfer learning:\n  Use pretrained weights (ImageNet) as starting point\n  Freeze early layers, fine-tune last few layers\n  Works even if your domain differs from ImageNet",
                "snippet": "import torch, torch.nn as nn\nfrom torchvision import models, transforms\n\n# Transfer learning with ResNet-50\nmodel = models.resnet50(weights='IMAGENET1K_V2')\n\n# Freeze all layers\nfor param in model.parameters():\n    param.requires_grad = False\n\n# Replace final FC layer for our task (e.g. 5 classes)\nmodel.fc = nn.Sequential(\n    nn.Linear(2048, 256),\n    nn.ReLU(),\n    nn.Dropout(0.4),\n    nn.Linear(256, 5)\n)\n\n# Only train the new head\noptimizer = torch.optim.Adam(model.fc.parameters(), lr=1e-3)\nprint(f'Trainable params: {sum(p.numel() for p in model.parameters() if p.requires_grad):,}')",
                "packages": ["torch", "torchvision"],
                "links": [("🎨 CNN Explainer (interactive)", "https://poloclub.github.io/cnn-explainer/"), ("🔍 Netron — inspect a model", "https://netron.app"), ("📖 CS231n CNN guide", "https://cs231n.github.io/convolutional-networks/"), ("📖 ResNet paper", "https://arxiv.org/abs/1512.03385")],
            },
            {
                "title": "RNN — Recurrent Neural Networks",
                "body": (
                    "RNNs process sequential data by maintaining a hidden state h_t that is updated at each time step using both the current input x_t and the previous hidden state h_{t-1}. This gives the network a form of memory. The critical weakness is vanishing gradients over long sequences — the gradient signal shrinks exponentially as it is backpropagated through time, making it hard to learn long-range dependencies. LSTM and GRU solve this."
                ),
                "diagram": "  RNN — Unrolled through time\n\n  x_1    x_2    x_3    x_4    x_5\n   |      |      |      |      |\n  [h_0]->[h_1]->[h_2]->[h_3]->[h_4]\n                                |\n                              output\n                          (many-to-one)\n\n  Single RNN cell:\n  ┌─────────────────────────────────────┐\n  │           RNN CELL                  │\n  │  h_{t-1} ──┐                        │\n  │             ├─> tanh(W_h*h_{t-1}    │\n  │  x_t    ───┘          + W_x*x_t     │\n  │                       + b_h) ─> h_t │\n  └─────────────────────────────────────┘\n\n  h_t = tanh( W_hh * h_{t-1} + W_xh * x_t + b )\n  y_t = W_hy * h_t + b_y\n\n  Vanishing gradient (BPTT):\n  dL/dh_1 = dL/dh_T * prod_{t=2}^{T} dh_t/dh_{t-1}\n  Each factor = W_hh^T * diag(tanh'(...))\n  ||W_hh|| < 1  ->  gradient -> 0  (vanishes)\n  ||W_hh|| > 1  ->  gradient -> inf (explodes)\n\n  RNN task patterns:\n  Many-to-one:  sentiment: [w1,w2,...,wn] -> label\n  One-to-many:  caption:   [image] -> [w1,w2,...]\n  Many-to-many: translation:[s1,...,sn] -> [t1,...,tm]",
                "snippet": "import torch, torch.nn as nn\n\nclass VanillaRNN(nn.Module):\n    def __init__(self, input_size, hidden_size, output_size, num_layers=1):\n        super().__init__()\n        self.rnn = nn.RNN(\n            input_size, hidden_size,\n            num_layers=num_layers,\n            batch_first=True,\n            nonlinearity='tanh',\n            dropout=0.2 if num_layers > 1 else 0\n        )\n        self.fc = nn.Linear(hidden_size, output_size)\n\n    def forward(self, x, h0=None):\n        # x: (batch, seq_len, input_size)\n        out, hn = self.rnn(x, h0)      # hn: final hidden state\n        return self.fc(out[:, -1, :])  # last step -> prediction\n\nmodel = VanillaRNN(input_size=1, hidden_size=64, output_size=1)\nx = torch.randn(32, 50, 1)  # batch=32, 50 timesteps, 1 feature\nprint(model(x).shape)       # (32, 1)",
                "packages": ["torch"],
                "links": [("📖 Colah's RNN blog", "https://colah.github.io/posts/2015-08-Understanding-LSTMs/"), ("📖 PyTorch RNN", "https://pytorch.org/docs/stable/generated/torch.nn.RNN.html")],
            },
            {
                "title": "LSTM — Long Short-Term Memory",
                "body": (
                    "LSTM (Hochreiter & Schmidhuber, 1997) solves vanishing gradients by introducing a separate Cell State C_t — a 'conveyor belt' that carries information across many steps with only small multiplicative interactions. Three learned gates control what enters, exits, and persists in the cell state. The forget gate decides what to erase, the input gate what new information to store, and the output gate what to expose as the hidden state."
                ),
                "diagram": "  LSTM Cell — Full Gate Architecture\n\n  Inputs:   x_t  (current input)\n            h_{t-1}  (previous hidden state)\n            C_{t-1}  (previous cell state)\n\n  ┌──────────────────────────────────────────────────┐\n  │                  LSTM CELL                       │\n  │                                                  │\n  │  C_{t-1} ──── x ──────────── + ────────> C_t   │\n  │               |               |                  │\n  │              [f]            [i * g]              │\n  │               |               |                  │\n  │  FORGET GATE  |   INPUT GATE  |   CELL GATE      │\n  │  f=sigmoid    |   i=sigmoid   |   g=tanh         │\n  │               |               |   OUTPUT GATE    │\n  │  h_t = o * tanh(C_t)          |   o=sigmoid      │\n  └──────────────────────────────────────────────────┘\n\n  Gate equations (concat [h_{t-1}, x_t] = cat):\n  f_t = sigmoid( W_f * cat + b_f )   forget gate\n  i_t = sigmoid( W_i * cat + b_i )   input gate\n  g_t = tanh   ( W_g * cat + b_g )   cell gate\n  o_t = sigmoid( W_o * cat + b_o )   output gate\n\n  C_t = f_t (*) C_{t-1}  +  i_t (*) g_t\n         forget past        add new\n  h_t = o_t (*) tanh(C_t)\n\n  Gate intuition:\n  f=0: erase C entirely   f=1: keep C unchanged\n  i=0: ignore new info    i=1: fully store g\n  o=0: hide state         o=1: fully expose state\n\n  Why C_t avoids vanishing:\n  dC_t/dC_{t-1} = f_t  (just multiplication by a gate)\n  If f_t ~ 1 for all t: gradient flows unchanged!",
                "tip": "LSTM vs GRU:\n  LSTM: 4 gates, 4*(h^2+ih) params — more expressive\n  GRU:  2 gates, 3*(h^2+ih) params — 25% fewer, faster\n  In practice: start with GRU, switch to LSTM if quality matters\n\nKey hyperparameters:\n  hidden_size:     64–512 typical\n  num_layers:      1–3 (stacked LSTMs)\n  bidirectional:   True doubles params, reads both directions\n  dropout:         0.2–0.5 between layers (not last)\n\nGradient clipping — prevent exploding gradients:\n  torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)",
                "snippet": "import torch, torch.nn as nn\n\nclass BiLSTMClassifier(nn.Module):\n    def __init__(self, vocab_size, embed_dim, hidden_size, num_classes):\n        super().__init__()\n        self.emb  = nn.Embedding(vocab_size, embed_dim, padding_idx=0)\n        self.lstm = nn.LSTM(\n            embed_dim, hidden_size,\n            num_layers=2, batch_first=True,\n            dropout=0.3, bidirectional=True\n        )\n        self.fc = nn.Linear(hidden_size * 2, num_classes)\n\n    def forward(self, x):\n        # x: (batch, seq_len)  — token ids\n        e = self.emb(x)                    # (B, L, embed)\n        out, (hn, cn) = self.lstm(e)       # hn: (4, B, H)\n        # concat last fwd + last bwd hidden states\n        h = torch.cat([hn[-2], hn[-1]], dim=1)  # (B, 2H)\n        return self.fc(h)\n\nmodel = BiLSTMClassifier(10000, 128, 256, 5)\nx = torch.randint(0, 10000, (32, 100))  # batch=32, seq=100\nprint(model(x).shape)  # (32, 5)",
                "packages": ["torch"],
                "links": [("🧊 TensorSpace — 3D model view", "https://tensorspace.org"), ("📖 Colah's LSTM (the classic)", "https://colah.github.io/posts/2015-08-Understanding-LSTMs/"), ("📖 PyTorch LSTM", "https://pytorch.org/docs/stable/generated/torch.nn.LSTM.html"), ("📖 LSTM paper (1997)", "https://www.bioinf.jku.at/publications/older/2604.pdf")],
            },
            {
                "title": "GRU — Gated Recurrent Unit",
                "body": (
                    "GRU (Cho et al., 2014) simplifies LSTM by merging the cell state and hidden state into a single h_t, and reducing to two gates: the Reset Gate (how much past to forget when computing the candidate) and the Update Gate (interpolation between old hidden state and new candidate). GRU has ~25% fewer parameters than LSTM and often matches its performance."
                ),
                "diagram": "  GRU Cell Architecture\n\n  Inputs: x_t, h_{t-1}  (no separate cell state!)\n\n  ┌──────────────────────────────────────────┐\n  │               GRU CELL                   │\n  │                                          │\n  │  RESET GATE:                             │\n  │  r_t = sigmoid( W_r [h_{t-1}, x_t] )   │\n  │                                          │\n  │  UPDATE GATE:                            │\n  │  z_t = sigmoid( W_z [h_{t-1}, x_t] )   │\n  │                                          │\n  │  CANDIDATE hidden state:                 │\n  │  h~_t = tanh( W [r_t (*) h_{t-1}, x_t])│\n  │                                          │\n  │  OUTPUT:                                 │\n  │  h_t = (1-z_t)(*) h_{t-1}               │\n  │          keep past                       │\n  │       + z_t (*) h~_t                     │\n  │          use candidate                   │\n  └──────────────────────────────────────────┘\n\n  Gate intuition:\n  z=0: h_t = h_{t-1}  (ignore input, keep past)\n  z=1: h_t = h~_t     (forget past, use candidate)\n  r=0: candidate ignores h_{t-1} entirely\n  r=1: candidate uses full h_{t-1}\n\n  GRU vs LSTM parameter count (hidden=256, input=128):\n  GRU:  3 * (256^2 + 128*256) = 294,912\n  LSTM: 4 * (256^2 + 128*256) = 393,216  (+33%)",
                "snippet": "import torch, torch.nn as nn\n\n# GRU for time-series forecasting (e.g. stock prices)\nclass GRUForecaster(nn.Module):\n    def __init__(self, n_features, hidden, n_out, layers=2):\n        super().__init__()\n        self.gru = nn.GRU(n_features, hidden, layers,\n                          batch_first=True, dropout=0.2)\n        self.fc  = nn.Linear(hidden, n_out)\n\n    def forward(self, x):\n        out, _ = self.gru(x)       # (B, seq, hidden)\n        return self.fc(out[:, -1]) # predict from last step\n\nmodel = GRUForecaster(n_features=5, hidden=128, n_out=7)\n# 5 features (OHLCV), lookback=30 days, predict 7 days ahead\nx = torch.randn(64, 30, 5)\nprint(model(x).shape)  # (64, 7)",
                "packages": ["torch"],
                "links": [("📝 colah — Understanding LSTMs", "https://colah.github.io/posts/2015-08-Understanding-LSTMs/"), ("📖 GRU paper (Cho 2014)", "https://arxiv.org/abs/1406.1078"), ("📖 PyTorch GRU", "https://pytorch.org/docs/stable/generated/torch.nn.GRU.html")],
            },
            {
                "title": "Transformer — Attention Is All You Need",
                "body": (
                    "The Transformer (Vaswani et al., 2017) discarded recurrence entirely. Self-attention allows every token to attend to every other token in parallel, capturing both local and global dependencies in a single operation. Multi-head attention runs H attention functions simultaneously, each learning different relationship types. Positional encoding injects order information since there is no sequential structure. The Transformer became the foundation for BERT, GPT, T5, LLaMA, and all modern LLMs."
                ),
                "diagram": "  Transformer Architecture (Vaswani et al. 2017)\n\n  Input tokens              Output tokens (shifted)\n       |                          |\n  [Embed + Pos Enc]         [Embed + Pos Enc]\n       |                          |\n  ┌────────────┐            ┌─────────────────────┐\n  │  ENCODER   │ x6         │      DECODER   x6   │\n  │            │            │                     │\n  │ Multi-Head │            │ Masked Multi-Head   │\n  │ Self-Attn  │            │ Self-Attn           │\n  │ Add & Norm │            │ Add & Norm          │\n  │            │ ─────────> │ Cross-Attention     │\n  │ Feed Fwd   │            │ (Q=decoder,K=V=enc) │\n  │ Add & Norm │            │ Add & Norm          │\n  └────────────┘            │ Feed Fwd            │\n                            │ Add & Norm          │\n                            └─────────────────────┘\n                                     |\n                            [Linear + Softmax]\n\n  Scaled Dot-Product Attention:\n  Q, K, V = X * W_Q,  X * W_K,  X * W_V\n  Attn = softmax( Q K^T / sqrt(d_k) ) * V\n\n  Why sqrt(d_k)?\n  Large d_k -> large dot products -> softmax saturates\n  -> gradients vanish.  Dividing keeps variance = 1.\n\n  Multi-Head (H heads):\n  head_i = Attention(Q W_i^Q, K W_i^K, V W_i^V)\n  MultiHead = Concat(head_1,...,head_H) * W_O\n\n  Positional Encoding (sinusoidal):\n  PE(pos,2i)   = sin(pos / 10000^{2i/d})\n  PE(pos,2i+1) = cos(pos / 10000^{2i/d})\n\n  Original model:  d=512, H=8, d_ff=2048, N=6 layers\n  Complexity:  Self-attn O(n^2 d) vs RNN O(n d^2)",
                "snippet": "import torch, torch.nn as nn, math\n\nclass MultiHeadAttention(nn.Module):\n    def __init__(self, d_model, n_heads):\n        super().__init__()\n        self.d_k = d_model // n_heads\n        self.h   = n_heads\n        self.W_q = nn.Linear(d_model, d_model)\n        self.W_k = nn.Linear(d_model, d_model)\n        self.W_v = nn.Linear(d_model, d_model)\n        self.W_o = nn.Linear(d_model, d_model)\n\n    def forward(self, Q, K, V, mask=None):\n        B = Q.size(0)\n        Q = self.W_q(Q).view(B,-1,self.h,self.d_k).transpose(1,2)\n        K = self.W_k(K).view(B,-1,self.h,self.d_k).transpose(1,2)\n        V = self.W_v(V).view(B,-1,self.h,self.d_k).transpose(1,2)\n        sc = torch.matmul(Q, K.transpose(-2,-1)) / math.sqrt(self.d_k)\n        if mask is not None: sc = sc.masked_fill(mask==0, -1e9)\n        attn = torch.softmax(sc, dim=-1)\n        out  = torch.matmul(attn, V)\n        out  = out.transpose(1,2).contiguous().view(B,-1,self.h*self.d_k)\n        return self.W_o(out)",
                "packages": ["torch"],
                "links": [("🎨 Transformer Explainer (interactive)", "https://poloclub.github.io/transformer-explainer/"), ("📖 Attention Is All You Need", "https://arxiv.org/abs/1706.03762"), ("📖 The Illustrated Transformer", "https://jalammar.github.io/illustrated-transformer/"), ("📖 Annotated Transformer", "https://nlp.seas.harvard.edu/annotated-transformer/")],
            },
            {
                "title": "BERT — Bidirectional Encoder Representations",
                "body": (
                    "BERT (Devlin et al., 2018) uses only the Transformer Encoder stack and is pre-trained bidirectionally — each token sees context from both left AND right. Pre-training tasks: Masked Language Modeling (predict 15% of randomly masked tokens) and Next Sentence Prediction. Fine-tuning adds a task-specific head on top of the [CLS] token embedding. BERT set state-of-the-art on 11 NLP benchmarks simultaneously upon release."
                ),
                "diagram": "  BERT vs GPT — Architecture Comparison\n\n  BERT (Encoder-only, Bidirectional):\n  Input: [CLS] I  love [MASK] learning [SEP]\n           |   |   |     |        |      |\n        [Transformer Encoder x12 or x24 layers]\n        (every token attends to ALL other tokens)\n           |   |   |     |        |      |\n         emb emb emb  'deep'     emb    emb\n          |\n        [CLS] -> Classification / QA head\n\n  GPT (Decoder-only, Causal/Left-to-right):\n  The quick brown fox ...\n   |    |     |     |\n  [->   ->    ->    -> ] each token sees only LEFT\n\n  BERT Pre-training:\n  1. MLM:  [MASK] -> predict original token\n     80%  replaced with [MASK]\n     10%  replaced with random token\n     10%  kept as original\n  2. NSP:  [CLS] sent_A [SEP] sent_B [SEP]\n           -> IsNextSentence? (50% real, 50% random)\n\n  Model sizes:\n  BERT-base:  12 layers, d=768,  12 heads, 110M params\n  BERT-large: 24 layers, d=1024, 16 heads, 340M params\n  RoBERTa:    same arch, better training (no NSP, more data)",
                "snippet": "from transformers import BertTokenizer, BertForSequenceClassification\nfrom transformers import Trainer, TrainingArguments\nimport torch\n\n# Fine-tune BERT for sentiment analysis\ntokenizer = BertTokenizer.from_pretrained('bert-base-uncased')\nmodel     = BertForSequenceClassification.from_pretrained(\n    'bert-base-uncased', num_labels=2)\n\ntexts  = ['I love this!', 'This is terrible.']\nlabels = [1, 0]\n\nenc = tokenizer(texts, padding=True, truncation=True,\n                max_length=128, return_tensors='pt')\n\n# Quick inference\nmodel.eval()\nwith torch.no_grad():\n    out  = model(**enc)\n    pred = torch.argmax(out.logits, dim=-1)\n    print(pred)  # tensor([1, 0])\n\n# Full fine-tuning -> use Trainer API:\n# trainer = Trainer(model, TrainingArguments(...))\n# trainer.train()",
                "packages": ["transformers", "torch"],
                "links": [("📖 BERT paper", "https://arxiv.org/abs/1810.04805"), ("📖 The Illustrated BERT", "https://jalammar.github.io/illustrated-bert/"), ("🌐 HuggingFace BERT", "https://huggingface.co/bert-base-uncased")],
            },
            {
                "title": "GPT — Generative Pre-trained Transformer",
                "body": (
                    "GPT uses only the Transformer Decoder stack (masked/causal self-attention). Pre-training objective: predict the next token given all previous tokens. This is called causal or autoregressive language modelling. The key insight from GPT-3: with enough parameters and data, in-context learning emerges — the model can perform new tasks from just a few examples in the prompt, without any weight updates (zero-shot / few-shot)."
                ),
                "diagram": "  GPT Architecture (Decoder-only)\n\n  Pre-training:  P(w_t | w_1, w_2, ..., w_{t-1})\n\n  The  quick  brown  fox\n   |     |      |     |\n  [Token Emb + Positional Enc]\n   |     |      |     |\n  ┌──────────────────────────┐\n  │  Causal Self-Attention   │  <- token i only sees 1..i\n  │  Add & Norm              │  <- no cross-attention!\n  │  Feed Forward            │\n  │  Add & Norm              │  x N layers\n  └──────────────────────────┘\n   |     |      |     |\n  [Linear + Softmax over vocab]\n   |     |      |     |\n  quick brown  fox  jumps    <- next token predictions\n\n  Scaling laws (Kaplan et al. 2020):\n  L(N) ~ N^{-0.076}  (loss vs params)\n  L(D) ~ D^{-0.095}  (loss vs tokens)\n  Optimal: scale params and data together\n\n  Model evolution:\n  GPT-1:  117M  params  | 2018  base model\n  GPT-2:  1.5B  params  | 2019  zero-shot tasks\n  GPT-3:  175B  params  | 2020  in-context learning\n  GPT-4:  ~1T   params  | 2023  multimodal, RLHF\n\n  Decoding strategies:\n  Greedy:      argmax at each step (deterministic)\n  Beam search: keep top-k sequences\n  Top-p:       nucleus — sample from p% probability mass\n  Temperature: T<1 -> sharper, T>1 -> more random",
                "snippet": "from transformers import GPT2LMHeadModel, GPT2Tokenizer\nimport torch\n\ntok   = GPT2Tokenizer.from_pretrained('gpt2')\nmodel = GPT2LMHeadModel.from_pretrained('gpt2')\ntok.pad_token = tok.eos_token\nmodel.eval()\n\nprompt  = 'The future of deep learning is'\ninputs  = tok(prompt, return_tensors='pt')\n\nwith torch.no_grad():\n    out = model.generate(\n        inputs.input_ids,\n        max_new_tokens=60,\n        do_sample=True,\n        temperature=0.8,     # < 1 = more focused\n        top_p=0.92,          # nucleus sampling\n        repetition_penalty=1.2,\n        pad_token_id=tok.eos_token_id\n    )\n\nprint(tok.decode(out[0], skip_special_tokens=True))",
                "packages": ["transformers", "torch"],
                "links": [("📖 GPT-3 paper", "https://arxiv.org/abs/2005.14165"), ("📖 Scaling Laws paper", "https://arxiv.org/abs/2001.08361"), ("🌐 HuggingFace GPT-2", "https://huggingface.co/gpt2")],
            },
        ],
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # Data Science
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "datascience",
        "icon": "📊",
        "title": "Data Science",
        "desc": "Pandas, plotting, Jupyter — explore data interactively",
        "color": "#a6e3a1",
        "topics": [
            {
                "title": "Pandas — DataFrames for Python",
                "body": (
                    "The Excel of Python. Load, clean, transform, and analyze tabular "
                    "data with an expressive, chainable API."
                ),
                "snippet": "import pandas as pd\nimport numpy as np\n\n# Create a DataFrame\ndf = pd.DataFrame({\n    'name': ['Alice', 'Bob', 'Charlie', 'Diana'],\n    'age': [25, 30, 35, 28],\n    'city': ['NYC', 'LA', 'NYC', 'Chicago'],\n    'score': [85, 92, 78, 95],\n})\n\n# Filter + sort\nresult = (df[df.age >= 28]\n    .sort_values('score', ascending=False)\n    .reset_index(drop=True))\nprint(result)\n\n# Group-by\nprint(df.groupby('city')['score'].agg(['mean', 'count']))\n\n# Apply custom function\ndf['category'] = df.score.apply(lambda s: 'A' if s >= 90 else 'B')\n\n# Read CSV / write Parquet\n# df = pd.read_csv('data.csv')\n# df.to_parquet('data.parquet')  # faster, smaller",
                "packages": ["pandas", "numpy"],
                "links": [
                    ("🌐 pandas.pydata.org", "https://pandas.pydata.org"),
                ],
            },
            {
                "title": "Matplotlib + Seaborn — Visualizations",
                "body": (
                    "Matplotlib for full control, Seaborn for beautiful statistical plots. "
                    "Together they cover 99% of plotting needs."
                ),
                "snippet": "import matplotlib.pyplot as plt\nimport seaborn as sns\nimport numpy as np\n\nsns.set_theme(style='whitegrid', palette='mako')\n\n# Generate data\nnp.random.seed(42)\nx = np.linspace(0, 10, 100)\ny = np.sin(x) + np.random.randn(100) * 0.1\n\nfig, axes = plt.subplots(1, 2, figsize=(12, 4))\n\n# Line plot with confidence band\naxes[0].plot(x, y, label='noisy sine')\naxes[0].fill_between(x, y-0.2, y+0.2, alpha=0.3)\naxes[0].set_title('Line with band')\naxes[0].legend()\n\n# Seaborn distribution plot\nsns.histplot(y, kde=True, ax=axes[1])\naxes[1].set_title('Distribution')\n\nplt.tight_layout()\nplt.savefig('plot.png', dpi=150)\nplt.show()",
                "packages": ["matplotlib", "seaborn", "numpy"],
                "links": [
                    ("🌐 matplotlib.org", "https://matplotlib.org"),
                    ("🌐 seaborn.pydata.org", "https://seaborn.pydata.org"),
                ],
            },
            {
                "title": "Plotly — Interactive Charts",
                "body": (
                    "Beautiful interactive plots that work in Jupyter, web apps, and "
                    "static HTML. Pan, zoom, hover tooltips — all out of the box."
                ),
                "snippet": "import plotly.express as px\nimport plotly.graph_objects as go\n\n# Quick interactive scatter\nfig = px.scatter(\n    x=[1, 2, 3, 4, 5], y=[2, 4, 1, 5, 3],\n    size=[10, 20, 30, 40, 50], color=[1, 2, 3, 4, 5],\n    hover_data={'label': ['A', 'B', 'C', 'D', 'E']},\n    title='Interactive Scatter'\n)\nfig.show()\n\n# 3D surface plot\nimport numpy as np\nx, y = np.meshgrid(np.linspace(-5, 5, 40), np.linspace(-5, 5, 40))\nz = np.sin(np.sqrt(x**2 + y**2))\n\nfig3d = go.Figure(data=[go.Surface(x=x, y=y, z=z, colorscale='Viridis')])\nfig3d.update_layout(title='sin(√(x²+y²))')\nfig3d.write_html('surface.html')",
                "packages": ["plotly", "numpy"],
                "links": [
                    ("🌐 plotly.com/python", "https://plotly.com/python/"),
                ],
            },
            {
                "title": "Jupyter Notebooks",
                "body": (
                    "The de-facto standard for data exploration and teaching. "
                    "Mix code, markdown, equations (LaTeX), and rich outputs in one document.\n\n"
                    "JupyterLab is the modern IDE; classic Notebook is still lovely and lightweight."
                ),
                "snippet": "# Install JupyterLab\npip install jupyterlab\n\n# Start the server\njupyter lab\n\n# Useful cell-level magics:\n# %time statement     — time a single statement\n# %%timeit            — time the whole cell\n# %%writefile f.py    — save cell content to a file\n# %load f.py          — load a file into a cell\n# %matplotlib inline  — plots render in cells\n# %pip install <pkg>  — install without leaving kernel\n\n# Jupyter-only interactive widgets\nfrom ipywidgets import interact\n\n@interact(frequency=(0.1, 5.0, 0.1))\ndef plot_sine(frequency=1.0):\n    import numpy as np, matplotlib.pyplot as plt\n    x = np.linspace(0, 2*np.pi, 200)\n    plt.plot(x, np.sin(frequency * x))\n    plt.show()",
                "packages": ["jupyterlab", "ipywidgets", "matplotlib"],
                "links": [
                    ("🌐 jupyter.org", "https://jupyter.org"),
                ],
            },
            {
                "title": "Polars — Blazing Fast DataFrames",
                "body": (
                    "Rust-powered DataFrame library. Often 5–30× faster than Pandas, "
                    "with a cleaner expression-based API. Great for larger-than-RAM data."
                ),
                "snippet": "import polars as pl\n\n# Read CSV lazily (doesn't load full file)\nlf = pl.scan_csv('huge.csv')\n\n# Build a query plan — executes at .collect()\nresult = (lf\n    .filter(pl.col('amount') > 100)\n    .group_by('category')\n    .agg([\n        pl.col('amount').sum().alias('total'),\n        pl.col('amount').mean().alias('avg'),\n        pl.col('id').count().alias('n'),\n    ])\n    .sort('total', descending=True)\n    .collect()\n)\nprint(result)\n\n# DataFrame basics\ndf = pl.DataFrame({'x': [1, 2, 3], 'y': [10, 20, 30]})\ndf = df.with_columns((pl.col('x') * pl.col('y')).alias('product'))",
                "packages": ["polars"],
                "links": [
                    ("🌐 pola.rs", "https://pola.rs"),
                ],
            },
            {
                "title": "Exploratory Data Analysis (EDA)",
                "body": (
                    "EDA is the first step in any data project: understand the data before modeling. Check distributions, find missing values, detect outliers, and discover correlations. pandas-profiling or sweetviz generate full EDA reports automatically."
                ),
                "snippet": "import pandas as pd\nimport matplotlib.pyplot as plt\nimport seaborn as sns\n\n# Load and inspect\ndf = sns.load_dataset('titanic')\nprint(df.shape)\nprint(df.dtypes)\nprint(df.isnull().sum())\nprint(df.describe())\n\n# Distribution of survivors by class and sex\nfig, axes = plt.subplots(1, 2, figsize=(12, 4))\nsns.countplot(data=df, x='class', hue='survived', ax=axes[0])\nsns.boxplot(data=df, x='class', y='age', ax=axes[1])\nplt.tight_layout(); plt.show()\n\n# Correlation heatmap\nnumeric = df.select_dtypes(include='number')\nsns.heatmap(numeric.corr(), annot=True, cmap='coolwarm')\nplt.show()",
                "packages": ["pandas", "seaborn", "matplotlib"],
                "links": [("🌐 pandas-profiling", "https://github.com/ydataai/ydata-profiling"), ("🌐 sweetviz", "https://github.com/fbdesignpro/sweetviz")],
            },
            {
                "title": "Feature Engineering",
                "body": (
                    "Feature engineering transforms raw data into inputs that machine learning models understand better. Often more impactful than choosing the algorithm. Includes encoding categoricals, scaling numerics, creating interaction features, and handling dates."
                ),
                "snippet": "import pandas as pd\nimport numpy as np\nfrom sklearn.preprocessing import StandardScaler, LabelEncoder\n\nnp.random.seed(42)\ndf = pd.DataFrame({\n    'price':    np.random.uniform(100, 1000, 100),\n    'category': np.random.choice(['A','B','C'], 100),\n    'date':     pd.date_range('2023-01-01', periods=100),\n    'size':     np.random.uniform(50, 200, 100),\n})\n\n# Date features\ndf['year']    = df['date'].dt.year\ndf['month']   = df['date'].dt.month\ndf['weekday'] = df['date'].dt.weekday\ndf['is_weekend'] = df['weekday'] >= 5\n\n# Interaction feature\ndf['price_per_sqm'] = df['price'] / df['size']\n\n# One-hot encode category\ndf = pd.get_dummies(df, columns=['category'], prefix='cat')\n\n# Scale numerics\nscaler = StandardScaler()\ndf[['price','size']] = scaler.fit_transform(df[['price','size']])\nprint(df.head())",
                "packages": ["pandas", "scikit-learn"],
                "links": [("📖 sklearn preprocessing", "https://scikit-learn.org/stable/modules/preprocessing.html")],
            },
            {
                "title": "Pandas GroupBy & Aggregation",
                "body": (
                    "GroupBy splits data into groups, applies a function, and combines the results. It is the pandas equivalent of SQL GROUP BY. Master it and you can answer most business questions in one or two lines."
                ),
                "snippet": "import pandas as pd\nimport numpy as np\n\nnp.random.seed(42)\ndf = pd.DataFrame({\n    'region':  np.random.choice(['North','South','East','West'], 200),\n    'product': np.random.choice(['A','B','C'], 200),\n    'sales':   np.random.exponential(100, 200),\n    'returns': np.random.exponential(10, 200),\n})\n\n# Simple groupby\nprint(df.groupby('region')['sales'].mean())\n\n# Multi-level groupby\nprint(df.groupby(['region','product'])['sales'].agg(['mean','sum','count']))\n\n# Multiple aggregations at once\nresult = df.groupby('region').agg(\n    total_sales=('sales', 'sum'),\n    avg_sales=('sales', 'mean'),\n    return_rate=('returns', lambda x: x.sum() / df.loc[x.index, 'sales'].sum()),\n).round(2)\nprint(result.sort_values('total_sales', ascending=False))",
                "packages": ["pandas"],
                "links": [("📖 pandas GroupBy docs", "https://pandas.pydata.org/docs/user_guide/groupby.html")],
            },
        ],
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # Astronomy
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "astronomy",
        "icon": "🌌",
        "title": "Astronomy",
        "desc": "astropy, skyfield, stellar physics",
        "color": "#f5c2e7",
        "topics": [
            {
                "title": "astropy — Units, Coordinates, Time",
                "body": (
                    "The standard library for astronomy. Handle units (km, parsec, Jy), "
                    "convert between coordinate frames (ICRS, Galactic), and work with "
                    "astronomical time scales."
                ),
                "snippet": "from astropy import units as u\nfrom astropy.coordinates import SkyCoord, EarthLocation, AltAz\nfrom astropy.time import Time\n\n# Unit arithmetic with dimensional analysis\nv = 300 * u.km / u.s\nd = 10 * u.Mpc\ntime_to_travel = (d / v).to(u.Gyr)\nprint(f\"Travel time: {time_to_travel:.3f}\")\n\n# Convert between coordinate systems\nm31 = SkyCoord.from_name('M31')  # Andromeda galaxy\nprint(f\"ICRS:     {m31}\")\nprint(f\"Galactic: {m31.galactic}\")\n\n# When is M31 visible from your location tonight?\nist = EarthLocation(lat=41.01*u.deg, lon=28.97*u.deg, height=40*u.m)\nnow = Time.now()\nm31_altaz = m31.transform_to(AltAz(obstime=now, location=ist))\nprint(f\"M31 altitude from Istanbul now: {m31_altaz.alt:.2f}\")",
                "packages": ["astropy"],
                "links": [
                    ("🌐 astropy.org", "https://astropy.org"),
                ],
            },
            {
                "title": "Skyfield — Planetary Positions",
                "body": (
                    "Precise positions of planets, moons, stars, and artificial satellites. "
                    "Uses JPL ephemerides for sub-arcsecond accuracy."
                ),
                "snippet": "from skyfield.api import load, wgs84\n\n# Load ephemeris (downloads first time, ~20 MB)\nplanets = load('de421.bsp')\nts = load.timescale()\nt = ts.now()\n\n# Position of Mars from Earth, right now\nearth, mars = planets['earth'], planets['mars']\napparent = earth.at(t).observe(mars).apparent()\nra, dec, distance = apparent.radec()\n\nprint(f\"Mars right ascension: {ra}\")\nprint(f\"Mars declination:     {dec}\")\nprint(f\"Distance from Earth:  {distance.au:.4f} AU\")\n\n# ISS position from TLE\nfrom skyfield.api import EarthSatellite\n# (fetch fresh TLE from https://celestrak.org/NORAD/elements/stations.txt)",
                "packages": ["skyfield"],
                "links": [
                    ("🌐 rhodesmill.org/skyfield", "https://rhodesmill.org/skyfield/"),
                ],
            },
            {
                "title": "Stellar Evolution — Main Sequence",
                "body": (
                    "Simple mass-luminosity and mass-radius relations. "
                    "Real stellar evolution uses MESA or Modules for Experiments in Stellar Astrophysics."
                ),
                "snippet": "import numpy as np\n\n# Solar units\nL_sun = 3.828e26  # W\nR_sun = 6.96e8    # m\nT_sun = 5778      # K\n\n# Main sequence mass-luminosity relation\ndef luminosity(M_solar):\n    \"\"\"L ~ M^3.5 for M > 0.43 M_sun.\"\"\"\n    return M_solar ** 3.5\n\n# Main sequence mass-radius relation\ndef radius(M_solar):\n    \"\"\"Rough fit for main sequence.\"\"\"\n    return M_solar ** 0.8\n\n# Main sequence lifetime (fuel / burn rate)\ndef lifetime_gyr(M_solar):\n    return 10 * (M_solar ** -2.5)\n\nprint(f\"{'M/M_sun':>8s} {'L/L_sun':>10s} {'R/R_sun':>10s} {'life (Gyr)':>12s}\")\nfor M in [0.5, 1.0, 2.0, 5.0, 20.0]:\n    print(f\"{M:8.2f} {luminosity(M):10.2f} {radius(M):10.2f} {lifetime_gyr(M):12.4f}\")",
                "packages": ["numpy"],
                "links": [("🌐 astropy.org", "https://www.astropy.org")],
            },
            {
                "title": "FITS Files — Astronomical Data Format",
                "body": (
                    "FITS (Flexible Image Transport System) is the standard file format "
                    "for astronomical data. astropy.io.fits reads images, spectra, "
                    "and tables from telescopes worldwide."
                ),
                "snippet": "from astropy.io import fits\nimport numpy as np\nimport matplotlib.pyplot as plt\n\n# Open a FITS file (e.g. Hubble image)\n# hdu = fits.open('hubble_image.fits')\n# hdu.info()  # list extensions\n\n# Create a synthetic FITS image\ndata = np.random.normal(1000, 50, (256, 256))\n# Add a fake star\nfor i in range(256):\n    for j in range(256):\n        r = np.sqrt((i-128)**2 + (j-128)**2)\n        data[i, j] += 50000 * np.exp(-r**2 / (2*5**2))\n\nhdu = fits.PrimaryHDU(data)\nhdu.header['TELESCOP'] = 'MySim'\nhdu.header['FILTER']   = 'V'\nhdu.writeto('/tmp/star.fits', overwrite=True)\n\n# Read it back\nwith fits.open('/tmp/star.fits') as hdul:\n    img = hdul[0].data\n    print(hdul[0].header['TELESCOP'])\n\nplt.imshow(img, cmap='inferno', origin='lower')\nplt.colorbar(label='Counts')\nplt.title('Simulated Star')\nplt.show()",
                "packages": ["astropy", "matplotlib"],
                "links": [
                    ("📖 FITS Standard", "https://fits.gsfc.nasa.gov/"),
                ],
            },
            {
                "title": "Spectroscopy — Analyzing Stellar Spectra",
                "body": (
                    "Spectrographs split starlight into wavelengths. "
                    "By analyzing absorption/emission lines we determine "
                    "temperature, chemical composition, and radial velocity."
                ),
                "snippet": "import numpy as np\nimport matplotlib.pyplot as plt\nfrom scipy.signal import find_peaks\n\n# Simulate a stellar spectrum (blackbody + absorption lines)\nwl = np.linspace(380, 750, 1000)  # nm\n\n# Planck function (T = 6000 K, like the Sun)\nh, c, k = 6.626e-34, 3e8, 1.38e-23\nT = 6000\nlambda_m = wl * 1e-9\nB = (2*h*c**2 / lambda_m**5) / (np.exp(h*c/(lambda_m*k*T)) - 1)\nB /= B.max()\n\n# Add Hydrogen Balmer absorption lines\nfor line_nm, depth in [(656.3, 0.3), (486.1, 0.2), (434.0, 0.15)]:\n    sigma = 2.0\n    B -= depth * np.exp(-0.5*((wl - line_nm)/sigma)**2)\n\nplt.plot(wl, B, 'b-', lw=0.8)\nplt.xlabel('Wavelength (nm)')\nplt.ylabel('Relative Flux')\nplt.title('Simulated Solar Spectrum (G2V)')\nplt.axvline(656.3, color='r', lw=0.5, label='Hα')\nplt.legend()\nplt.show()",
                "packages": ["numpy", "matplotlib", "scipy"],
                "links": [("🌐 specutils docs", "https://specutils.readthedocs.io")],
            },
            {
                "title": "N-Body Gravity Simulation",
                "body": (
                    "Simulate gravitational interactions between N bodies — "
                    "planets, stars, or dark matter particles. "
                    "Uses Leapfrog integration for energy conservation."
                ),
                "snippet": "import numpy as np\nimport matplotlib.pyplot as plt\n\nG = 6.674e-11  # gravitational constant\n\ndef nbody_step(pos, vel, mass, dt):\n    n = len(mass)\n    acc = np.zeros_like(pos)\n    for i in range(n):\n        for j in range(n):\n            if i == j: continue\n            r = pos[j] - pos[i]\n            dist = np.linalg.norm(r) + 1e-10\n            acc[i] += G * mass[j] * r / dist**3\n    vel += acc * dt\n    pos += vel * dt\n    return pos, vel\n\n# Sun + Earth system (AU units, G=4π²)\nG = 4 * np.pi**2\nmass = np.array([1.0, 3e-6])           # solar masses\npos  = np.array([[0.,0.], [1.,0.]])    # AU\nvel  = np.array([[0.,0.], [0., 2*np.pi]])  # AU/yr\n\ntrajectory = [pos.copy()]\nfor _ in range(1000):\n    pos, vel = nbody_step(pos, vel, mass, dt=0.001)\n    trajectory.append(pos.copy())\n\ntraj = np.array(trajectory)\nplt.plot(traj[:,1,0], traj[:,1,1], 'b-', lw=0.5)\nplt.plot(0, 0, 'yo', ms=12, label='Sun')\nplt.axis('equal'); plt.legend(); plt.title('Earth Orbit (1 year)')\nplt.show()",
                "packages": ["numpy", "matplotlib"],
            },
            {
                "title": "Radio Astronomy — Signal Processing",
                "body": (
                    "Radio telescopes detect faint signals and require heavy DSP. "
                    "FFT-based spectral analysis, folding pulsar signals, and "
                    "removing radio-frequency interference (RFI)."
                ),
                "snippet": "import numpy as np\nimport matplotlib.pyplot as plt\n\n# Simulate a pulsar signal\nfs = 10000   # sample rate (Hz)\nduration = 1 # second\nt = np.linspace(0, duration, fs * duration)\n\n# Pulsar period = 33 ms (like Crab pulsar)\nperiod = 0.033\npulse = np.zeros_like(t)\nfor i, ti in enumerate(t):\n    phase = (ti % period) / period\n    if phase < 0.05:  # 5% duty cycle\n        pulse[i] = np.exp(-((phase - 0.025)/0.01)**2)\n\n# Add noise\nnoise = np.random.normal(0, 0.3, len(t))\nsignal = pulse + noise\n\n# FFT spectrum\nfreqs = np.fft.rfftfreq(len(t), 1/fs)\nspectrum = np.abs(np.fft.rfft(signal))\n\nplt.figure(figsize=(12,4))\nplt.subplot(1,2,1); plt.plot(t[:1000], signal[:1000]); plt.title('Signal')\nplt.subplot(1,2,2); plt.semilogy(freqs[:200], spectrum[:200]); plt.title('Spectrum')\nplt.tight_layout(); plt.show()",
                "packages": ["numpy", "matplotlib"],
                "links": [("🌐 scipy.signal", "https://docs.scipy.org/doc/scipy/reference/signal.html")],
            },
            {
                "title": "Exoplanet Transit Detection",
                "body": (
                    "When a planet crosses its star, brightness dips slightly. "
                    "This transit photometry method discovered thousands of exoplanets. "
                    "Simulate and detect transits using lightkurve."
                ),
                "snippet": "import numpy as np\nimport matplotlib.pyplot as plt\n\n# Simulate a transit light curve\nt = np.linspace(0, 10, 1000)  # days\n\n# Planet parameters\nperiod = 3.5      # days\nt0 = 1.5          # first transit\ndepth = 0.01      # 1% dip (Earth-like around Sun = 0.008%)\nduration = 0.1    # days\n\nflux = np.ones_like(t)\nfor center in np.arange(t0, 10, period):\n    in_transit = np.abs(t - center) < duration/2\n    # Trapezoidal shape\n    flux[in_transit] -= depth * (1 - (np.abs(t[in_transit] - center) / (duration/2))**2)\n\n# Add photon noise\nflux += np.random.normal(0, 0.002, len(t))\n\nplt.figure(figsize=(12,4))\nplt.plot(t, flux, 'k.', ms=2, alpha=0.7)\nplt.axhline(1-depth, color='r', ls='--', label=f'Transit depth {depth:.1%}')\nplt.xlabel('Time (days)'); plt.ylabel('Relative Flux')\nplt.title('Simulated Exoplanet Transit'); plt.legend()\nplt.show()",
                "packages": ["numpy", "matplotlib"],
                "links": [
                    ("🌐 lightkurve.org", "https://lightkurve.org"),
                ],
            },
        ],
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # Game Development
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "gamedev",
        "icon": "🎮",
        "title": "Game Development",
        "desc": "Pygame, Pyglet, and 2D/3D game basics",
        "color": "#fab387",
        "topics": [
            {
                "title": "Pygame — Your First Game",
                "body": (
                    "A bouncing ball in 30 lines. Pygame is the easiest way to start "
                    "making 2D games in Python — ideal for learning game loops, events, "
                    "and rendering."
                ),
                "snippet": "import pygame\n\npygame.init()\nscreen = pygame.display.set_mode((640, 480))\npygame.display.set_caption('Bouncing Ball')\nclock = pygame.time.Clock()\n\nx, y = 100, 100\nvx, vy = 4, 3\nradius = 20\n\nrunning = True\nwhile running:\n    for event in pygame.event.get():\n        if event.type == pygame.QUIT:\n            running = False\n\n    # Update physics\n    x += vx\n    y += vy\n    if x - radius < 0 or x + radius > 640:\n        vx = -vx\n    if y - radius < 0 or y + radius > 480:\n        vy = -vy\n\n    # Render\n    screen.fill((20, 20, 30))\n    pygame.draw.circle(screen, (137, 180, 250), (x, y), radius)\n    pygame.display.flip()\n    clock.tick(60)\n\npygame.quit()",
                "packages": ["pygame"],
                "links": [
                    ("🌐 pygame.org", "https://www.pygame.org"),
                ],
            },
            {
                "title": "Pyglet — Modern OpenGL Games",
                "body": (
                    "Pyglet uses native OpenGL for hardware acceleration. "
                    "Cleaner API than Pygame, better for larger games, "
                    "supports 3D rendering and shaders."
                ),
                "snippet": "import pyglet\n\nwindow = pyglet.window.Window(640, 480, 'Pyglet Demo')\nlabel = pyglet.text.Label(\n    'Hello, Pyglet!',\n    font_name='Arial', font_size=32,\n    x=window.width//2, y=window.height//2,\n    anchor_x='center', anchor_y='center',\n)\n\nangle = 0.0\n\n@window.event\ndef on_draw():\n    window.clear()\n    label.draw()\n\ndef update(dt):\n    global angle\n    angle += dt * 50\n    label.rotation = angle\n\npyglet.clock.schedule_interval(update, 1/60)\npyglet.app.run()",
                "packages": ["pyglet"],
                "links": [
                    ("🌐 pyglet.org", "https://pyglet.org"),
                ],
            },
            {
                "title": "Arcade — Friendly Game Framework",
                "body": (
                    "Built on top of Pyglet, Arcade has a simpler and more pythonic API "
                    "than Pygame. Ships with physics, sprite systems, and tilemap loaders."
                ),
                "snippet": "import arcade\n\nWIDTH, HEIGHT = 800, 600\n\nclass Game(arcade.Window):\n    def __init__(self):\n        super().__init__(WIDTH, HEIGHT, 'Arcade Demo')\n        arcade.set_background_color(arcade.color.DARK_SLATE_BLUE)\n        self.x = WIDTH // 2\n        self.y = HEIGHT // 2\n\n    def on_draw(self):\n        self.clear()\n        arcade.draw_circle_filled(self.x, self.y, 30, arcade.color.AMBER)\n\n    def on_key_press(self, key, modifiers):\n        step = 20\n        if key == arcade.key.LEFT:  self.x -= step\n        if key == arcade.key.RIGHT: self.x += step\n        if key == arcade.key.UP:    self.y += step\n        if key == arcade.key.DOWN:  self.y -= step\n\nGame().run() if hasattr(Game(), 'run') else arcade.run()",
                "packages": ["arcade"],
                "links": [
                    ("🌐 api.arcade.academy", "https://api.arcade.academy/"),
                ],
            },
            {
                "title": "Collision Detection & Physics",
                "body": (
                    "Collision detection is the backbone of any game. "
                    "Pygame provides rect-based AABB collision. "
                    "For more realistic physics use pymunk (2D Chipmunk binding)."
                ),
                "snippet": "import pygame\nimport pymunk\nimport pymunk.pygame_util\n\npygame.init()\nscreen = pygame.display.set_mode((600, 400))\nclock = pygame.time.Clock()\n\nspace = pymunk.Space()\nspace.gravity = (0, -900)\n\n# Ground\nground = pymunk.Segment(space.static_body, (0, 50), (600, 50), 5)\nground.friction = 0.8\nspace.add(ground)\n\n# Falling ball\nbody = pymunk.Body(1, pymunk.moment_for_circle(1, 0, 20))\nbody.position = (300, 350)\nshape = pymunk.Circle(body, 20)\nshape.elasticity = 0.8\nspace.add(body, shape)\n\ndraw_options = pymunk.pygame_util.DrawOptions(screen)\n\nrunning = True\nwhile running:\n    for event in pygame.event.get():\n        if event.type == pygame.QUIT: running = False\n    screen.fill((20, 20, 30))\n    space.step(1/60)\n    space.debug_draw(draw_options)\n    pygame.display.flip()\n    clock.tick(60)\npygame.quit()",
                "packages": ["pygame", "pymunk"],
                "links": [("🌐 pymunk.org", "https://www.pymunk.org")],
            },
            {
                "title": "Sprite Sheets & Animation",
                "body": (
                    "Sprite sheets pack multiple animation frames into one image. "
                    "Load once, blit different regions each frame — faster than loading "
                    "individual files."
                ),
                "snippet": "import pygame\n\npygame.init()\nscreen = pygame.display.set_mode((400, 300))\nclock = pygame.time.Clock()\n\n# Load sprite sheet (each frame 64x64)\n# sheet = pygame.image.load('character.png').convert_alpha()\n# Simulate with colored rects\nCOLORS = [(255,0,0),(0,255,0),(0,0,255),(255,255,0)]\nFRAME_W, FRAME_H = 64, 64\nFPS = 8  # animation fps\n\nframe = 0\ntimer = 0\n\nrunning = True\nwhile running:\n    dt = clock.tick(60) / 1000\n    for event in pygame.event.get():\n        if event.type == pygame.QUIT: running = False\n\n    timer += dt\n    if timer >= 1/FPS:\n        frame = (frame + 1) % len(COLORS)\n        timer = 0\n\n    screen.fill((30, 30, 40))\n    # Draw current frame (colored rect as placeholder)\n    pygame.draw.rect(screen, COLORS[frame], (168, 118, FRAME_W, FRAME_H))\n    pygame.draw.rect(screen, (255,255,255), (168, 118, FRAME_W, FRAME_H), 2)\n    pygame.display.flip()\npygame.quit()",
                "packages": ["pygame"],
                "links": [("📖 pygame Sprite docs", "https://www.pygame.org/docs/ref/sprite.html")],
            },
            {
                "title": "Tilemap & Tiled Integration",
                "body": (
                    "Tilemaps build worlds from reusable tiles. "
                    "Design levels in Tiled editor (free), export as TMX, "
                    "and load with pytiled-parser or arcade's built-in loader."
                ),
                "snippet": "# With Arcade's built-in Tiled support:\nimport arcade\n\nclass TiledGame(arcade.Window):\n    def __init__(self):\n        super().__init__(800, 600, 'Tiled Map Demo')\n        self.tile_map = None\n        self.scene = None\n        self.camera = arcade.Camera(800, 600)\n\n    def setup(self):\n        # Load a .tmx file exported from Tiled editor\n        # self.tile_map = arcade.load_tilemap('map.tmx', scaling=2.0)\n        # self.scene = arcade.Scene.from_tilemap(self.tile_map)\n        pass\n\n    def on_draw(self):\n        self.clear()\n        self.camera.use()\n        # self.scene.draw()\n        arcade.draw_text('Load a .tmx tilemap!', 200, 300,\n                         arcade.color.WHITE, 24)\n\nTiledGame().setup()\nif __name__ == '__main__':\n    arcade.run()",
                "packages": ["arcade"],
                "links": [("🌐 mapeditor.org", "https://www.mapeditor.org/")],
            },
            {
                "title": "Sound & Music with Pygame",
                "body": (
                    "pygame.mixer handles sound effects and background music. "
                    "Load OGG/WAV files for sound effects, MP3/OGG for music. "
                    "Control volume, channels, and loop count."
                ),
                "snippet": "import pygame\nimport numpy as np\n\npygame.init()\npygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)\n\n# Generate a beep sound programmatically (440 Hz sine wave)\nfs = 44100\nduration = 0.3  # seconds\nt = np.linspace(0, duration, int(fs * duration), False)\nwave = (np.sin(2 * np.pi * 440 * t) * 32767).astype(np.int16)\nstereo = np.column_stack([wave, wave])\n\nsound = pygame.sndarray.make_sound(stereo)\n\n# Play sound\nscreen = pygame.display.set_mode((300, 200))\npygame.display.set_caption('Press SPACE to beep')\nclock = pygame.time.Clock()\n\nrunning = True\nwhile running:\n    for event in pygame.event.get():\n        if event.type == pygame.QUIT: running = False\n        if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:\n            sound.play()\n    clock.tick(60)\npygame.quit()",
                "packages": ["pygame", "numpy"],
                "links": [("📖 pygame.mixer docs", "https://www.pygame.org/docs/ref/mixer.html")],
            },
            {
                "title": "Game State Machine",
                "body": (
                    "A State Machine (FSM) cleanly separates Menu, Playing, Paused, "
                    "and GameOver states. Each state handles its own events, updates, "
                    "and rendering — no tangled if/else chains."
                ),
                "snippet": "import pygame\nfrom enum import Enum, auto\n\nclass State(Enum):\n    MENU = auto()\n    PLAYING = auto()\n    PAUSED = auto()\n    GAME_OVER = auto()\n\npygame.init()\nscreen = pygame.display.set_mode((400, 300))\nclock = pygame.time.Clock()\nfont = pygame.font.SysFont(None, 36)\n\nstate = State.MENU\nscore = 0\n\nrunning = True\nwhile running:\n    for event in pygame.event.get():\n        if event.type == pygame.QUIT: running = False\n        if event.type == pygame.KEYDOWN:\n            if state == State.MENU and event.key == pygame.K_RETURN:\n                state = State.PLAYING; score = 0\n            elif state == State.PLAYING and event.key == pygame.K_ESCAPE:\n                state = State.PAUSED\n            elif state == State.PAUSED and event.key == pygame.K_ESCAPE:\n                state = State.PLAYING\n            elif state == State.GAME_OVER and event.key == pygame.K_RETURN:\n                state = State.MENU\n\n    if state == State.PLAYING:\n        score += 1\n        if score > 300: state = State.GAME_OVER\n\n    screen.fill((20,20,30))\n    labels = {State.MENU: 'MENU — Press ENTER', State.PLAYING: f'PLAYING — score {score}',\n              State.PAUSED: 'PAUSED — ESC to resume', State.GAME_OVER: 'GAME OVER — ENTER'}\n    txt = font.render(labels[state], True, (200,200,200))\n    screen.blit(txt, (20, 130))\n    pygame.display.flip(); clock.tick(60)\npygame.quit()",
                "packages": ["pygame"],
                "links": [("📖 Wikipedia — FSM", "https://en.wikipedia.org/wiki/Finite-state_machine")],
            },
        ],
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # GUI / Desktop Apps
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "gui",
        "icon": "🖥️",
        "title": "GUI / Desktop Apps",
        "desc": "PySide6, Tkinter, Textual — build native apps",
        "color": "#74c7ec",
        "topics": [
            {
                "title": "PySide6 — Professional Qt GUIs",
                "body": (
                    "The same framework VenvStudio uses! Industrial-strength widgets, "
                    "native look and feel on Linux/macOS/Windows, comprehensive event system."
                ),
                "snippet": "from PySide6.QtWidgets import (\n    QApplication, QMainWindow, QWidget, QVBoxLayout,\n    QPushButton, QLabel, QSlider,\n)\nfrom PySide6.QtCore import Qt\nimport sys\n\nclass Demo(QMainWindow):\n    def __init__(self):\n        super().__init__()\n        self.setWindowTitle('PySide6 Demo')\n        self.resize(400, 300)\n\n        central = QWidget()\n        layout = QVBoxLayout(central)\n\n        self.label = QLabel('Slide me!')\n        self.label.setAlignment(Qt.AlignCenter)\n        self.label.setStyleSheet('font-size: 24px;')\n\n        slider = QSlider(Qt.Horizontal)\n        slider.setRange(0, 100)\n        slider.valueChanged.connect(\n            lambda v: self.label.setText(f'Value: {v}')\n        )\n\n        btn = QPushButton('Click me')\n        btn.clicked.connect(lambda: self.label.setText('Clicked!'))\n\n        layout.addWidget(self.label)\n        layout.addWidget(slider)\n        layout.addWidget(btn)\n        self.setCentralWidget(central)\n\napp = QApplication(sys.argv)\nwin = Demo()\nwin.show()\nsys.exit(app.exec())",
                "packages": ["PySide6"],
                "links": [
                    ("🌐 doc.qt.io/qtforpython", "https://doc.qt.io/qtforpython-6/"),
                ],
            },
            {
                "title": "Tkinter — Built-in & Simple",
                "body": (
                    "Ships with every Python install. Ugly by default but unbeatable for "
                    "quick utilities and single-file scripts. Pair with ttk for modern styling."
                ),
                "snippet": "import tkinter as tk\nfrom tkinter import ttk, messagebox\n\nroot = tk.Tk()\nroot.title('Tkinter Demo')\nroot.geometry('340x200')\n\n# Use ttk for modern native-looking widgets\nframe = ttk.Frame(root, padding=20)\nframe.pack(fill='both', expand=True)\n\nttk.Label(frame, text='Your name:', font=('Arial', 12)).pack(pady=4)\nname_var = tk.StringVar()\nttk.Entry(frame, textvariable=name_var, width=30).pack(pady=4)\n\ndef greet():\n    name = name_var.get() or 'stranger'\n    messagebox.showinfo('Greeting', f'Hello, {name}!')\n\nttk.Button(frame, text='Greet', command=greet).pack(pady=8)\nroot.mainloop()",
                "links": [
                    ("📖 Tk docs", "https://docs.python.org/3/library/tkinter.html"),
                ],
            },
            {
                "title": "Textual — Terminal UIs That Look Like Apps",
                "body": (
                    "Build rich TUI applications with CSS-like styling. Reactive, "
                    "async, cross-platform. Your terminal finally looks good."
                ),
                "snippet": "from textual.app import App, ComposeResult\nfrom textual.widgets import Header, Footer, Button, Static\nfrom textual.containers import Container\n\nclass DemoApp(App):\n    CSS = '''\n    Screen { align: center middle; }\n    Button { margin: 1 2; }\n    #count { text-align: center; color: $accent; text-style: bold; }\n    '''\n\n    def compose(self) -> ComposeResult:\n        yield Header()\n        yield Container(\n            Static('Counter: 0', id='count'),\n            Button('+', variant='success', id='inc'),\n            Button('-', variant='error', id='dec'),\n        )\n        yield Footer()\n\n    def on_mount(self):\n        self.count = 0\n\n    def on_button_pressed(self, event):\n        self.count += 1 if event.button.id == 'inc' else -1\n        self.query_one('#count').update(f'Counter: {self.count}')\n\nDemoApp().run()",
                "packages": ["textual"],
                "links": [
                    ("🌐 textual.textualize.io", "https://textual.textualize.io"),
                ],
            },
            {
                "title": "Layouts & Responsive UI",
                "body": (
                    "PySide6 layouts automatically resize widgets when the window grows. "
                    "QHBoxLayout, QVBoxLayout, QGridLayout, and QFormLayout are the four pillars. "
                    "Combine them to build complex UIs."
                ),
                "snippet": "from PySide6.QtWidgets import (\n    QApplication, QWidget, QHBoxLayout, QVBoxLayout,\n    QGridLayout, QLabel, QPushButton, QLineEdit, QSizePolicy\n)\nimport sys\n\napp = QApplication(sys.argv)\nwindow = QWidget()\nwindow.setWindowTitle('Layout Demo')\nwindow.resize(400, 300)\n\nmain = QVBoxLayout(window)\n\n# Top bar\ntop = QHBoxLayout()\ntop.addWidget(QLabel('Search:'))\ntop.addWidget(QLineEdit())\ntop.addWidget(QPushButton('Go'))\nmain.addLayout(top)\n\n# Grid of buttons\ngrid = QGridLayout()\nfor r in range(3):\n    for c in range(3):\n        btn = QPushButton(f'({r},{c})')\n        grid.addWidget(btn, r, c)\nmain.addLayout(grid)\n\n# Stretch to push everything up\nmain.addStretch()\nwindow.show()\nsys.exit(app.exec())",
                "packages": ["PySide6"],
                "links": [("📖 Qt Layouts", "https://doc.qt.io/qt-6/layout.html")],
            },
            {
                "title": "Signals & Slots — Event System",
                "body": (
                    "Qt's signal/slot mechanism connects events to handlers without tight coupling. "
                    "Built-in signals (clicked, textChanged) or define custom signals "
                    "with Signal()."
                ),
                "snippet": "from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QPushButton, QLabel, QSlider\nfrom PySide6.QtCore import Signal, QObject, Qt\nimport sys\n\nclass Counter(QObject):\n    value_changed = Signal(int)  # custom signal\n\n    def __init__(self):\n        super().__init__()\n        self._val = 0\n\n    def increment(self):\n        self._val += 1\n        self.value_changed.emit(self._val)  # emit signal\n\napp = QApplication(sys.argv)\nwindow = QWidget()\nlayout = QVBoxLayout(window)\n\nlabel = QLabel('Count: 0')\nbtn   = QPushButton('Click me')\ncounter = Counter()\n\n# Connect signal to slot (any callable)\ncounter.value_changed.connect(lambda v: label.setText(f'Count: {v}'))\nbtn.clicked.connect(counter.increment)\n\nlayout.addWidget(label)\nlayout.addWidget(btn)\nwindow.show()\nsys.exit(app.exec())",
                "packages": ["PySide6"],
                "links": [("📖 Qt Signals & Slots", "https://doc.qt.io/qt-6/signalsandslots.html")],
            },
            {
                "title": "Threading — Keep UI Responsive",
                "body": (
                    "Never run long tasks on the main thread — it freezes the UI. "
                    "Use QThread or concurrent.futures. "
                    "Communicate results back via signals."
                ),
                "snippet": "from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QPushButton, QLabel, QProgressBar\nfrom PySide6.QtCore import QThread, Signal\nimport time, sys\n\nclass Worker(QThread):\n    progress = Signal(int)\n    finished = Signal(str)\n\n    def run(self):\n        for i in range(1, 11):\n            time.sleep(0.3)          # simulate work\n            self.progress.emit(i * 10)\n        self.finished.emit('Done!')\n\napp = QApplication(sys.argv)\nwin = QWidget()\nlayout = QVBoxLayout(win)\n\nlabel = QLabel('Press Start')\nbar   = QProgressBar(); bar.setRange(0, 100)\nbtn   = QPushButton('Start')\n\nworker = Worker()\nworker.progress.connect(bar.setValue)\nworker.finished.connect(label.setText)\nbtn.clicked.connect(worker.start)\nbtn.clicked.connect(lambda: btn.setEnabled(False))\n\nlayout.addWidget(label); layout.addWidget(bar); layout.addWidget(btn)\nwin.show(); sys.exit(app.exec())",
                "packages": ["PySide6"],
                "links": [("📖 QThread docs", "https://doc.qt.io/qt-6/qthread.html")],
            },
            {
                "title": "System Tray & Notifications",
                "body": (
                    "QSystemTrayIcon lets your app live in the system tray. "
                    "Show notifications, context menus, and hide/show the main window "
                    "on tray icon click."
                ),
                "snippet": "from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu, QMainWindow\nfrom PySide6.QtGui import QIcon, QPixmap, QColor\nimport sys\n\napp = QApplication(sys.argv)\napp.setQuitOnLastWindowClosed(False)  # keep alive when window closed\n\n# Create a simple colored icon\npx = QPixmap(32, 32); px.fill(QColor('#89b4fa'))\nicon = QIcon(px)\n\ntray = QSystemTrayIcon(icon, app)\ntray.setToolTip('My Tray App')\n\nmenu = QMenu()\nshow_act  = menu.addAction('Show Window')\nquit_act  = menu.addAction('Quit')\ntray.setContextMenu(menu)\n\nwin = QMainWindow()\nwin.setWindowTitle('Tray Demo')\nwin.resize(300, 200)\n\nshow_act.triggered.connect(win.show)\nquit_act.triggered.connect(app.quit)\ntray.activated.connect(lambda r: win.show() if r == QSystemTrayIcon.Trigger else None)\n\ntray.show()\ntray.showMessage('Ready', 'App is running in tray!', QSystemTrayIcon.Information, 2000)\nwin.show()\nsys.exit(app.exec())",
                "packages": ["PySide6"],
                "links": [("📖 QSystemTrayIcon", "https://doc.qt.io/qt-6/qsystemtrayicon.html")],
            },
            {
                "title": "Tkinter — Built-in GUI",
                "body": (
                    "Tkinter ships with Python — no install needed. "
                    "Great for simple tools and scripts. "
                    "Supports ttk themed widgets for a modern look."
                ),
                "snippet": "import tkinter as tk\nfrom tkinter import ttk, messagebox\n\nroot = tk.Tk()\nroot.title('Tkinter Demo')\nroot.geometry('300x200')\n\n# ttk styled frame\nframe = ttk.Frame(root, padding=20)\nframe.pack(fill='both', expand=True)\n\nttk.Label(frame, text='Enter your name:').pack(anchor='w')\nentry = ttk.Entry(frame)\nentry.pack(fill='x', pady=4)\n\ndef greet():\n    name = entry.get().strip() or 'World'\n    messagebox.showinfo('Hello', f'Hello, {name}!')\n\nttk.Button(frame, text='Greet', command=greet).pack(pady=8)\n\n# Progress bar example\nbar = ttk.Progressbar(frame, mode='indeterminate')\nbar.pack(fill='x')\nbar.start(10)\n\nroot.mainloop()",
                "packages": [],
                "links": [("📖 Tkinter docs", "https://docs.python.org/3/library/tkinter.html"), ("🌐 TkDocs", "https://tkdocs.com")],
            },
            {
                "title": "File Dialogs & Settings Persistence",
                "body": (
                    "QFileDialog opens native file pickers. "
                    "QSettings stores user preferences in the OS-native location "
                    "(Registry on Windows, ~/.config on Linux, plist on macOS)."
                ),
                "snippet": "from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QPushButton, QLabel, QFileDialog\nfrom PySide6.QtCore import QSettings\nimport sys\n\napp = QApplication(sys.argv)\nwin = QWidget(); win.resize(400, 200)\nlayout = QVBoxLayout(win)\n\nsettings = QSettings('MyCompany', 'MyApp')\nlast_dir = settings.value('last_dir', '')\n\nlabel = QLabel('Last dir: ' + (last_dir or '(none)'))\nlayout.addWidget(label)\n\ndef open_file():\n    path, _ = QFileDialog.getOpenFileName(win, 'Open File', last_dir, '*.py')\n    if path:\n        import os; d = os.path.dirname(path)\n        settings.setValue('last_dir', d)\n        label.setText('Opened: ' + path)\n\nbtn = QPushButton('Open File'); btn.clicked.connect(open_file)\nlayout.addWidget(label); layout.addWidget(btn)\nwin.show(); sys.exit(app.exec())",
                "packages": ["PySide6"],
            }
        ],
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # Web Development
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "web",
        "icon": "🌐",
        "title": "Web Development",
        "desc": "FastAPI, Flask, Django — build web APIs and apps",
        "color": "#89b4fa",
        "topics": [
            {
                "title": "FastAPI — Modern Async APIs",
                "body": (
                    "Automatic OpenAPI docs, type-hint validation, async/await out of the box. "
                    "The go-to choice for new Python web APIs in 2026."
                ),
                "snippet": "from fastapi import FastAPI, HTTPException\nfrom pydantic import BaseModel\nfrom typing import Optional\n\napp = FastAPI(title='My API', version='1.0')\n\nclass Item(BaseModel):\n    name: str\n    price: float\n    is_offer: Optional[bool] = None\n\nitems_db: dict[int, Item] = {}\n\n@app.get('/')\ndef root():\n    return {'status': 'ok', 'items': len(items_db)}\n\n@app.post('/items/', status_code=201)\ndef create_item(item: Item) -> dict:\n    item_id = len(items_db) + 1\n    items_db[item_id] = item\n    return {'item_id': item_id, 'item': item}\n\n@app.get('/items/{item_id}')\ndef read_item(item_id: int) -> Item:\n    if item_id not in items_db:\n        raise HTTPException(404, 'Item not found')\n    return items_db[item_id]\n\n# Run: uvicorn main:app --reload\n# Interactive docs at http://localhost:8000/docs",
                "packages": ["fastapi", "uvicorn[standard]"],
                "links": [
                    ("🌐 fastapi.tiangolo.com", "https://fastapi.tiangolo.com"),
                ],
            },
            {
                "title": "Flask — Minimalist & Classic",
                "body": (
                    "The classic microframework. Small core, huge ecosystem. "
                    "Perfect when you want total control over your stack."
                ),
                "snippet": "from flask import Flask, jsonify, request, render_template_string\n\napp = Flask(__name__)\n\n@app.route('/')\ndef index():\n    return render_template_string('''\n        <h1>Hello, Flask!</h1>\n        <p>Try <a href=\"/api/hello/World\">/api/hello/World</a></p>\n    ''')\n\n@app.route('/api/hello/<name>')\ndef hello(name):\n    return jsonify(message=f'Hello, {name}!', tool='flask')\n\n@app.route('/api/echo', methods=['POST'])\ndef echo():\n    return jsonify(received=request.get_json())\n\nif __name__ == '__main__':\n    app.run(debug=True, port=5000)",
                "packages": ["flask"],
                "links": [
                    ("🌐 flask.palletsprojects.com", "https://flask.palletsprojects.com"),
                ],
            },
            {
                "title": "Streamlit — Data Apps in Minutes",
                "body": (
                    "Turn a Python script into a web app with no HTML or JS. "
                    "Perfect for ML demos, dashboards, and internal tools."
                ),
                "snippet": "import streamlit as st\nimport pandas as pd\nimport numpy as np\n\nst.set_page_config(page_title='My Dashboard', layout='wide')\nst.title('📊 Interactive Dashboard')\n\n# Sidebar controls\nn = st.sidebar.slider('Number of points', 10, 1000, 100)\nnoise = st.sidebar.slider('Noise', 0.0, 1.0, 0.2)\n\n# Generate data\nx = np.linspace(0, 4*np.pi, n)\ny = np.sin(x) + np.random.randn(n) * noise\ndf = pd.DataFrame({'x': x, 'y': y})\n\n# Layout\ncol1, col2 = st.columns(2)\ncol1.line_chart(df.set_index('x'))\ncol2.dataframe(df.describe())\n\nif st.button('Regenerate'):\n    st.rerun()\n\n# Run: streamlit run app.py",
                "packages": ["streamlit", "pandas", "numpy"],
                "links": [
                    ("🌐 streamlit.io", "https://streamlit.io"),
                ],
            },
            {
                "title": "httpx — Modern HTTP Client",
                "body": (
                    "The successor to requests. Same friendly API, plus async support "
                    "and HTTP/2. Use it for scripts, scrapers, and API clients."
                ),
                "snippet": "import httpx\nimport asyncio\n\n# Synchronous (requests-compatible)\nr = httpx.get('https://api.github.com/users/octocat')\nr.raise_for_status()\nprint(r.json()['bio'])\n\n# Async: fire many requests in parallel\nasync def fetch_all():\n    urls = [f'https://httpbin.org/delay/{i}' for i in range(1, 4)]\n    async with httpx.AsyncClient(timeout=10.0) as client:\n        tasks = [client.get(url) for url in urls]\n        responses = await asyncio.gather(*tasks)\n        for r in responses:\n            print(r.status_code, r.url)\n\nasyncio.run(fetch_all())",
                "packages": ["httpx"],
                "links": [
                    ("🌐 httpx.org", "https://www.python-httpx.org"),
                ],
            },
            {
                "title": "Django — Full-Stack Web Framework",
                "body": (
                    "Django is Python's batteries-included web framework. It comes with an ORM, admin panel, authentication, forms, and templating out of the box. Perfect for content sites, dashboards, and any project that needs a database-backed web app fast."
                ),
                "tip": "Django project structure:\n  myproject/\n    manage.py\n    myproject/settings.py\n    myapp/models.py     <- database tables\n    myapp/views.py      <- request handlers\n    myapp/urls.py       <- URL routing\n    myapp/templates/    <- HTML templates\n\nKey commands:\n  django-admin startproject mysite\n  python manage.py startapp blog\n  python manage.py makemigrations\n  python manage.py migrate\n  python manage.py runserver",
                "packages": ["Django"],
                "links": [("🌐 djangoproject.com", "https://www.djangoproject.com")],
            },
            {
                "title": "WebSockets & Real-Time Apps",
                "body": (
                    "WebSockets provide a persistent two-way connection between browser and server. Use them for live dashboards, chat apps, collaborative tools, and streaming ML results. FastAPI supports WebSockets natively. For scaling, use websockets or socket.io."
                ),
                "snippet": "# FastAPI WebSocket example\nfrom fastapi import FastAPI, WebSocket\nfrom fastapi.responses import HTMLResponse\n\napp = FastAPI()\n\n@app.websocket('/ws')\nasync def websocket_endpoint(ws: WebSocket):\n    await ws.accept()\n    while True:\n        data = await ws.receive_text()\n        await ws.send_text(f'Echo: {data}')\n\n# Client (JavaScript):\n# const ws = new WebSocket('ws://localhost:8000/ws')\n# ws.onmessage = e => console.log(e.data)\n# ws.send('Hello!')",
                "packages": ["fastapi", "uvicorn"],
                "links": [("📖 FastAPI WebSockets", "https://fastapi.tiangolo.com/advanced/websockets/"), ("🌐 websockets lib", "https://websockets.readthedocs.io")],
            },
            {
                "title": "REST API Design Best Practices",
                "body": (
                    "A well-designed REST API uses HTTP methods correctly, returns consistent JSON, and includes proper status codes and error messages. These patterns make your API predictable and easy to use."
                ),
                "tip": "HTTP methods:\n  GET    /items          list all items\n  GET    /items/{id}     get one item\n  POST   /items          create new item\n  PUT    /items/{id}     replace item\n  PATCH  /items/{id}     update fields\n  DELETE /items/{id}     delete item\n\nStatus codes:\n  200 OK        201 Created    204 No Content\n  400 Bad Request  401 Unauthorized  404 Not Found\n  422 Validation Error  500 Server Error",
                "links": [("📖 REST best practices", "https://restfulapi.net"), ("📖 HTTP status codes", "https://httpstatuses.io")],
            },
            {
                "title": "Celery — Background Tasks & Job Queues",
                "body": (
                    "Celery runs Python tasks asynchronously in the background. Sending emails, processing images, running ML inference, calling slow APIs — offload them to Celery workers so your web server stays responsive. Uses Redis or RabbitMQ as a message broker."
                ),
                "tip": "Celery workflow:\n  1. Define task with @celery.task decorator\n  2. Call task.delay(args) from your web view\n  3. Celery worker picks it up and runs it\n  4. Result stored in backend (Redis/DB)\n\nStart worker:\n  celery -A myapp worker --loglevel=info\n\nMonitor tasks:\n  celery -A myapp flower  (web dashboard)",
                "packages": ["celery", "redis"],
                "links": [("🌐 docs.celeryq.dev", "https://docs.celeryq.dev")],
            },
        ],
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # Testing & Quality
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "testing",
        "icon": "🧪",
        "title": "Testing & Code Quality",
        "desc": "pytest, mypy, ruff, pre-commit — ship with confidence",
        "color": "#94e2d5",
        "topics": [
            {
                "title": "pytest — The Testing Standard",
                "body": (
                    "Simpler than unittest, with powerful fixtures and plugins. "
                    "The expected testing tool in every Python project."
                ),
                "snippet": "# test_math.py\nimport pytest\n\ndef add(a, b):\n    return a + b\n\n# Basic test\ndef test_add_positive():\n    assert add(2, 3) == 5\n\n# Parametrize — one test, many cases\n@pytest.mark.parametrize('a,b,expected', [\n    (0, 0, 0),\n    (1, 2, 3),\n    (-1, 1, 0),\n    (1.5, 2.5, 4.0),\n])\ndef test_add(a, b, expected):\n    assert add(a, b) == expected\n\n# Fixture — reusable setup\n@pytest.fixture\ndef big_list():\n    return list(range(1000))\n\ndef test_len(big_list):\n    assert len(big_list) == 1000\n\n# Run: pytest -v\n# Run with coverage: pytest --cov=mypackage",
                "packages": ["pytest", "pytest-cov"],
                "links": [
                    ("🌐 docs.pytest.org", "https://docs.pytest.org"),
                ],
            },
            {
                "title": "ruff — Lightning-Fast Linter",
                "body": (
                    "Written in Rust, 10-100× faster than flake8/pylint. Also handles "
                    "formatting (drop-in Black replacement) and auto-fixes most issues."
                ),
                "snippet": "# Install\npip install ruff\n\n# Check your code\nruff check .\n\n# Auto-fix what's fixable\nruff check --fix .\n\n# Format (Black-compatible)\nruff format .\n\n# Configure in pyproject.toml:\n[tool.ruff]\nline-length = 100\ntarget-version = 'py311'\n\n[tool.ruff.lint]\nselect = ['E', 'F', 'W', 'I', 'N', 'UP', 'B']\nignore = ['E501']  # handled by formatter\n\n[tool.ruff.format]\nquote-style = 'double'",
                "packages": ["ruff"],
                "links": [
                    ("🌐 docs.astral.sh/ruff", "https://docs.astral.sh/ruff/"),
                ],
            },
            {
                "title": "mypy — Static Type Checking",
                "body": (
                    "Catches type errors before you run. Python's type hints get teeth — "
                    "find None-dereferences, wrong argument types, and more at compile time."
                ),
                "snippet": "# example.py\nfrom typing import Optional\n\ndef greet(name: str, times: int = 1) -> str:\n    return f'Hello, {name}! ' * times\n\ndef find_user(user_id: int) -> Optional[str]:\n    users = {1: 'alice', 2: 'bob'}\n    return users.get(user_id)\n\n# This will raise a type error:\nuser = find_user(3)\nprint(user.upper())  # mypy: error — user could be None!\n\n# Run type checker:\n# mypy example.py\n# mypy --strict example.py  # more paranoid mode\n\n# In pyproject.toml:\n[tool.mypy]\nstrict = true\npython_version = '3.11'",
                "packages": ["mypy"],
                "links": [
                    ("🌐 mypy-lang.org", "https://mypy-lang.org"),
                ],
            },
            {
                "title": "pre-commit — Automatic Git Hooks",
                "body": (
                    "Run ruff, mypy, and other checks automatically before every git commit. "
                    "Never accidentally push unformatted code again."
                ),
                "snippet": "# .pre-commit-config.yaml\nrepos:\n  - repo: https://github.com/astral-sh/ruff-pre-commit\n    rev: v0.6.0\n    hooks:\n      - id: ruff\n        args: [--fix]\n      - id: ruff-format\n\n  - repo: https://github.com/pre-commit/mirrors-mypy\n    rev: v1.11.0\n    hooks:\n      - id: mypy\n\n  - repo: https://github.com/pre-commit/pre-commit-hooks\n    rev: v4.6.0\n    hooks:\n      - id: trailing-whitespace\n      - id: end-of-file-fixer\n      - id: check-yaml\n      - id: check-added-large-files\n\n# Install the hooks\npip install pre-commit\npre-commit install\npre-commit run --all-files",
                "packages": ["pre-commit"],
                "links": [
                    ("🌐 pre-commit.com", "https://pre-commit.com"),
                ],
            },
            {
                "title": "pytest — Fixtures & Parametrize",
                "body": (
                    "pytest fixtures share setup code between tests. @pytest.mark.parametrize runs the same test with multiple inputs automatically. Together they eliminate test boilerplate and make your test suite DRY."
                ),
                "snippet": "import pytest\n\n# Fixture: shared setup, auto-cleaned up\n@pytest.fixture\ndef db_connection():\n    conn = create_test_db()\n    yield conn          # test runs here\n    conn.close()        # cleanup after test\n\n# Parametrize: same test, many inputs\n@pytest.mark.parametrize('inp, expected', [\n    (2,  4),\n    (3,  9),\n    (-1, 1),\n    (0,  0),\n])\ndef test_square(inp, expected):\n    assert inp ** 2 == expected\n\n# Run: pytest -v\n# Coverage: pytest --cov=src",
                "packages": ["pytest", "pytest-cov"],
                "links": [("📖 pytest fixtures", "https://docs.pytest.org/en/stable/reference/fixtures.html"), ("📖 parametrize", "https://docs.pytest.org/en/stable/how-to/parametrize.html")],
            },
            {
                "title": "Hypothesis — Property-Based Testing",
                "body": (
                    "Instead of writing specific test cases, Hypothesis generates hundreds of random inputs and finds edge cases you never thought of. It's especially powerful for finding off-by-one errors, overflow bugs, and encoding issues."
                ),
                "snippet": "from hypothesis import given, strategies as st\n\ndef encode_decode(s):\n    return s.encode('utf-8').decode('utf-8')\n\n@given(st.text())\ndef test_encode_decode_roundtrip(s):\n    assert encode_decode(s) == s  # must hold for ALL strings\n\n# Hypothesis tries: empty string, unicode, null bytes,\n# very long strings, special chars -- automatically!\n\n@given(\n    st.lists(st.integers(), min_size=1)\n)\ndef test_sort_idempotent(lst):\n    once = sorted(lst)\n    twice = sorted(sorted(lst))\n    assert once == twice",
                "packages": ["hypothesis"],
                "links": [("🌐 hypothesis.works", "https://hypothesis.works")],
            },
            {
                "title": "CI/CD with GitHub Actions",
                "body": (
                    "GitHub Actions runs your tests automatically on every push and pull request. Define a workflow YAML file in .github/workflows/ and GitHub runs it on their servers for free. Catch bugs before they reach main."
                ),
                "snippet": "# .github/workflows/tests.yml\nname: Tests\non: [push, pull_request]\n\njobs:\n  test:\n    runs-on: ubuntu-latest\n    strategy:\n      matrix:\n        python-version: ['3.11', '3.12', '3.13']\n    steps:\n      - uses: actions/checkout@v4\n      - uses: actions/setup-python@v5\n        with:\n          python-version: ${{ matrix.python-version }}\n      - run: pip install -e '.[dev]'\n      - run: pytest --cov=src\n      - run: ruff check .",
                "links": [("📖 GitHub Actions docs", "https://docs.github.com/en/actions"), ("🌐 actions/setup-python", "https://github.com/actions/setup-python")],
            },
            {
                "title": "Code Coverage — What to Measure",
                "body": (
                    "Coverage measures which lines of your code are executed during tests. High coverage does not guarantee bug-free code, but it shows which parts are untested. Aim for 80%+ on critical business logic; 100% coverage on everything is usually overkill."
                ),
                "tip": "pytest-cov commands:\n  pytest --cov=src                  basic report\n  pytest --cov=src --cov-report=html  HTML report\n  pytest --cov=src --cov-fail-under=80  fail if < 80%\n\nWhat to focus on:\n  - Core business logic: aim for 90%+\n  - Error handling paths: often untested\n  - Utility functions: easy to reach 100%\n  - UI code: hard to test, lower priority",
                "packages": ["pytest-cov"],
                "links": [("🌐 pytest-cov", "https://pytest-cov.readthedocs.io"), ("🌐 coverage.py", "https://coverage.readthedocs.io")],
            },
        ],
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # Automation & DevOps
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "automation",
        "icon": "⚙️",
        "title": "Automation & DevOps",
        "desc": "Scripts, tasks, scheduling, deployment",
        "color": "#fab387",
        "topics": [
            {
                "title": "pathlib — Modern File Paths",
                "body": (
                    "Forget os.path.join! pathlib is the modern, object-oriented "
                    "way to handle files and directories — cross-platform by default."
                ),
                "snippet": "from pathlib import Path\n\nhome = Path.home()\ndocs = home / 'Documents' / 'Python'\ndocs.mkdir(parents=True, exist_ok=True)\n\n# Write a file\n(docs / 'notes.txt').write_text('Hello, pathlib!')\n\n# Read it back\ncontent = (docs / 'notes.txt').read_text()\nprint(content)\n\n# Recursive search\nfor py_file in Path('.').rglob('*.py'):\n    size_kb = py_file.stat().st_size / 1024\n    print(f'{py_file}: {size_kb:.1f} KB')\n\n# Path operations\nfile = Path('/home/user/data.csv')\nprint(file.parent)     # /home/user\nprint(file.stem)       # data\nprint(file.suffix)     # .csv\nprint(file.with_suffix('.parquet'))  # /home/user/data.parquet",
                "links": [
                    ("📖 pathlib docs", "https://docs.python.org/3/library/pathlib.html"),
                ],
            },
            {
                "title": "Click — Beautiful CLIs",
                "body": (
                    "Build command-line tools with decorators. Automatic help screens, "
                    "argument parsing, nested commands — all while staying readable."
                ),
                "snippet": "import click\n\n@click.group()\ndef cli():\n    \"\"\"My awesome CLI tool.\"\"\"\n    pass\n\n@cli.command()\n@click.argument('name')\n@click.option('--count', '-c', default=1, help='Number of greetings')\n@click.option('--shout/--no-shout', default=False)\ndef greet(name, count, shout):\n    \"\"\"Greet someone.\"\"\"\n    message = f'Hello, {name}!'\n    if shout:\n        message = message.upper()\n    for _ in range(count):\n        click.echo(message)\n\n@cli.command()\n@click.argument('file', type=click.Path(exists=True))\ndef analyze(file):\n    \"\"\"Analyze a file.\"\"\"\n    size = click.format_filename(file)\n    click.secho(f'File: {size}', fg='green')\n\nif __name__ == '__main__':\n    cli()\n\n# Usage: python mycli.py greet Alice --count 3 --shout",
                "packages": ["click"],
                "links": [
                    ("🌐 click.palletsprojects.com", "https://click.palletsprojects.com"),
                ],
            },
            {
                "title": "Rich — Beautiful Terminal Output",
                "body": (
                    "Progress bars, tables, syntax-highlighted code, markdown, tracebacks — "
                    "all gorgeous in your terminal. Your scripts deserve to look this good."
                ),
                "snippet": "from rich import print\nfrom rich.console import Console\nfrom rich.table import Table\nfrom rich.progress import track\nimport time\n\nconsole = Console()\n\n# Colored output with markup\nprint('[bold red]Warning![/] Something [italic cyan]interesting[/] happened.')\n\n# Tables\ntable = Table(title='Planets')\ntable.add_column('Name', style='cyan')\ntable.add_column('Mass (Earth=1)', style='magenta', justify='right')\ntable.add_row('Mercury', '0.055')\ntable.add_row('Earth', '1.00')\ntable.add_row('Jupiter', '317.8')\nconsole.print(table)\n\n# Progress bar\nfor _ in track(range(30), description='Computing...'):\n    time.sleep(0.05)\n\n# Better tracebacks — install once:\n# from rich.traceback import install; install(show_locals=True)",
                "packages": ["rich"],
                "links": [
                    ("🌐 rich.readthedocs.io", "https://rich.readthedocs.io"),
                ],
            },
            {
                "title": "Selenium / Playwright — Browser Automation",
                "body": (
                    "Automate web browsers for scraping, testing, or bots. "
                    "Playwright is the modern choice — faster and more reliable than Selenium."
                ),
                "snippet": "# pip install playwright && playwright install\n\nfrom playwright.sync_api import sync_playwright\n\nwith sync_playwright() as p:\n    browser = p.chromium.launch(headless=False)\n    page = browser.new_page()\n\n    page.goto('https://pypi.org')\n    page.fill('input[name=q]', 'playwright')\n    page.press('input[name=q]', 'Enter')\n\n    # Wait for first result\n    page.wait_for_selector('a.package-snippet', timeout=5000)\n\n    # Grab the first package name\n    first = page.locator('a.package-snippet').first\n    print('First result:', first.text_content().strip())\n\n    page.screenshot(path='pypi-search.png')\n    browser.close()",
                "packages": ["playwright"],
                "links": [
                    ("🌐 playwright.dev/python", "https://playwright.dev/python/"),
                ],
            },
            {
                "title": "subprocess — Run System Commands",
                "body": (
                    "subprocess runs shell commands from Python and captures their output. Use it to call external tools, run scripts, process files with command-line utilities, or automate system administration tasks."
                ),
                "snippet": "import subprocess\n\n# Run command, capture output\nresult = subprocess.run(\n    ['git', 'log', '--oneline', '-5'],\n    capture_output=True, text=True, check=True\n)\nprint(result.stdout)\n\n# Run shell pipeline\nresult = subprocess.run(\n    'find . -name \"*.py\" | wc -l',\n    shell=True, capture_output=True, text=True\n)\nprint('Python files:', result.stdout.strip())\n\n# check=True raises CalledProcessError on non-zero exit\n# capture_output=True captures stdout + stderr\n# text=True decodes bytes to str",
                "links": [("📖 subprocess docs", "https://docs.python.org/3/library/subprocess.html")],
            },
            {
                "title": "Docker + Python — Containerizing Apps",
                "body": (
                    "Docker packages your Python app and all its dependencies into a container that runs identically everywhere. No more 'works on my machine'. Write a Dockerfile, build an image, and deploy anywhere."
                ),
                "tip": "Docker tips:\n  python:3.12-slim    smaller image than python:3.12\n  .dockerignore       exclude .venv, __pycache__, .git\n  --no-cache-dir      smaller image (no pip cache)\n  docker compose up   run multi-container apps",
                "snippet": "# Dockerfile\nFROM python:3.12-slim\n\nWORKDIR /app\n\n# Install dependencies first (Docker layer cache)\nCOPY pyproject.toml .\nRUN pip install --no-cache-dir .\n\n# Copy source code\nCOPY src/ ./src/\n\nEXPOSE 8000\nCMD [\"uvicorn\", \"src.main:app\", \"--host\", \"0.0.0.0\"]\n\n# Build and run:\n# docker build -t myapp .\n# docker run -p 8000:8000 myapp",
                "links": [("🌐 Docker docs", "https://docs.docker.com"), ("🌐 Docker Hub Python", "https://hub.docker.com/_/python")],
            },
            {
                "title": "schedule & APScheduler — Task Scheduling",
                "body": (
                    "Run Python functions on a schedule: every minute, daily at 9am, every Monday. schedule is simple and synchronous. APScheduler is more powerful with cron expressions and persistent job storage."
                ),
                "snippet": "import schedule\nimport time\n\ndef backup_database():\n    print('Running backup...')\n\ndef send_daily_report():\n    print('Sending report...')\n\ndef cleanup_temp_files():\n    print('Cleaning up...')\n\nschedule.every(10).minutes.do(backup_database)\nschedule.every().day.at('09:00').do(send_daily_report)\nschedule.every().monday.at('08:00').do(send_daily_report)\nschedule.every().hour.do(cleanup_temp_files)\n\nwhile True:\n    schedule.run_pending()\n    time.sleep(60)",
                "packages": ["schedule"],
                "links": [("🌐 schedule docs", "https://schedule.readthedocs.io"), ("🌐 APScheduler", "https://apscheduler.readthedocs.io")],
            },
            {
                "title": "Fabric & Paramiko — Remote Automation",
                "body": (
                    "Fabric runs Python code and shell commands on remote servers over SSH. Automate deployments, run database migrations, restart services, and manage servers from a single Python script — no Ansible or Bash required."
                ),
                "snippet": "from fabric import Connection\n\n# Connect to remote server\nc = Connection('user@myserver.com', connect_kwargs={'key_filename': '~/.ssh/id_rsa'})\n\n# Run commands\nresult = c.run('python --version')\nc.run('cd /app && git pull origin main')\nc.run('pip install -e .')\nc.run('systemctl restart myapp')\n\n# Upload/download files\nc.put('config.env', '/app/.env')\nc.get('/app/logs/error.log', 'local_errors.log')\n\n# Run as sudo\nc.sudo('systemctl reload nginx')",
                "packages": ["fabric"],
                "links": [("🌐 fabfile.org", "https://www.fabfile.org")],
            },
        ],
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # Rust ↔ Python
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "rust",
        "icon": "🦀",
        "title": "Rust ↔ Python",
        "desc": "PyO3, maturin — accelerate Python with Rust",
        "color": "#f38ba8",
        "topics": [
            {
                "title": "PyO3 — Rust Extensions for Python",
                "body": (
                    "Write native Python extensions in Rust. 10-100× speedups, "
                    "no GIL restrictions, full Python API access. Used by polars, pydantic v2, "
                    "and ruff."
                ),
                "snippet": "// src/lib.rs\nuse pyo3::prelude::*;\n\n/// Sum numbers in parallel.\n#[pyfunction]\nfn fast_sum(numbers: Vec<f64>) -> f64 {\n    numbers.iter().sum()\n}\n\n/// Compute the nth Fibonacci number.\n#[pyfunction]\nfn fib(n: u64) -> u64 {\n    if n <= 1 { return n; }\n    let (mut a, mut b) = (0u64, 1u64);\n    for _ in 2..=n {\n        let c = a + b;\n        a = b;\n        b = c;\n    }\n    b\n}\n\n#[pymodule]\nfn myrust(m: &Bound<'_, PyModule>) -> PyResult<()> {\n    m.add_function(wrap_pyfunction!(fast_sum, m)?)?;\n    m.add_function(wrap_pyfunction!(fib, m)?)?;\n    Ok(())\n}",
                "packages": [],
                "links": [
                    ("🌐 pyo3.rs", "https://pyo3.rs"),
                ],
            },
            {
                "title": "maturin — Build & Publish Rust Wheels",
                "body": (
                    "The official tool for building PyO3 extensions. Creates manylinux, "
                    "macOS, and Windows wheels with one command. Handles PyPI publishing too."
                ),
                "snippet": "# Install maturin\npip install maturin\n\n# Create a new mixed Rust/Python project\nmaturin new --bindings pyo3 myrust\ncd myrust\n\n# Build + install for local testing\nmaturin develop\n\n# Now use it from Python!\npython -c \"import myrust; print(myrust.fib(50))\"\n\n# Build release wheels\nmaturin build --release\n\n# Publish to PyPI (after testing)\nmaturin publish\n\n# Cross-compile for multiple Python versions/platforms (CI):\n# maturin build --release --strip --compatibility manylinux2014",
                "packages": ["maturin"],
                "links": [
                    ("🌐 maturin.rs", "https://www.maturin.rs"),
                ],
            },
            {
                "title": "uv — Rust-Powered Package Manager",
                "body": (
                    "From Astral (ruff, PyOxidizer team). 10-100× faster than pip. "
                    "Drop-in replacement that resolves deps in milliseconds, not minutes."
                ),
                "snippet": "# Install uv (standalone, no Python needed)\ncurl -LsSf https://astral.sh/uv/install.sh | sh    # macOS/Linux\npowershell -c \"irm https://astral.sh/uv/install.ps1 | iex\"  # Windows\n\n# Create a venv (instant!)\nuv venv myenv\n\n# Install packages (cached, parallelized)\nuv pip install numpy pandas scikit-learn\n\n# Or use uv's project management (à la Poetry/Cargo)\nuv init myproject\ncd myproject\nuv add requests\nuv run python main.py\n\n# Lockfile-based reproducible installs\nuv sync\n\n# Python version management\nuv python install 3.12\nuv python list",
                "packages": [],
                "links": [
                    ("🌐 docs.astral.sh/uv", "https://docs.astral.sh/uv/"),
                ],
            },
            {
                "title": "Maturin — Build & Publish Rust Extensions",
                "body": (
                    "Maturin builds PyO3 projects and publishes them to PyPI. "
                    "One command creates wheels for Linux, macOS, and Windows. "
                    "The fastest path from Rust code to `pip install`."
                ),
                "snippet": "# Terminal workflow:\n# pip install maturin\n# maturin new mylib --bindings pyo3\n# cd mylib\n# maturin develop          # install locally in editable mode\n# maturin build --release  # build .whl\n# maturin publish          # upload to PyPI\n\n# src/lib.rs (auto-generated):\n# use pyo3::prelude::*;\n# #[pyfunction]\n# fn sum_as_string(a: usize, b: usize) -> PyResult<String> {\n#     Ok((a + b).to_string())\n# }\n# #[pymodule]\n# fn mylib(_py: Python, m: &PyModule) -> PyResult<()> {\n#     m.add_function(wrap_pyfunction!(sum_as_string, m)?)?;\n#     Ok(())\n# }\n\n# After maturin develop:\nimport mylib  # your compiled Rust code!\nprint(mylib.sum_as_string(3, 4))  # '7'",
                "packages": ["maturin"],
                "links": [("🌐 maturin.rs", "https://www.maturin.rs")],
            },
            {
                "title": "cffi & ctypes — Call C/C++ from Python",
                "body": (
                    "Not everything needs Rust. ctypes is in stdlib, "
                    "cffi is more ergonomic. Both let you call compiled C libraries "
                    "without writing a wrapper — great for legacy codebases."
                ),
                "snippet": "import ctypes\nimport ctypes.util\n\n# Load system math library\nlibm = ctypes.CDLL(ctypes.util.find_library('m') or 'libm.so.6')\n\n# Set argument and return types\nlibm.sin.argtypes = [ctypes.c_double]\nlibm.sin.restype  = ctypes.c_double\nlibm.sqrt.argtypes = [ctypes.c_double]\nlibm.sqrt.restype  = ctypes.c_double\n\nimport math\nprint(f'sin(π/6) = {libm.sin(math.pi/6):.6f}')   # 0.5\nprint(f'sqrt(2)  = {libm.sqrt(2.0):.6f}')         # 1.414...\n\n# Create a struct\nclass Point(ctypes.Structure):\n    _fields_ = [('x', ctypes.c_double), ('y', ctypes.c_double)]\n\np = Point(3.0, 4.0)\ndist = libm.sqrt(p.x**2 + p.y**2)\nprint(f'Distance from origin: {dist:.2f}')  # 5.0",
                "packages": [],
                "links": [("📖 ctypes docs", "https://docs.python.org/3/library/ctypes.html"), ("🌐 cffi docs", "https://cffi.readthedocs.io")],
            },
            {
                "title": "Polars — Rust-Powered DataFrames",
                "body": (
                    "Polars is a DataFrame library written in Rust — typically 5–50× "
                    "faster than pandas for large datasets. "
                    "Lazy evaluation builds a query plan and optimizes it before executing."
                ),
                "snippet": "import polars as pl\nimport numpy as np\n\n# Create a DataFrame\nnp.random.seed(42)\nn = 1_000_000\ndf = pl.DataFrame({\n    'id':       np.arange(n),\n    'category': np.random.choice(['A','B','C','D'], n),\n    'value':    np.random.exponential(10, n),\n    'score':    np.random.normal(50, 15, n).clip(0, 100),\n})\n\n# Lazy query — optimized before execution\nresult = (\n    df.lazy()\n    .filter(pl.col('score') > 40)\n    .group_by('category')\n    .agg([\n        pl.col('value').mean().alias('avg_value'),\n        pl.col('score').median().alias('med_score'),\n        pl.len().alias('count'),\n    ])\n    .sort('avg_value', descending=True)\n    .collect()\n)\nprint(result)",
                "packages": ["polars"],
                "links": [("🌐 pola.rs", "https://pola.rs")],
            },
            {
                "title": "Ruff — Rust-Powered Python Linter",
                "body": (
                    "Ruff replaces flake8, isort, pyupgrade, and more — "
                    "10–100× faster because it's written in Rust. "
                    "Configured in pyproject.toml, CI-friendly, and editor-integrated."
                ),
                "snippet": "# Install\n# pip install ruff\n\n# Run on current directory\n# ruff check .\n# ruff check . --fix   # auto-fix safe issues\n# ruff format .        # format like Black\n\n# pyproject.toml configuration:\n# [tool.ruff]\n# line-length = 88\n# target-version = 'py311'\n# select = ['E', 'F', 'I', 'UP', 'N']  # rules to enable\n# ignore = ['E501']                    # rules to ignore\n\n# [tool.ruff.isort]\n# known-first-party = ['mypackage']\n\n# Example: run ruff programmatically\nimport subprocess, sys\nresult = subprocess.run(\n    [sys.executable, '-m', 'ruff', 'check', '--select=F', '.'],\n    capture_output=True, text=True\n)\nprint(result.stdout or 'No issues found!')",
                "packages": ["ruff"],
                "links": [("🌐 docs.astral.sh/ruff", "https://docs.astral.sh/ruff/")],
            },
        ],
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # Dev Tools
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "tools",
        "icon": "🛠️",
        "title": "Dev Tools",
        "desc": "Formatters, linters, debuggers, profilers",
        "color": "#f5c2e7",
        "topics": [
            {
                "title": "black — The Uncompromising Formatter",
                "body": (
                    "Format your code with zero configuration. The Python community "
                    "standard — what ruff-format is compatible with."
                ),
                "snippet": "# Install\npip install black\n\n# Format a file\nblack myfile.py\n\n# Format entire project\nblack .\n\n# Check without writing (useful in CI)\nblack --check .\n\n# Show what would change\nblack --diff myfile.py\n\n# In pyproject.toml:\n[tool.black]\nline-length = 100\ntarget-version = ['py311']\nskip-string-normalization = false",
                "packages": ["black"],
                "links": [
                    ("🌐 black.readthedocs.io", "https://black.readthedocs.io"),
                ],
            },
            {
                "title": "icecream — Better than print()",
                "body": (
                    "Replace `print(f'x={x}')` with `ic(x)`. Auto-detects variable names, "
                    "adds colors, shows file+line info. Your debugging workflow will thank you."
                ),
                "snippet": "from icecream import ic\n\nx = 42\ny = [1, 2, 3]\nname = 'Alice'\n\n# Single variable\nic(x)       # ic| x: 42\n\n# Multiple variables\nic(x, y, name)  # ic| x: 42, y: [1, 2, 3], name: 'Alice'\n\n# Expressions\nic(x * 2)   # ic| x * 2: 84\n\n# As a decorator\n@ic\ndef add(a, b):\n    return a + b\n\nadd(3, 4)   # ic| add(3, 4): 7\n\n# Replace all print statements globally (optional)\n# from icecream import install; install()",
                "packages": ["icecream"],
                "links": [
                    ("🌐 github.com/gruns/icecream", "https://github.com/gruns/icecream"),
                ],
            },
            {
                "title": "py-spy — Profile Running Python",
                "body": (
                    "Sampling profiler that attaches to any Python process — no code changes needed. "
                    "Works on production, finds bottlenecks in seconds."
                ),
                "snippet": "# Install\npip install py-spy\n\n# Real-time top-like view of a Python process\npy-spy top --pid 12345\n\n# Record a flamegraph (SVG)\npy-spy record -o profile.svg --pid 12345\n\n# Or launch + profile a script\npy-spy record -o profile.svg -- python myapp.py\n\n# Dump the current stack trace (great for hung processes)\npy-spy dump --pid 12345\n\n# Subprocesses too\npy-spy record -s -o profile.svg -- python parent.py",
                "packages": ["py-spy"],
                "links": [
                    ("🌐 github.com/benfred/py-spy", "https://github.com/benfred/py-spy"),
                ],
            },
            {
                "title": "Poetry & uv — Modern Dependency Management",
                "body": (
                    "Beyond pip: these tools manage lockfiles, virtualenvs, and publishing in one. "
                    "Poetry is mature; uv is the fast newcomer."
                ),
                "snippet": "# ── Poetry ──────────────────────\npip install poetry\npoetry new myproject && cd myproject\npoetry add requests 'pandas>=2.0'\npoetry add --group dev pytest ruff\npoetry install    # install all deps from poetry.lock\npoetry run pytest\npoetry shell      # activate the env\npoetry publish --build   # to PyPI\n\n# ── uv (faster, Rust-based) ─────\ncurl -LsSf https://astral.sh/uv/install.sh | sh\nuv init myproject && cd myproject\nuv add requests pandas\nuv sync           # install all deps from uv.lock\nuv run python main.py\n\n# Both read/write pyproject.toml — industry standard.",
                "packages": [],
                "links": [
                    ("🌐 python-poetry.org", "https://python-poetry.org"),
                    ("🌐 docs.astral.sh/uv", "https://docs.astral.sh/uv/"),
                ],
            },
            {
                "title": "rich — Beautiful Terminal Output",
                "body": (
                    "rich makes terminal output beautiful with colors, tables, progress bars, and syntax highlighting."
                ),
                "snippet": "from rich import print\nfrom rich.table import Table\nfrom rich.console import Console\nfrom rich.progress import track\nimport time\n\nprint('[bold green]Success![/bold green] [blue]Saved[/blue]')\n\ntable = Table(title='Results')\ntable.add_column('Name', style='cyan'); table.add_column('Score', style='green')\ntable.add_row('Alice', '0.95'); Console().print(table)\n\nfor _ in track(range(20), description='Processing...'): time.sleep(0.05)",
                "packages": ["rich"],
                "links": [("🌐 rich docs", "https://rich.readthedocs.io")],
            },
            {
                "title": "Loguru — Better Logging",
                "body": (
                    "Loguru replaces Python logging with a simpler API. Colored output, file rotation, and automatic exception tracebacks."
                ),
                "snippet": "from loguru import logger\nlogger.info('Server started'); logger.warning('Deprecated')\nlogger.add('app.log', rotation='10 MB', retention='7 days', level='INFO')\n\n@logger.catch\ndef risky(): raise ValueError('oops')\nrisky()  # full traceback logged automatically",
                "packages": ["loguru"],
                "links": [("🌐 loguru docs", "https://loguru.readthedocs.io")],
            },
            {
                "title": "Typer — CLI from Type Hints",
                "body": (
                    "Typer builds CLIs from Python type hints. Write a typed function and Typer generates --help and argument parsing."
                ),
                "snippet": "import typer\nfrom pathlib import Path\napp = typer.Typer()\n\n@app.command()\ndef process(\n    f: Path = typer.Argument(..., help='Input file'),\n    verbose: bool = typer.Option(False, '-v'),\n    limit: int = typer.Option(1000),\n):\n    if verbose: typer.echo(f'Processing {f}')\n    typer.echo(f'Done! {limit} rows.')\n\nif __name__ == '__main__': app()",
                "packages": ["typer"],
                "links": [("🌐 typer.tiangolo.com", "https://typer.tiangolo.com")],
            },
            {
                "title": "dotenv — Manage Secrets Safely",
                "body": (
                    "Never hardcode API keys. Store them in a .env file, load with python-dotenv, and add .env to .gitignore."
                ),
                "snippet": "# .env (never commit!): OPENAI_API_KEY=sk-...\n\nfrom dotenv import load_dotenv\nimport os\n\nload_dotenv()\napi_key = os.getenv('OPENAI_API_KEY')\ndb_url  = os.getenv('DATABASE_URL', 'sqlite:///local.db')\ndebug   = os.getenv('DEBUG', 'false').lower() == 'true'",
                "packages": ["python-dotenv"],
                "links": [("🌐 python-dotenv", "https://saurabh-kumar.com/python-dotenv/")],
            },
        ],
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # Core Libraries
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "core_libs",
        "icon": "📦",
        "title": "Core Libraries",
        "desc": "NumPy, Pandas, Matplotlib, Seaborn, Plotly, Requests, Pillow",
        "color": "#89b4fa",
        "topics": [
            {
                "title": "NumPy — Arrays & Vectorized Math",
                "body": (
                    "NumPy is the foundation of scientific Python. "
                    "ndarray gives you C-speed array operations in pure Python syntax. "
                    "Broadcasting lets you operate on arrays of different shapes without loops."
                ),
                "snippet": "import numpy as np\n\na = np.array([1, 2, 3, 4, 5])\nb = np.arange(0, 10, 2)          # [0 2 4 6 8]\nc = np.linspace(0, 1, 5)         # [0. .25 .5 .75 1.]\nz = np.zeros((3, 4))\nr = np.random.randn(100, 2)\n\n# Vectorized ops (no loops!)\nprint(a * 2)\nprint(np.sqrt(a))\nprint(a @ a)                     # dot product = 55\n\n# Broadcasting\nm = np.array([[1,2],[3,4],[5,6]])\nprint(m + np.array([10, 20]))    # add [10,20] to each row\n\n# Slicing\nprint(m[:, 0])                   # first column\nprint(m[m > 3])                  # boolean mask\n\n# Aggregations\nprint(m.mean(axis=0))\nprint(m.sum(), m.max(), m.std())",
                "packages": ["numpy"],
                "links": [("🌐 numpy.org", "https://numpy.org")],
            },
            {
                "title": "Pandas — DataFrames & Data Wrangling",
                "body": (
                    "Pandas is the Excel of Python — but programmable. "
                    "DataFrame is a table with labeled rows and columns. "
                    "Load, clean, transform, merge, and analyze tabular data in minutes."
                ),
                "snippet": "import pandas as pd\nimport numpy as np\n\ndf = pd.DataFrame({\n    'name':   ['Alice', 'Bob', 'Charlie', 'Diana'],\n    'age':    [25, 30, 35, 28],\n    'salary': [60000, 80000, 90000, 75000],\n    'dept':   ['Eng', 'Sales', 'Eng', 'HR'],\n})\n\nprint(df.head(2))\nprint(df.describe())\n\n# Filter\neng = df[df['dept'] == 'Eng']\nprint(df[['name', 'salary']])\n\n# GroupBy\nprint(df.groupby('dept')['salary'].mean())\n\n# New column\ndf['bonus'] = df['salary'] * 0.1\n\n# Handle missing\ndf2 = df.copy(); df2.loc[0, 'age'] = np.nan\ndf2['age'].fillna(df2['age'].median(), inplace=True)\n\n# Sort\nprint(df.sort_values('salary', ascending=False))",
                "packages": ["pandas"],
                "links": [("🌐 pandas.pydata.org", "https://pandas.pydata.org")],
            },
            {
                "title": "Matplotlib — Plotting Fundamentals",
                "body": (
                    "Matplotlib is the bedrock of Python visualization. "
                    "Full control over every pixel — axes, ticks, colors, annotations. "
                    "pyplot provides a MATLAB-like interface for quick plots."
                ),
                "snippet": "import matplotlib.pyplot as plt\nimport numpy as np\n\nx = np.linspace(0, 2*np.pi, 300)\n\nfig, axes = plt.subplots(2, 2, figsize=(10, 8))\nfig.suptitle('Matplotlib Gallery', fontsize=14, fontweight='bold')\n\naxes[0,0].plot(x, np.sin(x), 'b-', label='sin')\naxes[0,0].plot(x, np.cos(x), 'r--', label='cos')\naxes[0,0].legend(); axes[0,0].set_title('Trig Functions')\n\nnp.random.seed(42)\nxs, ys = np.random.randn(200), np.random.randn(200)\naxes[0,1].scatter(xs, ys, c=xs+ys, cmap='viridis', alpha=0.6)\naxes[0,1].set_title('Scatter')\n\ncats = ['A','B','C','D']\naxes[1,0].bar(cats, [23,45,12,67], color='steelblue')\naxes[1,0].set_title('Bar Chart')\n\naxes[1,1].hist(np.random.randn(1000), bins=30, color='salmon', edgecolor='white')\naxes[1,1].set_title('Histogram')\n\nplt.tight_layout()\nplt.show()",
                "packages": ["matplotlib"],
                "links": [("🌐 matplotlib.org", "https://matplotlib.org")],
            },
            {
                "title": "Seaborn — Statistical Visualization",
                "body": (
                    "Seaborn builds on Matplotlib with beautiful defaults and "
                    "high-level functions for statistical plots. "
                    "Heatmaps, violin plots, pair plots — one line each."
                ),
                "snippet": "import seaborn as sns\nimport matplotlib.pyplot as plt\n\nsns.set_theme(style='darkgrid', palette='muted')\ntips = sns.load_dataset('tips')\n\nfig, axes = plt.subplots(1, 3, figsize=(14, 4))\n\nsns.histplot(tips['total_bill'], kde=True, ax=axes[0])\naxes[0].set_title('Distribution')\n\nsns.boxplot(data=tips, x='day', y='total_bill', hue='sex', ax=axes[1])\naxes[1].set_title('Box Plot')\n\ncorr = tips[['total_bill','tip','size']].corr()\nsns.heatmap(corr, annot=True, fmt='.2f', cmap='coolwarm', ax=axes[2])\naxes[2].set_title('Correlation')\n\nplt.tight_layout()\nplt.show()\n\n# One-liner pair plot:\n# sns.pairplot(tips, hue='sex'); plt.show()",
                "packages": ["seaborn"],
                "links": [("🌐 seaborn.pydata.org", "https://seaborn.pydata.org")],
            },
            {
                "title": "Plotly — Interactive Charts",
                "body": (
                    "Plotly creates interactive charts that zoom, pan, and hover. "
                    "plotly.express is the high-level API — one line for most chart types. "
                    "Works in Jupyter, browsers, and Dash apps."
                ),
                "snippet": "import plotly.express as px\nimport plotly.graph_objects as go\nimport numpy as np\n\n# Gapminder bubble chart\ndf = px.data.gapminder().query('year == 2007')\nfig = px.scatter(\n    df, x='gdpPercap', y='lifeExp',\n    size='pop', color='continent',\n    hover_name='country', log_x=True,\n    title='GDP vs Life Expectancy (2007)',\n)\nfig.show()\n\n# 3D surface\nx = np.linspace(-3, 3, 60)\ny = np.linspace(-3, 3, 60)\nX, Y = np.meshgrid(x, y)\nZ = np.sin(np.sqrt(X**2 + Y**2))\nfig2 = go.Figure(go.Surface(z=Z, x=X, y=Y, colorscale='Viridis'))\nfig2.update_layout(title='3D Surface: sinc function')\nfig2.show()",
                "packages": ["plotly"],
                "links": [("🌐 plotly.com/python", "https://plotly.com/python/")],
            },
            {
                "title": "Requests — HTTP for Humans",
                "body": (
                    "The most downloaded Python package. "
                    "GET, POST, auth, sessions, timeouts — all with a clean API. "
                    "For async HTTP use httpx."
                ),
                "snippet": "import requests\n\n# Simple GET\nr = requests.get('https://httpbin.org/get', params={'q': 'python'})\nprint(r.status_code)   # 200\nprint(r.json())\n\n# POST with JSON body\nr = requests.post('https://httpbin.org/post',\n    json={'name': 'Alice', 'score': 99},\n    headers={'Authorization': 'Bearer mytoken'},\n    timeout=10,\n)\nprint(r.json()['json'])\n\n# Session (reuses TCP connection + cookies)\nwith requests.Session() as s:\n    s.headers['User-Agent'] = 'MyBot/1.0'\n    r1 = s.get('https://httpbin.org/cookies/set?foo=bar')\n    r2 = s.get('https://httpbin.org/cookies')\n    print(r2.json())\n\n# Download a file\nwith requests.get('https://httpbin.org/image/png', stream=True) as r:\n    with open('/tmp/img.png', 'wb') as f:\n        for chunk in r.iter_content(8192):\n            f.write(chunk)",
                "packages": ["requests"],
                "links": [("🌐 docs.python-requests.org", "https://docs.python-requests.org")],
            },
            {
                "title": "Pillow — Image Processing",
                "body": (
                    "Pillow (PIL fork) opens, edits, and saves images. "
                    "Resize, crop, rotate, filter, draw text — all without ImageMagick."
                ),
                "snippet": "from PIL import Image, ImageDraw, ImageFilter\n\nimg = Image.new('RGB', (400, 300), color=(30, 30, 46))\ndraw = ImageDraw.Draw(img)\n\ndraw.ellipse([50, 50, 150, 150], fill=(137, 180, 250))\ndraw.rectangle([200, 80, 350, 200], outline=(166, 227, 161), width=3)\ndraw.line([0, 250, 400, 250], fill=(243, 139, 168), width=2)\ndraw.text((160, 260), 'Hello Pillow!', fill=(205, 214, 244))\n\nblurred = img.filter(ImageFilter.GaussianBlur(radius=2))\n\nimport numpy as np\narr = np.array(img)\nimg2 = Image.fromarray(arr)\n\nthumb = img.copy()\nthumb.thumbnail((200, 150))\nprint(thumb.size)\n\nimg.save('/tmp/demo.png')\nimg.show()",
                "packages": ["Pillow"],
                "links": [("🌐 pillow.readthedocs.io", "https://pillow.readthedocs.io")],
            },
            {
                "title": "rich — Beautiful Terminal Output",
                "body": (
                    "rich makes terminal output beautiful with colors, tables, progress bars, syntax-highlighted code, and markdown rendering. Replace ugly print() statements with rich.print() for instant improvement."
                ),
                "snippet": "from rich import print\nfrom rich.console import Console\nfrom rich.table import Table\nfrom rich.progress import track\nimport time\n\nconsole = Console()\n\n# Colored output\nprint('[bold green]Success![/bold green] [blue]File saved[/blue]')\n\n# Table\ntable = Table(title='Results')\ntable.add_column('Name', style='cyan')\ntable.add_column('Score', style='green')\ntable.add_row('Alice', '0.95')\ntable.add_row('Bob',   '0.87')\nconsole.print(table)\n\n# Progress bar\nfor item in track(range(20), description='Processing...'):\n    time.sleep(0.05)",
                "packages": ["rich"],
                "links": [("🌐 rich docs", "https://rich.readthedocs.io")],
            },
            {
                "title": "Loguru — Better Logging",
                "body": (
                    "Loguru replaces Python's standard logging module with a much simpler API. Colored output, file rotation, structured logs, and exception tracebacks — all in one line of setup."
                ),
                "snippet": "from loguru import logger\n\n# Basic usage — works immediately\nlogger.debug('Debug message')\nlogger.info('Server started on port 8000')\nlogger.warning('Deprecated API called')\nlogger.error('Database connection failed')\n\n# Log to file with rotation\nlogger.add('logs/app.log',\n    rotation='10 MB',    # new file every 10MB\n    retention='7 days',  # keep 7 days\n    compression='zip',   # compress old files\n    level='INFO',\n)\n\n# Automatic exception logging\n@logger.catch\ndef risky_function():\n    raise ValueError('Something went wrong')\n\nrisky_function()  # full traceback in logs",
                "packages": ["loguru"],
                "links": [("🌐 loguru docs", "https://loguru.readthedocs.io")],
            },
            {
                "title": "Typer — CLI Apps with Type Hints",
                "body": (
                    "Typer builds command-line interfaces from Python type hints. Write a function with typed parameters — Typer generates --help, argument parsing, and tab completion automatically. Built on top of Click."
                ),
                "snippet": "import typer\nfrom pathlib import Path\n\napp = typer.Typer()\n\n@app.command()\ndef process(\n    input_file: Path = typer.Argument(..., help='Input CSV file'),\n    output: Path = typer.Option('out.csv', help='Output file'),\n    verbose: bool = typer.Option(False, '--verbose', '-v'),\n    limit: int = typer.Option(1000, help='Max rows to process'),\n):\n    if verbose:\n        typer.echo(f'Processing {input_file} -> {output}')\n    # ... your logic here\n    typer.echo(f'Done! Processed {limit} rows.')\n\nif __name__ == '__main__':\n    app()\n\n# python script.py --help   (auto-generated!)\n# python script.py data.csv --verbose --limit 500",
                "packages": ["typer"],
                "links": [("🌐 typer.tiangolo.com", "https://typer.tiangolo.com")],
            },
            {
                "title": "dotenv — Environment Variables",
                "body": (
                    "Never hardcode secrets (API keys, passwords, database URLs) in your code. Store them in a .env file, load with python-dotenv, and add .env to .gitignore. This pattern works for development and production."
                ),
                "snippet": "# .env file (NEVER commit to git!)\n# DATABASE_URL=postgresql://user:pass@localhost/db\n# OPENAI_API_KEY=sk-...\n# DEBUG=true\n\nfrom dotenv import load_dotenv\nimport os\n\nload_dotenv()  # loads .env into os.environ\n\ndb_url   = os.getenv('DATABASE_URL')\napi_key  = os.getenv('OPENAI_API_KEY')\ndebug    = os.getenv('DEBUG', 'false').lower() == 'true'\n\n# Different .env per environment:\n# load_dotenv('.env.production')\n# load_dotenv('.env.test')\n\n# .gitignore must include:\n# .env\n# .env.*",
                "packages": ["python-dotenv"],
                "links": [("🌐 python-dotenv", "https://saurabh-kumar.com/python-dotenv/")],
            },
        ],
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # Data & Finance
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "finance",
        "icon": "📈",
        "title": "Data & Finance",
        "desc": "yfinance, pandas-ta, Prophet, ARIMA, portfolio analysis",
        "color": "#a6e3a1",
        "topics": [
            {
                "title": "yfinance — Stock & Market Data",
                "body": (
                    "yfinance downloads historical OHLCV data, dividends, splits, "
                    "and company info from Yahoo Finance. "
                    "Free, no API key required."
                ),
                "snippet": "import yfinance as yf\nimport matplotlib.pyplot as plt\n\naapl = yf.download('AAPL', start='2023-01-01', end='2024-01-01', progress=False)\nprint(aapl.tail())\n\n# Multiple tickers\ntickers = yf.download(['AAPL','MSFT','GOOGL'], start='2023-01-01', progress=False)\nclosing = tickers['Close']\n\nnorm = closing / closing.iloc[0] * 100\nnorm.plot(figsize=(10,5), title='Normalized Price (base=100)')\nplt.ylabel('Index'); plt.grid(alpha=0.3); plt.show()\n\n# Company info\ntic = yf.Ticker('AAPL')\ninfo = tic.info\nprint('Market Cap: $' + str(round(info.get('marketCap',0)/1e9, 1)) + 'B')\nprint('P/E Ratio:', info.get('trailingPE','N/A'))",
                "packages": ["yfinance", "matplotlib"],
                "links": [("🌐 github.com/ranaroussi/yfinance", "https://github.com/ranaroussi/yfinance")],
            },
            {
                "title": "Time Series — ARIMA & Forecasting",
                "body": (
                    "ARIMA (AutoRegressive Integrated Moving Average) is the classical "
                    "approach to time series forecasting. "
                    "statsmodels provides ARIMA, SARIMA, and SARIMAX."
                ),
                "snippet": "import pandas as pd\nimport numpy as np\nimport matplotlib.pyplot as plt\nfrom statsmodels.tsa.arima.model import ARIMA\n\nnp.random.seed(42)\ndates = pd.date_range('2020-01', periods=60, freq='ME')\ntrend = np.linspace(100, 200, 60)\nseason = 20 * np.sin(2 * np.pi * np.arange(60) / 12)\nnoise = np.random.normal(0, 5, 60)\nseries = pd.Series(trend + season + noise, index=dates)\n\nmodel = ARIMA(series, order=(1,1,1), seasonal_order=(1,1,1,12))\nresult = model.fit()\n\nforecast = result.get_forecast(steps=12)\nfc = forecast.predicted_mean\nci = forecast.conf_int()\n\nplt.figure(figsize=(12,4))\nplt.plot(series, label='Actual')\nplt.plot(fc, label='Forecast', color='red')\nplt.fill_between(ci.index, ci.iloc[:,0], ci.iloc[:,1], alpha=0.2, color='red')\nplt.title('SARIMA Forecast'); plt.legend(); plt.show()",
                "packages": ["statsmodels", "matplotlib"],
                "links": [("🌐 statsmodels.org", "https://www.statsmodels.org")],
            },
            {
                "title": "Prophet — Facebook's Forecasting Tool",
                "body": (
                    "Prophet handles holidays, seasonality, and missing data automatically. "
                    "Works great for business time series (sales, traffic, demand). "
                    "Requires a DataFrame with ds (date) and y (value) columns."
                ),
                "snippet": "from prophet import Prophet\nimport pandas as pd\nimport numpy as np\nimport matplotlib.pyplot as plt\n\nnp.random.seed(0)\ndates = pd.date_range('2021-01-01', periods=365*2, freq='D')\ntrend = np.linspace(100, 300, len(dates))\nseason_w = 15 * np.sin(2*np.pi*np.arange(len(dates))/7)\nseason_y = 40 * np.sin(2*np.pi*np.arange(len(dates))/365)\nnoise = np.random.normal(0, 8, len(dates))\n\ndf = pd.DataFrame({'ds': dates, 'y': trend + season_w + season_y + noise})\n\nmodel = Prophet(yearly_seasonality=True, weekly_seasonality=True,\n                changepoint_prior_scale=0.05)\nmodel.fit(df)\n\nfuture = model.make_future_dataframe(periods=90)\nforecast = model.predict(future)\n\nmodel.plot(forecast)\nplt.title('Prophet Forecast')\nplt.show()",
                "packages": ["prophet", "matplotlib"],
                "links": [("🌐 facebook.github.io/prophet", "https://facebook.github.io/prophet/")],
            },
            {
                "title": "Portfolio Analysis & Risk Metrics",
                "body": (
                    "Sharpe ratio, drawdown, VaR, correlation — the essential metrics "
                    "for evaluating a portfolio. Pure Python/pandas, no paid data needed."
                ),
                "snippet": "import numpy as np\nimport pandas as pd\nimport yfinance as yf\nimport matplotlib.pyplot as plt\n\ntickers = ['AAPL', 'MSFT', 'BND', 'GLD']\nprices = yf.download(tickers, start='2020-01-01', progress=False)['Close']\nreturns = prices.pct_change().dropna()\n\nweights = np.array([0.25, 0.25, 0.25, 0.25])\nport_ret = returns @ weights\n\nann_ret  = port_ret.mean() * 252\nann_vol  = port_ret.std() * np.sqrt(252)\nsharpe   = ann_ret / ann_vol\n\ncum = (1 + port_ret).cumprod()\nmax_dd = ((cum - cum.cummax()) / cum.cummax()).min()\nvar_95 = np.percentile(port_ret, 5)\n\nprint(f'Annual Return: {ann_ret:.1%}')\nprint(f'Annual Vol:    {ann_vol:.1%}')\nprint(f'Sharpe Ratio:  {sharpe:.2f}')\nprint(f'Max Drawdown:  {max_dd:.1%}')\nprint(f'VaR (95%):     {var_95:.2%} per day')\n\ncum.plot(title='Portfolio Cumulative Return')\nplt.show()",
                "packages": ["yfinance", "matplotlib"],
                "links": [("🌐 QuantStats", "https://github.com/ranaroussi/quantstats"), ("📖 Sharpe ratio", "https://en.wikipedia.org/wiki/Sharpe_ratio")],
            },
            {
                "title": "Technical Analysis with pandas-ta",
                "body": (
                    "pandas-ta adds 130+ technical indicators as DataFrame methods. RSI, MACD, Bollinger Bands, EMA — one line each. Combine with yfinance to build full trading signal pipelines."
                ),
                "snippet": "import pandas as pd\nimport pandas_ta as ta\nimport yfinance as yf\n\ndf = yf.download('BTC-USD', period='6mo', progress=False)\ndf.columns = [c[0].lower() for c in df.columns]\n\ndf['rsi']   = ta.rsi(df['close'], length=14)\ndf['ema20'] = ta.ema(df['close'], length=20)\ndf['ema50'] = ta.ema(df['close'], length=50)\n\nmacd = ta.macd(df['close'])\nbb   = ta.bbands(df['close'], length=20)\ndf   = pd.concat([df, macd, bb], axis=1)\n\n# Signal: EMA crossover\ndf['signal'] = (df['ema20'] > df['ema50']).astype(int)\nprint(df[['close','rsi','ema20','ema50','signal']].tail())",
                "packages": ["pandas_ta", "yfinance"],
                "links": [("🌐 github.com/twopirllc/pandas-ta", "https://github.com/twopirllc/pandas-ta")],
            },
            {
                "title": "Backtesting a Trading Strategy",
                "body": (
                    "Backtesting checks how a strategy would have performed on historical data. Always be aware of lookahead bias (using future data accidentally) and overfitting. A strategy that works on past data is not guaranteed to work in the future."
                ),
                "snippet": "import pandas as pd\nimport numpy as np\nimport yfinance as yf\nimport matplotlib.pyplot as plt\n\ndf = yf.download('SPY', start='2018-01-01', progress=False)\ndf.columns = [c[0].lower() for c in df.columns]\n\n# EMA crossover signal\ndf['ema20'] = df['close'].ewm(span=20).mean()\ndf['ema50'] = df['close'].ewm(span=50).mean()\ndf['signal'] = (df['ema20'] > df['ema50']).astype(int)\ndf['position'] = df['signal'].shift(1)  # avoid lookahead!\n\ndf['market_ret']   = df['close'].pct_change()\ndf['strategy_ret'] = df['market_ret'] * df['position']\n\ncum_m = (1 + df['market_ret']).cumprod()\ncum_s = (1 + df['strategy_ret']).cumprod()\n\nsharpe = df['strategy_ret'].mean() / df['strategy_ret'].std() * np.sqrt(252)\nprint(f'Strategy: {cum_s.iloc[-1]-1:.1%}  |  Buy&Hold: {cum_m.iloc[-1]-1:.1%}')\nprint(f'Sharpe: {sharpe:.2f}')",
                "packages": ["yfinance", "matplotlib"],
                "links": [("🌐 backtesting.py", "https://kernc.github.io/backtesting.py/")],
            },
            {
                "title": "darts — Time Series Made Easy",
                "body": (
                    "darts is a unified time series library: ARIMA, Prophet, N-BEATS, Transformer, and 30+ other models all share the same API. Train any model with .fit(series), forecast with .predict(n)."
                ),
                "snippet": "from darts import TimeSeries\nfrom darts.models import ExponentialSmoothing, ARIMA\nfrom darts.datasets import AirPassengersDataset\nimport matplotlib.pyplot as plt\n\nseries = AirPassengersDataset().load()\ntrain, val = series[:-36], series[-36:]\n\n# Every model has the same API\nfor ModelClass in [ExponentialSmoothing, ARIMA]:\n    model = ModelClass()\n    model.fit(train)\n    pred = model.predict(36)\n    mae = (pred - val).abs().mean().values()[0]\n    print(f'{ModelClass.__name__}: MAE={mae:.2f}')\n\nseries.plot(label='Actual')\npred.plot(label='Forecast')\nplt.legend(); plt.show()",
                "packages": ["darts", "matplotlib"],
                "links": [("🌐 unit8co.github.io/darts", "https://unit8co.github.io/darts/")],
            },
            {
                "title": "QuantStats — Portfolio Tearsheet",
                "body": (
                    "QuantStats generates professional portfolio performance reports. One function call creates a full tearsheet: Sharpe, Sortino, max drawdown, monthly returns heatmap, rolling metrics — everything a quant needs."
                ),
                "snippet": "import quantstats as qs\nimport yfinance as yf\n\n# Download returns\nspy = yf.download('SPY', start='2020-01-01', progress=False)['Close']\nreturns = spy.pct_change().dropna()\n\n# Key metrics\nprint(f'Sharpe:       {qs.stats.sharpe(returns):.2f}')\nprint(f'Max Drawdown: {qs.stats.max_drawdown(returns):.1%}')\nprint(f'CAGR:         {qs.stats.cagr(returns):.1%}')\nprint(f'Volatility:   {qs.stats.volatility(returns):.1%}')\n\n# Full HTML tearsheet\n# qs.reports.html(returns, output='report.html')\n\n# Plot\nqs.plots.drawdown(returns)",
                "packages": ["quantstats", "yfinance"],
                "links": [("🌐 github.com/ranaroussi/quantstats", "https://github.com/ranaroussi/quantstats")],
            },
        ],
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # AI / LLM
    # ═══════════════════════════════════════════════════════════════════════════
    {
        "id": "llm",
        "icon": "🤖",
        "title": "AI / LLM",
        "desc": "OpenAI, Ollama, LangChain, HuggingFace, embeddings, RAG",
        "color": "#cba6f7",
        "topics": [
            {
                "title": "OpenAI API — Chat Completions",
                "body": (
                    "The OpenAI Python SDK lets you call GPT-4o, o1, and others. "
                    "Chat completions, streaming, function calling, vision — all in a clean API. "
                    "Set OPENAI_API_KEY in your environment."
                ),
                "snippet": "from openai import OpenAI\n\nclient = OpenAI()  # reads OPENAI_API_KEY from env\n\n# Simple chat\nresponse = client.chat.completions.create(\n    model='gpt-4o-mini',\n    messages=[\n        {'role': 'system', 'content': 'You are a helpful Python tutor.'},\n        {'role': 'user',   'content': 'Explain list comprehensions briefly.'},\n    ],\n    max_tokens=100,\n)\nprint(response.choices[0].message.content)\n\n# Streaming\nstream = client.chat.completions.create(\n    model='gpt-4o-mini',\n    messages=[{'role': 'user', 'content': 'Count to 5.'}],\n    stream=True,\n)\nfor chunk in stream:\n    if chunk.choices[0].delta.content:\n        print(chunk.choices[0].delta.content, end='', flush=True)\nprint()",
                "packages": ["openai"],
                "links": [("🌐 platform.openai.com/docs", "https://platform.openai.com/docs")],
            },
            {
                "title": "Ollama — Run LLMs Locally",
                "body": (
                    "Ollama runs open-source LLMs (Llama 3, Mistral, Phi-3, Gemma) "
                    "locally on your machine — no API key, no cloud, no cost. "
                    "Python SDK mirrors the OpenAI API for easy switching."
                ),
                "snippet": "# First: install Ollama from ollama.com and run:\n# ollama pull llama3.2\n\nimport ollama\n\nresponse = ollama.chat(\n    model='llama3.2',\n    messages=[{'role': 'user', 'content': 'What is a Python decorator?'}],\n)\nprint(response['message']['content'])\n\n# Streaming\nfor chunk in ollama.chat(\n    model='llama3.2',\n    messages=[{'role': 'user', 'content': 'Write a haiku about Python.'}],\n    stream=True,\n):\n    print(chunk['message']['content'], end='', flush=True)\nprint()\n\n# List available models\nmodels = ollama.list()\nfor m in models['models']:\n    size_gb = m.get('size', 0) / 1e9\n    print(m['name'] + ' -- ' + str(round(size_gb, 1)) + ' GB')",
                "packages": ["ollama"],
                "links": [("🌐 ollama.com", "https://ollama.com")],
            },
            {
                "title": "Embeddings & Semantic Search",
                "body": (
                    "Embeddings convert text into vectors. Similar meaning = similar vectors. "
                    "Use sentence-transformers for local embeddings, "
                    "then cosine similarity or a vector DB to find related documents."
                ),
                "snippet": "from sentence_transformers import SentenceTransformer\nimport numpy as np\n\nmodel = SentenceTransformer('all-MiniLM-L6-v2')  # 80MB, runs locally\n\ndocs = [\n    'Python is great for data science.',\n    'Machine learning requires lots of data.',\n    'The Eiffel Tower is in Paris.',\n    'Neural networks are a type of ML model.',\n]\n\nembeddings = model.encode(docs)\nprint('Embedding shape:', embeddings.shape)  # (4, 384)\n\nquery = 'What programming language is good for AI?'\nq_emb = model.encode([query])\n\ndef cosine_sim(a, b):\n    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))\n\nsimilarities = [cosine_sim(q_emb[0], d) for d in embeddings]\nranked = sorted(zip(similarities, docs), reverse=True)\n\nprint('Query:', query)\nfor score, doc in ranked[:3]:\n    print(f'  {score:.3f} -- {doc}')",
                "packages": ["sentence-transformers"],
                "links": [("🌐 sbert.net", "https://www.sbert.net")],
            },
            {
                "title": "RAG — Retrieval Augmented Generation",
                "body": (
                    "RAG grounds LLM answers in your own documents. "
                    "Chunk docs, embed, store in vector DB, retrieve relevant chunks, "
                    "then send to LLM with the question. Reduces hallucination dramatically."
                ),
                "snippet": "from sentence_transformers import SentenceTransformer\nimport numpy as np\n\ndocs = [\n    'Python was created by Guido van Rossum in 1991.',\n    'Python 3.0 was released in December 2008.',\n    'Python is named after Monty Python, not the snake.',\n    'The Zen of Python: Beautiful is better than ugly.',\n    'pip is the package installer for Python.',\n    'Virtual environments isolate project dependencies.',\n]\n\nmodel = SentenceTransformer('all-MiniLM-L6-v2')\ndoc_embs = model.encode(docs)\n\ndef retrieve(query, top_k=2):\n    q_emb = model.encode([query])[0]\n    scores = doc_embs @ q_emb / (\n        np.linalg.norm(doc_embs, axis=1) * np.linalg.norm(q_emb)\n    )\n    idx = np.argsort(scores)[::-1][:top_k]\n    return [docs[i] for i in idx]\n\nquery = 'When was Python created?'\ncontext = retrieve(query)\nprint('Retrieved context:')\nfor c in context:\n    print('  -', c)\n\nprompt = 'Context:\\n' + '\\n'.join(context) + '\\n\\nQuestion: ' + query + '\\nAnswer:'\nprint('\\nPrompt sent to LLM:\\n' + prompt)\n# response = llm.invoke(prompt)  # plug in OpenAI/Ollama here",
                "packages": ["sentence-transformers"],
                "links": [("🌐 huggingface.co/docs/hub/rag", "https://huggingface.co/docs/hub/rag")],
            },
            {
                "title": "HuggingFace Transformers — Local Models",
                "body": (
                    "HuggingFace hosts 500,000+ models. "
                    "transformers library lets you run them locally: "
                    "text generation, classification, NER, summarization, translation."
                ),
                "snippet": "from transformers import pipeline\n\n# Sentiment analysis\nsentiment = pipeline('sentiment-analysis',\n    model='distilbert-base-uncased-finetuned-sst-2-english')\nprint(sentiment('I love using Python for machine learning!'))\n# [{'label': 'POSITIVE', 'score': 0.9998}]\n\n# Text summarization\nsummarizer = pipeline('summarization', model='sshleifer/distilbart-cnn-12-6')\ntext = (\n    'Python is a high-level, general-purpose programming language. '\n    'Its design philosophy emphasizes code readability. '\n    'Python is dynamically typed and supports multiple paradigms.'\n)\nsummary = summarizer(text, max_length=60, min_length=20, do_sample=False)\nprint(summary[0]['summary_text'])\n\n# Named entity recognition\nner = pipeline('ner', grouped_entities=True)\nresult = ner('Guido van Rossum created Python at CWI in Amsterdam.')\nfor entity in result:\n    print(entity['entity_group'].ljust(10), entity['word'])",
                "packages": ["transformers", "torch"],
                "links": [("🌐 huggingface.co", "https://huggingface.co")],
            },
            {
                "title": "LangChain — LLM Application Framework",
                "body": (
                    "LangChain chains prompts, models, tools, and memory. Build chatbots, document QA, agents, and pipelines. Works with OpenAI, Ollama, Anthropic, and 50+ providers."
                ),
                "snippet": "from langchain_openai import ChatOpenAI\nfrom langchain_core.prompts import ChatPromptTemplate\nfrom langchain_core.output_parsers import StrOutputParser\n\nllm = ChatOpenAI(model='gpt-4o-mini', temperature=0)\n\nprompt = ChatPromptTemplate.from_messages([\n    ('system', 'You are an expert in {language} programming.'),\n    ('user', 'Explain {concept} in one paragraph.'),\n])\n\nchain = prompt | llm | StrOutputParser()\n\nresult = chain.invoke({'language': 'Python', 'concept': 'generators'})\nprint(result)",
                "packages": ["langchain", "langchain-openai"],
                "links": [("🌐 python.langchain.com", "https://python.langchain.com")],
            },
            {
                "title": "Prompt Engineering Best Practices",
                "body": (
                    "How you phrase your prompt dramatically affects LLM output quality. Good prompts are specific, provide examples, define the output format, and set the context. Bad prompts get generic, off-target responses."
                ),
                "snippet": "from openai import OpenAI\nclient = OpenAI()\n\n# Bad prompt\nresponse = client.chat.completions.create(\n    model='gpt-4o-mini',\n    messages=[{'role': 'user', 'content': 'Tell me about Python'}],\n)\nprint('BAD:', response.choices[0].message.content[:100])\n\n# Good prompt: specific, structured, examples\nprompt = '''You are a Python tutor writing for beginners.\n\nExplain list comprehensions in exactly 3 bullet points.\nEach bullet must:\n- Start with an action verb\n- Be max 15 words\n- Include a tiny code example\n\nExample format:\n- Create lists: [x*2 for x in range(5)] doubles each element'''\n\nresponse = client.chat.completions.create(\n    model='gpt-4o-mini',\n    messages=[{'role': 'user', 'content': prompt}],\n)\nprint('GOOD:', response.choices[0].message.content)",
                "packages": ["openai"],
                "links": [("🌐 OpenAI Prompt Guide", "https://platform.openai.com/docs/guides/prompt-engineering"), ("🌐 Anthropic Prompt Guide", "https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/overview")],
            },
            {
                "title": "Vector Databases — ChromaDB & Pinecone",
                "body": (
                    "Vector databases store and search embeddings efficiently. Unlike regular databases that match exact values, vector DBs find semantically similar items. ChromaDB runs locally in Python. Pinecone and Weaviate are cloud-hosted."
                ),
                "snippet": "import chromadb\nfrom sentence_transformers import SentenceTransformer\n\nclient = chromadb.Client()\ncollection = client.create_collection('my_docs')\n\n# Add documents\ndocs = [\n    'Python is great for data science.',\n    'Machine learning needs lots of data.',\n    'The Eiffel Tower is in Paris.',\n    'France is known for its cuisine.',\n]\nmodel = SentenceTransformer('all-MiniLM-L6-v2')\nembeddings = model.encode(docs).tolist()\n\ncollection.add(\n    documents=docs,\n    embeddings=embeddings,\n    ids=[f'doc_{i}' for i in range(len(docs))]\n)\n\n# Query\nquery = 'What is good for AI programming?'\nresults = collection.query(\n    query_embeddings=model.encode([query]).tolist(),\n    n_results=2,\n)\nprint('Query:', query)\nfor doc in results['documents'][0]:\n    print(' ->', doc)",
                "packages": ["chromadb", "sentence-transformers"],
                "links": [("🌐 chromadb.io", "https://www.trychroma.com")],
            },
        ],
    },

    {
        "id": "data_ml_apps",
        "icon": "🚀",
        "title": "Data & ML Apps",
        "desc": "JupyterLab, Spyder, Streamlit, Gradio, MLflow, TensorBoard and more",
        "color": "#f38ba8",
        "topics": [
            {
                "title": "JupyterLab — How to Use",
                "body": (
                    "JupyterLab is a browser-based IDE for notebooks. Launch with `jupyter lab` and it opens at http://localhost:8888. The interface has a file browser on the left, a main work area in the center, and a context panel on the right. Drag tabs to arrange notebooks, terminals, and CSV viewers side by side."
                ),
                "diagram": "  JupyterLab Layout\n  +----------+------------------+---------+\n  | File     |  Notebook        | Context |\n  | Browser  |  [ Code Cell ]   | Variable|\n  |          |  Output: plot    | Inspector\n  | /project |------------------+---------+\n  | notebook |  Terminal                  |\n  | data.csv |  $ python script.py        |\n  +----------+----------------------------+",
                "tip": "Key shortcuts (press Esc to enter command mode):\n  Shift+Enter   Run cell and advance\n  B             Insert cell Below\n  D D           Delete cell\n  M / Y         Switch to Markdown / Code\n  Ctrl+Shift+C  Command Palette",
                "packages": ["jupyterlab"],
                "links": [("🌐 jupyter.org", "https://jupyter.org"), ("📖 Docs", "https://jupyterlab.readthedocs.io")],
            },
            {
                "title": "Spyder IDE — How to Use",
                "body": (
                    "Spyder is a scientific Python IDE designed to feel like MATLAB. The Variable Explorer shows all live variables as a table. Split scripts into cells with `# %%` and run them independently with Ctrl+Enter. Select any code and press F9 to run just that selection."
                ),
                "diagram": "  Spyder Layout\n  +-----------------+-----------------+\n  | Editor          | Variable Explorer|\n  | # %% Section 1  | df  DataFrame   |\n  | import numpy    | x   array  100  |\n  | # %% Section 2  | res float  3.14 |\n  | print(x.mean()) +-----------------+\n  +-----------------| Plots (inline)  |\n  | IPython Console | [figure here]   |\n  | In [1]: 0.023   |                 |\n  +-----------------+-----------------+",
                "tip": "Shortcuts:\n  Ctrl+Enter   Run current # %% cell\n  F5           Run entire file\n  F9           Run selected code\n  Ctrl+I       Show help for selected function\n  Ctrl+1       Toggle comment",
                "packages": ["spyder"],
                "links": [("🌐 spyder-ide.org", "https://www.spyder-ide.org")],
            },
            {
                "title": "Streamlit — How to Use",
                "body": (
                    "Streamlit turns a plain Python script into a web app with no HTML needed. Add `st.slider()`, `st.selectbox()`, `st.line_chart()` to your script. Run `streamlit run app.py`. Every widget interaction reruns the script top-to-bottom automatically."
                ),
                "diagram": "  How Streamlit Executes\n\n  Your script (app.py)         Browser\n  st.title('Dashboard')  ->   == Dashboard ==\n  n = st.slider(50,500)  ->   [---O---] 150\n  df = generate(n)             user drags\n  st.line_chart(df)      ->   /\\/  chart\n  st.dataframe(df)       ->   | table |\n\n  Widget change -> script reruns -> UI updates",
                "tip": "Streamlit tips:\n  @st.cache_data          cache slow functions\n  st.sidebar.slider()     add to sidebar panel\n  st.columns(3)           side-by-side layout\n  st.session_state        persist data across reruns\n  Community Cloud = free hosting at share.streamlit.io",
                "packages": ["streamlit"],
                "links": [("🌐 streamlit.io", "https://streamlit.io"), ("🌐 Community Cloud", "https://streamlit.io/cloud")],
            },
            {
                "title": "Gradio — How to Use",
                "body": (
                    "Gradio creates a web UI for any Python function in minutes. Define inputs (image, text, slider) and outputs (label, plot, audio) — Gradio builds the interface automatically. Share your demo permanently via Hugging Face Spaces for free."
                ),
                "diagram": "  def predict(image, threshold): ...\n\n  +------------------------+-----------+\n  | INPUT                  | OUTPUT    |\n  | [ Upload Image  ]      | Cat: 0.97 |\n  | Threshold [--O-] 0.5   |           |\n  | [ Submit ]             |           |\n  +------------------------+-----------+\n\n  gr.Interface()   simple: one function\n  gr.Blocks()      advanced: tabs, rows, columns",
                "tip": "Gradio tips:\n  demo.launch(share=True)   generate public URL\n  demo.queue()              handle multiple users\n  gr.Examples([...])        add example inputs\n  Hugging Face Spaces = free permanent hosting",
                "packages": ["gradio"],
                "links": [("🌐 gradio.app", "https://www.gradio.app"), ("🌐 HF Spaces", "https://huggingface.co/spaces")],
            },
            {
                "title": "MLflow — How to Use",
                "body": (
                    "MLflow tracks every training run: parameters, metrics, artifacts, and models. Launch the UI with `mlflow ui` to compare runs in a table or chart. You never lose a result again. MLflow also handles model versioning and deployment as a REST API."
                ),
                "diagram": "  MLflow Workflow\n\n  Code                  Tracking UI (port 5000)\n  mlflow.start_run()    Run 1: lr=0.01  acc=0.82\n  log_param(lr=0.01)    Run 2: lr=0.001 acc=0.91  <- best\n  log_metric(acc=0.91)  Run 3: lr=0.1   acc=0.74\n  log_model(model)      -------------------------\n                        Compare charts\n                        Register best model\n                        mlflow models serve ...",
                "tip": "MLflow tips:\n  mlflow ui                   launch tracking UI\n  mlflow.autolog()            auto-log sklearn/keras/xgboost\n  mlflow.set_experiment(name) organize by project\n  mlflow models serve -m ...  deploy as REST API",
                "packages": ["mlflow"],
                "links": [("🌐 mlflow.org", "https://mlflow.org")],
            },
            {
                "title": "TensorBoard — How to Use",
                "body": (
                    "TensorBoard visualizes what happens during training. Your code writes logs to a folder; TensorBoard reads and displays them live. The Scalars tab shows loss and accuracy curves, Histograms shows weight distributions epoch by epoch, and Graphs shows the full model architecture."
                ),
                "diagram": "  Launch: tensorboard --logdir=runs\n  Open:   http://localhost:6006\n\n  [ Scalars ] [ Images ] [ Graphs ] [ Histograms ]\n\n  Loss/train        Loss/val\n  1.0 |\\            1.0 |\\\n  0.5 |  \\_          0.5 |  \\_\n  0.0 |    \\___     0.0 |     \\__\n       0  50 100         0  50 100 epoch",
                "tip": "TensorBoard tips:\n  add_scalar(tag, value, step)   log a metric\n  add_image(tag, tensor, step)   log an image\n  add_histogram(tag, weights)    weight distribution\n  add_graph(model, input)        model architecture\n\nWorks with PyTorch (torch.utils.tensorboard) and TensorFlow.",
                "packages": ["tensorboard"],
                "links": [("🌐 tensorboard.dev", "https://www.tensorflow.org/tensorboard")],
            },
            {
                "title": "Marimo — How to Use",
                "body": (
                    "Marimo is a reactive notebook: change a variable in one cell and all dependent cells update automatically. Unlike Jupyter, there is no hidden state. A Marimo notebook is a plain .py file — run it as a script or deploy it as a web app. `marimo edit app.py` for the editor, `marimo run app.py` for a clean app."
                ),
                "diagram": "  Reactive vs Manual Execution\n\n  Jupyter (manual):      Marimo (reactive):\n  x = 5                  x = 5\n  y = x * 2              y = x * 2  <- auto-updates\n  [run manually]         print(y)   <- auto-updates\n\n  marimo edit app.py     full editor, code visible\n  marimo run  app.py     app mode, only UI visible\n\n  mo.ui.slider()   mo.ui.dropdown()   mo.ui.table()",
                "tip": "Marimo tips:\n  mo.ui.slider(1, 100)   reactive slider widget\n  mo.ui.dropdown([])     reactive dropdown\n  mo.md(f'...')          live Markdown with values\n  mo.pyplot(fig)         display matplotlib figure\n  marimo run app.py      clean app, no code visible",
                "packages": ["marimo"],
                "links": [("🌐 marimo.io", "https://marimo.io")],
            },
            {
                "title": "Datasette — How to Use",
                "body": (
                    "Datasette turns any SQLite database into a web application instantly. Run `datasette mydata.db` and get a browsable table UI, a SQL query editor, and automatic JSON/CSV endpoints. No backend code needed. Perfect for sharing data with non-technical colleagues."
                ),
                "diagram": "  datasette products.db\n  http://localhost:8001\n\n  /products              table view with pagination\n  /products.json         automatic JSON API\n  /products.csv          automatic CSV export\n\n  SQL editor in browser:\n  SELECT name, price FROM products\n  WHERE category = 'Electronics'\n  ORDER BY price DESC\n  [ Run ]  [ Export CSV ]",
                "tip": "Datasette tips:\n  datasette serve data.db --open   launch + open browser\n  datasette publish cloudrun data.db  deploy to cloud\n  datasette install datasette-vega  add charts plugin\n  datasette install datasette-maps  add map plugin",
                "packages": ["datasette"],
                "links": [("🌐 datasette.io", "https://datasette.io")],
            },
            {
                "title": "Ollama — How to Use",
                "body": (
                    "Ollama runs large language models on your own computer with no API key or cloud required. Install Ollama, pull a model, and start chatting in the terminal or via REST API. Install Open WebUI to get a browser interface identical to ChatGPT, completely private and offline."
                ),
                "diagram": "  Setup:\n  1. Install: ollama.com\n  2. Pull:    ollama pull llama3.2\n  3. Chat:    ollama run  llama3.2\n\n  Recommended models:\n  llama3.2    2GB  fast, everyday tasks\n  mistral     4GB  balanced quality/speed\n  deepseek-coder    excellent for coding\n\n  Open WebUI (browser UI like ChatGPT):\n  pip install open-webui\n  open-webui serve  ->  http://localhost:8080",
                "tip": "Ollama commands:\n  ollama pull llama3.2   download a model\n  ollama run  llama3.2   chat in terminal\n  ollama list            show installed models\n  ollama rm   llama3.2   remove a model\n  ollama serve           start API server",
                "packages": ["ollama"],
                "links": [("🌐 ollama.com", "https://ollama.com"), ("🌐 Open WebUI", "https://openwebui.com")],
            },
            {
                "title": "Quarto — How to Use",
                "body": (
                    "Quarto converts .qmd files (Python code + Markdown) into HTML reports, PDFs, Word documents, or slide decks. Write your analysis once, publish it in any format. Run `quarto preview` for live reload in the browser as you edit. Use `quarto publish gh-pages` to host on GitHub Pages for free."
                ),
                "diagram": "  report.qmd file:\n  ---\n  title: My Analysis\n  format: html\n  ---\n\n  ## Results\n  ```python\n  import pandas as pd\n  df.describe()\n  ```\n\n  quarto render report.qmd       -> report.html\n  quarto render --to pdf         -> report.pdf\n  quarto render --to revealjs    -> slide deck\n  quarto publish gh-pages        -> GitHub Pages",
                "tip": "Quarto tips:\n  quarto preview report.qmd    live browser preview\n  echo: false                  hide code, show output\n  execute: cache: true         cache slow cells\n  quarto create project website  create a full site",
                "packages": ["jupyter"],
                "links": [("🌐 quarto.org", "https://quarto.org"), ("📖 Gallery", "https://quarto.org/docs/gallery/")],
            },
            {
                "title": 'Orange Data Mining — How to Use',
                "body": ('**Orange** is visual programming for data science: build ML pipelines by dragging widgets onto a canvas — no code required. Great for teaching, quick EDA, and prototyping models before writing them properly.'),
                "tip": 'Heavy Qt app — give it its own environment. The VenvStudio launcher card handles install + launch in one click.',
                "snippet": 'pip install orange3\n\n# Launch the canvas\npython -m Orange.canvas',
                "packages": ['orange3'],
                "links": [("🌐 Site", "https://orangedatamining.com"), ("📖 Docs", "https://orangedatamining.com/docs/"), ("🐙 GitHub", "https://github.com/biolab/orange3")],
            },
            {
                "title": 'IPython — How to Use',
                "body": ("**IPython** is Python's shell on steroids: tab completion, syntax highlighting, `?` for instant help, `%timeit` benchmarking, and magic commands. It is also the kernel that powers Jupyter."),
                "tip": 'Magics to memorize: %timeit, %run script.py, %debug (post-mortem), %history.',
                "snippet": 'pip install ipython\nipython\n\nIn [1]: %timeit sum(range(1000))\nIn [2]: import pandas as pd; pd.DataFrame?   # instant docs',
                "packages": ['ipython'],
                "links": [("🌐 Site", "https://ipython.org"), ("📖 Docs", "https://ipython.readthedocs.io"), ("🐙 GitHub", "https://github.com/ipython/ipython")],
            },
            {
                "title": 'Dash — How to Use',
                "body": ('**Dash** (by Plotly) builds interactive analytical web apps in pure Python. Components are declarative; callbacks wire inputs to outputs. The go-to for production dashboards with fine-grained control.'),
                "tip": 'Dash vs Streamlit: Streamlit is faster to write, Dash gives more layout/callback control for complex apps.',
                "snippet": 'pip install dash\n\n# app.py\nfrom dash import Dash, html, dcc\napp = Dash()\napp.layout = html.Div([dcc.Graph(figure={})])\napp.run(debug=True)   # http://127.0.0.1:8050',
                "packages": ['dash'],
                "links": [("🌐 Site", "https://plotly.com/dash"), ("📖 Docs", "https://dash.plotly.com"), ("🐙 GitHub", "https://github.com/plotly/dash")],
            },
            {
                "title": 'Panel — How to Use',
                "body": ('**Panel** (HoloViz) turns notebooks, plots, and widgets into dashboards — works with almost every plotting library (Matplotlib, Bokeh, Plotly, hvPlot). Strong in the scientific Python world.'),
                "tip": 'Killer feature: `panel serve notebook.ipynb` serves a notebook as an app directly.',
                "snippet": 'pip install panel\n\n# app.py\nimport panel as pn\npn.extension()\npn.panel("# Hello Panel").servable()\n\n# panel serve app.py  → http://localhost:5006',
                "packages": ['panel'],
                "links": [("🌐 Site", "https://panel.holoviz.org"), ("📖 Docs", "https://panel.holoviz.org/reference/index.html"), ("🐙 GitHub", "https://github.com/holoviz/panel")],
            },
            {
                "title": 'Voilà — How to Use',
                "body": ('**Voilà** turns a Jupyter notebook into a standalone web app: code cells are hidden, widgets stay interactive. Zero rewriting — your notebook IS the app.'),
                "tip": 'Perfect for sharing analysis with non-programmers: they see widgets and results, never the code.',
                "snippet": 'pip install voila\n\nvoila my_notebook.ipynb   # → http://localhost:8866\nvoila --strip_sources=False nb.ipynb   # keep code visible',
                "packages": ['voila'],
                "links": [("🌐 Site", "https://voila.readthedocs.io"), ("📖 Docs", "https://voila.readthedocs.io/en/stable/"), ("🐙 GitHub", "https://github.com/voila-dashboards/voila")],
            },
            {
                "title": 'R Console & RStudio — How to Use',
                "body": ('**R** is the statistics-first language; **RStudio** its standard IDE. VenvStudio can launch both if installed on your system. Python↔R bridges: `rpy2` (call R from Python) and reticulate (call Python from R).'),
                "tip": 'Statistics/bioinformatics packages often land in R first (CRAN/Bioconductor). jamovi/JASP below give R power with a GUI.',
                "snippet": '# Linux (Arch/CachyOS)\nsudo pacman -S r\n# Windows: winget install RProject.R RStudio\n\nR             # console\n> install.packages("tidyverse")',
                "links": [("🌐 Site", "https://posit.co/products/open-source/rstudio/"), ("📖 Docs", "https://docs.posit.co/ide/user/")],
            },
            {
                "title": 'DBeaver — How to Use',
                "body": ('**DBeaver** is the universal database GUI: PostgreSQL, MySQL, SQLite, DuckDB and dozens more. Browse schemas, write SQL with autocompletion, export results — the standard tool for poking at databases.'),
                "tip": 'Pairs well with Datasette: DBeaver to edit/query, Datasette to publish/explore read-only.',
                "snippet": '# Linux\nsudo pacman -S dbeaver     # or flatpak install io.dbeaver.DBeaverCommunity\n# Windows\nwinget install dbeaver.dbeaver',
                "links": [("🌐 Site", "https://dbeaver.io"), ("📖 Docs", "https://dbeaver.com/docs/dbeaver/"), ("🐙 GitHub", "https://github.com/dbeaver/dbeaver")],
            },
            {
                "title": 'jamovi & JASP — Statistics Without Code',
                "body": ("**jamovi** and **JASP** are free, open-source statistical GUIs built on R — think 'open SPSS'. Point-and-click t-tests, ANOVA, regression, factor analysis; JASP adds first-class **Bayesian** versions of everything. Ideal for teaching and for papers."),
                "tip": 'Reviewer asked for Bayes factors? JASP. Want R syntax alongside the GUI? jamovi shows the equivalent R code for every analysis.',
                "snippet": '# Linux\nflatpak install org.jamovi.jamovi\nflatpak install org.jaspstats.JASP\n# Windows: installers from the official sites',
                "links": [("🌐 Site", "https://www.jamovi.org"), ("📖 Docs", "https://www.jamovi.org/user-manual.html")],
            },
            {
                "title": "Shiny — How to Use",
                "body": (
                    "Shiny for Python (by Posit) builds reactive web apps in pure Python. You define a UI layout and a server function; when an input changes, only the outputs that depend on it recompute. No callbacks to wire by hand — Shiny tracks the dependencies for you."
                ),
                "diagram": "  Reactive model\n\n  ui: slider('n', 1..100)      server:\n        |                        @render.plot\n        v                        def hist():\n     input.n()  ------------->      draw(input.n())\n                                 (reruns only when n changes)\n\n  Run: shiny run app.py --reload",
                "tip": "Shiny tips:\n  @reactive.calc     cache a derived value\n  @render.table      output a DataFrame\n  ui.sidebar(...)    collapsible side panel\n  shiny create       scaffold a starter app\n  Deploy free on shinyapps.io or Posit Connect",
                "packages": ["shiny"],
                "links": [("🌐 shiny.posit.co", "https://shiny.posit.co/py/"), ("📖 Docs", "https://shiny.posit.co/py/docs/overview.html")],
            },
            {
                "title": "NiceGUI — How to Use",
                "body": (
                    "NiceGUI builds web UIs with a friendly Python API — buttons, inputs, charts, tables, even 3D scenes — running on FastAPI under the hood. Great for dashboards, control panels, and hardware/IoT front-ends. The same code runs in the browser and can be packaged as a desktop app."
                ),
                "diagram": "  from nicegui import ui\n\n  ui.label('Hello')\n  ui.button('Click', on_click=lambda: ui.notify('Hi'))\n  ui.slider(min=0, max=100)\n  ui.plotly(fig)\n  ui.run()          # serves at http://localhost:8080\n\n  Event -> Python handler -> UI updates live (websockets)",
                "tip": "NiceGUI tips:\n  ui.run(native=True)   run as a desktop window\n  @ui.refreshable       redraw part of the page\n  ui.timer(1.0, fn)     periodic updates\n  ui.upload / ui.download for files\n  Binds directly to Python variables",
                "packages": ["nicegui"],
                "links": [("🌐 nicegui.io", "https://nicegui.io"), ("📖 Docs", "https://nicegui.io/documentation")],
            },
            {
                "title": "Dash — How to Use",
                "body": (
                    "Dash turns Plotly figures into a web application. You describe the page as a tree of components in app.layout, then write callbacks saying which inputs feed which outputs — Dash wires up the browser side for you. It suits dashboards needing precise layout control and several interacting widgets, where Streamlit's rerun-everything model starts to fight you."
                ),
                "diagram": "  How a Dash app fits together\n\n  app.layout = html.Div([\n      dcc.Dropdown(id='city', options=[...]),\n      dcc.Graph(id='chart'),\n  ])\n\n  @callback(Output('chart', 'figure'),\n            Input('city', 'value'))\n  def redraw(city):\n      return px.line(df[df.city == city], x='date', y='temp')\n\n  app.run(debug=True)   ->  http://127.0.0.1:8050",
                "tip": "Dash tips:\n  dcc.Graph            any Plotly figure\n  Input / Output / State  callback wiring\n  prevent_initial_call=True  skip the first fire\n  dcc.Store            state without a global\n  dash-bootstrap-components  ready-made layouts\n  Only the callback reruns — not the whole script",
                "packages": ["dash", "plotly", "pandas"],
                "links": [("🌐 dash.plotly.com", "https://dash.plotly.com"), ("📖 Docs", "https://dash.plotly.com/tutorial")],
            },
            {
                "title": "Panel — How to Use",
                "body": (
                    "Panel builds dashboards from objects you already have — a Matplotlib figure, a Bokeh plot, a DataFrame — without asking you to commit to one plotting library. Mark a function with @pn.depends and its widgets become live controls. The same code runs inline in a Jupyter notebook and as a standalone server, which is why it suits turning exploratory work into something shareable."
                ),
                "diagram": "  From notebook to dashboard\n\n  import panel as pn\n  pn.extension()\n\n  slider = pn.widgets.IntSlider(name='Window', start=1, end=30)\n\n  @pn.depends(slider)\n  def plot(window):\n      return df.rolling(window).mean().plot()\n\n  pn.Column(slider, plot).servable()\n\n  In the notebook  ->  renders inline\n  panel serve app.py --show  ->  http://localhost:5006",
                "tip": "Panel tips:\n  .servable()          marks what the server shows\n  pn.Row / pn.Column   layout\n  pn.bind(fn, widget)  newer than @pn.depends\n  pn.template.*        polished page templates\n  Built on Bokeh — Bokeh models work directly",
                "packages": ["panel", "bokeh", "pandas"],
                "links": [("🌐 panel.holoviz.org", "https://panel.holoviz.org"), ("📖 Docs", "https://panel.holoviz.org/getting_started/index.html")],
            },
            {
                "title": "Voilà — How to Use",
                "body": (
                    "Voilà serves an existing notebook as a web page with the code hidden — readers see the widgets and output, not the cells. Nothing needs rewriting: if the notebook already uses ipywidgets, Voilà runs it and shows the result. It is the shortest path from a finished analysis to something a colleague can open in a browser."
                ),
                "diagram": "  A notebook, minus the code\n\n  notebook.ipynb\n    cell 1  import ipywidgets as w   (hidden)\n    cell 2  slider = w.IntSlider()   (hidden)\n    cell 3  display(slider, chart)   -> shown\n\n  voila notebook.ipynb\n    -> http://localhost:8866\n    -> widgets live, one kernel per visitor, no code visible",
                "tip": "Voilà tips:\n  --template=lab       JupyterLab styling\n  --strip_sources=False  show the code after all\n  One kernel per visitor — watch memory\n  Widgets must be ipywidgets to stay interactive\n  Serve a directory to list several notebooks",
                "packages": ["voila", "ipywidgets", "notebook"],
                "links": [("🌐 voila.readthedocs.io", "https://voila.readthedocs.io"), ("📖 Docs", "https://voila.readthedocs.io/en/stable/using.html")],
            },
            {
                "title": "Bokeh — How to Use",
                "body": (
                    "Bokeh creates interactive plots that render in the browser — pan, zoom, hover tooltips, linked selections — all without writing JavaScript. Use it for standalone HTML charts, or run `bokeh serve` for a live app whose plots update from Python callbacks and streaming data."
                ),
                "diagram": "  Two ways to use Bokeh\n\n  1) Standalone HTML\n     from bokeh.plotting import figure, show\n     p = figure(); p.line(x, y); show(p)  -> chart.html\n\n  2) Bokeh server (interactive)\n     bokeh serve --show app.py\n     slider.on_change -> update ColumnDataSource\n     -> plot redraws live in the browser",
                "tip": "Bokeh tips:\n  ColumnDataSource     shared data -> linked plots\n  HoverTool(tooltips)  rich hover info\n  gridplot([[p1, p2]]) dashboards\n  figure(x_axis_type='datetime') time series\n  Powers Panel & HoloViews under the hood",
                "packages": ["bokeh"],
                "links": [("🌐 bokeh.org", "https://bokeh.org"), ("📖 Docs", "https://docs.bokeh.org/en/latest/")],
            },
            {
                "title": "Chainlit — How to Use",
                "body": (
                    "Chainlit builds chat UIs for LLM apps in minutes. Decorate a function with @cl.on_message and Chainlit gives you a full chat interface with streaming responses, message history, and rich elements (images, files, buttons). It plugs into LangChain, LlamaIndex, or a raw OpenAI/Anthropic call."
                ),
                "diagram": "  import chainlit as cl\n\n  @cl.on_message\n  async def main(msg: cl.Message):\n      answer = await llm(msg.content)   # your LLM call\n      await cl.Message(content=answer).send()\n\n  Run: chainlit run app.py -w\n  Browser: chat window + streaming + history",
                "tip": "Chainlit tips:\n  chainlit run app.py -w   auto-reload on save\n  cl.Message(elements=[...]) attach images/files\n  @cl.on_chat_start        greet / set up session\n  cl.user_session          per-user state\n  Built-in auth & data persistence hooks",
                "packages": ["chainlit"],
                "links": [("🌐 chainlit.io", "https://chainlit.io"), ("📖 Docs", "https://docs.chainlit.io")],
            },
        ],
    },

    {
        "id": "ai_concepts",
        "icon": "🤖",
        "title": "AI Concepts",
        "desc": "ML, Deep Learning, Transformers & Time Series — visual crash courses",
        "color": "#cba6f7",
        "topics": [
            {
                "title": "Machine Learning 101",
                "body": (
                    "**Machine Learning** = programs that learn patterns from data "
                    "instead of following hand-written rules.\n\n"
                    "Three main paradigms:\n"
                    "• **Supervised** — learn from labeled examples (spam / not spam)\n"
                    "• **Unsupervised** — find structure in unlabeled data (clustering)\n"
                    "• **Reinforcement** — learn by trial & reward (game agents, robotics)"
                ),
                "diagram": (
                    "                 ┌──────────────────────────┐\n"
                    "   DATA ────────▶│         MODEL            │────▶ PREDICTION\n"
                    "  (features X)   │  learns f(X) ≈ y         │      (ŷ)\n"
                    "                 └────────────▲─────────────┘\n"
                    "                              │ adjust weights\n"
                    "   LABELS (y) ───▶ LOSS ──────┘  (training loop)\n"
                    "\n"
                    "  Supervised:    X + y  →  classify / regress\n"
                    "  Unsupervised:  X only →  cluster / reduce dims\n"
                    "  Reinforcement: state + reward → policy"
                ),
                "tip": (
                    "Golden rule: **split your data** — train on one part, evaluate on "
                    "unseen data. A model that only memorizes the training set is "
                    "*overfitting*."
                ),
                "snippet": "from sklearn.model_selection import train_test_split\nfrom sklearn.ensemble import RandomForestClassifier\nfrom sklearn.metrics import accuracy_score\n\nX_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2)\nmodel = RandomForestClassifier().fit(X_train, y_train)\nprint(accuracy_score(y_test, model.predict(X_test)))",
                "packages": ["scikit-learn"],
                "links": [("📖 scikit-learn", "https://scikit-learn.org/stable/user_guide.html"), ("▶ YouTube", "https://www.youtube.com/results?search_query=machine+learning+basics")],
            },
            {
                "title": "Neural Networks & Deep Learning",
                "body": (
                    "A **neural network** stacks layers of simple units (neurons). "
                    "Each layer transforms its input; depth lets the network learn "
                    "hierarchical features (edges → shapes → objects).\n\n"
                    "Training = **backpropagation**: compute the loss, flow gradients "
                    "backwards, nudge every weight a little (gradient descent)."
                ),
                "diagram": (
                    "   INPUT          HIDDEN LAYERS           OUTPUT\n"
                    "                                          \n"
                    "    x1 ──●━━━━━━━●━━━━━━●━━━━━━━●\n"
                    "          ╲     ╱ ╲    ╱ ╲     ╱ ╲\n"
                    "    x2 ──●━━╳━━━●━━╳━━●━━━╳━━━●──▶ ŷ (prediction)\n"
                    "          ╱     ╲ ╱    ╲ ╱     ╲ ╱\n"
                    "    x3 ──●━━━━━━━●━━━━━━●━━━━━━━●\n"
                    "\n"
                    "   forward pass ────────────────────▶\n"
                    "   ◀──────────────── backpropagation (gradients)\n"
                    "\n"
                    "   each ● = neuron:  output = activation(Σ wᵢ·xᵢ + b)"
                ),
                "tip": (
                    "Start small. A 2-layer network on clean data beats a 50-layer "
                    "network on messy data. **GPU matters**: training is matrix math — "
                    "see the Local LLM topics for hardware guidance."
                ),
                "snippet": "import torch.nn as nn\n\nmodel = nn.Sequential(\n    nn.Linear(3, 16), nn.ReLU(),\n    nn.Linear(16, 16), nn.ReLU(),\n    nn.Linear(16, 1),\n)\n# loss → backward() → optimizer.step()  (training loop)",
                "packages": ["torch"],
                "links": [("📖 PyTorch Tutorials", "https://pytorch.org/tutorials/"), ("🌐 3Blue1Brown NN", "https://www.3blue1brown.com/topics/neural-networks")],
            },
            {
                "title": "CNN vs RNN — Which Architecture When?",
                "body": (
                    "• **CNN** (Convolutional): slides small filters over the input — "
                    "perfect for **images** and any grid-like data.\n"
                    "• **RNN/LSTM** (Recurrent): processes sequences step by step with "
                    "memory — classic choice for **text & time series** (today mostly "
                    "replaced by Transformers, but still worth knowing)."
                ),
                "diagram": (
                    "  CNN — filters scan the image:        RNN — memory over steps:\n"
                    "  ┌───────────────┐                                          \n"
                    "  │ ▣ ▣ ░ ░ ░ ░ │   3×3 filter        x1 ──▶[h1]──▶[h2]──▶[h3]──▶ ŷ\n"
                    "  │ ▣ ▣ ░ ░ ░ ░ │   slides →                 ▲      ▲      ▲\n"
                    "  │ ░ ░ ░ ░ ░ ░ │                            x1     x2     x3\n"
                    "  └───────────────┘                     hidden state h carries memory\n"
                    "  edges → textures → shapes → objects"
                ),
                "tip": (
                    "Rule of thumb (2026): images → CNN or Vision Transformer; "
                    "text/sequences → Transformer; tiny sequential data on a budget → "
                    "LSTM still fine."
                ),
                "snippet": "import torch.nn as nn\n\ncnn = nn.Conv2d(in_channels=3, out_channels=16, kernel_size=3)\nlstm = nn.LSTM(input_size=8, hidden_size=32, batch_first=True)",
                "packages": ["torch"],
                "links": [("📖 CNN Explainer", "https://poloclub.github.io/cnn-explainer/"), ("▶ YouTube", "https://www.youtube.com/results?search_query=cnn+vs+rnn")],
            },
            {
                "title": "Transformers & Attention",
                "body": (
                    "The **Transformer** (2017, *Attention Is All You Need*) replaced "
                    "recurrence with **self-attention**: every token looks at every "
                    "other token at once and decides *what matters*.\n\n"
                    "Why it won: parallel training (no step-by-step), long-range "
                    "context, and it scales — GPT, Claude, LLaMA are all Transformers."
                ),
                "diagram": (
                    "   \"The  cat  sat  on  the  mat\"\n"
                    "     │    │    │    │    │    │\n"
                    "     ▼    ▼    ▼    ▼    ▼    ▼\n"
                    "   ┌─────────────────────────────┐\n"
                    "   │      SELF-ATTENTION          │  every token attends to\n"
                    "   │  \"sat\" ◀──strong──▶ \"cat\"    │  every other token\n"
                    "   │  \"sat\" ◀──weak────▶ \"the\"    │  (weighted by relevance)\n"
                    "   └──────────────┬──────────────┘\n"
                    "   ┌──────────────▼──────────────┐\n"
                    "   │      FEED-FORWARD            │  × N layers (stacked blocks)\n"
                    "   └──────────────┬──────────────┘\n"
                    "                  ▼\n"
                    "        next-token prediction\n"
                    "\n"
                    "   Attention(Q,K,V) = softmax(QKᵀ/√d)·V"
                ),
                "tip": (
                    "**Tokens ≠ words** — text is split into subword pieces. Context "
                    "window = how many tokens the model can attend to at once. This is "
                    "the architecture behind every LLM you use."
                ),
                "snippet": "from transformers import pipeline\n\nclf = pipeline(\"sentiment-analysis\")\nprint(clf(\"VenvStudio makes environments painless!\"))",
                "packages": ["transformers", "torch"],
                "links": [("📖 Illustrated Transformer", "https://jalammar.github.io/illustrated-transformer/"), ("🤗 HF Course", "https://huggingface.co/learn/nlp-course")],
            },
            {
                "title": "LLMs — Pretraining, Fine-tuning, RAG",
                "body": (
                    "A **Large Language Model** is a huge Transformer trained on "
                    "internet-scale text to predict the next token.\n\n"
                    "Three ways to adapt one to *your* problem:\n"
                    "1. **Prompting** — just ask well (cheapest)\n"
                    "2. **RAG** — retrieve your documents, stuff them into the prompt\n"
                    "3. **Fine-tuning** (LoRA/QLoRA) — actually update the weights"
                ),
                "diagram": (
                    "  PRETRAINING          FINE-TUNING            RAG\n"
                    "  (once, $$$)          (your data)            (no training)\n"
                    "  ┌──────────┐        ┌──────────┐        ┌───────────┐\n"
                    "  │ internet │        │ base LLM │        │ your docs │\n"
                    "  │  corpus  │        │  + LoRA  │        │  → vector │\n"
                    "  └────┬─────┘        │ adapters │        │     DB    │\n"
                    "       ▼              └────┬─────┘        └─────┬─────┘\n"
                    "  ┌──────────┐             ▼               retrieve top-k\n"
                    "  │ base LLM │        specialized               ▼\n"
                    "  └──────────┘          model            prompt + context → LLM\n"
                    "\n"
                    "  Rule of thumb: try prompting → RAG → fine-tune, in that order."
                ),
                "tip": (
                    "Running locally? **VRAM decides everything**: 7B quantized ≈ 6-8 GB, "
                    "70B needs multiple GPUs. See the Ollama launcher card to get "
                    "started in one click."
                ),
                "snippet": "# Local LLM via Ollama (after: ollama pull llama3)\nimport ollama\n\nresp = ollama.chat(model=\"llama3\", messages=[\n    {\"role\": \"user\", \"content\": \"Explain venvs in one sentence\"},\n])\nprint(resp[\"message\"][\"content\"])",
                "packages": ["ollama"],
                "links": [("🌐 Ollama", "https://ollama.com"), ("📖 LoRA paper", "https://arxiv.org/abs/2106.09685")],
            },
            {
                "title": "Time Series Forecasting",
                "body": (
                    "**Time series** = data with a time order (sales, sensors, prices). "
                    "Order matters — so the usual random train/test split is **wrong**.\n\n"
                    "Classic decomposition: **Trend + Seasonality + Residual**. "
                    "Models: ARIMA/Prophet (classical), gradient boosting on lag "
                    "features, or Transformers for large multi-series data."
                ),
                "diagram": (
                    "  value                                                \n"
                    "   ▲        ╭─╮      ╭─╮      ╭─╮      ← seasonality   \n"
                    "   │   ╭─╮ ╱   ╲╭─╮ ╱   ╲╭─╮ ╱   ╲                     \n"
                    "   │  ╱   ╳     ╳   ╳     ╳   ╳    ╲  ↗ trend          \n"
                    "   │ ╱                                                 \n"
                    "   └──────────────────────────────────▶ time           \n"
                    "\n"
                    "   TRAIN ──────────────────┤ TEST ────┤                \n"
                    "   past                    │ future   │                \n"
                    "   ⚠ NEVER shuffle — always split by time!             \n"
                    "   Cross-validation = expanding window:                \n"
                    "   [train──][test]                                     \n"
                    "   [train──────][test]                                 \n"
                    "   [train──────────][test]"
                ),
                "tip": (
                    "Always beat the **naive baseline** first (tomorrow = today). "
                    "Many fancy models don't. Lag features + LightGBM is a brutally "
                    "strong starting point."
                ),
                "snippet": "import pandas as pd\n\ndf[\"lag_1\"] = df[\"y\"].shift(1)\ndf[\"lag_7\"] = df[\"y\"].shift(7)\ndf[\"rolling_7\"] = df[\"y\"].shift(1).rolling(7).mean()\n\ncutoff = df.index[-30]          # last 30 days = test\ntrain, test = df[df.index < cutoff], df[df.index >= cutoff]",
                "packages": ["pandas", "statsmodels"],
                "links": [("📖 Forecasting book (fpp3)", "https://otexts.com/fpp3/"), ("🌐 sktime", "https://www.sktime.net")],
            },
        ],
    },

    {
        "id": 'async_concurrency',
        "icon": '⚡',
        "title": 'Async & Concurrency',
        "desc": 'asyncio, async HTTP, and background task queues for I/O-bound work',
        "color": '#89dceb',
        "topics": [
            {
                "title": 'async / await — The Basics',
                "body": (
                    'Async lets one thread juggle thousands of I/O-bound tasks (network, disk) by switching whenever something waits. `async def` defines a coroutine; `await` yields control while a slow call runs. It is concurrency without threads — no locks for the common cases.'
                ),
                "tip": "Rule of thumb: async shines for I/O-bound work (many network calls). For CPU-bound work use multiprocessing instead — async won't help.",
                "snippet": 'import asyncio\n\nasync def fetch(name, delay):\n    await asyncio.sleep(delay)   # non-blocking wait\n    return f"{name} done"\n\nasync def main():\n    results = await asyncio.gather(\n        fetch("A", 2), fetch("B", 1), fetch("C", 3),\n    )\n    print(results)   # all three ran concurrently (~3s, not 6)\n\nasyncio.run(main())',
                "packages": ['anyio', 'trio'],
                "links": [('📖 asyncio docs', 'https://docs.python.org/3/library/asyncio.html'), ('🌐 Real Python', 'https://realpython.com/async-io-python/')],
            },
            {
                "title": 'HTTPX & aiohttp — Async HTTP',
                "body": (
                    'Making 100 API calls one-by-one is slow because each waits for the last. Async HTTP clients fire them concurrently. HTTPX offers a requests-like API with async support; aiohttp is the battle-tested async-first client/server.'
                ),
                "tip": 'Reuse ONE AsyncClient for many requests — it pools connections. Creating a client per request throws away that speedup.',
                "snippet": 'import httpx, asyncio\n\nasync def get_all(urls):\n    async with httpx.AsyncClient() as client:\n        tasks = [client.get(u) for u in urls]\n        responses = await asyncio.gather(*tasks)\n        return [r.status_code for r in responses]\n\nprint(asyncio.run(get_all(["https://example.com"]*10)))',
                "packages": ['httpx', 'aiohttp'],
                "links": [('🌐 HTTPX', 'https://www.python-httpx.org'), ('🌐 aiohttp', 'https://docs.aiohttp.org')],
            },
            {
                "title": 'Celery — Background Task Queue',
                "body": (
                    "When a web request triggers slow work (send email, process video), you don't make the user wait. Celery pushes that work to a queue; worker processes pick it up in the background. A broker (Redis/RabbitMQ) carries the messages."
                ),
                "tip": 'Start the broker first (Redis is easiest). Use `.delay(args)` to enqueue; check results with the returned AsyncResult if you need them.',
                "snippet": 'from celery import Celery\n\napp = Celery("tasks", broker="redis://localhost:6379/0")\n\n@app.task\ndef send_report(user_id):\n    ...   # slow work here\n    return "sent"\n\n# In your web code — returns instantly:\nsend_report.delay(42)\n\n# Run a worker:\n#   celery -A tasks worker --loglevel=info',
                "packages": ['celery', 'redis'],
                "links": [('🌐 Celery', 'https://docs.celeryq.dev'), ('🌐 Redis', 'https://redis.io')],
            },
        ],
    },
    {
        "id": 'web_scraping',
        "icon": '🕸️',
        "title": 'Web Scraping',
        "desc": 'Parse HTML, crawl at scale, and handle JavaScript-heavy pages',
        "color": '#f38ba8',
        "topics": [
            {
                "title": 'BeautifulSoup — Parse HTML',
                "body": (
                    'BeautifulSoup turns messy HTML into a navigable tree. Fetch a page with requests, then find elements by tag, class, or CSS selector. Perfect for one-off scrapes and small scripts.'
                ),
                "tip": "Use `select()` for CSS selectors (like the browser). Always check the site's robots.txt and terms before scraping at scale.",
                "snippet": 'import requests\nfrom bs4 import BeautifulSoup\n\nhtml = requests.get("https://example.com").text\nsoup = BeautifulSoup(html, "html.parser")\n\ntitle = soup.find("h1").text\nlinks = [a["href"] for a in soup.select("a[href]")]\nprint(title, len(links), "links")',
                "packages": ['beautifulsoup4', 'requests', 'lxml'],
                "links": [('🌐 BeautifulSoup', 'https://www.crummy.com/software/BeautifulSoup/bs4/doc/'), ('🌐 Real Python', 'https://realpython.com/beautiful-soup-web-scraper-python/')],
            },
            {
                "title": 'Scrapy — Production Crawling',
                "body": (
                    "Scrapy is a full framework for large crawls: it handles concurrency, retries, throttling, pipelines, and exporting — things you'd hand-roll with requests. You write a Spider that yields items and follows links."
                ),
                "tip": "Set DOWNLOAD_DELAY and respect robots.txt. Scrapy's AutoThrottle adapts to the server so you don't get banned.",
                "snippet": 'import scrapy\n\nclass QuotesSpider(scrapy.Spider):\n    name = "quotes"\n    start_urls = ["https://quotes.toscrape.com"]\n\n    def parse(self, response):\n        for q in response.css("div.quote"):\n            yield {\n                "text": q.css("span.text::text").get(),\n                "author": q.css("small.author::text").get(),\n            }\n        nxt = response.css("li.next a::attr(href)").get()\n        if nxt:\n            yield response.follow(nxt, self.parse)\n\n# Run:  scrapy runspider quotes.py -o quotes.json',
                "packages": ['scrapy'],
                "links": [('🌐 Scrapy', 'https://scrapy.org'), ('📖 Docs', 'https://docs.scrapy.org')],
            },
            {
                "title": 'Playwright — JavaScript-Heavy Pages',
                "body": (
                    'Many sites render content with JavaScript, so requests sees an empty shell. Playwright drives a real browser (Chromium/Firefox/WebKit), waits for the page to render, and lets you click, type, and scrape the final DOM.'
                ),
                "tip": 'Run `playwright install` once to download browsers. Use headless=False to watch it work while debugging.',
                "snippet": 'from playwright.sync_api import sync_playwright\n\nwith sync_playwright() as p:\n    browser = p.chromium.launch()\n    page = browser.new_page()\n    page.goto("https://example.com")\n    page.wait_for_selector("h1")\n    print(page.inner_text("h1"))\n    browser.close()\n\n# First time: playwright install chromium',
                "packages": ['playwright'],
                "links": [('🌐 Playwright', 'https://playwright.dev/python/'), ('📖 Docs', 'https://playwright.dev/python/docs/intro')],
            },
        ],
    },
    {
        "id": 'data_engineering',
        "icon": '🔧',
        "title": 'Data Engineering',
        "desc": 'Fast DataFrames, in-process SQL, columnar storage, and pipelines',
        "color": '#fab387',
        "topics": [
            {
                "title": 'Polars — Fast DataFrames',
                "body": (
                    'Polars is a DataFrame library written in Rust — often 5-30x faster than pandas and able to handle datasets larger than RAM via lazy evaluation. The API is expression-based, which reads cleanly and parallelizes automatically.'
                ),
                "tip": 'Use scan_csv/scan_parquet + .collect() for lazy execution — Polars optimizes the whole query and streams data too big for memory.',
                "snippet": 'import polars as pl\n\ndf = pl.read_csv("sales.csv")\n\nout = (\n    df.filter(pl.col("amount") > 100)\n      .group_by("region")\n      .agg(pl.col("amount").sum().alias("total"))\n      .sort("total", descending=True)\n)\nprint(out)',
                "packages": ['polars'],
                "links": [('🌐 Polars', 'https://pola.rs'), ('📖 Docs', 'https://docs.pola.rs')],
            },
            {
                "title": 'DuckDB — SQL on Your Data',
                "body": (
                    "DuckDB is an in-process analytical database — think 'SQLite for analytics'. Query CSV, Parquet, or pandas/Polars DataFrames directly with SQL, no server to set up. Blazing fast for aggregations over millions of rows."
                ),
                "tip": 'DuckDB reads Parquet lazily and in parallel — you can query files bigger than RAM. It also speaks directly to pandas/Polars DataFrames by name.',
                "snippet": 'import duckdb\n\nout = duckdb.sql("""\n    SELECT region, SUM(amount) AS total\n    FROM \'sales.parquet\'\n    WHERE amount > 100\n    GROUP BY region\n    ORDER BY total DESC\n""").df()          # -> pandas DataFrame\nprint(out)',
                "packages": ['duckdb'],
                "links": [('🌐 DuckDB', 'https://duckdb.org'), ('📖 Docs', 'https://duckdb.org/docs/')],
            },
            {
                "title": 'Parquet & PyArrow — Columnar Storage',
                "body": (
                    'CSV is slow and huge; Parquet is a compressed, columnar format that reads specific columns fast and preserves types. PyArrow is the engine behind it, shared by pandas, Polars, and DuckDB.'
                ),
                "tip": 'Prefer Parquet over CSV for any dataset you reload often: smaller files, typed columns, and column pruning make it far faster.',
                "snippet": 'import pandas as pd\n\ndf = pd.read_csv("big.csv")\n\n# Save as Parquet — smaller + faster to reload\ndf.to_parquet("data.parquet", compression="zstd")\n\n# Read back just two columns (columnar = fast)\nsub = pd.read_parquet("data.parquet", columns=["region", "amount"])\nprint(sub.shape)',
                "packages": ['pyarrow', 'pandas'],
                "links": [('🌐 Apache Arrow', 'https://arrow.apache.org'), ('📖 Parquet', 'https://parquet.apache.org')],
            },
            {
                "title": 'Prefect — Workflow Orchestration',
                "body": (
                    'When data pipelines have many steps (extract -> clean -> load -> report), Prefect turns plain Python functions into a monitored workflow with retries, scheduling, caching, and a dashboard — without the heavy setup of older tools.'
                ),
                "tip": 'Add @task(retries=3, cache_key_fn=...) to make steps resilient and skip repeated work. `prefect server start` gives a local dashboard.',
                "snippet": 'from prefect import flow, task\n\n@task(retries=3)\ndef extract():\n    return [1, 2, 3]\n\n@task\ndef transform(data):\n    return [x * 10 for x in data]\n\n@flow\ndef pipeline():\n    raw = extract()\n    return transform(raw)\n\nif __name__ == "__main__":\n    print(pipeline())',
                "packages": ['prefect'],
                "links": [('🌐 Prefect', 'https://www.prefect.io'), ('📖 Docs', 'https://docs.prefect.io')],
            },
        ],
    },
]


# ═══════════════════════════════════════════════════════════════════════════
# Translation (Learn multi-language, phase 1)
# ═══════════════════════════════════════════════════════════════════════════
#
# LEARN_CATEGORIES above stays ENGLISH and stays the source of truth. A
# translation is an overlay: a flat dict of key -> text that replaces the
# fields it names and leaves everything else alone.
#
# Key format:   <category id>.title
#               <category id>.desc
#               <category id>.topic<N>.title        (N is the index, from 0)
#               <category id>.topic<N>.body
#               <category id>.topic<N>.tip
#               <category id>.topic<N>.note
#               <category id>.topic<N>.warning
#               <category id>.topic<N>.table.<R>.<C>
#
# Flat keys, not nested dicts, for one reason: a translator (or a future me)
# can see at a glance which fields exist and which are missing, and a missing
# key is a fallback rather than a KeyError three levels down.
#
# What is NOT translated, deliberately:
#   snippet   -- code. Translating identifiers breaks the copy button, which
#                is the only reason the snippet is there.
#   links     -- URLs, and the label is already an icon plus a proper noun.
#   diagram   -- ASCII art whose alignment is counted in characters; a
#                translated label of a different width tears the drawing. A
#                translation MAY override it with its own aligned art, and
#                that is why the key exists, but it is never the default.
#   packages  -- package names.
#   icon, color, id -- not text.

_LEARN_TRANSLATIONS = {}


def _load_learn_translations(lang: str) -> dict:
    """The overlay for `lang`, or {} when there is none.

    Imported on demand and cached: the Turkish overlay alone is a few
    hundred kilobytes, and importing eleven of them at start-up to use one
    would be paid by every user on every launch.
    """
    lang = (lang or "en").lower()
    if lang in _LEARN_TRANSLATIONS:
        return _LEARN_TRANSLATIONS[lang]
    _data = {}
    if lang not in ("", "en"):
        try:
            _mod = __import__(f"src.utils.i18n_data.learn_{lang}",
                              fromlist=["LEARN_TEXT"])
            _data = dict(getattr(_mod, "LEARN_TEXT", {}) or {})
        except Exception:
            _data = {}
    _LEARN_TRANSLATIONS[lang] = _data
    return _data


_TOPIC_TEXT_FIELDS = ("title", "body", "tip", "note", "warning", "diagram")


def get_learn_categories(lang: str = "en") -> list:
    """LEARN_CATEGORIES in `lang`, falling back field by field to English.

    Field by field, not topic by topic: a half-finished translation should
    show its finished sentences and the English original for the rest, not
    drop a whole topic back to English because one tip is missing.

    Returns a fresh structure every call. The UI mutates what it is handed
    (bookmarks, expanded state), and handing out the module-level list would
    let one language's edits leak into another's.
    """
    _cats = LEARN_CATEGORIES + _generated_categories(lang)
    _tx = _load_learn_translations(lang)
    if not _tx:
        return [dict(_c, topics=[dict(_t) for _t in _c.get("topics", [])])
                for _c in _cats]

    try:
        from src.utils.data_files import load_learn_table_translations
        _cells = load_learn_table_translations().get(lang, {})
    except Exception:
        _cells = {}

    _out = []
    for _cat in _cats:
        _cid = _cat.get("id", "")
        _new = dict(_cat)
        for _f in ("title", "desc"):
            _v = _tx.get(f"{_cid}.{_f}")
            if _v:
                _new[_f] = _v
        _topics = []
        for _i, _topic in enumerate(_cat.get("topics", [])):
            _nt = dict(_topic)
            _prefix = f"{_cid}.topic{_i}"
            for _f in _TOPIC_TEXT_FIELDS:
                _v = _tx.get(f"{_prefix}.{_f}")
                if _v and _f in _nt:
                    _nt[_f] = _v
                elif _v and _f == "title":
                    _nt[_f] = _v
            # Tables. This looked for lists of rows, and every table in the
            # curriculum is a {headers, rows} -- so none of the fourteen had
            # ever been shown in any language but English.
            _tbl = _nt.get("table")
            if isinstance(_tbl, dict) and not _cat.get("generated"):
                _nt["table"] = {
                    "headers": [_cells.get(_x, _x)
                                for _x in _tbl.get("headers", [])],
                    "rows": [[_cells.get(str(_x), _x) for _x in _row]
                             for _row in _tbl.get("rows", [])]}
            _topics.append(_nt)
        _new["topics"] = _topics
        _out.append(_new)
    return _out


def _fold(text: str) -> str:
    """No case, no accents, no dotless i: for comparing titles."""
    import unicodedata
    text = text.replace("\u0131", "i").replace("\u0130", "i")
    return "".join(c for c in unicodedata.normalize("NFKD", text)
                   if not unicodedata.combining(c)).casefold()


def local_topic_title(title: str, lang: str = "en") -> str:
    """The title this topic has in `lang`, whatever language `title` is in.

    B304. Topics are named by title everywhere: the book icon beside a
    package, Learn about on a launcher card, a bookmark. The first two carry
    the ENGLISH title, and the page looked for it among the titles it was
    showing -- so in every other language those links switched to the Learn
    page and stopped there. A bookmark made in one language was lost in the
    next, and so were the Turkish ones when their letters were restored.
    """
    def _places(code):
        return [t.get("title", "") for c in get_learn_categories(code)
                for t in c.get("topics", [])]

    shown = _places(lang)
    if title in shown:
        return title
    from src.utils.i18n import TRANSLATIONS
    want = _fold(title)
    for code in ["en", lang, *TRANSLATIONS]:
        for place, other in enumerate(_places(code)):
            if _fold(other) == want and place < len(shown):
                return shown[place]
    return title


def _generated_categories(lang: str = "en") -> list:
    """Categories built from data rather than written out (F226).

    Currently one: the Package Reference, assembled from PACKAGE_CATALOG so
    that the 525 packages VenvStudio offers all have somewhere to go. Kept
    out of LEARN_CATEGORIES on purpose -- that list is the curriculum, and
    appending 39 generated topics to it would make every test and every
    translation count treat generated rows as written content.

    Its text is translated where it is kept: the descriptions in
    catalog_i18n.json, the sentences around them in i18n_data.
    """
    try:
        from src.gui.package_reference import build_category
        _cat = build_category(lang)
    except Exception:
        return []

    _tx = _load_learn_translations(lang)
    for _f in ("title", "desc"):
        _v = _tx.get(f"{_cat['id']}.{_f}")
        if _v:
            _cat[_f] = _v
    return [_cat]


def learn_translation_coverage(lang: str) -> tuple:
    """(translated, total) text fields, for the tests and the TODO.

    A number worth having: "Turkish is done" is a claim, and this is the
    thing that checks it.
    """
    _tx = _load_learn_translations(lang)
    _done = _total = 0
    for _cat in LEARN_CATEGORIES:
        _cid = _cat.get("id", "")
        for _f in ("title", "desc"):
            _total += 1
            _done += 1 if _tx.get(f"{_cid}.{_f}") else 0
        for _i, _topic in enumerate(_cat.get("topics", [])):
            for _f in _TOPIC_TEXT_FIELDS:
                if _f == "diagram" or _f not in _topic:
                    continue
                _total += 1
                _done += 1 if _tx.get(f"{_cid}.topic{_i}.{_f}") else 0
    return _done, _total


# ═══════════════════════════════════════════════════════════════════════════
# Topics added in v1.6.122
# ═══════════════════════════════════════════════════════════════════════════
#
# Four categories were thin enough to look unfinished next to the others --
# ai_concepts had six topics, async_concurrency and web_scraping three each,
# data_engineering four, against a median of eight. A category a reader opens
# and exhausts in two minutes reads as a stub, whatever is in it.
#
# APPENDED, not merged into the literals above, for one reason that matters:
# the translation keys are positional (`<cat>.topic<N>.body`). Inserting a
# topic in the middle would silently re-point every key after it, and the
# Turkish overlay would start captioning the wrong topics -- the kind of
# fault that renders perfectly and is wrong everywhere. Appending leaves
# every existing index exactly where it was.

_EXTRA_TOPICS = {

"ai_concepts": [
    {
        "title": "Overfitting — When a Model Memorises",
        "body": (
            "A model that scores 99% on its training data and 70% on new data has not "
            "learned the pattern — it has **memorised the examples**. That gap is "
            "overfitting, and it is the single most common way a promising model turns "
            "out to be worthless.\n\n"
            "The three cures, in the order worth trying them:\n"
            "1. **More data** — almost always the strongest, and almost always the hardest\n"
            "2. **A simpler model** — fewer parameters have less room to memorise\n"
            "3. **Regularisation** — penalise complexity (L1/L2), drop units (dropout), "
            "or stop early"
        ),
        "tip": (
            "Watch the two curves, not the final number. Training loss falling while "
            "validation loss rises is overfitting happening in front of you — that "
            "crossing point is where early stopping belongs."
        ),
        "snippet": (
            "from sklearn.model_selection import learning_curve\n"
            "import numpy as np\n\n"
            "sizes, train, val = learning_curve(\n"
            "    model, X, y, cv=5, scoring=\"accuracy\",\n"
            "    train_sizes=np.linspace(0.1, 1.0, 10))\n\n"
            "print(\"train:\", train.mean(axis=1).round(3))\n"
            "print(\"valid:\", val.mean(axis=1).round(3))\n"
            "# a widening gap = overfitting\n"
            "# both low and close = underfitting"
        ),
        "links": [
            ("\U0001f4d6 scikit-learn", "https://scikit-learn.org/stable/modules/learning_curve.html"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=overfitting+explained"),
        ],
        "packages": ["scikit-learn"],
    },
    {
        "title": "Metrics — Why Accuracy Lies",
        "body": (
            "Take a dataset where 1% of transactions are fraud. A model that answers "
            "\"not fraud\" every single time scores **99% accuracy** and catches nothing. "
            "Accuracy is the wrong question whenever the classes are unbalanced — which "
            "is most of the interesting ones.\n\n"
            "• **Precision** — of what I flagged, how much was right? (cost of a false alarm)\n"
            "• **Recall** — of what was there, how much did I find? (cost of a miss)\n"
            "• **F1** — their harmonic mean, when both matter\n"
            "• **ROC-AUC** — ranking quality across every threshold"
        ),
        "tip": (
            "Decide which mistake is worse BEFORE you pick a metric. Missing a tumour and "
            "flagging a healthy patient are not the same error, and no single number "
            "knows that."
        ),
        "snippet": (
            "from sklearn.metrics import classification_report, confusion_matrix\n\n"
            "y_pred = model.predict(X_test)\n"
            "print(confusion_matrix(y_test, y_pred))\n"
            "print(classification_report(y_test, y_pred, digits=3))\n\n"
            "# shift the threshold when recall matters more\n"
            "proba = model.predict_proba(X_test)[:, 1]\n"
            "y_pred = (proba > 0.30).astype(int)"
        ),
        "links": [
            ("\U0001f4d6 scikit-learn", "https://scikit-learn.org/stable/modules/model_evaluation.html"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=precision+recall+f1+explained"),
        ],
        "packages": ["scikit-learn"],
    },
    {
        "title": "Embeddings — Meaning as Coordinates",
        "body": (
            "An **embedding** is a list of numbers that stands for a piece of text, an "
            "image or a user. The useful property is that *closeness in that space means "
            "closeness in meaning*: \"dog\" and \"puppy\" land near each other, \"dog\" and "
            "\"tax return\" do not.\n\n"
            "Everything built on top follows from that one property — semantic search, "
            "recommendations, clustering, deduplication, and the retrieval half of RAG."
        ),
        "tip": (
            "Compare with **cosine similarity**, not Euclidean distance. Embedding models "
            "care about direction, and two vectors can point the same way at very "
            "different lengths."
        ),
        "snippet": (
            "from sentence_transformers import SentenceTransformer\n"
            "import numpy as np\n\n"
            "m = SentenceTransformer(\"all-MiniLM-L6-v2\")\n"
            "v = m.encode([\"a small dog\", \"a puppy\", \"a tax return\"])\n\n"
            "def cos(a, b):\n"
            "    return a @ b / (np.linalg.norm(a) * np.linalg.norm(b))\n\n"
            "print(round(cos(v[0], v[1]), 3))   # high\n"
            "print(round(cos(v[0], v[2]), 3))   # low"
        ),
        "links": [
            ("\U0001f310 SBERT", "https://www.sbert.net"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=text+embeddings+explained"),
        ],
        "packages": ["sentence-transformers"],
    },
    {
        "title": "Prompting, RAG or Fine-tuning — Which One",
        "body": (
            "Three ways to make a general model do your job, and they are usually tried "
            "in the wrong order. Start at the top and stop as soon as it works:\n\n"
            "1. **Prompting** — minutes, free, no infrastructure. Often enough.\n"
            "2. **RAG** — the model cannot know your documents, so hand them to it at "
            "question time. Fixes *missing knowledge*.\n"
            "3. **Fine-tuning** — changes the weights. Fixes *format, tone and behaviour*, "
            "and costs a dataset, a GPU and a retrain every time the data moves."
        ),
        "tip": (
            "The common mistake is fine-tuning to teach facts. Facts move; weights do not. "
            "Fine-tune for how to answer, retrieve for what to answer with."
        ),
        "snippet": (
            "# 1. prompting\n"
            "msg = [{\"role\": \"system\", \"content\": \"Answer in one sentence.\"},\n"
            "       {\"role\": \"user\", \"content\": question}]\n\n"
            "# 2. RAG -- the same call, with context fetched first\n"
            "docs = store.search(question, k=4)\n"
            "ctx = \"\\n\\n\".join(d.text for d in docs)\n"
            "msg = [{\"role\": \"system\",\n"
            "        \"content\": f\"Answer ONLY from:\\n{ctx}\"},\n"
            "       {\"role\": \"user\", \"content\": question}]\n\n"
            "# 3. fine-tuning -- a dataset, not a prompt\n"
            "# {\"messages\": [...]} x thousands, then a training run"
        ),
        "links": [
            ("\U0001f4d6 LangChain RAG", "https://python.langchain.com/docs/tutorials/rag/"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=rag+vs+fine+tuning"),
        ],
        "packages": ["langchain"],
    },
    {
        "title": "Diffusion Models — How Image Generation Works",
        "body": (
            "A diffusion model is trained to do one small thing well: **take a slightly "
            "noisy image and make it slightly less noisy**. Training adds noise to real "
            "images in steps and teaches the network to undo one step.\n\n"
            "Generation then starts from pure noise and runs that same step twenty to "
            "fifty times. There is no \"draw a cat\" operation anywhere in it — the text "
            "prompt simply steers which direction each denoising step takes. Stable "
            "Diffusion, Midjourney and DALL-E are all this idea."
        ),
        "tip": (
            "Fewer steps is faster and blurrier; more steps hits diminishing returns "
            "around 30-50 for most samplers. The seed fixes the starting noise, which is "
            "why the same seed and prompt reproduce the same picture."
        ),
        "snippet": (
            "from diffusers import StableDiffusionPipeline\n"
            "import torch\n\n"
            "pipe = StableDiffusionPipeline.from_pretrained(\n"
            "    \"stabilityai/stable-diffusion-2-1\",\n"
            "    torch_dtype=torch.float16).to(\"cuda\")\n\n"
            "g = torch.Generator(\"cuda\").manual_seed(42)\n"
            "img = pipe(\"a lighthouse in fog, oil painting\",\n"
            "           num_inference_steps=30,\n"
            "           generator=g).images[0]\n"
            "img.save(\"out.png\")"
        ),
        "links": [
            ("\U0001f4d6 Diffusers", "https://huggingface.co/docs/diffusers/index"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=diffusion+models+explained"),
        ],
        "packages": ["diffusers", "torch"],
    },
    {
        "title": "Reinforcement Learning & RLHF",
        "body": (
            "Reinforcement learning has no labelled answers. An **agent** acts in an "
            "**environment**, receives a **reward**, and adjusts so that future actions "
            "earn more of it. That is how game engines, robot controllers and trading "
            "agents are trained.\n\n"
            "**RLHF** is the version that shaped the assistants you use. Humans rank model "
            "answers, a reward model learns to predict those rankings, and the language "
            "model is then tuned to score well against it — which is how \"helpful\" gets "
            "turned into a number a machine can optimise."
        ),
        "tip": (
            "Reward is the whole specification. An agent will find the cheapest thing that "
            "scores well, which is rarely what you meant — reward a cleaning robot for "
            "dirt collected and it will tip the bin over and sweep it up again."
        ),
        "snippet": (
            "import gymnasium as gym\n\n"
            "env = gym.make(\"CartPole-v1\")\n"
            "obs, info = env.reset(seed=0)\n\n"
            "total = 0.0\n"
            "for _ in range(500):\n"
            "    action = env.action_space.sample()   # a real agent decides here\n"
            "    obs, reward, done, truncated, info = env.step(action)\n"
            "    total += reward\n"
            "    if done or truncated:\n"
            "        break\n"
            "print(\"return:\", total)"
        ),
        "links": [
            ("\U0001f4d6 Gymnasium", "https://gymnasium.farama.org"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=reinforcement+learning+rlhf+explained"),
        ],
        "packages": ["gymnasium"],
    },
],

}

_EXTRA_TOPICS["async_concurrency"] = [
    {
        "title": "Running Coroutines Together — gather & TaskGroup",
        "body": (
            "Writing `await` three times in a row runs three things **in sequence**. "
            "That is the commonest async mistake: all the machinery is there and none "
            "of the benefit, because nothing overlaps.\n\n"
            "`asyncio.gather()` starts them all and waits for the lot. "
            "`asyncio.TaskGroup` (3.11+) does the same with one important difference: if "
            "one task raises, the rest are cancelled and the error reaches you, instead "
            "of being swallowed while its siblings carry on."
        ),
        "tip": (
            "Prefer TaskGroup on 3.11 and newer. gather(..., return_exceptions=True) "
            "hands you exceptions as RESULTS, which is useful exactly once and a silent "
            "bug every other time."
        ),
        "snippet": (
            "import asyncio\n\n"
            "async def work(n):\n"
            "    await asyncio.sleep(1)\n"
            "    return n * 2\n\n"
            "async def main():\n"
            "    # sequential: 3 seconds\n"
            "    a = [await work(i) for i in range(3)]\n\n"
            "    # concurrent: 1 second\n"
            "    b = await asyncio.gather(*(work(i) for i in range(3)))\n\n"
            "    # 3.11+: one failure cancels the rest\n"
            "    async with asyncio.TaskGroup() as tg:\n"
            "        t = [tg.create_task(work(i)) for i in range(3)]\n"
            "    c = [x.result() for x in t]\n"
            "    return a, b, c\n\n"
            "asyncio.run(main())"
        ),
        "links": [
            ("\U0001f4d6 asyncio", "https://docs.python.org/3/library/asyncio-task.html"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=asyncio+gather+taskgroup"),
        ],
    },
    {
        "title": "Threads, Processes or Async — Choosing",
        "body": (
            "Three tools, one question: **what is the program waiting for?**\n\n"
            "• **Waiting on the network or disk** → async. Thousands of waits, one thread, "
            "no locks.\n"
            "• **Waiting on the CPU** → processes. The GIL lets only one thread run Python "
            "bytecode at a time, so threads buy nothing here.\n"
            "• **Blocking library with no async version** → threads. A thread can sit in "
            "a C call that would otherwise freeze the event loop."
        ),
        "tip": (
            "Measure before choosing. If the profile says the time goes to `recv` you want "
            "async; if it says it goes to your own loops you want multiprocessing, and no "
            "amount of async will help."
        ),
        "snippet": (
            "import asyncio, time\n"
            "from concurrent.futures import ProcessPoolExecutor\n\n"
            "def crunch(n):           # CPU-bound\n"
            "    return sum(i * i for i in range(n))\n\n"
            "async def main():\n"
            "    loop = asyncio.get_running_loop()\n"
            "    with ProcessPoolExecutor() as pool:\n"
            "        out = await asyncio.gather(*[\n"
            "            loop.run_in_executor(pool, crunch, 5_000_000)\n"
            "            for _ in range(4)])\n"
            "    return out\n\n"
            "asyncio.run(main())"
        ),
        "links": [
            ("\U0001f4d6 concurrent.futures", "https://docs.python.org/3/library/concurrent.futures.html"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=python+threads+vs+processes+vs+async"),
        ],
    },
    {
        "title": "Blocking Calls — asyncio.to_thread",
        "body": (
            "One `time.sleep(5)` or `requests.get()` inside a coroutine stops the **entire "
            "event loop** for its duration. Every other task freezes, including the ones "
            "that were only waiting on a socket. This is the failure that makes people "
            "conclude async \"does not work\".\n\n"
            "`asyncio.to_thread()` hands the blocking call to a worker thread and awaits "
            "it, so the loop keeps turning."
        ),
        "tip": (
            "Run with `PYTHONASYNCIODEBUG=1` during development: asyncio then logs any "
            "callback that held the loop too long, and the line it names is the blocking "
            "call you did not know about."
        ),
        "snippet": (
            "import asyncio, time, requests\n\n"
            "def slow():                       # blocking, no async version\n"
            "    return requests.get(\"https://example.com\").status_code\n\n"
            "async def bad():\n"
            "    return slow()                 # freezes the whole loop\n\n"
            "async def good():\n"
            "    return await asyncio.to_thread(slow)\n\n"
            "async def main():\n"
            "    t0 = time.perf_counter()\n"
            "    await asyncio.gather(good(), good(), good())\n"
            "    print(round(time.perf_counter() - t0, 2), \"s\")\n\n"
            "asyncio.run(main())"
        ),
        "links": [
            ("\U0001f4d6 to_thread", "https://docs.python.org/3/library/asyncio-task.html#asyncio.to_thread"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=asyncio+blocking+call+to_thread"),
        ],
    },
    {
        "title": "Timeouts & Cancellation",
        "body": (
            "A network call with no timeout is a hang waiting to happen — the default in "
            "most clients is to wait forever. `asyncio.timeout()` (3.11+) wraps any block "
            "and cancels what is inside it when the clock runs out.\n\n"
            "Cancellation in asyncio is **an exception**, not a kill: the task gets "
            "`CancelledError` at its next await and can clean up. Which also means a "
            "`try/except Exception` that swallows everything will swallow a cancellation "
            "and leave a task that refuses to die."
        ),
        "tip": (
            "Never catch CancelledError to ignore it. Catch it to close a file or a "
            "connection, then re-raise — CancelledError inherits from BaseException "
            "in 3.8+ precisely so that a blanket `except Exception` misses it."
        ),
        "snippet": (
            "import asyncio\n\n"
            "async def slow():\n"
            "    try:\n"
            "        await asyncio.sleep(10)\n"
            "    except asyncio.CancelledError:\n"
            "        print(\"cleaning up\")\n"
            "        raise                      # always re-raise\n\n"
            "async def main():\n"
            "    try:\n"
            "        async with asyncio.timeout(1.0):\n"
            "            await slow()\n"
            "    except TimeoutError:\n"
            "        print(\"gave up after 1s\")\n\n"
            "asyncio.run(main())"
        ),
        "links": [
            ("\U0001f4d6 asyncio.timeout", "https://docs.python.org/3/library/asyncio-task.html#asyncio.timeout"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=asyncio+timeout+cancellation"),
        ],
    },
    {
        "title": "Async Context Managers & Iterators",
        "body": (
            "`with` and `for` have async twins, and they exist because setup and teardown "
            "can themselves wait. `async with` runs `__aenter__`/`__aexit__` as "
            "coroutines — which is how an HTTP client closes its connection pool without "
            "blocking. `async for` pulls items as they arrive rather than building the "
            "whole list first, which is what makes streaming a large response possible "
            "at all."
        ),
        "tip": (
            "An async generator is just a function with both `async def` and `yield`. "
            "Reach for one whenever results trickle in — paginated APIs, server-sent "
            "events, a tailed log file."
        ),
        "snippet": (
            "import asyncio, httpx\n\n"
            "async def pages(url):              # async generator\n"
            "    async with httpx.AsyncClient() as client:\n"
            "        while url:\n"
            "            r = await client.get(url)\n"
            "            data = r.json()\n"
            "            for item in data[\"items\"]:\n"
            "                yield item\n"
            "            url = data.get(\"next\")\n\n"
            "async def main():\n"
            "    async for item in pages(\"https://api.example.com/items\"):\n"
            "        print(item[\"id\"])\n\n"
            "asyncio.run(main())"
        ),
        "links": [
            ("\U0001f4d6 async for / with", "https://docs.python.org/3/reference/compound_stmts.html#the-async-for-statement"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=python+async+generator+context+manager"),
        ],
        "packages": ["httpx"],
    },
    {
        "title": "Structured Concurrency — anyio & Trio",
        "body": (
            "Structured concurrency is one rule: **a task cannot outlive the block that "
            "started it.** No orphans running after the function returned, no errors "
            "disappearing into a task nobody awaited.\n\n"
            "Trio built the idea; asyncio borrowed it as TaskGroup in 3.11. **anyio** sits "
            "on top of both, so a library written against anyio runs on either backend — "
            "which is why FastAPI and HTTPX use it rather than picking a side."
        ),
        "tip": (
            "If you are writing a LIBRARY, target anyio: your users choose the event loop, "
            "not you. For an application, asyncio's own TaskGroup is one less dependency."
        ),
        "snippet": (
            "import anyio\n\n"
            "async def worker(n):\n"
            "    await anyio.sleep(n)\n"
            "    print(\"done\", n)\n\n"
            "async def main():\n"
            "    # the block does not exit until every task has finished\n"
            "    async with anyio.create_task_group() as tg:\n"
            "        for n in (1, 2, 3):\n"
            "            tg.start_soon(worker, n)\n"
            "    print(\"all finished\")\n\n"
            "anyio.run(main)"
        ),
        "links": [
            ("\U0001f4d6 anyio", "https://anyio.readthedocs.io"),
            ("\U0001f310 Trio", "https://trio.readthedocs.io"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=structured+concurrency+python+trio+anyio"),
        ],
        "packages": ["anyio"],
    },
]

_EXTRA_TOPICS["web_scraping"] = [
    {
        "title": "Scrape Politely — robots.txt, Rate Limits, Identity",
        "body": (
            "Before the first request: read `/robots.txt`, read the terms, and check "
            "whether an API exists. Most sites that are worth scraping have one, and it "
            "is faster, stable and permitted.\n\n"
            "Then behave like a guest. Identify yourself in the User-Agent with a way to "
            "be contacted, leave a delay between requests, and back off when you see 429 "
            "or 503. A scraper that hammers a small site is a denial of service whatever "
            "it was written for."
        ),
        "tip": (
            "Cache everything you fetch during development. You will run the parser fifty "
            "times while getting the selectors right, and there is no reason for the site "
            "to serve the same page fifty times."
        ),
        "snippet": (
            "import time, urllib.robotparser as rp\n"
            "import requests\n\n"
            "r = rp.RobotFileParser()\n"
            "r.set_url(\"https://example.com/robots.txt\")\n"
            "r.read()\n\n"
            "UA = \"my-research-bot/1.0 (+mailto:me@example.com)\"\n"
            "url = \"https://example.com/products\"\n\n"
            "if r.can_fetch(UA, url):\n"
            "    resp = requests.get(url, headers={\"User-Agent\": UA}, timeout=20)\n"
            "    time.sleep(r.crawl_delay(UA) or 1.0)\n"
            "else:\n"
            "    print(\"disallowed by robots.txt\")"
        ),
        "links": [
            ("\U0001f4d6 robots.txt", "https://developers.google.com/search/docs/crawling-indexing/robots/intro"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=ethical+web+scraping+robots+txt"),
        ],
        "packages": ["requests"],
    },
    {
        "title": "Find the JSON Behind the Page",
        "body": (
            "Before writing a single selector, open the browser's Network tab and filter "
            "to **Fetch/XHR**. Modern pages fetch their data as JSON and draw it with "
            "JavaScript — and that JSON endpoint is usually callable directly.\n\n"
            "When it is, the whole problem changes: no HTML parsing, no browser "
            "automation, clean typed fields, and a response that does not break the next "
            "time somebody renames a CSS class. Always look for this first."
        ),
        "tip": (
            "Right-click the request in the Network tab and choose Copy as cURL, then "
            "translate it to Python. That carries the headers and cookies the endpoint "
            "actually requires, instead of guessing them."
        ),
        "snippet": (
            "import requests\n\n"
            "# found in the Network tab, not in the HTML\n"
            "api = \"https://example.com/api/v2/products\"\n"
            "params = {\"page\": 1, \"per_page\": 100}\n"
            "headers = {\"Accept\": \"application/json\",\n"
            "           \"User-Agent\": \"my-bot/1.0\"}\n\n"
            "rows = []\n"
            "while True:\n"
            "    d = requests.get(api, params=params,\n"
            "                     headers=headers, timeout=20).json()\n"
            "    rows += d[\"items\"]\n"
            "    if not d.get(\"has_more\"):\n"
            "        break\n"
            "    params[\"page\"] += 1\n"
            "print(len(rows), \"rows, no HTML parsed\")"
        ),
        "links": [
            ("\U0001f4d6 DevTools Network", "https://developer.chrome.com/docs/devtools/network"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=find+hidden+api+web+scraping"),
        ],
        "packages": ["requests"],
    },
    {
        "title": "selectolax & lxml — When BeautifulSoup Is the Bottleneck",
        "body": (
            "BeautifulSoup is the friendliest HTML parser and the slowest. On one page "
            "that does not matter; on fifty thousand it is the whole runtime.\n\n"
            "`lxml` is a C library with full XPath support. `selectolax` wraps a browser's "
            "own parser and is faster again for plain CSS selection. Both read the same "
            "messy real-world HTML — the difference is the API, and in selectolax's case, "
            "that there is less of one."
        ),
        "tip": (
            "Profile before switching. If the time goes to the network, a faster parser "
            "changes nothing and you have swapped a comfortable API for an awkward one."
        ),
        "snippet": (
            "from selectolax.parser import HTMLParser\n\n"
            "tree = HTMLParser(html)\n"
            "for card in tree.css(\"div.product\"):\n"
            "    name = card.css_first(\"h3\").text(strip=True)\n"
            "    price = card.css_first(\".price\").text(strip=True)\n"
            "    print(name, price)\n\n"
            "# lxml, when you need XPath\n"
            "from lxml import html as lh\n"
            "doc = lh.fromstring(html)\n"
            "print(doc.xpath('//div[@class=\"product\"]/h3/text()'))"
        ),
        "links": [
            ("\U0001f4d6 selectolax", "https://selectolax.readthedocs.io"),
            ("\U0001f4d6 lxml", "https://lxml.de"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=selectolax+lxml+fast+html+parsing"),
        ],
        "packages": ["selectolax", "lxml"],
    },
    {
        "title": "Sessions, Cookies & Pagination",
        "body": (
            "A fresh connection per request is slow and often logged out. A `Session` "
            "keeps the TCP connection alive and carries cookies, so a login survives into "
            "the next call — which is most of what \"it works in the browser but not in "
            "my script\" turns out to mean.\n\n"
            "Pagination comes in three shapes: a page number, an offset, or a cursor in "
            "the response. Only the cursor is safe while the data changes under you; the "
            "other two can skip or repeat rows when something is inserted mid-crawl."
        ),
        "tip": (
            "Stop on the data, not on a guessed page count: loop until the page returns "
            "no rows. A hard-coded `range(1, 50)` breaks the day a 51st page appears, and "
            "silently."
        ),
        "snippet": (
            "import requests\n"
            "from requests.adapters import HTTPAdapter, Retry\n\n"
            "s = requests.Session()\n"
            "s.headers[\"User-Agent\"] = \"my-bot/1.0\"\n"
            "s.mount(\"https://\", HTTPAdapter(max_retries=Retry(\n"
            "    total=5, backoff_factor=1.0,\n"
            "    status_forcelist=[429, 500, 502, 503, 504])))\n\n"
            "s.post(\"https://example.com/login\",\n"
            "       data={\"user\": \"x\", \"pass\": \"y\"}, timeout=20)\n\n"
            "page = 1\n"
            "while True:\n"
            "    rows = s.get(\"https://example.com/data\",\n"
            "                 params={\"page\": page}, timeout=20).json()\n"
            "    if not rows:\n"
            "        break\n"
            "    page += 1"
        ),
        "links": [
            ("\U0001f4d6 requests Session", "https://requests.readthedocs.io/en/latest/user/advanced/"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=requests+session+retry+pagination"),
        ],
        "packages": ["requests"],
    },
    {
        "title": "Where the Scraped Data Should Land",
        "body": (
            "Appending rows to a CSV as you go loses everything if the run dies at 90%, "
            "and gives you no way to resume. Two better habits:\n\n"
            "• **SQLite** while crawling — write each row as it arrives, with the source "
            "URL as a unique key. A re-run then skips what it already has instead of "
            "fetching it again.\n"
            "• **Parquet** for the finished dataset — typed columns, a fraction of the "
            "size, and it loads in seconds rather than minutes."
        ),
        "tip": (
            "Keep the raw HTML of anything expensive to fetch. Selectors are wrong on the "
            "first attempt about half the time, and re-parsing a local file costs nothing "
            "while re-crawling costs an afternoon."
        ),
        "snippet": (
            "import sqlite3, pandas as pd\n\n"
            "db = sqlite3.connect(\"scrape.db\")\n"
            "db.execute(\"\"\"CREATE TABLE IF NOT EXISTS pages (\n"
            "  url TEXT PRIMARY KEY, title TEXT, price REAL)\"\"\")\n\n"
            "# INSERT OR IGNORE makes the crawl resumable\n"
            "db.execute(\"INSERT OR IGNORE INTO pages VALUES (?,?,?)\",\n"
            "           (url, title, price))\n"
            "db.commit()\n\n"
            "# once finished, hand it to pandas\n"
            "df = pd.read_sql(\"SELECT * FROM pages\", db)\n"
            "df.to_parquet(\"pages.parquet\", index=False)"
        ),
        "links": [
            ("\U0001f4d6 sqlite3", "https://docs.python.org/3/library/sqlite3.html"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=store+scraped+data+sqlite+parquet"),
        ],
        "packages": ["pandas", "pyarrow"],
    },
    {
        "title": "Blocked — What Helps, and When to Stop",
        "body": (
            "Most blocks are not clever defences; they are a missing header, a request "
            "rate no human could produce, or a session that never keeps a cookie. Fix "
            "those three and the majority of 403s go away.\n\n"
            "But a CAPTCHA, a login wall or a terms-of-service clause is an answer, not "
            "an obstacle. Working around those moves the question from technical to "
            "legal, and the right next step is to ask for an API key or permission — "
            "which is often granted, and always cheaper than the alternative."
        ),
        "tip": (
            "Read the response body on a 403 before changing anything. It frequently "
            "names the reason — rate limit, missing header, region — and saves a day of "
            "guessing at proxies you did not need."
        ),
        "snippet": (
            "import time, random, requests\n\n"
            "def polite_get(s, url, tries=4):\n"
            "    for i in range(tries):\n"
            "        r = s.get(url, timeout=20)\n"
            "        if r.status_code == 200:\n"
            "            return r\n"
            "        if r.status_code in (429, 503):\n"
            "            wait = float(r.headers.get(\"Retry-After\", 2 ** i))\n"
            "            time.sleep(wait + random.random())\n"
            "            continue\n"
            "        print(r.status_code, r.text[:200])   # read the reason\n"
            "        break\n"
            "    return None"
        ),
        "links": [
            ("\U0001f4d6 HTTP 429", "https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/429"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=web+scraping+429+blocked+retry+after"),
        ],
        "packages": ["requests"],
    },
]

_EXTRA_TOPICS["data_engineering"] = [
    {
        "title": "Idempotent Loads — Running It Twice Must Be Safe",
        "body": (
            "Pipelines fail halfway. The network drops, the pod is evicted, somebody "
            "re-runs yesterday's job to fill a gap. A load that appends blindly turns "
            "every one of those into duplicated rows that nobody notices until a total "
            "is wrong.\n\n"
            "**Idempotent** means running it twice leaves the same result as running it "
            "once. The usual shapes: delete-and-reload the partition you are writing, or "
            "upsert on a natural key. Both let you re-run without thinking."
        ),
        "tip": (
            "Give every row the time it was loaded and the run that loaded it. When a "
            "number looks wrong six months later, that column is the difference between "
            "an answer in minutes and an archaeology project."
        ),
        "snippet": (
            "import duckdb\n\n"
            "con = duckdb.connect(\"warehouse.db\")\n"
            "con.execute(\"\"\"CREATE TABLE IF NOT EXISTS sales (\n"
            "  day DATE, region TEXT, amount DOUBLE,\n"
            "  loaded_at TIMESTAMP, run_id TEXT)\"\"\")\n\n"
            "# replace the partition instead of appending to it\n"
            "con.execute(\"DELETE FROM sales WHERE day = ?\", [day])\n"
            "con.execute(\"\"\"INSERT INTO sales\n"
            "  SELECT *, now(), ? FROM read_parquet(?)\"\"\",\n"
            "  [run_id, f\"raw/sales/{day}.parquet\"])"
        ),
        "links": [
            ("\U0001f4d6 DuckDB", "https://duckdb.org/docs/"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=idempotent+data+pipeline+upsert"),
        ],
        "packages": ["duckdb"],
    },
    {
        "title": "Validate at the Door — Pandera & Great Expectations",
        "body": (
            "Bad data does not announce itself. A column silently becomes text, a price "
            "arrives negative, a join quietly drops a third of the rows — and the "
            "pipeline reports success, because nothing raised.\n\n"
            "A schema check at the entrance turns that into a loud failure at the right "
            "moment. **Pandera** writes the contract in Python next to the code; **Great "
            "Expectations** is a heavier suite with profiling and a report for people who "
            "do not read Python."
        ),
        "tip": (
            "Check the things that are true about your BUSINESS, not just the types: a "
            "date in the future, a negative quantity, a 40% drop in row count against "
            "yesterday. Those catch the faults that a type check never will."
        ),
        "snippet": (
            "import pandera.pandas as pa\n"
            "from pandera.typing import Series\n\n"
            "class Sales(pa.DataFrameModel):\n"
            "    day: Series[pa.DateTime]\n"
            "    region: Series[str] = pa.Field(isin=[\"EU\", \"US\", \"APAC\"])\n"
            "    amount: Series[float] = pa.Field(ge=0)\n\n"
            "    class Config:\n"
            "        strict = True          # no unexpected columns\n\n"
            "df = Sales.validate(df)        # raises with the offending rows"
        ),
        "links": [
            ("\U0001f4d6 Pandera", "https://pandera.readthedocs.io"),
            ("\U0001f310 Great Expectations", "https://greatexpectations.io"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=pandera+data+validation+python"),
        ],
        "packages": ["pandera"],
    },
    {
        "title": "Partitioning — How the Files Are Laid Out",
        "body": (
            "One enormous Parquet file means every query reads all of it. Split by the "
            "column people filter on — nearly always a date — and the engine skips whole "
            "directories without opening them.\n\n"
            "The trap at the other end is too many tiny files: thousands of 2 KB parts "
            "cost more in listing and opening than they save in skipping. Aim for parts "
            "in the low hundreds of megabytes."
        ),
        "tip": (
            "Partition by what the WHERE clause says, not by what is convenient to write. "
            "Partitioning by customer id when every query filters on date gives you all "
            "of the small-file cost and none of the skipping."
        ),
        "snippet": (
            "import polars as pl\n\n"
            "df.write_parquet(\n"
            "    \"warehouse/sales\",\n"
            "    use_pyarrow=True,\n"
            "    pyarrow_options={\"partition_cols\": [\"year\", \"month\"]})\n\n"
            "# warehouse/sales/year=2026/month=11/part-0.parquet\n\n"
            "# the scan now reads one month, not the whole table\n"
            "out = (pl.scan_parquet(\"warehouse/sales/**/*.parquet\",\n"
            "                       hive_partitioning=True)\n"
            "         .filter((pl.col(\"year\") == 2026) &\n"
            "                 (pl.col(\"month\") == 11))\n"
            "         .group_by(\"region\")\n"
            "         .agg(pl.col(\"amount\").sum())\n"
            "         .collect())"
        ),
        "links": [
            ("\U0001f4d6 Hive partitioning", "https://duckdb.org/docs/stable/data/partitioning/hive_partitioning"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=parquet+partitioning+small+files+problem"),
        ],
        "packages": ["polars", "pyarrow"],
    },
    {
        "title": "SQLAlchemy — Talking to the Database",
        "body": (
            "`pandas.read_sql` is fine until you need a connection pool, a transaction, or "
            "the same code against both SQLite and PostgreSQL. SQLAlchemy is the layer "
            "underneath nearly every Python tool that touches a database.\n\n"
            "Two halves: **Core**, which builds SQL and manages connections, and the "
            "**ORM**, which maps rows to objects. Data work usually wants Core — you are "
            "moving sets of rows, not editing one customer at a time."
        ),
        "tip": (
            "Never build SQL with f-strings. Bound parameters are not only how injection "
            "is prevented, they also let the database reuse its query plan instead of "
            "parsing a new statement every call."
        ),
        "snippet": (
            "from sqlalchemy import create_engine, text\n"
            "import pandas as pd\n\n"
            "eng = create_engine(\"postgresql+psycopg://user:pw@host/db\",\n"
            "                    pool_size=5, pool_pre_ping=True)\n\n"
            "with eng.begin() as con:                  # one transaction\n"
            "    df = pd.read_sql(\n"
            "        text(\"SELECT * FROM sales WHERE day >= :d\"),\n"
            "        con, params={\"d\": \"2026-01-01\"})\n\n"
            "    df.to_sql(\"sales_clean\", con,\n"
            "              if_exists=\"append\", index=False)"
        ),
        "links": [
            ("\U0001f4d6 SQLAlchemy", "https://docs.sqlalchemy.org"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=sqlalchemy+core+pandas+tutorial"),
        ],
        "packages": ["sqlalchemy", "pandas"],
    },
    {
        "title": "Orchestrators — Airflow, Prefect, Dagster",
        "body": (
            "cron runs a script at a time. An orchestrator knows that step B needs step A, "
            "retries what failed, shows you which run broke and why, and does not start "
            "tomorrow's load on top of a job that is still running.\n\n"
            "• **Airflow** — the incumbent; everywhere, heaviest to operate\n"
            "• **Prefect** — plain Python functions with decorators; lightest to start\n"
            "• **Dagster** — built around the data ASSETS produced rather than the tasks "
            "run, which fits analytics work well"
        ),
        "tip": (
            "Do not reach for one until a plain script genuinely hurts. Two steps and a "
            "cron entry do not need a scheduler, a database and a web server to babysit."
        ),
        "snippet": (
            "from prefect import flow, task\n\n"
            "@task(retries=3, retry_delay_seconds=30)\n"
            "def extract(day):\n"
            "    return fetch_sales(day)\n\n"
            "@task\n"
            "def load(rows, day):\n"
            "    write_partition(rows, day)\n\n"
            "@flow(name=\"daily-sales\")\n"
            "def daily(day: str):\n"
            "    load(extract(day), day)        # the dependency is the call\n\n"
            "if __name__ == \"__main__\":\n"
            "    daily(\"2026-12-10\")"
        ),
        "links": [
            ("\U0001f4d6 Prefect", "https://docs.prefect.io"),
            ("\U0001f310 Dagster", "https://dagster.io"),
            ("\U0001f310 Airflow", "https://airflow.apache.org"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=airflow+vs+prefect+vs+dagster"),
        ],
        "packages": ["prefect"],
    },
    {
        "title": "Batch or Stream — and What Changes",
        "body": (
            "Batch processes a bounded set on a schedule: yesterday's orders, at 02:00. "
            "Streaming processes events as they arrive and never finishes.\n\n"
            "Streaming is not batch made faster — it brings problems batch does not have. "
            "Events arrive out of order and late, so \"the 10:00 window\" is never truly "
            "closed; state has to live somewhere between events; and exactly-once "
            "delivery is a design decision rather than a default. Most teams want a "
            "shorter batch interval and think they want Kafka."
        ),
        "tip": (
            "Ask what the data is worth at each age. If a five-minute-old answer is as "
            "good as a one-second-old one, run batch every five minutes and keep your "
            "evenings."
        ),
        "snippet": (
            "from confluent_kafka import Consumer\n\n"
            "c = Consumer({\"bootstrap.servers\": \"localhost:9092\",\n"
            "              \"group.id\": \"sales-etl\",\n"
            "              \"auto.offset.reset\": \"earliest\",\n"
            "              \"enable.auto.commit\": False})\n"
            "c.subscribe([\"orders\"])\n\n"
            "while True:\n"
            "    msg = c.poll(1.0)\n"
            "    if msg is None or msg.error():\n"
            "        continue\n"
            "    handle(msg.value())\n"
            "    c.commit(msg)        # commit AFTER the work, not before"
        ),
        "links": [
            ("\U0001f4d6 Kafka Python", "https://docs.confluent.io/kafka-clients/python/current/overview.html"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=batch+vs+streaming+data+pipeline"),
        ],
        "packages": ["confluent-kafka"],
    },
]

_EXTRA_TOPICS["rust"] = [
    {
        "title": "Releasing the GIL — Real Parallelism from Rust",
        "body": (
            "A Rust extension is fast, but by default it still holds the GIL while it "
            "runs, so four Python threads calling it still take turns. "
            "`Python::allow_threads` hands the GIL back for the duration of a "
            "computation that touches no Python objects — and only then do those four "
            "threads actually run at the same time.\n\n"
            "This is the real reason libraries like Polars scale across cores from "
            "ordinary Python code: the heavy loop is Rust, and while it runs the "
            "interpreter is free."
        ),
        "tip": (
            "The rule is absolute: no Python object may be touched inside the released "
            "block. Copy what you need into plain Rust types first — PyO3's borrow "
            "checker enforces it, which is why this is safe rather than merely fast."
        ),
        "snippet": (
            "use pyo3::prelude::*;\n\n"
            "#[pyfunction]\n"
            "fn sum_squares(py: Python<'_>, data: Vec<f64>) -> f64 {\n"
            "    // GIL released: other Python threads keep running\n"
            "    py.allow_threads(|| {\n"
            "        data.iter().map(|x| x * x).sum()\n"
            "    })\n"
            "}\n\n"
            "#[pymodule]\n"
            "fn fastmath(m: &Bound<'_, PyModule>) -> PyResult<()> {\n"
            "    m.add_function(wrap_pyfunction!(sum_squares, m)?)\n"
            "}"
        ),
        "links": [
            ("\U0001f4d6 PyO3 GIL", "https://pyo3.rs/latest/parallelism.html"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=pyo3+allow_threads+gil"),
        ],
    },
    {
        "title": "When Rust Is Not the Answer",
        "body": (
            "Rewriting in Rust is the most expensive optimisation available, and it is "
            "often the third-best one. Before reaching for it:\n\n"
            "• **Profile.** The slow part is rarely where it feels. `py-spy top -- python "
            "x.py` answers in seconds and needs no code changes.\n"
            "• **Vectorise.** A NumPy or Polars expression is already C or Rust. Rewriting "
            "a Python loop as an array operation often wins the same 50x for an hour's "
            "work.\n"
            "• **Cache.** `functools.lru_cache` on the right function has ended more "
            "performance projects than any rewrite.\n\n"
            "Rust earns its keep when the hot loop is genuinely scalar, genuinely yours, "
            "and genuinely the bottleneck."
        ),
        "tip": (
            "A Rust extension also costs you a build toolchain, wheels for three "
            "platforms and a CI matrix. Count that before the benchmark, not after."
        ),
        "snippet": (
            "# 1. find out where the time actually goes\n"
            "#    pip install py-spy && py-spy top -- python slow.py\n\n"
            "# 2. try the cheap fix first\n"
            "import numpy as np\n\n"
            "def slow(xs):                 # 1.2 s for 10M\n"
            "    return [x * x for x in xs]\n\n"
            "def fast(xs):                 # 0.02 s for 10M\n"
            "    return np.square(xs)\n\n"
            "# 3. only now consider Rust"
        ),
        "links": [
            ("\U0001f4d6 py-spy", "https://github.com/benfred/py-spy"),
            ("\u25b6 YouTube", "https://www.youtube.com/results?search_query=python+profiling+before+optimizing"),
        ],
        "packages": ["py-spy", "numpy"],
    },
]


# Appended last, so the indices above stay put (see the note on _EXTRA_TOPICS).
for _c in LEARN_CATEGORIES:
    _c["topics"].extend(_EXTRA_TOPICS.get(_c.get("id", ""), []))
