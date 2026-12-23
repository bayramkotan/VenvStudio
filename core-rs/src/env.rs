//! Which environments are on this machine, and what is in them.
//!
//! The Python side is `list_venvs_fast` in src/core/venv_manager.py. This
//! gives the same names, kinds, versions, counts and paths in the same
//! order, and tools/check_rust_parity.py compares the two on environments
//! it makes for the purpose. Two differences are deliberate:
//!
//! * Nothing here writes while looking. The Python side files markers and a
//!   cache as it goes; a listing from this binary leaves the disk alone.
//! * Everything is read from disk. No interpreter and no pip is started, so
//!   a listing works on a machine whose Python has gone.

use serde_json::Value;
use std::collections::BTreeMap;
use std::env;
use std::fs;
use std::path::{Path, PathBuf};

pub const WINDOWS: bool = cfg!(windows);

#[derive(Debug, Clone)]
pub struct Env {
    pub name: String,
    pub kind: String,
    pub python: String,
    pub packages: usize,
    pub path: PathBuf,
    pub broken: bool,
}

pub fn var(name: &str) -> Option<String> {
    env::var(name).ok().filter(|v| !v.is_empty())
}

pub fn home() -> PathBuf {
    // HOME is not consulted on Windows: Python's Path.home() is not either.
    let name = if WINDOWS { "USERPROFILE" } else { "HOME" };
    PathBuf::from(var(name).unwrap_or_default())
}

pub fn config_dir() -> PathBuf {
    let base = if WINDOWS {
        var("APPDATA").map(PathBuf::from).unwrap_or_else(|| home().join("AppData").join("Roaming"))
    } else if cfg!(target_os = "macos") {
        home().join("Library").join("Application Support")
    } else {
        var("XDG_CONFIG_HOME").map(PathBuf::from).unwrap_or_else(|| home().join(".config"))
    };
    base.join("VenvStudio")
}

fn read_json(path: &Path) -> Option<Value> {
    serde_json::from_str(&fs::read_to_string(path).ok()?).ok()
}

fn text<'a>(value: &'a Value, key: &str) -> &'a str {
    value.get(key).and_then(Value::as_str).unwrap_or("")
}

pub fn settings() -> Value {
    read_json(&config_dir().join("settings.json")).unwrap_or(Value::Null)
}

pub fn base_dir(settings: &Value) -> PathBuf {
    match text(settings, "venv_base_dir") {
        "" if WINDOWS => PathBuf::from("C:/venv"),
        "" => home().join("venv"),
        chosen => PathBuf::from(chosen),
    }
}

/// A path set under Settings > Paths, when its switch is on.
fn chosen_path(settings: &Value, enabled: &str, key: &str) -> Option<PathBuf> {
    let on = settings.get(enabled).and_then(Value::as_bool).unwrap_or(false);
    Some(text(settings, key)).filter(|p| on && !p.is_empty()).map(PathBuf::from)
}

fn pipx_home(settings: &Value) -> Option<PathBuf> {
    if let Some(p) = chosen_path(settings, "pipx_home_enabled", "pipx_home") {
        return Some(p);
    }
    if let Some(p) = var("PIPX_HOME").map(PathBuf::from).filter(|p| p.is_dir()) {
        return Some(p);
    }
    let share = var("XDG_DATA_HOME").map(PathBuf::from)
        .unwrap_or_else(|| home().join(".local").join("share"));
    let mut places = vec![share.join("pipx")];
    places.extend(var("LOCALAPPDATA").map(|p| Path::new(&p).join("pipx")));
    places.push(home().join(".local").join("pipx"));
    places.push(home().join("pipx"));
    places.extend(var("APPDATA").map(|p| Path::new(&p).join("pipx")));
    places.iter().find(|p| p.join("venvs").is_dir())
        .or_else(|| places.iter().find(|p| p.is_dir()))
        .cloned()
}

fn poetry_home(settings: &Value) -> PathBuf {
    if let Some(p) = chosen_path(settings, "poetry_venvs_path_enabled", "poetry_venvs_path") {
        return p;
    }
    if WINDOWS {
        let base = var("LOCALAPPDATA").or_else(|| var("APPDATA")).unwrap_or_default();
        Path::new(&base).join("pypoetry").join("Cache").join("virtualenvs")
    } else if cfg!(target_os = "macos") {
        home().join("Library/Caches/pypoetry/virtualenvs")
    } else {
        home().join(".cache/pypoetry/virtualenvs")
    }
}

