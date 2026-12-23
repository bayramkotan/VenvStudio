"""
VenvStudio - Constants and Popular Package Catalog
"""

from src.utils import data_files as _data_files

APP_NAME = "VenvStudio"
APP_VERSION = "1.6.134"

# ─── Environment cache schema ───────────────────────────────────────────────
# B213. env_cache.json used to be deleted whenever APP_VERSION changed, so
# the first launch after every release did a full rescan of every
# environment. What the cache holds -- python_version, package_count, size
# -- has nothing to do with VenvStudio's version, so the comparison is made
# against this number instead. Raise it ONLY when the meaning of a cached
# field changes; the next launch then drops the cache once, as intended.
ENV_CACHE_SCHEMA = 3
# Caches written by a VenvStudio older than this are dropped whatever the
# recorded schema says. v1.4.96 is where the pip-list race was fixed, which
# is the reason the wipe existed in the first place.
ENV_CACHE_MIN_VERSION = "1.4.96"
# B243: this block used to appear twice, verbatim. Same values both times,
# so nothing behaved differently -- but two definitions of one constant is
# a thing to edit twice and remember to.

# ─── Shared Package Cache ─────────────────────────────────────────────────────
# Default path for pip/uv shared download cache.
# pip  → --cache-dir <path>
# uv   → UV_CACHE_DIR env var
import os as _os
DEFAULT_SHARED_CACHE_DIR = str(_os.path.join(_os.path.expanduser("~"), ".venvstudio", "pkg-cache"))
APP_DESCRIPTION = "Lightweight Python Virtual Environment Manager"
APP_AUTHOR = "VenvStudio Team"

# ─── Educational: Preset Descriptions ────────────────────────────────────────
# Shown on preset cards to explain what each preset is for and who should use it.

