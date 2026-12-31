//! clone, rename and export: an environment under another name, or as a
//! file somebody else can build it from.

use crate::commands::{bad_name, create, find, freeze_text, no_installer, pip, plain, python_of,
                      CreateArgs};
use clap::{Args, ValueEnum};
use serde_json::json;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::Stdio;
use venvstudio_core::env::{self, Env};

#[derive(Args)]
pub struct CloneArgs {
    source: String,
    target: String,
}

#[derive(Args)]
pub struct RenameArgs {
    old: String,
    new: String,
    /// Install everything again under the new name, then delete the old one
    #[arg(long)]
    full: bool,
}

#[derive(Clone, Copy, PartialEq, ValueEnum)]
pub enum Format {
    Requirements,
    Dockerfile,
    Compose,
    Pyproject,
    Conda,
    Json,
}

#[derive(Args)]
pub struct ExportArgs {
    env: String,
    #[arg(short, long, value_enum, default_value = "requirements")]
    format: Format,
    /// A file, or a directory to put it in. Without it: print the text
    #[arg(short, long)]
    output: Option<PathBuf>,
}

/// The interpreter an environment was made from (B308): a copy of a 3.11
/// environment on 3.13 would be given pins made for 3.11.
fn base_python(env: &Path) -> Option<PathBuf> {
    let home = env::cfg_value(env, &["home"]);
    if home.is_empty() {
        return None;
    }
    let version = env::cfg_version(env);
    let short = version.split('.').take(2).collect::<Vec<_>>().join(".");
    [format!("python{short}"), "python3".into(), "python".into(), "python.exe".into()].iter()
        .map(|name| Path::new(&home).join(name)).find(|p| p.is_file())
}

fn taken(name: &str) -> bool {
    let exists = env::base_dir(&env::settings()).join(name).exists()
        || env::list().iter().any(|e| e.name == name);
    if exists {
        eprintln!("Error: environment '{name}' already exists.");
    }
    exists
}

fn copy(source: &Env, target: &str) -> i32 {
    // Read first: an environment nobody can read is not worth starting on.
    let Some(mut asked) = pip(source, &["freeze"]) else { return no_installer(source) };
    let wanted = match asked.stdin(Stdio::null()).output() {
        Ok(done) if done.status.success() => done.stdout,
        Ok(done) => {
            eprintln!("Error: could not read the packages of '{}':\n{}", source.name,
                      String::from_utf8_lossy(&done.stderr).trim());
            return 1;
        }
        Err(why) => {
            eprintln!("Error: could not read the packages of '{}': {why}", source.name);
            return 1;
        }
    };
    let python = base_python(&source.path);
    let code = create(&CreateArgs::like(target, &source.kind, python.as_deref()));
    if code != 0 {
        return code;
    }
    if wanted.iter().all(u8::is_ascii_whitespace) {
        return 0;
    }
    let made = find(target);
    let file = made.path.join("requirements_clone.txt");
    if let Err(why) = fs::write(&file, &wanted) {
        eprintln!("Error: {}: {why}", file.display());
        return 1;
    }
    let Some(mut c) = pip(&made, &["install", "-r", &file.to_string_lossy()]) else {
        return no_installer(&made);
    };
    let done = c.status();
    let _ = fs::remove_file(&file);
    env::forget(&made.path);
    if !matches!(done, Ok(status) if status.success()) {
        eprintln!("Error: '{target}' was made, but not every package could be installed.");
        return 1;
    }
    0
}

pub fn clone(args: &CloneArgs) -> i32 {
    let source = find(&args.source);
    if !plain(&source, "clone") {
        return 1;
    }
    if bad_name(&args.target) {
        return 2;
    }
    if taken(&args.target) {
        return 1;
    }
    let code = copy(&source, &args.target);
    if code == 0 {
        out!("Environment '{}' cloned to '{}'.", args.source, args.target);
    }
    code
}