/// `pppp` from `pppp-InEhWoJ9-py3.14`, and anything else unchanged (B141).
pub fn poetry_name(dir: &str) -> &str {
    let Some((head, version)) = dir.rsplit_once("-py") else { return dir };
    let numbers: Vec<&str> = version.split('.').collect();
    if numbers.len() != 2
        || numbers.iter().any(|n| n.is_empty() || !n.bytes().all(|b| b.is_ascii_digit())) {
        return dir;
    }
    // Eight characters of hash, which may themselves contain a hyphen.
    let bytes = head.as_bytes();
    if bytes.len() < 10 || bytes[bytes.len() - 9] != b'-' {
        return dir;
    }
    let hash = &bytes[bytes.len() - 8..];
    if hash.iter().all(|b| b.is_ascii_alphanumeric() || matches!(b, b'-' | b'_')) {
        &head[..head.len() - 9]
    } else {
        dir
    }
}

fn dirs_in(path: &Path) -> Vec<PathBuf> {
    let mut found: Vec<PathBuf> = fs::read_dir(path).into_iter().flatten().flatten()
        .map(|e| e.path()).filter(|p| p.is_dir()).collect();
    if WINDOWS {
        // Python compares Windows paths without case.
        found.sort_by_key(|p| p.to_string_lossy().to_lowercase());
    } else {
        found.sort();
    }
    found
}

fn file_name(path: &Path) -> String {
    path.file_name().map(|n| n.to_string_lossy().into_owned()).unwrap_or_default()
}

/// The value of `key` in pyvenv.cfg.
pub fn cfg_value(env: &Path, keys: &[&str]) -> String {
    let bytes = fs::read(env.join("pyvenv.cfg")).unwrap_or_default();
    for line in String::from_utf8_lossy(&bytes).lines() {
        if let Some((key, value)) = line.split_once('=') {
            if keys.contains(&key.trim()) {
                return value.trim().to_string();
            }
        }
    }
    String::new()
}

/// "3.13.13" from pyvenv.cfg, whatever release level follows it (B296).
pub fn cfg_version(env: &Path) -> String {
    let raw = cfg_value(env, &["version", "version_info"]);
    let digits: Vec<&str> = raw.split('.')
        .take_while(|p| !p.is_empty() && p.bytes().all(|b| b.is_ascii_digit())).collect();
    if digits.is_empty() { raw } else { digits.join(".") }
}

/// The directory that holds bin/ or Scripts/ (B301): PDM and pixi keep the
/// environment inside the project.
pub fn root(env: &Path) -> PathBuf {
    let is_env = |p: &Path| p.join("pyvenv.cfg").is_file() || p.join("conda-meta").is_dir();
    if !is_env(env) {
        for inner in [env.join(".venv"), env.join(".pixi").join("envs").join("default")] {
            if is_env(&inner) {
                return inner;
            }
        }
    }
    env.to_path_buf()
}

pub fn bin_dir(env: &Path) -> PathBuf {
    root(env).join(if WINDOWS { "Scripts" } else { "bin" })
}

pub fn interpreter(env: &Path) -> PathBuf {
    if let Some(marker) = read_json(&env.join(".venvstudio_env")) {
        if text(&marker, "type") == "pipx" && Path::new(text(&marker, "python_path")).exists() {
            return PathBuf::from(text(&marker, "python_path"));
        }
    }
    if WINDOWS {
        let (at_root, scripts) = (root(env).join("python.exe"), bin_dir(env).join("python.exe"));
        return if at_root.exists() && !scripts.exists() { at_root } else { scripts };
    }
    bin_dir(env).join("python")
}

/// Every site-packages directory of an environment.
fn site_packages(env: &Path) -> Vec<PathBuf> {
    let root = root(env);
    let mut found = vec![root.join("Lib").join("site-packages")];
    for lib in ["lib", "lib64"] {
        for dir in dirs_in(&root.join(lib)) {
            if file_name(&dir).starts_with("python") {
                found.push(dir.join("site-packages"));
            }
        }
    }
    found.retain(|p| p.is_dir());
    found
}

/// Distinct names with a .dist-info or .egg-info: count_installed_packages.
pub fn count_packages(env: &Path) -> usize {
    let mut names = std::collections::HashSet::new();
    for site in site_packages(env) {
        for entry in fs::read_dir(site).into_iter().flatten().flatten() {
            let name = entry.file_name().to_string_lossy().into_owned();
            if name.ends_with(".dist-info") || name.ends_with(".egg-info") {
                names.insert(name.split('-').next().unwrap_or("").to_lowercase());
            }
        }
    }
    names.len()
}

/// PEP 503: runs of -, _ and . are one hyphen.
pub fn canon(name: &str) -> String {
    let mut out = String::new();
    for c in name.trim().chars() {
        if matches!(c, '-' | '_' | '.') {
            if !out.ends_with('-') {
                out.push('-');
            }
        } else {
            out.extend(c.to_lowercase());
        }
    }
    out
}