PRESET_DESCRIPTIONS = {
    "📊 Data Science Starter": (
        "Essential tools for data analysis and visualization. "
        "Includes NumPy for numerical computing, Pandas for data manipulation, "
        "Matplotlib for plotting, Scikit-learn for ML, and Jupyter for interactive notebooks. "
        "Perfect for beginners starting their data science journey."
    ),
    "🌐 Web API (FastAPI)": (
        "Build modern, high-performance REST APIs. "
        "FastAPI provides automatic API documentation (Swagger UI), "
        "Pydantic handles data validation, SQLAlchemy manages databases, "
        "and Uvicorn serves your application. Great for backend development."
    ),
    "🌐 Web App (Django)": (
        "Full-featured web application framework with batteries included. "
        "Django provides ORM, admin panel, authentication, and templating out of the box. "
        "Includes PostgreSQL support and Celery for background tasks."
    ),
    "🌐 Web App (Flask)": (
        "Lightweight and flexible web framework. "
        "Flask gives you the basics and lets you choose your own tools. "
        "Includes SQLAlchemy for database, CORS support, and Gunicorn for production serving."
    ),
    "🤖 ML Starter": (
        "Machine learning essentials for building and evaluating models. "
        "Scikit-learn provides classification, regression, and clustering algorithms. "
        "XGBoost adds powerful gradient boosting. Jupyter enables interactive experimentation."
    ),
    "👁️ Computer Vision": (
        "Tools for image processing and object detection. "
        "OpenCV handles image/video operations, Pillow for image manipulation, "
        "YOLOv8 (Ultralytics) for real-time object detection, "
        "and PyTorch + TorchVision for deep learning models."
    ),
    "🧪 Testing Suite": (
        "Professional testing tools for Python projects. "
        "Pytest is the standard testing framework, pytest-cov measures code coverage, "
        "Factory Boy creates test fixtures, and Faker generates realistic test data."
    ),
    "🛠️ Dev Essentials": (
        "Code quality tools every Python developer should use. "
        "Black auto-formats your code, Flake8 checks for style issues, "
        "MyPy catches type errors before runtime, isort organizes imports, "
        "and pre-commit runs checks automatically on every git commit."
    ),
    "🔬 NLP Toolkit": (
        "Natural Language Processing tools for text analysis. "
        "Transformers provides pre-trained models (BERT, GPT, etc.), "
        "NLTK for tokenization and linguistic analysis, "
        "spaCy for production-ready NLP pipelines. "
        "⚠️ spaCy requires Python 3.10+ on Windows."
    ),
    "🖥️ GUI Development": (
        "Build desktop applications with Python. "
        "PySide6 is the official Qt for Python binding — create professional cross-platform GUIs. "
        "PyInstaller packages your app into a standalone .exe or .app file."
    ),
    "📊 Visualization Suite": (
        "Advanced data visualization libraries. "
        "Matplotlib for static plots, Seaborn for statistical graphics, "
        "Plotly for interactive charts, Bokeh for web-based dashboards, "
        "and Altair for declarative visualizations."
    ),
    "🧪 JupyterLab Full": (
        "Complete JupyterLab setup with interactive widgets. "
        "JupyterLab is the next-generation notebook interface. "
        "ipywidgets adds interactive controls (sliders, buttons, dropdowns) to your notebooks."
    ),
    "📈 Time Series (Classic)": (
        "Statistical time series analysis and forecasting. "
        "Statsmodels for ARIMA/SARIMAX, pmdarima for auto-ARIMA, "
        "Prophet for trend/seasonality decomposition, "
        "sktime for unified ML, tsfresh for automatic feature extraction."
    ),
    "📈 Time Series (Deep Learning)": (
        "Neural network-based time series forecasting. "
        "PyTorch Forecasting for temporal fusion transformers, "
        "Darts for easy-to-use forecasting models, "
        "NeuralForecast for state-of-the-art neural models, "
        "GluonTS for probabilistic forecasting."
    ),
    "💰 Financial Analysis": (
        "Quantitative finance and portfolio analysis. "
        "yfinance downloads market data, QuantLib prices derivatives, "
        "TA-Lib computes technical indicators, arch models volatility, "
        "quantstats and pyfolio-reloaded report portfolio performance, "
        "mplfinance draws candlestick charts."
    ),
    "💰 Financial LLM": (
        "Fine-tune large language models for financial applications. "
        "Transformers + PEFT for parameter-efficient fine-tuning, "
        "bitsandbytes for quantization (reduce memory usage), "
        "Accelerate for distributed training."
    ),
    "🕸️ Web Scraping": (
        "Crawl and extract data from websites. Scrapy for large crawls, Playwright for JavaScript-heavy pages, BeautifulSoup and lxml for parsing."
    ),
    "⚡ Async Backend": (
        "High-throughput async API stack. FastAPI with async PostgreSQL (asyncpg), SQLAlchemy, HTTPX, and Celery for background tasks."
    ),
    "🗣️ LLM App Starter": (
        "Build applications on top of large language models. OpenAI and Anthropic clients, LangChain orchestration, and ChromaDB for embeddings."
    ),
    "🧠 Deep Learning (PyTorch)": (
        "Train neural networks with PyTorch. Lightning for structured training loops, timm for image models, TensorBoard for monitoring."
    ),
    "🧠 Deep Learning (JAX)": (
        "High-performance deep learning with JAX. Flax for neural networks and Optax for optimizers — great for research and TPUs."
    ),
    "🎨 Audio Processing": (
        "Analyze and manipulate audio. Librosa for music/audio analysis, SoundFile and PyDub for I/O and editing."
    ),
    "🎬 Video Processing": (
        "Edit and process video. MoviePy for editing, ImageIO and OpenCV for frame-level work."
    ),
    "🗺️ Geospatial Analysis": (
        "Work with geographic data. GeoPandas and Shapely for geometry, Folium for maps, Rasterio for raster data."
    ),
    "🧬 Bioinformatics": (
        "Analyze biological data. Biopython for sequences, Scanpy and AnnData for single-cell analysis."
    ),
    "🎮 Game Dev (Pygame)": (
        "Build 2D games with Pygame — a mature, beginner-friendly cross-platform game library."
    ),
    "🎮 Game Dev (Arcade)": (
        "Modern 2D game development with Arcade — a cleaner, Pythonic alternative to Pygame."
    ),
    "📄 PDF & Documents": (
        "Generate and parse documents. pypdf and pdfplumber for PDFs, python-docx and openpyxl for Office files, WeasyPrint for HTML-to-PDF."
    ),
    "📚 Documentation Site": (
        "Build project documentation. MkDocs with the Material theme for Markdown docs, Sphinx for API references."
    ),
    "📊 Data Engineering": (
        "Build data pipelines. PyArrow and DuckDB for fast columnar data, Polars for DataFrames, Prefect for orchestration."
    ),
    "🔬 Data Science Full": (
        "A complete data science toolkit — NumPy, Pandas, SciPy, visualization, Scikit-learn, JupyterLab, and Polars."
    ),
    "🛠️ Modern Dev (Ruff)": (
        "Fast modern Python tooling. Ruff for linting/formatting, mypy for types, pytest for tests, pre-commit hooks."
    ),
    "🧪 Testing Full": (
        "Comprehensive testing stack. pytest with coverage, mocking, parallel runs, async support, Hypothesis, and Faker."
    ),
    "🌐 Full-Stack (Reflex)": (
        "Build full web apps in pure Python with Reflex — no JavaScript required — plus SQLModel for the database."
    ),
    "📈 Interactive Dashboard": (
        "Create data dashboards fast. Streamlit for the UI, Plotly and Altair for interactive charts."
    ),
    "🔌 Messaging (Kafka)": (
        "Event streaming with Apache Kafka. kafka-python client plus Pydantic for message schemas."
    ),
    "💬 Bot Development": (
        "Build chat bots. python-telegram-bot and discord.py for Telegram and Discord, with async HTTP support."
    ),
    "🔐 Security Toolkit": (
        "Security and cryptography tools. cryptography and bcrypt for encryption, PyJWT for tokens, nmap and scapy for networking."
    ),
    "☁️ AWS Cloud": (
        "Interact with AWS services. boto3 and botocore SDKs plus the AWS CLI."
    ),
    "🐳 DevOps Toolkit": (
        "Automate infrastructure. Docker SDK, Fabric and Paramiko for SSH, YAML config, Rich output."
    ),
    "🤖 Computer Vision (Full)": (
        "Complete computer vision stack. OpenCV, Pillow, scikit-image, Albumentations augmentation, and PyTorch with Ultralytics YOLO."
    ),
    "📝 NLP (Transformers)": (
        "Modern NLP with Hugging Face Transformers, Datasets, and Tokenizers, plus spaCy and NLTK."
    ),
    "🔭 Astronomy & Astrophysics": (
        "Python tools for astronomy and astrophysics. "
        "Astropy as the core framework, AstroQuery for catalog access, "
        "Astroplan for observation planning, Reproject for WCS reprojection, "
        "and Matplotlib for sky maps and spectra."
    ),
    "⚛️ Physics Simulation": (
        "Simulate physical systems in Python. "
        "SciPy for ODEs and linear algebra, SymPy for symbolic math, "
        "Pint for unit handling, Matplotlib for visualizations, "
        "and QuTiP for quantum mechanics simulations."
    ),
    "🧪 Computational Chemistry": (
        "Molecular modeling and computational chemistry. "
        "RDKit for cheminformatics and molecular manipulation, "
        "MDAnalysis for molecular dynamics trajectories, "
        "Mendeleev for element data, and ASE (Atomic Simulation Environment) "
        "for atomistic simulations."
    ),
    "🌍 Climate & Earth Science": (
        "Analyze climate and Earth science data. "
        "Xarray for labeled N-D arrays (NetCDF/HDF5), Cartopy for map projections, "
        "cfgrib for GRIB files, MetPy for meteorological calculations, "
        "and Pandas for time series."
    ),
    "🔬 Scientific Computing (SciPy Stack)": (
        "The full scientific Python stack. "
        "NumPy for arrays, SciPy for algorithms (optimization, FFT, signal processing), "
        "SymPy for symbolic math, Matplotlib for plotting, "
        "Pandas for data, and Numba for JIT-compiled fast loops."
    ),
}

