<p align="center">
  <img src="assets/icon.png" alt="VenvStudio" width="128" height="128">
</p>

<h1 align="center">🐍 VenvStudio</h1>

<p align="center">
  <strong>Lightweight Python Virtual Environment Manager</strong><br>
  <sub>Create, manage, and launch your Python environments — all from a modern GUI</sub>
</p>

<p align="center">
  <a href="https://venvstudio.com"><b>venvstudio.com</b></a> •
  <a href="https://kotan.tech">kotan.tech</a> •
  <a href="https://github.com/kotan-tech">github.com/kotan-tech</a> •
  <a href="https://bayramkotan.com">bayramkotan.com</a>
</p>

<p align="center">
  <img src="assets/screenshots/virtual_environments.png" alt="VenvStudio — every environment on the machine in one table, with its tool, Python and size" width="860">
</p>

<p align="center">
  <a href="https://github.com/bayramkotan/VenvStudio/releases/latest">
    <img src="https://img.shields.io/github/v/release/bayramkotan/VenvStudio?style=for-the-badge&color=89b4fa&logo=github" alt="Release">
  </a>
  <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-f9e2af?style=for-the-badge" alt="Platform">
  <a href="https://github.com/bayramkotan/VenvStudio/stargazers">
    <img src="https://img.shields.io/github/stars/bayramkotan/VenvStudio?style=for-the-badge&color=f5c2e7&logo=github" alt="Stars">
  </a>
  <a href="https://github.com/bayramkotan/VenvStudio/issues">
    <img src="https://img.shields.io/github/issues/bayramkotan/VenvStudio?style=for-the-badge&color=fab387&logo=github" alt="Issues">
  </a>
</p>

<p align="center">
  <a href="https://pypi.org/project/venvstudio/">
    <img src="https://img.shields.io/pypi/v/venvstudio?style=flat-square&color=89b4fa&logo=pypi&logoColor=white" alt="PyPI version">
  </a>
  <a href="https://pypi.org/project/venvstudio/">
    <img src="https://img.shields.io/pypi/pyversions/venvstudio?style=flat-square&color=a6e3a1&logo=python&logoColor=white" alt="Python versions">
  </a>
  <a href="https://pypistats.org/packages/venvstudio">
    <img src="https://img.shields.io/pypi/dd/venvstudio?style=flat-square&color=94e2d5&label=downloads%2Fday" alt="Downloads per day">
  </a>
  <a href="https://pypistats.org/packages/venvstudio">
    <img src="https://img.shields.io/pypi/dw/venvstudio?style=flat-square&color=94e2d5&label=downloads%2Fweek" alt="Downloads per week">
  </a>
  <a href="https://pepy.tech/projects/venvstudio">
    <img src="https://img.shields.io/pypi/dm/venvstudio?style=flat-square&color=94e2d5&label=downloads%2Fmonth" alt="Downloads per month">
  </a>
  <a href="https://pepy.tech/projects/venvstudio">
    <img src="https://static.pepy.tech/personalized-badge/venvstudio?period=total&units=international_system&left_color=grey&right_color=89b4fa&left_text=total%20downloads" alt="Total downloads">
  </a>
</p>

<p align="center">
  <a href="#-educational-by-design">Educational</a> •
  <a href="#-install">Install</a> •
  <a href="#-features">Features</a> •
  <a href="#-supported-environment-types">Env Types</a> •
  <a href="#-conflict-manager">Conflict Manager</a> •
  <a href="#-screenshots">Screenshots</a> •
  <a href="#-quick-start">Quick Start</a> •
  <a href="#-export-and-import">Export/Import</a> •
  <a href="#-code-structure">Code Structure</a> •
  <a href="#-build-from-source">Build</a>
</p>

---

## 🎓 Educational by Design

VenvStudio never hides the command it's actually running. Whether you're
creating an environment, installing a package, deleting one, or
launching an app, you see the **exact, real shell command** behind the
action — not just a spinner. Click Copy and reuse it in a terminal,
a script, or `requirements.txt` — or just read it and learn what's
really happening under the hood.

<p align="center">
  <img src="assets/screenshots/Educational_1.png" alt="Create Environment — real python -m venv / activate / install commands shown live" width="800">
</p>
<p align="center">
  <img src="assets/screenshots/Educational_2.png" alt="Create Environment (PDM) — the pdm init / pdm add commands, before anything runs" width="800">
</p>
<p align="center">
  <img src="assets/screenshots/Educational_3.png" alt="Environments — the Command Reference shows the rm -rf behind Delete" width="800">
</p>
<p align="center">
  <img src="assets/screenshots/Educational_4.png" alt="Launch — the real install command (pip install jupyterlab) with a Copy button while it runs" width="800">
</p>
<p align="center">
  <img src="assets/screenshots/Educational_5.png" alt="Log Viewer — the command that installed JupyterLab, logged with everything around it" width="800">
</p>

This shows up throughout the app:
- **Create New Environment** — the Progress panel prints the real
  command for the chosen backend (`python -m venv`, `uv venv`,
  `pdm init`, `poetry new`, `hatch new`, `pixi init`, `conda create`,
  `pipx install`) plus activate/deactivate commands, live as it runs
- **Environments page** and **Projects page** — a Command Reference panel
  shows the exact command behind delete, clone, rename, and export actions.
  It appears when you run one and goes away when you move to something
  else, so it never shows you a command belonging to a different
  environment
- **Launch / Install** — the real install command (`pip install`,
  `uv pip install`, `pdm add`, `poetry add`, `hatch run pip install`,
  `conda install`, `pixi add`, `pipx install` — whichever fits the
  environment) is shown with a one-click **Copy** button before it runs
- **Command History** and **Log Viewer** — every command run this
  session is logged verbatim, filterable, and copyable — a running,
  searchable record of exactly what VenvStudio has done
- **🧩 Conflict Manager** — the detail panel shows the exact install
  command for the package + environment type you're looking at (see
  below)

Every preset card is written the same way — it doesn't just install a
pile of packages, it tells you what each one is *for*:

<details open>
<summary><b>📋 All 47 presets, in full</b></summary>
<br>