#[derive(Debug, Clone, Default)]
pub struct Package {
    pub name: String,
    pub version: String,
    /// What it needs, canonical, without the optional extras.
    pub requires: Vec<String>,
}

/// What is installed, from the metadata every installer leaves (PEP 376).
pub fn packages(env: &Path) -> BTreeMap<String, Package> {
    let mut found = BTreeMap::new();
    if env.join("venvs").is_dir() && !env.join("pyvenv.cfg").is_file() {
        // pipx: one environment per application, named after it.
        for app in dirs_in(&env.join("venvs")) {
            let key = canon(&file_name(&app));
            if let Some(package) = packages(&app).remove(&key) {
                found.insert(key, package);
            }
        }
        return found;
    }
    for site in site_packages(env) {
        for info in dirs_in(&site) {
            if !file_name(&info).ends_with(".dist-info") {
                continue;
            }
            let Ok(bytes) = fs::read(info.join("METADATA")) else { continue };
            let mut package = Package::default();
            for line in String::from_utf8_lossy(&bytes).lines() {
                if line.trim().is_empty() {
                    break; // the end of the headers
                }
                if let Some(v) = line.strip_prefix("Name:") {
                    package.name = v.trim().to_string();
                } else if let Some(v) = line.strip_prefix("Version:") {
                    package.version = v.trim().to_string();
                } else if let Some(v) = line.strip_prefix("Requires-Dist:") {
                    let (head, marker) = v.split_once(';').unwrap_or((v, ""));
                    if marker.contains("extra") && marker.contains("==") {
                        continue;
                    }
                    let name: String = head.trim().chars()
                        .take_while(|c| c.is_ascii_alphanumeric() || matches!(c, '.' | '_' | '-'))
                        .collect();
                    if !name.is_empty() {
                        package.requires.push(canon(&name));
                    }
                }
            }
            if !package.name.is_empty() {
                found.entry(canon(&package.name)).or_insert(package);
            }
        }
    }
    found
}

/// {package being removed: who needs it and stays}, one step deep.
pub fn dependents(env: &Path, removing: &[String]) -> Vec<(String, Vec<String>)> {
    let installed = packages(env);
    let going: Vec<String> = removing.iter()
        .map(|p| canon(&crate::conflict::normalise(p))).collect();
    let mut out = Vec::new();
    for (asked, key) in removing.iter().zip(&going) {
        let needed_by: Vec<String> = installed.iter()
            .filter(|(name, p)| !going.contains(name) && p.requires.contains(key))
            .map(|(name, _)| name.clone()).collect();
        if !needed_by.is_empty() {
            out.push((asked.clone(), needed_by));
        }
    }
    out
}

fn conda_packages(env: &Path) -> usize {
    fs::read_dir(root(env).join("conda-meta")).into_iter().flatten().flatten()
        .filter(|e| e.path().extension().is_some_and(|x| x == "json")).count()
}

/// One directory of the environments folder.
fn describe(path: &Path) -> Option<Env> {
    let mut env = Env {
        name: file_name(path),
        kind: "venv".into(),
        python: String::new(),
        packages: 0,
        path: path.to_path_buf(),
        broken: false,
    };
    let marker_file = path.join(".venvstudio_env");
    if marker_file.exists() {
        let marker = read_json(&marker_file).unwrap_or(Value::Null);
        let kind = match text(&marker, "type") { "" => "system_tools", k => k };
        // B199: a tools marker on something with a pyvenv.cfg is a mislabel.
        if !(kind == "system_tools" && path.join("pyvenv.cfg").is_file()) {
            if kind == "pipx" || kind == "poetry" {
                return None; // listed from their own homes
            }
            env.kind = kind.to_string();
            let recorded = text(&marker, "python_version").to_string();
            let or_cfg = |v: String, p: &Path| if v.is_empty() { cfg_version(&root(p)) } else { v };
            match kind {
                "system_tools" => {}
                "conda" => {
                    env.python = recorded;
                    env.packages = conda_packages(path);
                }
                "pixi" => {
                    env.python = recorded;
                    env.packages = conda_packages(path) + count_packages(path);
                }
                _ => {
                    let real = PathBuf::from(text(&marker, "hatch_env_path"));
                    if kind == "hatch" && real.is_dir() {
                        env.path = real;
                    }
                    env.python = or_cfg(recorded, &env.path);
                    env.packages = count_packages(&env.path);
                }
            }
            return Some(env);
        }
    }
    if interpreter(path).exists() {
        env.python = cfg_version(path);
        env.packages = count_packages(path);
    } else if path.join("pyvenv.cfg").is_file() {
        env.broken = true;
        env.python = cfg_version(path);
        env.packages = count_packages(path);
    } else {
        env.kind = "system_tools".into();
    }
    Some(env)
}