# ─── Educational: Launcher Tooltips ──────────────────────────────────────────
# Detailed tooltips for launcher cards — shown on hover.
# Format: {package_name: "tooltip text"}

LAUNCHER_TOOLTIPS = {
    "jupyterlab": (
        "🔬 JupyterLab — Interactive Computing Environment\n\n"
        "JupyterLab is a web-based IDE for notebooks, code, and data.\n"
        "You can write Python code in cells, see results instantly,\n"
        "mix code with visualizations and Markdown text.\n\n"
        "💡 Perfect for: data exploration, prototyping, teaching\n"
        "🌐 Opens in your browser at http://localhost:8888"
    ),
    "notebook": (
        "📓 Jupyter Notebook — Classic Notebook Interface\n\n"
        "The original Jupyter Notebook — simple, document-centric.\n"
        "Each notebook is a .ipynb file with code cells and outputs.\n\n"
        "💡 Perfect for: quick experiments, sharing analysis\n"
        "🌐 Opens in your browser at http://localhost:8888"
    ),
    "orange3": (
        "🍊 Orange Data Mining — Visual Programming\n\n"
        "Build data analysis workflows by connecting visual blocks.\n"
        "No coding required! Drag-and-drop widgets for classification,\n"
        "clustering, visualization, and more.\n\n"
        "💡 Perfect for: learning ML concepts, quick prototyping\n"
        "⚠️ Requires PyQt5 (installed automatically)"
    ),
    "spyder": (
        "🕷️ Spyder IDE — Scientific Python IDE\n\n"
        "A MATLAB-like development environment for Python.\n"
        "Features variable explorer, integrated plots, debugger,\n"
        "and IPython console.\n\n"
        "💡 Perfect for: scientific computing, data analysis"
    ),
    "ipython": (
        "🐍 IPython — Enhanced Python Shell\n\n"
        "A powerful interactive Python shell with:\n"
        "• Tab completion and syntax highlighting\n"
        "• Magic commands (%timeit, %run, %matplotlib)\n"
        "• Rich history and auto-indentation\n\n"
        "💡 Perfect for: quick testing, learning Python interactively"
    ),
    "streamlit": (
        "🎈 Streamlit — Data Apps in Minutes\n\n"
        "Turn Python scripts into interactive web apps.\n"
        "Just use st.write(), st.slider(), st.plot() etc.\n"
        "No HTML/CSS/JS knowledge needed!\n\n"
        "💡 Perfect for: dashboards, data demos, ML model showcases\n"
        "🌐 Opens at http://localhost:8501"
    ),
    "gradio": (
        "🤗 Gradio — ML Demo Builder\n\n"
        "Create web interfaces for ML models in 3 lines of code.\n"
        "Supports text, image, audio, video inputs/outputs.\n"
        "Share your demo with a public link instantly.\n\n"
        "💡 Perfect for: ML model demos, AI prototypes\n"
        "🌐 Opens at http://localhost:7860"
    ),
    "dash": (
        "📊 Dash by Plotly — Analytical Dashboards\n\n"
        "Build interactive analytical web apps with Python.\n"
        "Combines Plotly charts with HTML components.\n"
        "Reactive callbacks update charts automatically.\n\n"
        "💡 Perfect for: business dashboards, data reporting\n"
        "🌐 Opens at http://localhost:8050"
    ),
    "panel": (
        "🔲 Panel — HoloViz Dashboard Toolkit\n\n"
        "Create dashboards and data apps from notebooks or scripts.\n"
        "Works with Matplotlib, Plotly, Bokeh, and more.\n\n"
        "💡 Perfect for: scientific dashboards, interactive reports"
    ),
    "voila": (
        "📓 Voilà — Notebooks as Web Apps\n\n"
        "Turns Jupyter notebooks into standalone web applications.\n"
        "Hides all code cells — only shows outputs and widgets.\n\n"
        "💡 Perfect for: sharing analysis with non-technical users"
    ),
    "mlflow": (
        "🧪 MLflow — ML Experiment Tracking\n\n"
        "Track experiments, compare model metrics, manage models.\n"
        "Log parameters, metrics, and artifacts for every run.\n"
        "Built-in model registry for versioning.\n\n"
        "💡 Perfect for: ML experimentation, model management\n"
        "🌐 Opens at http://localhost:5000"
    ),
    "tensorboard": (
        "📈 TensorBoard — Training Visualization\n\n"
        "Visualize training metrics, model graphs, embeddings.\n"
        "Works with TensorFlow, PyTorch, and other frameworks.\n"
        "Select a log directory to see training progress.\n\n"
        "💡 Perfect for: monitoring deep learning training\n"
        "🌐 Opens at http://localhost:6006"
    ),
    "fastapi": (
        "⚡ FastAPI — Modern Web API Framework\n\n"
        "Build APIs with automatic documentation (Swagger UI).\n"
        "Type hints → automatic validation and serialization.\n"
        "Async support for high-performance applications.\n\n"
        "💡 Perfect for: REST APIs, microservices, backends\n"
        "🌐 API docs at http://localhost:8000/docs"
    ),
    "datasette": (
        "🗄️ Datasette — Explore SQLite Databases\n\n"
        "Instantly publish and explore SQLite databases as a web app.\n"
        "Browse tables, run SQL queries, export data as JSON/CSV.\n\n"
        "💡 Perfect for: data exploration, publishing open data\n"
        "🌐 Opens at http://localhost:8001"
    ),
    "marimo": (
        "🌊 Marimo — Reactive Notebook\n\n"
        "A next-generation Python notebook where every cell is reactive.\n"
        "Change a variable and all dependent cells update automatically.\n"
        "Notebooks run as scripts, apps, or slides too.\n\n"
        "💡 Perfect for: interactive data exploration, reproducible analysis\n"
        "🌐 Opens at http://localhost:2718"
    ),
    "r_console": (
        "📐 R Console — Statistical Computing\n\n"
        "R is the leading language for statistical analysis and data science.\n"
        "Thousands of packages via CRAN for statistics, ML, and visualization.\n\n"
        "💡 Perfect for: statistics, bioinformatics, academic research\n"
        "⚠️ Requires R to be installed: https://cran.r-project.org"
    ),
    "rstudio": (
        "🎯 RStudio — R Development Environment\n\n"
        "The most popular IDE for R with integrated console, plots,\n"
        "environment inspector, package manager, and R Markdown support.\n\n"
        "💡 Perfect for: data analysis, statistical modeling, reporting\n"
        "⚠️ Requires RStudio: https://posit.co/download/rstudio-desktop"
    ),
    "ollama": (
        "🦙 Ollama — Local LLM Runner\n\n"
        "Run large language models locally on your own hardware.\n"
        "Supports Llama 3, Mistral, Gemma, Phi, Qwen, and many more.\n"
        "Starts an OpenAI-compatible API at http://localhost:11434\n\n"
        "💡 Perfect for: private AI, offline LLMs, API integration\n"
        "⚠️ Requires Ollama: https://ollama.com"
    ),
    "dbeaver": (
        "🦫 DBeaver — Universal Database Manager\n\n"
        "Connect to PostgreSQL, MySQL, SQLite, MongoDB, and 80+ databases.\n"
        "Visual query builder, ER diagrams, data export/import.\n\n"
        "💡 Perfect for: database exploration, SQL development\n"
        "⚠️ Requires DBeaver: https://dbeaver.io"
    ),
    "quarto": (
        "📝 Quarto — Scientific Publishing System\n\n"
        "Create documents, slides, websites, and books from notebooks.\n"
        "Supports Python, R, Julia, and Observable JS in one document.\n"
        "Output to HTML, PDF, Word, Reveal.js, and more.\n\n"
        "💡 Perfect for: research reports, technical documentation\n"
        "⚠️ Requires Quarto: https://quarto.org"
    ),
    "jamovi": (
        "🧩 jamovi — Point-and-Click Statistics\n\n"
        "A free, open SPSS alternative with a clean modern interface.\n"
        "Runs on R under the hood — no coding needed.\n"
        "Descriptives, t-tests, ANOVA, regression, factor analysis and more.\n\n"
        "💡 Perfect for: students, researchers, SPSS/SPSS migrants\n"
        "⚠️ System install — VenvStudio will auto-install if not found"
    ),
    "jasp": (
        "📊 JASP — Bayesian & Frequentist Statistics\n\n"
        "Beautiful free statistics software with Bayesian analysis.\n"
        "Point-and-click interface with publication-ready output.\n"
        "Covers t-tests, ANOVA, regression, SEM, meta-analysis and more.\n\n"
        "💡 Perfect for: academic research, Bayesian inference\n"
        "⚠️ System install — VenvStudio will auto-install if not found"
    ),
    "shiny": (
        "✨ Shiny — Reactive Web Apps in Pure Python\n\nPosit's Shiny for Python builds interactive web apps with\nreactive outputs — no HTML/JS required.\n\n💡 Perfect for: dashboards, data apps, interactive reports\n🌐 Opens in your browser at http://localhost:8000"
    ),
    "nicegui": (
        "🎯 NiceGUI — Web UI with Python\n\nCreate buttons, charts, tables, 3D scenes and more with a\nfriendly Python API. Runs in the browser.\n\n💡 Perfect for: dashboards, control panels, quick UIs\n🌐 Opens in your browser at http://localhost:8080"
    ),
    "bokeh": (
        "🌈 Bokeh — Interactive Visualization Server\n\nServe interactive plots and data apps that update in the\nbrowser. Great for streaming and large datasets.\n\n💡 Perfect for: interactive charts, live dashboards\n🌐 Opens in your browser at http://localhost:5006"
    ),
    "chainlit": (
        "💬 Chainlit — Conversational AI UIs\n\nBuild chat interfaces for LLM apps quickly, with streaming,\nmessage history and rich elements.\n\n💡 Perfect for: chatbots, LLM demos, RAG frontends\n🌐 Opens in your browser at http://localhost:8000"
    ),
}