| Preset | What it's for | Key packages |
|:---|:---|:---|
| **📊 Data Science Starter** | Essential tools for data analysis and visualization. | `numpy`, `pandas`, `matplotlib`, `scikit-learn`, `jupyter` |
| **🌐 Web API (FastAPI)** | Build modern, high-performance REST APIs. | `fastapi`, `uvicorn`, `sqlalchemy`, `pydantic`, `python-dotenv` |
| **🌐 Web App (Django)** | Full-featured web application framework with batteries included. | `django`, `psycopg2-binary`, `djangorestframework`, `celery` |
| **🌐 Web App (Flask)** | Lightweight and flexible web framework. | `flask`, `sqlalchemy`, `flask-cors`, `gunicorn` |
| **🤖 ML Starter** | Machine learning essentials for building and evaluating models. | `numpy`, `pandas`, `scikit-learn`, `matplotlib`, `jupyter`, `xgboost` |
| **👁️ Computer Vision** | Tools for image processing and object detection. | `opencv-python`, `pillow`, `scikit-image`, `ultralytics`, `torch`, `torchvision` |
| **🧪 Testing Suite** | Professional testing tools for Python projects. | `pytest`, `pytest-cov`, `pytest-asyncio`, `factory-boy`, `faker` |
| **🛠️ Dev Essentials** | Code quality tools every Python developer should use. | `black`, `flake8`, `mypy`, `isort`, `pre-commit`, `pytest` |
| **🔬 NLP Toolkit** | Natural Language Processing tools for text analysis. | `transformers`, `nltk`, `spacy`, `pandas`, `numpy` |
| **🖥️ GUI Development** | Build desktop applications with Python. | `PySide6`, `pyinstaller` |
| **📊 Visualization Suite** | Advanced data visualization libraries. | `matplotlib`, `seaborn`, `plotly`, `bokeh`, `altair` |
| **🧪 JupyterLab Full** | Complete JupyterLab setup with interactive widgets. | `jupyterlab`, `ipywidgets`, `numpy`, `pandas`, `matplotlib` |
| **📈 Time Series (Classic)** | Statistical time series analysis and forecasting. | `statsmodels`, `pmdarima`, `prophet`, `sktime`, `tsfresh`, `pandas` +1 more |
| **📈 Time Series (Deep Learning)** | Neural network-based time series forecasting. | `pytorch-forecasting`, `darts`, `neuralforecast`, `gluonts`, `transformers`, `torch` |
| **💰 Financial Analysis** | Quantitative finance and algorithmic trading tools. | `yfinance`, `quantlib`, `zipline-reloaded`, `pyfolio`, `ta-lib`, `pandas` +1 more |
| **💰 Financial LLM** | Fine-tune large language models for financial applications. | `transformers`, `datasets`, `peft`, `bitsandbytes`, `accelerate`, `sentencepiece` +1 more |
| **🕸️ Web Scraping** | Crawl and extract data from websites. | `scrapy`, `playwright`, `beautifulsoup4`, `lxml`, `requests`, `pandas` |
| **⚡ Async Backend** | High-throughput async API stack. | `fastapi`, `uvicorn`, `asyncpg`, `sqlalchemy`, `pydantic`, `httpx` +1 more |
| **🗣️ LLM App Starter** | Build applications on top of large language models. | `openai`, `anthropic`, `langchain`, `tiktoken`, `chromadb`, `python-dotenv` |
| **🧠 Deep Learning (PyTorch)** | Train neural networks with PyTorch. | `torch`, `torchvision`, `lightning`, `timm`, `numpy`, `matplotlib` +1 more |
| **🧠 Deep Learning (JAX)** | High-performance deep learning with JAX. | `jax`, `flax`, `optax`, `numpy`, `matplotlib` |
| **🎨 Audio Processing** | Analyze and manipulate audio. | `librosa`, `soundfile`, `pydub`, `numpy`, `scipy`, `matplotlib` |
| **🎬 Video Processing** | Edit and process video. | `moviepy`, `imageio`, `opencv-python`, `pillow`, `numpy` |
| **🗺️ Geospatial Analysis** | Work with geographic data. | `geopandas`, `shapely`, `folium`, `rasterio`, `pyproj`, `pandas` |
| **🧬 Bioinformatics** | Analyze biological data. | `biopython`, `scanpy`, `anndata`, `numpy`, `pandas`, `matplotlib` |
| **🎮 Game Dev (Pygame)** | Build 2D games with Pygame — a mature, beginner-friendly cross-platform game library. | `pygame`, `numpy`, `pillow` |
| **🎮 Game Dev (Arcade)** | Modern 2D game development with Arcade — a cleaner, Pythonic alternative to Pygame. | `arcade`, `pillow`, `numpy` |
| **📄 PDF & Documents** | Generate and parse documents. | `pypdf`, `pdfplumber`, `python-docx`, `openpyxl`, `reportlab`, `weasyprint` |
| **📚 Documentation Site** | Build project documentation. | `mkdocs`, `mkdocs-material`, `sphinx`, `jinja2` |
| **📊 Data Engineering** | Build data pipelines. | `pyarrow`, `duckdb`, `polars`, `sqlalchemy`, `prefect`, `pandas` |
| **🔬 Data Science Full** | A complete data science toolkit — NumPy, Pandas, SciPy, visualization, Scikit-learn, JupyterLab, and Polars. | `numpy`, `pandas`, `scipy`, `matplotlib`, `seaborn`, `scikit-learn` +3 more |
| **🛠️ Modern Dev (Ruff)** | Fast modern Python tooling. | `ruff`, `mypy`, `pytest`, `pytest-cov`, `pre-commit`, `black` |
| **🧪 Testing Full** | Comprehensive testing stack. | `pytest`, `pytest-cov`, `pytest-mock`, `pytest-xdist`, `pytest-asyncio`, `hypothesis` +2 more |
| **🌐 Full-Stack (Reflex)** | Build full web apps in pure Python with Reflex — no JavaScript required — plus SQLModel for the database. | `reflex`, `sqlmodel`, `httpx`, `python-dotenv` |
| **📈 Interactive Dashboard** | Create data dashboards fast. | `streamlit`, `plotly`, `pandas`, `numpy`, `altair` |
| **🔌 Messaging (Kafka)** | Event streaming with Apache Kafka. | `kafka-python`, `pydantic`, `python-dotenv` |
| **💬 Bot Development** | Build chat bots. | `python-telegram-bot`, `discord.py`, `aiohttp`, `python-dotenv` |
| **🔐 Security Toolkit** | Security and cryptography tools. | `cryptography`, `bcrypt`, `pyjwt`, `python-nmap`, `scapy` |
| **☁️ AWS Cloud** | Interact with AWS services. | `boto3`, `botocore`, `awscli`, `python-dotenv` |
| **🐳 DevOps Toolkit** | Automate infrastructure. | `docker`, `fabric`, `paramiko`, `pyyaml`, `rich` |
| **🤖 Computer Vision (Full)** | Complete computer vision stack. | `opencv-python`, `pillow`, `scikit-image`, `albumentations`, `torch`, `torchvision` +1 more |
| **📝 NLP (Transformers)** | Modern NLP with Hugging Face Transformers, Datasets, and Tokenizers, plus spaCy and NLTK. | `transformers`, `datasets`, `tokenizers`, `sentencepiece`, `torch`, `spacy` +1 more |
| **🔭 Astronomy & Astrophysics** | Python tools for astronomy and astrophysics. | `astropy`, `astroquery`, `astroplan`, `reproject`, `matplotlib`, `numpy` +1 more |
| **⚛️ Physics Simulation** | Simulate physical systems in Python. | `scipy`, `sympy`, `numpy`, `pint`, `matplotlib`, `qutip` |
| **🧪 Computational Chemistry** | Molecular modeling and computational chemistry. | `rdkit`, `mdanalysis`, `mendeleev`, `ase`, `numpy`, `matplotlib` |
| **🌍 Climate & Earth Science** | Analyze climate and Earth science data. | `xarray`, `cartopy`, `cfgrib`, `metpy`, `pandas`, `numpy` +1 more |
| **🔬 Scientific Computing (SciPy Stack)** | The full scientific Python stack. | `numpy`, `scipy`, `sympy`, `matplotlib`, `pandas`, `numba` |