/// The old place is written inside: pyvenv.cfg, the first line of every
/// script, activate. Links are left alone, they lead out of here.
fn relocate(dir: &Path, old: &Path) -> std::io::Result<()> {
    let (from, to) = (old.to_string_lossy().into_owned(), dir.to_string_lossy().into_owned());
    let mut files = vec![dir.join("pyvenv.cfg")];
    files.extend(fs::read_dir(env::bin_dir(dir)).into_iter().flatten().flatten().map(|e| e.path()));
    for file in files {
        if !fs::symlink_metadata(&file).map(|m| m.is_file()).unwrap_or(false) {
            continue;
        }
        let body = fs::read(&file)?;
        let changed = replace(&body, from.as_bytes(), to.as_bytes());
        if changed != body {
            fs::write(&file, changed)?;
        }
    }
    Ok(())
}

/// Every `from` that is the whole of a path or a directory of it: in
/// "/venv/ml-lab", "/venv/ml" is neither.
fn replace(body: &[u8], from: &[u8], to: &[u8]) -> Vec<u8> {
    let mut out = Vec::with_capacity(body.len());
    let mut i = 0;
    while i < body.len() {
        let ends = body.get(i + from.len())
            .is_none_or(|c| !(c.is_ascii_alphanumeric() || b"-_.".contains(c) || *c >= 0x80));
        if !from.is_empty() && body[i..].starts_with(from) && ends {
            out.extend_from_slice(to);
            i += from.len();
        } else {
            out.push(body[i]);
            i += 1;
        }
    }
    out
}

pub fn rename(args: &RenameArgs) -> i32 {
    let e = find(&args.old);
    if !plain(&e, "rename") {
        return 1;
    }
    if bad_name(&args.new) {
        return 2;
    }
    if taken(&args.new) {
        return 1;
    }
    if args.full {
        if !e.path.join("pyvenv.cfg").is_file() {
            eprintln!("Error: {} does not look like an environment.", e.path.display());
            return 1;
        }
        let code = copy(&e, &args.new);
        if code != 0 {
            eprintln!("'{}' is untouched.", args.old);
            return code;
        }
        env::drop_entry(&e.path);
        if let Err(why) = fs::remove_dir_all(&e.path) {
            eprintln!("Error: '{}' is ready, but {} could not be deleted: {why}",
                      args.new, e.path.display());
            return 1;
        }
    } else {
        let path = env::base_dir(&env::settings()).join(&args.new);
        if let Err(why) = fs::rename(&e.path, &path) {
            eprintln!("Error: {}: {why}", e.path.display());
            return 1;
        }
        env::drop_entry(&e.path);
        env::drop_entry(&path);
        if let Err(why) = relocate(&path, &e.path) {
            eprintln!("Error: '{}' was moved, but a script in it could not be rewritten: {why}\n\
                       Try: vs-core rename {} OTHER --full", args.new, args.new);
            return 1;
        }
    }
    out!("Environment '{}' renamed to '{}'.", args.old, args.new);
    0
}

// ── export: the same text as src/core/env_export_text.py ───────────────

const HEADER: &str = "# Auto-generated by VenvStudio\n";

fn lines(freeze: &str) -> Vec<&str> {
    freeze.trim().lines().map(str::trim)
        .filter(|l| !l.is_empty() && !l.starts_with('#')).collect()
}

fn requirements(freeze: &str) -> String {
    let text = freeze.trim();
    if text.is_empty() { String::new() } else { format!("{text}\n") }
}

fn compose_dockerfile(python: &str) -> String {
    format!("FROM python:{python}-slim\nWORKDIR /app\nCOPY requirements.txt .\n\
             RUN pip install --no-cache-dir -r requirements.txt\nCOPY . .\n")
}