# ─── Educational: UI Tooltips ────────────────────────────────────────────────
# Tooltips for buttons, labels, and UI elements throughout the app.

UI_TOOLTIPS = {
    # Main Window — Sidebar
    "sidebar_packages": "📦 Manage packages in your virtual environments.\nInstall, uninstall, and update Python packages.",
    "sidebar_environments": "📁 View and manage your virtual environments.\nCreate, delete, clone, rename, and export envs.",
    "sidebar_settings": "⚙️ Configure VenvStudio.\nTheme, language, Python versions, terminal, CLI tools.",

    # Environments Page
    "btn_new_env": "➕ Create a new virtual environment.\n\n💡 A virtual environment (venv) is an isolated Python installation.\nPackages installed in one venv don't affect others.",
    "btn_refresh": "🔄 Refresh the environment list.\nRe-scans the base directory for new or changed envs.",
    "btn_manage_pkgs": "📦 Open the package manager for this environment.\nInstall, uninstall, and update packages.",
    "btn_terminal": "🖥️ Open a terminal with this environment activated.\n\n💡 The terminal will automatically run the activation command\nso you can use Python and pip directly.",
    "btn_clone": "📋 Create a copy of this environment.\nA new env is created with the same packages installed.",
    "btn_rename": "✏️ Rename this environment.\nCreates a new env with the same packages and removes the old one.",
    "btn_export": "📤 Export this environment's packages.\nChoose from: requirements.txt, Dockerfile, docker-compose.yml,\npyproject.toml, environment.yml, or clipboard.",
    "btn_delete": "🗑️ Delete this environment permanently.\n⚠️ This cannot be undone!",
    "btn_make_default": "⭐ Set as default environment.\nThis env will be opened automatically when VenvStudio starts.",

    # Package Panel
    "env_selector": "🔄 Select which virtual environment to manage.\nPackages shown below belong to the selected env.",
    "btn_open_terminal": "🖥️ Open a terminal with this env activated.\n\n💡 Equivalent command:\n  source venv/bin/activate  (Linux/Mac)\n  .\\Scripts\\Activate.ps1    (Windows)",
    "tab_launch": "🚀 Launch installed applications.\nStart Jupyter, Streamlit, Gradio, and other tools\ndirectly from VenvStudio.",
    "tab_installed": "📦 View all installed packages.\nSelect packages to uninstall or check for updates.",
    "tab_catalog": "📚 Browse popular Python packages by category.\nClick to install packages you need.",
    "tab_presets": "⚡ Install pre-configured package sets.\nOne click to install a complete development stack.",
    "tab_manual": "✏️ Manually install packages by name.\nType package names separated by spaces or newlines.\n\n💡 You can paste from pip install commands — VenvStudio\nwill automatically extract the package names.",

    # Quick Launch
    "ql_section": "⚡ Quick Launch\nLaunch installed apps directly from the sidebar.\nSelect an environment from the dropdown below.",
}