/// Every environment VenvStudio manages, in the order it lists them.
pub fn list() -> Vec<Env> {
    let settings = settings();
    let base = base_dir(&settings);
    let mut found = Vec::new();
    if !base.exists() {
        return found;
    }

    if let Some(home) = pipx_home(&settings) {
        let marker_file = home.join(".venvstudio_env");
        if marker_file.exists() {
            let marker = read_json(&marker_file).unwrap_or(Value::Null);
            found.push(Env {
                name: match text(&marker, "name") { "" => "pipx".into(), n => n.to_string() },
                kind: "pipx".into(),
                python: text(&marker, "python_version").to_string(),
                packages: dirs_in(&home.join("venvs")).len(),
                path: home,
                broken: false,
            });
        }
    }

    for path in dirs_in(&poetry_home(&settings)) {
        let dir = file_name(&path);
        let shown = fs::read_to_string(path.join(".venvstudio_display_name")).unwrap_or_default();
        found.push(Env {
            name: match shown.trim() { "" => poetry_name(&dir).to_string(), n => n.to_string() },
            kind: "poetry".into(),
            python: cfg_version(&path),
            packages: count_packages(&path),
            path,
            broken: false,
        });
    }

    let mut places = dirs_in(&base);
    let in_base: Vec<String> = places.iter().map(|p| file_name(p)).collect();
    if let Some(Value::Array(rows)) = read_json(&config_dir().join("custom_env_locations.json")) {
        places.extend(rows.iter().map(|r| PathBuf::from(text(r, "path"))).filter(|p| p.is_dir()));
    }
    found.extend(places.iter().filter_map(|p| describe(p)));

    let hatch = if WINDOWS {
        Path::new(&var("APPDATA").unwrap_or_default()).join("hatch").join("env").join("virtual")
    } else {
        home().join(".local/share/hatch/env/virtual")
    };
    for project in dirs_in(&hatch) {
        if in_base.contains(&file_name(&project)) {
            continue;
        }
        let real = dirs_in(&project).iter().flat_map(|h| dirs_in(h))
            .find(|p| interpreter(p).exists());
        if let Some(path) = real {
            found.push(Env {
                name: file_name(&project),
                kind: "hatch".into(),
                python: cfg_version(&path),
                packages: count_packages(&path),
                path,
                broken: false,
            });
        }
    }
    found
}

/// The key env_cache.json files an environment under.
fn cache_key(path: &Path) -> String {
    let full = fs::canonicalize(path).unwrap_or_else(|_| path.to_path_buf());
    let key = full.to_string_lossy().replace('\\', "/");
    key.strip_prefix("//?/").unwrap_or(&key).to_string()
}

/// Tell the window that what it remembers about this environment is old
/// (B297). Written beside and moved over, as the Python side does (B224).
pub fn forget(path: &Path) {
    edit_cache(path, false)
}

/// The same for an environment that is going away (B303).
pub fn drop_entry(path: &Path) {
    edit_cache(path, true)
}

fn edit_cache(path: &Path, remove: bool) {
    let file = config_dir().join("env_cache.json");
    let Some(Value::Object(mut cache)) = read_json(&file) else { return };
    let key = cache_key(path);
    if remove {
        cache.shift_remove(&key);
    } else if let Some(entry) = cache.get_mut(&key).and_then(Value::as_object_mut) {
        entry.insert("needs_refresh".into(), 1.into());
    } else {
        return;
    }
    let temporary = file.with_extension(format!("{}.tmp", std::process::id()));
    if let Ok(body) = serde_json::to_string_pretty(&Value::Object(cache)) {
        if fs::write(&temporary, body).is_ok() && fs::rename(&temporary, &file).is_err() {
            let _ = fs::remove_file(&temporary);
        }
    }
}

/// The size of everything under `path`: links to files count, links to
/// directories are not followed. os.walk with getsize.
pub fn size(path: &Path) -> u64 {
    let mut total = 0;
    let mut waiting = vec![path.to_path_buf()];
    while let Some(dir) = waiting.pop() {
        for entry in fs::read_dir(dir).into_iter().flatten().flatten() {
            match entry.file_type() {
                Ok(kind) if kind.is_dir() => waiting.push(entry.path()),
                _ => if let Ok(meta) = fs::metadata(entry.path()) {
                    if meta.is_file() {
                        total += meta.len();
                    }
                }
            }
        }
    }
    total
}