fn render(format: Format, name: &str, freeze: &str, python: &str) -> String {
    match format {
        Format::Requirements => requirements(freeze),
        Format::Dockerfile => format!(
            "{HEADER}FROM python:{python}-slim\n\nWORKDIR /app\n\n\
             RUN apt-get update && apt-get install -y --no-install-recommends \\\n    gcc \\\n    \
             && rm -rf /var/lib/apt/lists/*\n\nCOPY requirements.txt .\n\
             RUN pip install --no-cache-dir -r requirements.txt\n\nCOPY . .\n\n\
             # CMD [\"python\", \"main.py\"]\n"),
        Format::Compose => format!(
            "{HEADER}services:\n  app:\n    build: .\n    container_name: myapp\n    ports:\n      \
             - \"8000:8000\"\n    volumes:\n      - .:/app\n    environment:\n      \
             - PYTHONUNBUFFERED=1\n"),
        Format::Pyproject => {
            let deps: Vec<String> = lines(freeze).iter().map(|l| if l.starts_with('-') {
                format!("    # {l}")
            } else {
                format!("    \"{}\",", l.replace('\\', "\\\\").replace('"', "\\\""))
            }).collect();
            format!("[build-system]\nrequires = [\"setuptools>=68.0\", \"wheel\"]\n\
                     build-backend = \"setuptools.build_meta\"\n\n[project]\n\
                     name = \"myproject\"\nversion = \"0.1.0\"\nrequires-python = \">={python}\"\n\
                     dependencies = [\n{}\n]\n", deps.join("\n"))
        }
        Format::Conda => {
            let deps: Vec<String> = lines(freeze).iter().map(|l| format!("    - {l}")).collect();
            format!("name: myenv\nchannels:\n  - defaults\n  - conda-forge\ndependencies:\n  \
                     - python={python}\n  - pip\n  - pip:\n{}\n", deps.join("\n"))
        }
        Format::Json => {
            let packages: Vec<_> = lines(freeze).iter().map(|l| match l.split_once("==") {
                Some((n, v)) => json!({"name": n.trim(), "version": v.trim()}),
                None => json!({"name": l, "version": ""}),
            }).collect();
            let data = json!({"environment": name, "python_version": python,
                              "package_count": packages.len(), "packages": packages});
            serde_json::to_string_pretty(&data).unwrap_or_default() + "\n"
        }
    }
}

fn default_name(format: Format) -> &'static str {
    match format {
        Format::Requirements => "requirements.txt",
        Format::Dockerfile => "Dockerfile",
        Format::Compose => "docker-compose.yml",
        Format::Pyproject => "pyproject.toml",
        Format::Conda => "environment.yml",
        Format::Json => "environment.json",
    }
}

pub fn export(args: &ExportArgs) -> i32 {
    let e = find(&args.env);
    let Some(freeze) = freeze_text(&e, "export") else { return 1 };
    if freeze.trim().is_empty() && args.format != Format::Json {
        eprintln!("'{}' has no packages installed; nothing to export.", e.name);
        return 1;
    }
    let python = match python_of(&e) {
        v if v.is_empty() => "3.12".to_string(),
        v => v,
    };
    let text = render(args.format, &e.name, &freeze, &python);
    let Some(output) = &args.output else {
        out!("{}", text.trim_end_matches('\n'));
        return 0;
    };
    let file = if output.is_dir() { output.join(default_name(args.format)) } else { output.clone() };
    let folder = file.parent().map(Path::to_path_buf).unwrap_or_default();
    let mut files = vec![(file, text)];
    if args.format == Format::Compose {
        files.push((folder.join("Dockerfile"), compose_dockerfile(&python)));
    }
    if [Format::Compose, Format::Dockerfile].contains(&args.format) {
        files.push((folder.join("requirements.txt"), requirements(&freeze)));
    }
    if !folder.as_os_str().is_empty() {
        if let Err(why) = fs::create_dir_all(&folder) {
            eprintln!("Error: {}: {why}", folder.display());
            return 1;
        }
    }
    for (path, body) in &files {
        if let Err(why) = fs::write(path, body) {
            eprintln!("Error: {}: {why}", path.display());
            return 1;
        }
        out!("Wrote {}", path.display());
    }
    0
}

#[cfg(test)]
mod tests {
    use super::replace;

    #[test]
    fn a_neighbour_with_a_longer_name_is_left_alone() {
        let body = b"#!/venv/ml/bin/python\n/venv/ml-lab/bin /venv/ml";
        assert_eq!(replace(body, b"/venv/ml", b"/venv/new"),
                   b"#!/venv/new/bin/python\n/venv/ml-lab/bin /venv/new");
    }
}