# ─── Educational: Concept Explanations ───────────────────────────────────────
# Short explanations for concepts that appear in the UI.

EDUCATIONAL_HINTS = {
    "what_is_venv": (
        "💡 What is a Virtual Environment?\n\n"
        "A virtual environment (venv) is an isolated Python installation.\n"
        "Each venv has its own packages — installing NumPy in one venv\n"
        "doesn't affect other venvs or your system Python.\n\n"
        "This prevents version conflicts between projects.\n"
        "For example, Project A needs Django 4.2 and Project B needs Django 5.0\n"
        "— each can have its own venv with the right version."
    ),
    "what_is_pip": (
        "💡 What is pip?\n\n"
        "pip is Python's package installer. It downloads and installs\n"
        "packages from PyPI (Python Package Index) — a repository\n"
        "of over 500,000 Python packages.\n\n"
        "Common commands:\n"
        "  pip install numpy      — install a package\n"
        "  pip uninstall numpy    — remove a package\n"
        "  pip list               — show installed packages\n"
        "  pip freeze             — export package versions"
    ),
    "what_is_pypi": (
        "💡 What is PyPI?\n\n"
        "PyPI (Python Package Index) is the official repository\n"
        "for Python packages. When you run 'pip install numpy',\n"
        "pip downloads it from pypi.org.\n\n"
        "🌐 Browse packages: https://pypi.org"
    ),
    "what_is_requirements": (
        "💡 What is requirements.txt?\n\n"
        "A text file listing all packages and their versions.\n"
        "Used to recreate the same environment on another machine.\n\n"
        "  pip freeze > requirements.txt   — export\n"
        "  pip install -r requirements.txt — import\n\n"
        "This is how teams share their project dependencies."
    ),
}