</details>

---

## 📦 Install

```bash
pip install venvstudio
venvstudio
```

<details>
<summary><b>🐧 On Linux, pip may refuse to install</b></summary>
<br>

Most current distributions mark the system Python as *externally managed*
(PEP 668), so a plain `pip install` stops with
`error: externally-managed-environment`. Two ways around it:

```bash
# Isolated — recommended, no system packages touched
pipx install venvstudio

# Into the system Python — needs the override flag
sudo pip install venvstudio --break-system-packages --no-cache-dir -U
```

The same flag applies when upgrading a system-wide install later on.

</details>

Or download the standalone binary — **no Python required:**

| Platform | File | Notes |
|:--------:|:-----|:------|
| 🪟 **Windows** | [`VenvStudio.exe`](https://github.com/bayramkotan/VenvStudio/releases/latest) | Portable — just run |
| 🐧 **Linux** | [`VenvStudio-x86_64.AppImage`](https://github.com/bayramkotan/VenvStudio/releases/latest) | `chmod +x` then run |
| 🍎 **macOS** | `pip install venvstudio` | The surest way. A release may also carry a build; on Apple silicon it needs Rosetta 2 |

---

## ✨ Features

<table>
<tr>
<td width="50%" valign="top">

### 🗂️ Environment Management
- **8 environment types** — venv, uv, Poetry, Conda, pipx, Hatch, PDM, Pixi
- Create, rename, clone, delete environments with a modern GUI
- **Type** column in the environment table — see each env's manager at a glance
- Auto-detect existing environments at startup
- **Size bar** — what every environment weighs, on one line; click a piece to select its row
- Per-environment cache — instant load, zero delays
- **Default Environment** — opens automatically on launch
- Open terminal with env pre-activated
- **Command History** — every command run this session, filterable, copy to clipboard
- Export to 6+ formats (see below)

</td>
<td width="50%" valign="top">

### 📦 Package Management
- **Installed** — filter, select, uninstall, export, import
- **Catalog** — 535 curated packages across 39 categories
- **47 Presets** — one-click bundles, including modern AI/data stacks: **LLM App Starter** (openai, anthropic, langchain, chromadb), **RAG/NLP** (transformers, datasets, spacy, torch), **Data Engineering** (polars, duckdb, pyarrow, prefect), plus Data Science, Web API, Django, Flask, Computer Vision, Deep Learning (PyTorch/JAX), Financial Analysis, and more
- **Manual Install** — paste package names or version specs
- pip or **uv** backend (10–100× faster)
- Check for package updates

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 📁 Projects

- **One table for every project**, whichever tool built it — uv, Poetry, PDM, Hatch and Pixi side by side
- **Scan for Projects** finds existing ones on disk; **New Project** scaffolds one with the tool you pick
- **Source and environment sized separately**, so you can see that 900 MB of a project is its environment and 20 KB is your code
- **Command Reference** shows the exact commands behind every button — `poetry install`, `pdm add <package>` — because the point is that you learn them
- **Add Package** goes through the project's own tool, so `pyproject.toml` is updated rather than bypassed
- Right-click for Packages, Open Terminal, Open Folder, Clone, Rename, Export, and removal that distinguishes *from the list* from *from disk*

### 🚀 Quick Launch
- Sidebar shows installed apps for active env
- **26 one-click launchers** — [see full list below](#-supported-launchers)
- **Install Launcher** (File menu) — pick any app, VenvStudio finds a compatible environment automatically or offers to create one
- **Conda applications** — R, napari, ParaView, JupyterHub and more, from conda-forge
- **External applications** — RStudio, jamovi, JASP, DBeaver and Ollama are opened if present
- **Jupyter Working Directory** — configurable per launch
- **Create Desktop Shortcut** for any app
- Instant sync across sidebar, table, and panel

</td>
<td width="50%" valign="top">

### 🐍 Python Management
- Auto-detect all system Python installations
- Add custom Python paths
- Set **User** or **System Default** Python (PATH management)
- Download standalone builds from [python-build-standalone](https://github.com/astral-sh/python-build-standalone)
- **Log Viewer** — live, filterable application log, right from the app

</td>
</tr>
<tr>
<td width="50%" valign="top">

### ⚙️ Settings
- 🌙 **16 themes** (9 dark + 7 light), three spacings, and an editor to change one or make your own
- 3-level font system (Headings / UI & Menus / Details)
- 🌍 11 languages: EN, TR, DE, ES, RU, JA, AR, FR, PT, ZH, KO
- **Go to anything** — `Ctrl+P` finds an environment, page, setting, menu command, theme or Learn topic
- **Disk usage** — what pip, uv, Poetry and the others left behind, and a button that clears the caches only
- **Conda mirrors** — reorderable list, automatic failover, `Skip Mirror` mid-install
- **pipx interpreter** — pin the Python your CLI apps are installed with
- Custom venv directory, terminal, catalog, presets
- Export/Import settings
- Auto-check for updates

</td>
<td width="50%" valign="top">

### 🖥️ CLI/TUI Tools
- Install & configure **Starship** prompt
  - Preset preview with descriptions
  - Inline `starship.toml` editor
  - "Test in terminal" button
- Install & configure **Oh My Posh** prompt
- Install **Nerd Fonts** for proper rendering
- pip-installable: **Rich**, **Textual**, **Prompt Toolkit**

</td>
</tr>
</table>

---

## 🔧 Supported Environment Types

VenvStudio supports **8 environment types**, each with its own icon and color in the environment table:

| Icon | Type | Backend | Description |
|:----:|:-----|:--------|:------------|
| 🐍 | **Python venv** | `python -m venv` | Standard Python virtual environment with pip |
| ⚡ | **uv** | `uv venv` | Rust-powered — 10–100× faster than pip |
| 📜 | **Poetry** | `poetry new` | Dependency management with lock file and pyproject.toml |
| 📦 | **pipx** | `pipx install` | Install Python CLI apps in isolated environments |
| 🦎 | **Conda** | micromamba | conda-forge powered — R, napari, ParaView, JupyterHub, MinIO and 25,000+ packages |
| 🏗️ | **Hatch** | `hatch new` | Modern Python project manager by PyPA with pyproject.toml |
| 📦 | **PDM** | `pdm init` | PEP 582 / pyproject.toml based package manager |
| 🌊 | **Pixi** | `pixi init` | conda-forge + PyPI, blazing fast Rust-powered environment |

Each environment is tracked with a `.venvstudio_env` marker file, and the **Runtime** column shows the actual Python version detected from the environment's binary.

---

## 🧰 Tools

| | What it does |
|:--|:--|
| **🗺️ Code Map** | Reads the codebase and reports what is defined twice, which mixin methods are shadowed, which constants are twins and which definitions nothing calls. Written because the same fix kept having to be applied in two places. |
| **📓 Running Jupyter Servers** | A launched notebook server outlives the click that started it, and with `--no-browser` it never had a window at all. This lists what is actually running — wherever it was started from — with its port, working directory, kernel count and last activity, and stops it properly rather than killing it. |
| **📊 External Apps** | Applications VenvStudio cannot install because they are in no conda channel. Launches them if they are already on the system, opens the vendor's download page if not. |

---

## 🧩 Conflict Manager

VenvStudio checks packages against a curated compatibility list **before** installing them — every install path (Catalog, Presets, Manual Install, Install Launcher) goes through the same check, so nothing slips through.

- **218 curated rules** — packages with known Python-version limits, environment restrictions, or that need a native/conda build instead of a plain pip wheel
- **Live PyPI fallback** — for packages not on the curated list, VenvStudio checks PyPI directly for a matching wheel before installing
- **Reads wheel tags properly** — a `cp310-abi3` wheel is the stable ABI: one
  file that serves Python 3.10 *and every version after it*, and a `py3-none`
  wheel is pure Python wherever it was built. VenvStudio reads both correctly,
  so PyQt6 and astropy are no longer refused on a new Python that they
  support
- **Tells wheel from source** — "a wheel exists" and "pip can install it" are
  different answers. Packages that cap their wheels at an older Python but
  still ship an sdist (vpython, fiona, kivy) are reported as *installs, but
  compiles* rather than as unavailable
- Click any package for a **detail panel**: plain-English explanation, the exact install command for your environment type, and one-click actions:
  - 🚀 **Install** — into the current environment, if compatible
  - 🌱 **Create New Environment…** — if it isn't
  - 🔄 **Try Alternative** — swap in a known-good replacement (e.g. PyQt5 → PySide6) and install it directly
  - 📚 **Open in Learn** — jump to the matching tutorial, if one exists
- **Scan Environment** — check every package already installed, not just new ones
- **Export** — save the full compatibility table as CSV or JSON

### When an install fails, it says why

pip answers `No matching distribution found` for two completely different
reasons — the name is wrong, or the name is right and nothing in the release
fits this Python. VenvStudio used to read it as the first one every time and
told you to check a package name that was already correct.

It now asks PyPI about each name separately and says which of the two it is:

```
pip could not find a matching distribution.

  tensorflow 2.21.0 -- exists, but has no file for Python 3.14 on linux.
      Available for Python 3.9, 3.10, 3.11, 3.12, 3.13.

  pandsa -- no package by this name on PyPI.  Did you mean: pandas?
```

---

## 📸 Screenshots

More of them, in the dark and the light theme, at [venvstudio.com/screenshots](https://venvstudio.com/screenshots.html).

<details open>
<summary><b>🗂️ Environments</b></summary>
<br>
<p align="center">
  <img src="assets/screenshots/light_theme.png" alt="Environments — the same table in the light theme" width="800">
</p>
<p align="center">
  <img src="assets/screenshots/environments_right_click.png" alt="Environments — right-click context menu" width="800">
</p>
<p align="center">
  <img src="assets/screenshots/export.png" alt="Environments — Export dropdown" width="800">
</p>
</details>

<details>
<summary><b>🔎 Go to anything (Ctrl+P)</b></summary>
<br>
<p align="center">
  <img src="assets/screenshots/palette.png" alt="The search box: environments, commands, Learn topics and settings from one place" width="800">
</p>
</details>

<details>
<summary><b>🚀 Launch Apps</b></summary>
<br>
<p align="center">
  <img src="assets/screenshots/launch_apps.png" alt="Launch — installed apps first, the rest one click away" width="800">
</p>
</details>

<details>
<summary><b>📁 Projects</b></summary>
<br>
<p align="center">
  <img src="assets/screenshots/projects.png" alt="Projects — four projects made with uv and Poetry, and the right-click menu" width="800">
</p>
</details>

<details>
<summary><b>📦 Installed Packages</b></summary>
<br>
<p align="center">
  <img src="assets/screenshots/installed_apps_1.png" alt="Package Info dialog" width="800">
</p>
<p align="center">
  <img src="assets/screenshots/installed_apps_2.png" alt="Right-click menu — copy install commands, open on PyPI" width="800">
</p>
</details>

<details>
<summary><b>📚 Package Catalog</b></summary>
<br>
<p align="center">
  <img src="assets/screenshots/catalog_1.png" alt="Package Catalog — browsing by category" width="800">
</p>
<p align="center">
  <img src="assets/screenshots/catalog_2.png" alt="Package Catalog — one category" width="800">
</p>
</details>

<details>
<summary><b>⚡ Presets</b></summary>
<br>

47 one-click bundles — from classic (Data Science, Web API, Django) to
modern AI/data stacks: **LLM App Starter**, **RAG/NLP**, **Deep
Learning (PyTorch/JAX)**, **Data Engineering (Polars/DuckDB)**,
**Computer Vision**, **Financial Analysis**, and more.

<p align="center">
  <img src="assets/screenshots/presets.png" alt="Presets — Data Science, Web API, Django, Flask, ML, Computer Vision" width="800">
</p>
<p align="center">
  <img src="assets/screenshots/presets1.png" alt="Presets — Testing, Dev Essentials, NLP, GUI Development, Visualization" width="800">
</p>
<p align="center">
  <img src="assets/screenshots/presets2.png" alt="Presets — Time Series, Financial Analysis, Financial LLM, Web Scraping" width="800">
</p>
<p align="center">
  <img src="assets/screenshots/presets3.png" alt="Presets — LLM App Starter, Deep Learning (PyTorch, JAX), Audio, Video, Geospatial" width="800">
</p>
</details>

<details>
<summary><b>📝 Manual Install</b></summary>
<br>
<p align="center">
  <img src="assets/screenshots/manual_install.png" alt="Manual Install — the command, and what uv answered" width="800">
</p>
</details>

<details>
<summary><b>🧩 Conflict Manager</b></summary>
<br>
<p align="center">
  <img src="assets/screenshots/conflict_manager.png" alt="Conflict Manager — All Known Rules" width="800">
</p>
</details>

<details>
<summary><b>🚀 Install Launcher</b></summary>
<br>
<p align="center">
  <img src="assets/screenshots/install_launcher.png" alt="Install Launcher — pick an app, auto-detect a compatible environment" width="800">
</p>
</details>

<details>
<summary><b>📖 Learn</b></summary>
<br>
<p align="center">
  <img src="assets/screenshots/learn.png" alt="Learn — tutorials with runnable code" width="800">
</p>
</details>

<details>
<summary><b>🕘 Command History</b></summary>
<br>
<p align="center">
  <img src="assets/screenshots/command_history.png" alt="Command History — every command run this session" width="800">
</p>
</details>

<details>
<summary><b>📜 Log Viewer</b></summary>
<br>
<p align="center">
  <img src="assets/screenshots/log_viewer.png" alt="Log Viewer — live, filterable application log" width="800">
</p>
</details>

<details>
<summary><b>⚙️ Settings</b></summary>
<br>
<p align="center">
  <img src="assets/screenshots/settings-1.png" alt="Settings — Appearance and language" width="800">
</p>
<p align="center">
  <img src="assets/screenshots/settings-2.png" alt="Settings — Paths, package cache, conda channels and mirrors" width="800">
</p>
<p align="center">
  <img src="assets/screenshots/settings-3.png" alt="Settings — Toolchain Manager" width="800">
</p>
<p align="center">
  <img src="assets/screenshots/settings-4.png" alt="Settings — Terminal, Nerd Fonts and prompt tools" width="800">
</p>
<p align="center">
  <img src="assets/screenshots/settings-5.png" alt="Settings — Editor Integration" width="800">
</p>
<p align="center">
  <img src="assets/screenshots/settings-6.png" alt="Settings — Custom Categories and Preset Manager" width="800">
</p>
<p align="center">
  <img src="assets/screenshots/settings-7.png" alt="Settings — Disk usage and Diagnostics" width="800">
</p>
<p align="center">
  <img src="assets/screenshots/settings-8.png" alt="Settings — General" width="800">
</p>
<p align="center">
  <img src="assets/screenshots/settings-9.png" alt="Settings — Command Line and About" width="800">
</p>
<p align="center">
  <img src="assets/screenshots/settings_python_install.png" alt="Settings — Python Versions, with Download Python" width="800">
</p>
</details>

---

## 🚀 Supported Launchers

<div align="center">

*Launch any of these tools directly from VenvStudio — if installed in the active environment, it appears in the sidebar automatically.*

</div>

### 📓 Python Launchers (venv, uv, Hatch, PDM, Poetry)

| | Tool | Description | Category | Website |
|:---:|:-----|:-----------|:--------:|:-------:|
| ![Jupyter](https://img.shields.io/badge/-F37626?style=flat-square&logo=jupyter&logoColor=white) | **JupyterLab** | Next-gen interactive development environment for notebooks | 📓 Notebooks | [jupyter.org](https://jupyter.org/) |
| ![Jupyter](https://img.shields.io/badge/-F37626?style=flat-square&logo=jupyter&logoColor=white) | **Jupyter Notebook** | Classic notebook interface for interactive computing | 📓 Notebooks | [jupyter.org](https://jupyter.org/) |
| ![Streamlit](https://img.shields.io/badge/-FF4B4B?style=flat-square&logo=streamlit&logoColor=white) | **Streamlit** | Build data apps in minutes with pure Python | 🌐 Web Apps | [streamlit.io](https://streamlit.io/) |
| ![Gradio](https://img.shields.io/badge/-F97316?style=flat-square&logo=gradio&logoColor=white) | **Gradio** | Build and share ML demos and web apps | 🌐 Web Apps | [gradio.app](https://gradio.app/) |
| ![Dash](https://img.shields.io/badge/-3F4F75?style=flat-square&logo=plotly&logoColor=white) | **Plotly Dash** | Analytical web applications with Python | 🌐 Web Apps | [dash.plotly.com](https://dash.plotly.com/) |
| ![Panel](https://img.shields.io/badge/-4E8BBE?style=flat-square) | **Panel** | High-level app and dashboarding framework | 🌐 Web Apps | [panel.holoviz.org](https://panel.holoviz.org/) |
| ![Voilà](https://img.shields.io/badge/-5B4B8A?style=flat-square) | **Voilà** | Turn Jupyter notebooks into standalone web apps | 🌐 Web Apps | [voila.readthedocs.io](https://voila.readthedocs.io/) |
| ![FastAPI](https://img.shields.io/badge/-009688?style=flat-square&logo=fastapi&logoColor=white) | **FastAPI** | Modern, fast web framework for building APIs | ⚡ API | [fastapi.tiangolo.com](https://fastapi.tiangolo.com/) |
| ![TensorBoard](https://img.shields.io/badge/-FF6F00?style=flat-square&logo=tensorflow&logoColor=white) | **TensorBoard** | Visualization toolkit for machine learning experiments | 📊 ML Ops | [tensorflow.org/tensorboard](https://www.tensorflow.org/tensorboard) |
| ![MLflow](https://img.shields.io/badge/-0194E2?style=flat-square&logo=mlflow&logoColor=white) | **MLflow** | Platform for the complete ML lifecycle | 📊 ML Ops | [mlflow.org](https://mlflow.org/) |
| ![Spyder](https://img.shields.io/badge/-838485?style=flat-square&logo=spyderide&logoColor=white) | **Spyder IDE** | Scientific Python development environment | 🔬 IDE | [spyder-ide.org](https://www.spyder-ide.org/) |
| ![Orange](https://img.shields.io/badge/-E6812C?style=flat-square) | **Orange Data Mining** | Visual programming for data analysis and ML | 🔬 Data Science | [orangedatamining.com](https://orangedatamining.com/) |
| ![Datasette](https://img.shields.io/badge/-4A8B6E?style=flat-square) | **Datasette** | Explore and publish data with instant JSON API | 🗄️ Data | [datasette.io](https://datasette.io/) |
| ![Marimo](https://img.shields.io/badge/-8B5CF6?style=flat-square) | **Marimo** | Reactive notebook — no hidden state, runs as an app | 📓 Notebooks | [marimo.io](https://marimo.io/) |
| ![Quarto](https://img.shields.io/badge/-75AADB?style=flat-square&logo=quarto&logoColor=white) | **Quarto** | Publish documents, reports and dashboards | 📄 Publishing | [quarto.org](https://quarto.org/) |
| ![IPython](https://img.shields.io/badge/-3776AB?style=flat-square&logo=python&logoColor=white) | **IPython** | Enhanced interactive Python shell | 🐍 Shell | [ipython.org](https://ipython.org/) |
| ![Chainlit](https://img.shields.io/badge/-000000?style=flat-square) | **Chainlit** | Build conversational AI / LLM chat apps | 🗣️ LLM & GenAI | [chainlit.io](https://chainlit.io/) |
| ![Shiny](https://img.shields.io/badge/-4E9BCD?style=flat-square) | **Shiny** | Python web apps for data science, R-inspired | 🌐 Web Apps | [shiny.posit.co](https://shiny.posit.co/py/) |
| ![NiceGUI](https://img.shields.io/badge/-5898D4?style=flat-square) | **NiceGUI** | Python-only web UIs, no HTML/CSS/JS needed | 🌐 Web Apps | [nicegui.io](https://nicegui.io/) |
| ![Bokeh](https://img.shields.io/badge/-2E7D9E?style=flat-square) | **Bokeh** | Interactive visualization for modern browsers | 📊 ML Ops | [bokeh.org](https://bokeh.org/) |
| ![Prefect](https://img.shields.io/badge/-070E10?style=flat-square) | **Prefect** | Workflow orchestration — runs the Prefect server UI | 🔀 Orchestration | [prefect.io](https://www.prefect.io/) |
| ![Evidently](https://img.shields.io/badge/-ED0400?style=flat-square) | **Evidently** | Data and model monitoring — drift, quality, performance | 📉 Monitoring | [evidentlyai.com](https://www.evidentlyai.com/) |
| ![Jupyter](https://img.shields.io/badge/-F37626?style=flat-square&logo=jupyter&logoColor=white) | **Notebook (classic)** | The classic notebook interface on modern Jupyter Server | 📓 Notebooks | [jupyter.org](https://jupyter.org/) |

### 🛠️ Conda Applications

*Available in Conda environments, installed from conda-forge into the environment itself.*

| Tool | Description | conda-forge package | Download size |
|:-----|:-----------|:--------------------|:--------------|
| **R Console** | R statistical computing language | `r-base` | — |
| **napari** | n-dimensional image viewer | `napari` | 149 MB |
| **Glue** | Linked-view exploration of related datasets | `glueviz` | 340 MB |
| **Veusz** | Scientific plotting and graphing | `veusz` | 148 MB |
| **OpenRefine** | Clean and transform messy data | `openrefine` | 328 MB |
| **ParaView** | Large-scale scientific visualisation | `paraview` | 272 MB |
| **JupyterHub** | Multi-user Jupyter server | `jupyterhub` | 55 MB |
| **MinIO** | S3-compatible object storage server | `minio-server` | 33 MB |
| **Quarto** | Publishing system for notebooks | `quarto` | — |

Sizes are what `micromamba install --dry-run` reported on 2026-09-09, not estimates.

### 🌐 External Applications

*Not available from any conda channel. Tools → External Apps launches them if
they are already on the system, and opens the vendor's download page if not.*

| Tool | Description | Why not installed here |
|:-----|:-----------|:-----------------------|
| **RStudio** | IDE for R | `rstudio-desktop` exists in no channel; plain `rstudio` only in Anaconda's `defaults`, which needs a licence for commercial use |
| **jamovi** | Statistical spreadsheet | In no conda channel |
| **JASP** | Bayesian statistics | In no conda channel |
| **DBeaver** | Universal database tool | Neither `dbeaver` nor `dbeaver-ce` in any channel |
| **Ollama** | Run large language models locally | Official installer gives a working setup; the conda package did not |

Checked with micromamba 2.9.0 against conda-forge, bioconda, defaults, r and
anaconda. R itself **is** installable — see the R Console card above.

---

## 🚀 Quick Start

### From PyPI

```bash
pip install venvstudio
venvstudio
```

### From Source

```bash
git clone https://github.com/bayramkotan/VenvStudio.git
cd VenvStudio
pip install PySide6
python main.py
```

### Linux — System Dependencies

Before running VenvStudio on Linux, install the required Qt/XCB libraries:

**Debian / Ubuntu / Pardus / Linux Mint:**
```bash
sudo apt update
sudo apt install libxcb-xinerama0 libxcb-cursor0 libxcb-icccm4 libxcb-image0 \
                 libxcb-keysyms1 libxcb-render-util0 libxcb-shape0 libxkbcommon-x11-0
```

**Arch Linux / CachyOS / Manjaro:**
```bash
sudo pacman -S xcb-util-cursor xcb-util-icccm xcb-util-image \
               xcb-util-keysyms xcb-util-renderutil libxkbcommon-x11
```

**Fedora / RHEL / CentOS:**
```bash
sudo dnf install libxcb xcb-util-cursor xcb-util-icccm xcb-util-image \
                 xcb-util-keysyms xcb-util-renderutil libxkbcommon-x11
```

**openSUSE Leap / Tumbleweed:**
```bash
sudo zypper install libxcb-cursor0 libxcb-icccm4 libxcb-image0 \
                    libxcb-keysyms1 libxcb-render-util0 libxkbcommon-x11-0 libgthread-2_0-0
```

> **Note:** If the AppImage fails with `Could not load the Qt platform plugin "xcb"`, installing these packages will fix it.

### CLI

VenvStudio is a GUI first, but **everything the window does, `vs` does** — handy
over SSH, in scripts, in CI, or when you just want one quick thing done.

Installing with pip gives you two names for the same tool: **`vs`** to type and
**`venvstudio`** to read. Use whichever you like.

Every install and every removal goes through the same Conflict Manager the window
uses, so `vs install` refuses what the window would refuse and `vs uninstall`
tells you what else needs the package first — which pip never does.

Exit codes: `0` done · `1` failed · `2` bad arguments · `3` refused by the
conflict check. `--json` is available on `list`, `packages`, `info`, `outdated`, `check`, `search`,
`catalog`, `show`, `pythons`, `tools`, `cache` and `config`.

| Short | Full | What it does |
|:------|:-----|:-------------|
| `vs` | `venvstudio` | Launch the GUI |
| `vs list` | `venvstudio list` | List every detected environment |
| `vs create NAME` | `venvstudio create NAME` | Create a venv environment |
| `vs create NAME -t uv` | `venvstudio create NAME -t uv` | Create a uv environment |
| `vs create NAME -t poetry` | `venvstudio create NAME -t poetry` | Create a Poetry environment |
| `vs create NAME -t conda` | `venvstudio create NAME -t conda` | Create a Conda environment |
| `vs create NAME -t hatch` | `venvstudio create NAME -t hatch` | Create a Hatch environment |
| `vs create NAME -t pdm` | `venvstudio create NAME -t pdm` | Create a PDM environment |
| `vs create NAME -t pixi` | `venvstudio create NAME -t pixi` | Create a Pixi environment |
| `vs delete NAME` | `venvstudio delete NAME` | Delete an environment (asks first) |
| `vs delete NAME -y` | `venvstudio delete NAME -y` | Delete without the confirmation prompt |
| `vs packages ENV` | `venvstudio packages ENV` | List packages installed in ENV |
| `vs install ENV PKG...` | `venvstudio install ENV PKG...` | Install one or more packages into ENV |
| `vs uninstall ENV PKG...` | `venvstudio uninstall ENV PKG...` | Uninstall packages from ENV |
| `vs preset list` | `venvstudio preset list` | List every preset with its packages |
| `vs preset install NAME ENV` | `venvstudio preset install NAME ENV` | Install a whole preset into ENV |
| `vs preset remove NAME ENV` | `venvstudio preset remove NAME ENV` | Uninstall a preset's packages from ENV |
| `vs install ENV PKG... -f` | | Install even if the conflict check refuses |
| `vs uninstall ENV PKG... -y` | | Remove without being asked about dependents |
| `vs info ENV` | | One environment in detail: type, Python, size, packages |
| `vs clone SRC DST` | | Copy an environment under a new name |
| `vs rename OLD NEW` | | Rename it (`--full` reinstalls, fixing absolute paths) |
| `vs doctor [ENV]` | | Check environments and report what is wrong |
| `vs upgrade ENV [PKG...]` | | Upgrade packages (`--all` for everything outdated) |
| `vs outdated ENV` | | What has a newer release |
| `vs check ENV [PKG...]` | | Run the Conflict Manager, install nothing |
| `vs run ENV CMD...` | | Run a command inside ENV — `vs run ml jupyter lab` |
| `vs activate ENV` | | Print the activation line for your shell |
| `vs python ENV` / `vs path ENV` | | Print the interpreter / the directory |
| `vs freeze ENV [-o FILE]` | | `pip freeze` for ENV |
| `vs import ENV FILE` | | Install a requirements file (conflict-checked first) |
| `vs export ENV -f FORMAT` | | requirements, dockerfile, compose, pyproject, conda, json |
| `vs search QUERY` | | Search the 535-package catalogue |
| `vs catalog --categories` | | Browse the catalogue |
| `vs show PKG` | | Catalogue entry, conflict rule, and where it is installed |
| `vs pythons` | | Every Python interpreter found on this machine |
| `vs tools` | | uv, poetry, pdm, hatch, pixi, micromamba, pipx, conda |
| `vs tools install TOOL...` | | Put one on this machine (`remove` takes it off) |
| `vs project list\|scan\|new\|info` | | Find projects, make one, look at one |
| `vs project sync\|run\|add\|build` | | Work in one with the tool that owns it |
| `vs learn [WORDS]` | | The Learn pages, in the terminal, in eleven languages |
| `vs cache [--clean]` | | What the toolchain left on this disk, and clean it |
| `vs config list\|get KEY\|set K V` | | Read and write VenvStudio settings |
| `vs gui` | | Start the window explicitly |
| `vs update` | `venvstudio update` | Update VenvStudio itself to the latest release |
| `vs update -c` | `venvstudio update -c` | Only check — print the available version, change nothing |
| `vs update -y` | `venvstudio update -y` | Update without the confirmation prompt |
| `vs completion bash\|zsh\|fish` | | Print a shell completion script |
| `vs -V` | `venvstudio -V` | Show version (also: `version`) |
| `vs -h` | `venvstudio -h` | Show help, grouped by what you are doing |

```bash
vs                        # short and sweet
venvstudio list           # or spell it out
vs install myenv requests httpx

vs run myenv jupyter lab               # no activation needed
eval "$(vs activate myenv)"            # or activate this shell
vs export myenv -f dockerfile -o ./deploy
vs doctor                              # check every environment
vs cache --clean                       # reclaim the toolchain caches
```

On Windows, `venvstudio-gui` starts the GUI without a console window.

**No Python on the machine?** [`vs-core`](core-rs/README.md) is the command line
alone, as one small binary: `vs-core list`, `create`, `clone`, `rename`, `export`,
`install`, `run`, `doctor`, `cache`, `check` and the catalogue. Take it from the
[releases](https://github.com/bayramkotan/VenvStudio/releases), or
`cargo install venvstudio-core`.

---

## 📤 Export and Import

Export your environment from the **Export ▾** dropdown (Environments
page or Installed tab):

| Format | File(s) | Use Case |
|--------|---------|----------|
| 📄 requirements.txt | `requirements.txt` | Standard pip |
| 🔒 requirements-frozen.txt | `requirements-frozen.txt` | Reproducible install with SHA-256 hashes |
| 📋 JSON | `packages.json` | Machine-readable package list |
| 🐳 Dockerfile | `Dockerfile` + `requirements.txt` | Docker container |
| 🐳 docker-compose.yml | 3 files | Docker Compose |
| 📦 pyproject.toml | `pyproject.toml` | Modern Python packaging |
| 🐍 environment.yml | `environment.yml` | Conda compatibility |
| 📋 Clipboard | — | Quick copy-paste |

**Import** does the reverse — pick a `requirements.txt`-style file and
VenvStudio installs everything in it into the current environment,
using the right command for that environment's type (`pip install -r`,
`uv pip install -r`, `poetry install`, `conda install --file`) — the
same "show the real command" philosophy as everywhere else in the app.

---

## ⬇️ Python Downloader

Download standalone Python builds straight from VenvStudio — no system install,
no admin rights needed.

**Five sources, tried in order until one answers:**

| Source | What it serves |
|:-------|:---------------|
| **Astral** *(default)* | [python-build-standalone](https://github.com/astral-sh/python-build-standalone) via GitHub Releases — the same builds `uv` uses |
| **GitHub Releases** | Same builds, fetched directly |
| **python.org** | Official CPython source tarballs |
| **SourceForge** | Mirror — often faster in some regions |
| **Custom URL** | Point it anywhere you like |

The default chain is Astral → GitHub → python.org: if one is unreachable or slow,
VenvStudio moves to the next on its own. Pick your preferred source in
**Settings → Python**.

**Install target:**

- **User Install** — no admin required, stored in VenvStudio config
- **System Install** — Windows (`C:\Program Files`), Linux (`/opt/python`), macOS (`/usr/local/python`)

---

## 🏗️ Build from Source

```bash
pip install pyinstaller PySide6 Pillow
python build.py
```

GitHub Actions builds the Windows and Linux (AppImage) binaries on every tagged release, and the macOS one when a machine for it is available.

---

## 🧱 Code Structure

<!-- CODE-STRUCTURE:BEGIN -->

134 Python files under `src/`, 110,334 lines in all.

| Package | Files | What is in it |
|---|---|---|
| `src/` | 3 | application entry point and package root |
| `src/commands/` | 10 |  |
| `src/core/` | 26 | everything that works without a window: environments, pip/uv/poetry/pdm/hatch/pixi/conda drivers, the conflict resolver, the Python downloader, config |
| `src/gui/` | 64 | the interface: pages, dialogs, the launcher, settings mixins, themes |
| `src/utils/` | 9 | constants, the i18n tables, platform helpers, logging |
| `src/utils/i18n_data/` | 22 | one dictionary per language |

The ten longest modules, which is also the queue for splitting them up:

- `src/gui/learn_content.py` — 4,244 lines
- `src/gui/settings_toolchain.py` — 2,882 lines
- `src/utils/i18n_data/learn_tr.py` — 2,879 lines
- `src/utils/i18n_data/learn_fr.py` — 2,704 lines
- `src/utils/i18n_data/learn_de.py` — 2,690 lines
- `src/utils/platform_utils.py` — 2,687 lines
- `src/utils/i18n_data/learn_es.py` — 2,626 lines
- `src/utils/i18n_data/learn_pt.py` — 2,611 lines
- `src/utils/i18n_data/learn_ru.py` — 2,555 lines
- `src/gui/env_dialog.py` — 2,537 lines

Every class and function, with the file and line it is defined on, is in [PROJECT_MAP.md](PROJECT_MAP.md) — generated by `tools/gen_project_map.py`, so it cannot drift from the source. This section is generated by the same script.

<!-- CODE-STRUCTURE:END -->

---

## 📝 License

[LGPL-3.0](LICENSE)

---

<div align="center">

**Made with ❤️ by [Bayram Kotan](https://bayramkotan.com) · [Kotan Tech](https://kotan.tech)**

[Website](https://venvstudio.com) · [GitHub](https://github.com/bayramkotan/VenvStudio) · [PyPI](https://pypi.org/project/venvstudio/) · [Releases](https://github.com/bayramkotan/VenvStudio/releases) · [Issues](https://github.com/bayramkotan/VenvStudio/issues)

⭐ **If VenvStudio helps you, give it a star!** ⭐

</div>
