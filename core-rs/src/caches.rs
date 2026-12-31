//! What the tools have left on this disk, and what of it can go.
//!
//! The table is src/core/tool_caches.py's. A cache can be deleted and the
//! tool fills it again. Data cannot: it is what somebody installed, and
//! poetry keeps it inside a directory called cache. Data is listed with its
//! size, and there is no way to remove it from here.

use crate::commands::confirm;
use crate::print_json;
use clap::Args;
use serde_json::json;
use std::collections::HashSet;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::Stdio;
use venvstudio_core::env::{self, var, WINDOWS};
use venvstudio_core::machine::{self, command};

#[derive(Args)]
pub struct CacheArgs {
    /// Clean every cache, or one tool's
    #[arg(long, value_name = "TOOL", num_args = 0..=1, default_missing_value = "all")]
    clean: Option<String>,
    #[arg(short, long)]
    yes: bool,
    #[arg(long)]
    json: bool,
}

struct Row {
    tool: &'static str,
    data: bool,
    label: &'static str,
    path: PathBuf,
    /// The tool's own command for it; None: the directory is removed.
    clean: Option<(PathBuf, Vec<&'static str>)>,
    size: u64,
}

fn dir(name: &str, fallback: PathBuf) -> PathBuf {
    var(name).map(PathBuf::from).unwrap_or(fallback)
}

fn table() -> Vec<(&'static str, bool, &'static str, Vec<PathBuf>)> {
    let home = env::home();
    if WINDOWS {
        let local = dir("LOCALAPPDATA", home.join("AppData").join("Local"));
        let roaming = dir("APPDATA", home.join("AppData").join("Roaming"));
        let poetry = local.join("pypoetry").join("Cache");
        return vec![
            ("pip", false, "cache", vec![local.join("pip").join("Cache")]),
            ("uv", false, "cache", vec![local.join("uv").join("cache")]),
            ("poetry", false, "cache", vec![poetry.join("cache"), poetry.join("artifacts")]),
            ("poetry", true, "virtualenvs", vec![poetry.join("virtualenvs")]),
            ("pdm", false, "cache", vec![local.join("pdm").join("Cache")]),
            ("hatch", false, "cache", vec![local.join("hatch").join("Cache")]),
            ("hatch", true, "environments", vec![local.join("hatch").join("Data").join("env")]),
            ("pixi", false, "cache", vec![local.join("rattler").join("cache")]),
            ("conda", false, "pkgs", conda(&home)),
            ("pipx", false, "cache", vec![local.join("pipx").join("Cache")]),
            ("pipx", true, "applications", vec![local.join("pipx")]),
            ("venvstudio", false, "cache", vec![roaming.join("VenvStudio").join("cache")]),
        ];
    }
    let mac = cfg!(target_os = "macos");
    let cache = dir("XDG_CACHE_HOME", home.join(".cache"));
    let data = dir("XDG_DATA_HOME", home.join(".local").join("share"));
    let own = if mac { home.join("Library").join("Caches") } else { cache.clone() };
    let poetry = own.join("pypoetry");
    vec![
        ("pip", false, "cache", vec![own.join("pip")]),
        ("uv", false, "cache", vec![cache.join("uv")]),
        ("poetry", false, "cache", vec![poetry.join("cache"), poetry.join("artifacts")]),
        ("poetry", true, "virtualenvs", vec![poetry.join("virtualenvs")]),
        ("pdm", false, "cache", vec![cache.join("pdm")]),
        ("hatch", false, "cache", vec![cache.join("hatch")]),
        ("hatch", true, "environments", vec![data.join("hatch").join("env")]),
        ("pixi", false, "cache", vec![cache.join("rattler"), cache.join("pixi")]),
        ("conda", false, "pkgs", conda(&home)),
        ("pipx", false, "cache", vec![cache.join("pipx")]),
        ("pipx", true, "applications", vec![data.join("pipx"), home.join(".local").join("pipx")]),
        ("venvstudio", false, "cache", vec![cache.join("venvstudio")]),
    ]
}

fn conda(home: &Path) -> Vec<PathBuf> {
    [".conda", "micromamba", ".mamba"].iter().map(|d| home.join(d).join("pkgs")).collect()
}

/// (where the tool says its cache is, the command that empties it).
fn ask(tool: &str) -> Option<(PathBuf, PathBuf, Vec<&'static str>)> {
    let (program, words, clean) = match tool {
        "pip" => (machine::pythons().into_iter().next()?.1, vec!["-m", "pip", "cache", "dir"],
                  vec!["-m", "pip", "cache", "purge"]),
        "uv" => (machine::find_tool("uv")?, vec!["cache", "dir"], vec!["cache", "clean"]),
        _ => return None,
    };
    let done = command(&program).args(words).stdin(Stdio::null()).output().ok()?;
    if !done.status.success() {
        return None;
    }
    let text = String::from_utf8_lossy(&done.stdout).into_owned();
    let path = PathBuf::from(text.lines().rev().map(str::trim).find(|l| !l.is_empty())?);
    path.is_absolute().then_some((path, program, clean))
}

fn rows() -> Vec<Row> {
    let mut seen = HashSet::new();
    let mut out = vec![];
    for (tool, data, label, mut paths) in table() {
        let mut clean = None;
        if let Some((told, program, words)) = ask(tool) {
            paths.retain(|p| *p != told);
            paths.insert(0, told);
            clean = Some((program, words));
        }
        for path in paths {
            let Ok(real) = fs::canonicalize(&path) else { continue };
            if !real.is_dir() || !seen.insert(real.to_string_lossy().to_lowercase()) {
                continue;
            }
            let size = env::size(&path);
            out.push(Row { tool, data, label, path, clean: clean.clone(), size });
        }
    }
    out
}

/// As vs writes it: whole bytes, and one decimal above that.
fn human(bytes: u64) -> String {
    if bytes < 1024 {
        return format!("{bytes} B");
    }
    let mut size = bytes as f64;
    for unit in ["B", "KB", "MB", "GB"] {
        if size < 1024.0 {
            return format!("{size:.1} {unit}");
        }
        size /= 1024.0;
    }
    format!("{size:.1} TB")
}

fn empty(row: &Row) -> Result<(), String> {
    if let Some((program, words)) = &row.clean {
        let done = command(program).args(words).stdin(Stdio::null()).output()
            .map_err(|e| e.to_string())?;
        return if done.status.success() { Ok(()) }
               else { Err(String::from_utf8_lossy(&done.stderr).trim().to_string()) };
    }
    fs::remove_dir_all(&row.path).map_err(|e| e.to_string())
}

pub fn cache(args: &CacheArgs) -> i32 {
    let rows = rows();
    if args.json {
        return print_json(rows.iter().map(|r| json!({
            "tool": r.tool, "kind": if r.data { "data" } else { "cache" }, "label": r.label,
            "path": r.path, "size_bytes": r.size,
            "cleaned_by": if r.data { "none" } else if r.clean.is_some() { "command" }
                          else { "delete" },
        })).collect());
    }
    if rows.is_empty() {
        out!("Nothing found on this machine.");
        return 0;
    }
    out!("{:<12}{:<22}{:>10}  PATH", "TOOL", "WHAT", "SIZE");
    for r in &rows {
        let kind = if r.data { "data" } else { "cache" };
        let what = if r.label == kind { kind.to_string() } else { format!("{kind} / {}", r.label) };
        out!("{:<12}{:<22}{:>10}  {}", r.tool, what, human(r.size), r.path.display());
    }
    let free: u64 = rows.iter().filter(|r| !r.data).map(|r| r.size).sum();
    out!();
    out!("{} in all, {} can be freed.", human(rows.iter().map(|r| r.size).sum()), human(free));
    let Some(which) = &args.clean else {
        if free > 0 {
            out!("Clean it with: vs-core cache --clean");
        }
        return 0;
    };
    let targets: Vec<&Row> = rows.iter()
        .filter(|r| !r.data && (which == "all" || which == r.tool)).collect();
    if targets.is_empty() {
        eprintln!("No cache for '{which}'.");
        return 1;
    }
    if !args.yes && !confirm(&format!("Clean {} cache(s)?", targets.len())) {
        out!("Aborted.");
        return 1;
    }
    let (mut freed, mut failed) = (0, 0);
    for row in targets {
        match empty(row) {
            Ok(()) => freed += row.size,
            Err(why) => {
                failed += 1;
                eprintln!("  failed: {}: {why}", row.tool);
            }
        }
    }
    out!("Freed {}.", human(freed));
    i32::from(failed > 0)
}