#: The package catalogue the Packages tab shows and vs search / vs catalog
#: / vs show read. B275: the 736-line literal that used to sit here is now
#: package_catalog.json next to this file, and the Rust core reads the same
#: file. The shape is unchanged -- {category: {"icon", "packages":
#: [{"name", "desc"}]}} -- so every call site reads it exactly as before.
PACKAGE_CATALOG = _data_files.load_package_catalog()

PRESETS = {
    "📊 Data Science Starter": ["numpy", "pandas", "matplotlib", "scikit-learn", "jupyter"],
    "🌐 Web API (FastAPI)": ["fastapi", "uvicorn", "sqlalchemy", "pydantic", "python-dotenv"],
    "🌐 Web App (Django)": ["django", "psycopg2-binary", "djangorestframework", "celery"],
    "🌐 Web App (Flask)": ["flask", "sqlalchemy", "flask-cors", "gunicorn"],
    "🤖 ML Starter": ["numpy", "pandas", "scikit-learn", "matplotlib", "jupyter", "xgboost"],
    "👁️ Computer Vision": ["opencv-python", "pillow", "scikit-image", "ultralytics", "torch", "torchvision"],
    "🧪 Testing Suite": ["pytest", "pytest-cov", "pytest-asyncio", "factory-boy", "faker"],
    "🛠️ Dev Essentials": ["black", "flake8", "mypy", "isort", "pre-commit", "pytest"],
    "🔬 NLP Toolkit": ["transformers", "nltk", "spacy", "pandas", "numpy"],
    "🖥️ GUI Development": ["PySide6", "pyinstaller"],
    "📊 Visualization Suite": ["matplotlib", "seaborn", "plotly", "bokeh", "altair"],
    "🧪 JupyterLab Full": ["jupyterlab", "ipywidgets", "numpy", "pandas", "matplotlib"],
    "📈 Time Series (Classic)": ["statsmodels", "pmdarima", "prophet", "sktime", "tsfresh", "pandas", "numpy"],
    "📈 Time Series (Deep Learning)": ["pytorch-forecasting", "darts", "neuralforecast", "gluonts", "transformers", "torch"],
    # B157. MEASURED against PyPI on 2026-09-25, not guessed:
    #   pyfolio 0.9.2        sdist ONLY, last release 2019 -- its
    #                        versioneer.py calls configparser.SafeConfigParser,
    #                        removed in Python 3.12, so the build dies before
    #                        pip gets anywhere. Replaced by pyfolio-reloaded.
    #   zipline-reloaded     wheels stop at cp313; on 3.14 pip compiles it and
    #                        fails. Dropped -- a backtesting engine is a preset
    #                        of its own, not a line in this one.
    # Everything below has a wheel for cp314.
    "💰 Financial Analysis": ["yfinance", "pandas", "numpy", "matplotlib",
                              "statsmodels", "quantlib", "ta-lib", "arch",
                              "quantstats", "pyfolio-reloaded",
                              "empyrical-reloaded", "mplfinance"],
    "💰 Financial LLM": ["transformers", "datasets", "peft", "bitsandbytes", "accelerate", "sentencepiece", "pandas"],
    "🕸️ Web Scraping": ["scrapy", "playwright", "beautifulsoup4", "lxml", "requests", "pandas"],
    "⚡ Async Backend": ["fastapi", "uvicorn", "asyncpg", "sqlalchemy", "pydantic", "httpx", "celery"],
    "🗣️ LLM App Starter": ["openai", "anthropic", "langchain", "tiktoken", "chromadb", "python-dotenv"],
    "🧠 Deep Learning (PyTorch)": ["torch", "torchvision", "lightning", "timm", "numpy", "matplotlib", "tensorboard"],
    "🧠 Deep Learning (JAX)": ["jax", "flax", "optax", "numpy", "matplotlib"],
    "🎨 Audio Processing": ["librosa", "soundfile", "pydub", "numpy", "scipy", "matplotlib"],
    "🎬 Video Processing": ["moviepy", "imageio", "opencv-python", "pillow", "numpy"],
    "🗺️ Geospatial Analysis": ["geopandas", "shapely", "folium", "rasterio", "pyproj", "pandas"],
    "🧬 Bioinformatics": ["biopython", "scanpy", "anndata", "numpy", "pandas", "matplotlib"],
    "🎮 Game Dev (Pygame)": ["pygame", "numpy", "pillow"],
    "🎮 Game Dev (Arcade)": ["arcade", "pillow", "numpy"],
    "📄 PDF & Documents": ["pypdf", "pdfplumber", "python-docx", "openpyxl", "reportlab", "weasyprint"],
    "📚 Documentation Site": ["mkdocs", "mkdocs-material", "sphinx", "jinja2"],
    "📊 Data Engineering": ["pyarrow", "duckdb", "polars", "sqlalchemy", "prefect", "pandas"],
    "🔬 Data Science Full": ["numpy", "pandas", "scipy", "matplotlib", "seaborn", "scikit-learn", "jupyterlab", "statsmodels", "polars"],
    "🛠️ Modern Dev (Ruff)": ["ruff", "mypy", "pytest", "pytest-cov", "pre-commit", "black"],
    "🧪 Testing Full": ["pytest", "pytest-cov", "pytest-mock", "pytest-xdist", "pytest-asyncio", "hypothesis", "faker", "responses"],
    "🌐 Full-Stack (Reflex)": ["reflex", "sqlmodel", "httpx", "python-dotenv"],
    "📈 Interactive Dashboard": ["streamlit", "plotly", "pandas", "numpy", "altair"],
    "🔌 Messaging (Kafka)": ["kafka-python", "pydantic", "python-dotenv"],
    "💬 Bot Development": ["python-telegram-bot", "discord.py", "aiohttp", "python-dotenv"],
    "🔐 Security Toolkit": ["cryptography", "bcrypt", "pyjwt", "python-nmap", "scapy"],
    "☁️ AWS Cloud": ["boto3", "botocore", "awscli", "python-dotenv"],
    "🐳 DevOps Toolkit": ["docker", "fabric", "paramiko", "pyyaml", "rich"],
    "🤖 Computer Vision (Full)": ["opencv-python", "pillow", "scikit-image", "albumentations", "torch", "torchvision", "ultralytics"],
    "📝 NLP (Transformers)": ["transformers", "datasets", "tokenizers", "sentencepiece", "torch", "spacy", "nltk"],
    "🔭 Astronomy & Astrophysics": ["astropy", "astroquery", "astroplan", "reproject", "matplotlib", "numpy", "scipy"],
    "⚛️ Physics Simulation": ["scipy", "sympy", "numpy", "pint", "matplotlib", "qutip"],
    "🧪 Computational Chemistry": ["rdkit", "mdanalysis", "mendeleev", "ase", "numpy", "matplotlib"],
    "🌍 Climate & Earth Science": ["xarray", "cartopy", "cfgrib", "metpy", "pandas", "numpy", "matplotlib"],
    "🔬 Scientific Computing (SciPy Stack)": ["numpy", "scipy", "sympy", "matplotlib", "pandas", "numba"],
}

