//! The programs on this computer: interpreters and environment tools.

use crate::env::{home, var, WINDOWS};
use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

/// The tools VenvStudio manages: MANAGED_TOOLS in src/commands/machine.py.
pub const TOOLS: [&str; 9] = ["uv", "poetry", "pdm", "hatch", "pixi", "micromamba",
                              "pipx", "conda", "mamba"];

/// A command that opens no console window and inherits no other Python.
pub fn command(program: &Path) -> Command {
    let mut c = Command::new(program);
    c.env_remove("PYTHONHOME").env_remove("PYTHONPATH");
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        c.creation_flags(0x0800_0000); // CREATE_NO_WINDOW
    }
    c
}

/// What a program printed, whichever stream it used, or "".
pub fn answer(program: &Path, args: &[&str]) -> String {
    match command(program).args(args).stdin(Stdio::null()).output() {
        Ok(out) => {
            let first = String::from_utf8_lossy(&out.stdout).trim().to_string();
            if first.is_empty() {
                String::from_utf8_lossy(&out.stderr).trim().to_string()
            } else {
                first
            }
        }
        Err(_) => String::new(),
    }
}

#[cfg(unix)]
fn runnable(path: &Path) -> bool {
    use std::os::unix::fs::PermissionsExt;
    fs::metadata(path).is_ok_and(|m| m.is_file() && m.permissions().mode() & 0o111 != 0)
}

#[cfg(not(unix))]
fn runnable(path: &Path) -> bool {
    path.is_file()
}

/// The names a program can have on disk.
fn spellings(name: &str) -> Vec<String> {
    if WINDOWS && Path::new(name).extension().is_none() {
        [".exe", ".cmd", ".bat"].iter().map(|e| format!("{name}{e}")).collect()
    } else {
        vec![name.to_string()]
    }
}

pub fn which_in(name: &str, dirs: impl IntoIterator<Item = PathBuf>) -> Option<PathBuf> {
    dirs.into_iter()
        .flat_map(|d| spellings(name).into_iter().map(move |n| d.join(n)))
        .find(|p| runnable(p))
}

pub fn path_dirs() -> Vec<PathBuf> {
    std::env::var_os("PATH").map(|p| std::env::split_paths(&p).collect()).unwrap_or_default()
}

/// The per-user copy first, then PATH, then where each installs itself.
pub fn find_tool(name: &str) -> Option<PathBuf> {
    let home = home();
    let mut dirs = Vec::new();
    if WINDOWS {
        if let Some(roaming) = var("APPDATA") {
            let python = Path::new(&roaming).join("Python");
            dirs.push(python.join("Scripts"));
            let mut versions: Vec<PathBuf> = fs::read_dir(&python).into_iter().flatten().flatten()
                .map(|e| e.path().join("Scripts")).collect();
            versions.sort();
            versions.reverse();
            dirs.extend(versions);
        }
    }
    dirs.push(home.join(".local").join("bin"));
    dirs.extend(path_dirs());
    if name == "poetry" {
        dirs.extend(var("POETRY_HOME").map(|p| Path::new(&p).join("bin")));
        dirs.push(home.join(".local/share/pypoetry/bin"));
        dirs.push(home.join("Library/Application Support/pypoetry/bin"));
        dirs.extend(var("APPDATA").map(|p| Path::new(&p).join("pypoetry").join("bin")));
    }
    dirs.push(home.join(".pixi").join("bin"));
    dirs.push(home.join(".cargo").join("bin"));
    which_in(name, dirs)
}

/// "0.11.32" from whatever shape a tool answers --version in.
pub fn version_number(text: &str) -> String {
    let line = text.trim().lines().next().unwrap_or("");
    let is_number = |w: &str| {
        let mut parts = w.split('.');
        let digits = |p: Option<&str>| {
            p.is_some_and(|p| p.starts_with(|c: char| c.is_ascii_digit()))
        };
        digits(parts.next()) && digits(parts.next())
    };
    line.split(|c: char| c.is_whitespace() || matches!(c, '(' | ')' | ','))
        .map(|w| w.trim_start_matches(|c: char| !c.is_ascii_digit()))
        .find(|w| is_number(w))
        .map(str::to_string)
        .unwrap_or_else(|| line.chars().take(24).collect())
}

/// Install directories from the registry. reg.exe rather than a crate: one
/// call, and its REG_SZ column is the same in every language of Windows.
fn registry_pythons() -> Vec<PathBuf> {
    if !WINDOWS {
        return Vec::new();
    }
    let mut found = Vec::new();
    for hive in ["HKLM", "HKCU"] {
        for key in [r"SOFTWARE\Python\PythonCore", r"SOFTWARE\WOW6432Node\Python\PythonCore"] {
            let text = answer(Path::new("reg"),
                              &["query", &format!(r"{hive}\{key}"), "/s", "/f", "InstallPath", "/k"]);
            for line in text.lines().filter(|l| l.trim_end().ends_with("InstallPath")) {
                let value = answer(Path::new("reg"), &["query", line.trim(), "/ve"]);
                if let Some((_, dir)) = value.split_once("REG_SZ") {
                    found.push(Path::new(dir.trim()).join("python.exe"));
                }
            }
        }
    }
    found
}

/// Every interpreter, newest first: find_system_pythons.
pub fn pythons() -> Vec<(String, PathBuf)> {
    let mut candidates: Vec<PathBuf> = ["python", "python3"].iter()
        .filter_map(|n| which_in(n, path_dirs())).collect();
    if WINDOWS {
        candidates.extend(registry_pythons());
        let roots = [var("PROGRAMFILES"), var("PROGRAMFILES(X86)"), var("LOCALAPPDATA"),
                     var("USERPROFILE")];
        for root in roots.into_iter().flatten() {
            for entry in fs::read_dir(root).into_iter().flatten().flatten() {
                if entry.file_name().to_string_lossy().to_lowercase().starts_with("python") {
                    candidates.push(entry.path().join("python.exe"));
                }
            }
        }
    } else {
        let home = home();
        for dir in [PathBuf::from("/usr/bin"), "/usr/local/bin".into(),
                    "/opt/homebrew/bin".into(), home.join(".local/bin"),
                    home.join(".pyenv/shims")] {
            let mut here: Vec<PathBuf> = fs::read_dir(dir).into_iter().flatten().flatten()
                .filter(|e| e.file_name().to_string_lossy().starts_with("python"))
                .map(|e| e.path()).filter(|p| p.is_file()).collect();
            here.sort();
            candidates.extend(here);
        }
    }

    let mut seen = std::collections::HashSet::new();
    let mut found: Vec<(String, PathBuf)> = Vec::new();
    for path in candidates {
        let key = path.to_string_lossy().to_lowercase();
        // The Store's stand-ins open a shop window rather than Python.
        if !path.is_file() || key.contains("windowsapps")
            || !seen.insert(if WINDOWS { key } else { path.to_string_lossy().into_owned() }) {
            continue;
        }
        let version = answer(&path, &["--version"]).replace("Python ", "");
        if version.starts_with(|c: char| c.is_ascii_digit()) {
            found.push((version, path));
        }
    }
    let key = |v: &str| -> Vec<u64> {
        v.split('.').map(|p| p.parse()).collect::<Result<_, _>>().unwrap_or_else(|_| vec![0])
    };
    found.sort_by_key(|(version, _)| std::cmp::Reverse(key(version)));
    found
}