COMMAND_HINTS = {
    "install": "pip install {packages}",
    "uninstall": "pip uninstall -y {packages}",
    "list": "pip list --format=json",
    "freeze": "pip freeze > requirements.txt",
    "import_req": "pip install -r requirements.txt",
    "create_venv": "python -m venv {name}",
    "activate_win": r"{path}\Scripts\Activate.ps1",
    "activate_unix": "source {path}/bin/activate",
    "clone": "pip freeze > req.txt && python -m venv {target} && pip install -r req.txt",
}
# ─── Conflict Rules ──────────────────────────────────────────────
# Known package incompatibilities with Python versions and env types.
# Used by the pre-flight installer check and the Conflict Manager dialog.
#
# B275: the 218 rules and their 19 aliases were 1,959 lines of literal
# here. They now live in conflict_rules.json next to this file, which is
# the file the Rust core reads as well -- one list, not two copies to
# drift apart.
#
# The field list that used to be written out here had gone stale: it
# described max_python, min_python, blocked_envs, note and severity, and
# never mentioned category, alternative or latest_python, all three of
# which rules have carried for some time. The current list is in that
# file's "_about" block and is enforced by data_files.RULE_FIELDS, so a
# field can no longer be documented in one place and read in another.
#
# tools/audit_conflict_rules.py checks the file: offline for rules that
# contradict themselves, and with --online against what PyPI actually
# publishes today.
#
# Sources: PyPI classifiers, GitHub issues, personal testing (2026-08),
# re-measured against PyPI 2026-12-13.
CONFLICT_RULES, CONFLICT_RULES_ALIASES = _data_files.load_conflict_rules()
