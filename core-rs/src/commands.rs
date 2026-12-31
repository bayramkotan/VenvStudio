//! The commands that need an environment. Same names, same --json shapes and
//! same exit codes as `vs`.

use crate::{caches, copies, exit, print_json, EXIT_REFUSED};
use clap::{Args, Subcommand};
use serde_json::{json, Value};
use std::fs;
use std::io::{BufRead, IsTerminal, Write};
use std::path::{Path, PathBuf};
use std::process::Stdio;
use venvstudio_core::env::{self, Env};
use venvstudio_core::machine::{self, command};
use venvstudio_core::{conflict, data::Data};

#[derive(Subcommand)]
pub enum EnvCommand {
    /// Every environment VenvStudio manages
    List(Json),
    /// One environment in detail
    Info(OneJson),
    /// The environment's directory, for scripts
    Path(One),
    /// The environment's interpreter, for editors and shebangs
    Python(One),
    /// PRINT the line that activates it: eval "$(vs-core activate ml)"
    Activate(ActivateArgs),
    /// Run a command inside an environment and return its exit code
    Run(RunArgs),
    /// What is installed
    Packages(OneJson),
    /// The same, as a requirements file
    Freeze(One),
    /// What has a newer release
    Outdated(OneJson),
    /// Check one environment, or all of them
    Doctor(DoctorArgs),
    /// Every Python on this machine, newest first
    Pythons(Json),
    /// Which environment tools are installed, and where
    Tools(ToolsArgs),
    /// Make an environment, with uv when there is no Python yet
    Create(CreateArgs),
    /// Delete an environment
    Delete(DeleteArgs),
    /// Copy an environment under a new name, on the same Python
    Clone(copies::CloneArgs),
    /// Rename an environment
    Rename(copies::RenameArgs),
    /// requirements, dockerfile, compose, pyproject, conda or json
    Export(copies::ExportArgs),
    /// What the tools left on this disk, and freeing it with --clean
    Cache(caches::CacheArgs),
    /// Install packages, after the conflict check
    Install(ChangeArgs),
    /// Remove packages, after asking what needs them
    Uninstall(RemoveArgs),
    /// Upgrade the named packages, or everything with --all
    Upgrade(UpgradeArgs),
}

#[derive(Args)]
pub struct Json {
    #[arg(long)]
    json: bool,
}

#[derive(Args)]
pub struct One {
    env: String,
}

#[derive(Args)]
pub struct OneJson {
    env: String,
    #[arg(long)]
    json: bool,
}

#[derive(Args)]
pub struct ActivateArgs {
    env: String,
    /// bash, zsh, fish, powershell, cmd or nu
    #[arg(short, long, default_value = "")]
    shell: String,
}

#[derive(Args)]
pub struct RunArgs {
    env: String,
    #[arg(required = true, trailing_var_arg = true, allow_hyphen_values = true)]
    cmd: Vec<String>,
}

#[derive(Args)]
pub struct DoctorArgs {
    env: Option<String>,
}

#[derive(Args)]
pub struct ToolsArgs {
    /// Do not start each tool to ask its version
    #[arg(long)]
    fast: bool,
    #[arg(long)]
    json: bool,
}

#[derive(Args)]
pub struct CreateArgs {
    name: String,
    /// venv or uv. Default: venv when there is a Python, uv when there is not
    #[arg(short = 't', long = "type", default_value = "")]
    kind: String,
    /// An interpreter, or with uv a version: 3.13
    #[arg(short, long, default_value = "")]
    python: String,
    #[arg(long)]
    no_pip: bool,
}

#[derive(Args)]
pub struct DeleteArgs {
    name: String,
    #[arg(short, long)]
    yes: bool,
}

#[derive(Args)]
pub struct ChangeArgs {
    env: String,
    #[arg(required = true)]
    packages: Vec<String>,
    /// Go ahead even if the conflict check refuses
    #[arg(short, long)]
    force: bool,
}

#[derive(Args)]
pub struct RemoveArgs {
    env: String,
    #[arg(required = true)]
    packages: Vec<String>,
    /// Do not ask when other packages need these
    #[arg(short, long)]
    yes: bool,
}

#[derive(Args)]
pub struct UpgradeArgs {
    env: String,
    packages: Vec<String>,
    #[arg(short, long)]
    all: bool,
    #[arg(short, long)]
    force: bool,
}

/// The environment called `name`, or say so and stop.
pub fn find(name: &str) -> Env {
    env::list().into_iter().find(|e| e.name == name).unwrap_or_else(|| {
        eprintln!("Error: environment '{name}' not found. Try: vs-core list");
        exit(1)
    })
}

fn minor(version: &str) -> String {
    version.split('.').take(2).collect::<Vec<_>>().join(".")
}

/// "3.12", from pyvenv.cfg or by asking the interpreter.
pub fn python_of(env: &Env) -> String {
    let known = env::cfg_version(&env::root(&env.path));
    let full = if known.is_empty() {
        machine::answer(&env::interpreter(&env.path), &["--version"]).replace("Python ", "")
    } else {
        known
    };
    minor(&full)
}

fn human(bytes: u64) -> String {
    let mut size = bytes as f64;
    for unit in ["B", "KB", "MB", "GB"] {
        if size < 1024.0 {
            return format!("{size:.1} {unit}");
        }
        size /= 1024.0;
    }
    format!("{size:.1} TB")
}

fn width<'a>(names: impl Iterator<Item = &'a str>) -> usize {
    names.map(|n| n.chars().count()).max().unwrap_or(0).max(4) + 2
}

fn list(args: &Json) -> i32 {
    let envs = env::list();
    if args.json {
        return print_json(envs.iter().map(|e| json!({
            "name": e.name, "type": e.kind, "python": e.python, "packages": e.packages,
            "path": e.path, "broken": e.broken,
        })).collect());
    }
    if envs.is_empty() {
        out!("No environments found.");
        return 0;
    }
    let w = width(envs.iter().map(|e| e.name.as_str()));
    out!("{:<w$}{:<8}{:<10}{:<10}PATH", "NAME", "TYPE", "PYTHON", "PACKAGES");
    for e in &envs {
        let python = if e.python.is_empty() { "?" } else { &e.python };
        out!("{:<w$}{:<8}{:<10}{:<10}{}", e.name, e.kind, python, e.packages, e.path.display());
    }
    0
}

fn info(args: &OneJson) -> i32 {
    let e = find(&args.env);
    let python = env::interpreter(&e.path);
    let size = env::size(&e.path);
    let count = env::packages(&e.path).len();
    if args.json {
        return print_json(json!({
            "name": e.name, "type": e.kind, "python": python_of(&e), "interpreter": python,
            "path": e.path, "packages": count, "size_bytes": size,
            "interpreter_present": python.exists(),
        }));
    }
    out!("Name         {}", e.name);
    out!("Type         {}", e.kind);
    out!("Python       {}", python_of(&e));
    out!("Interpreter  {}", python.display());
    out!("Path         {}", e.path.display());
    out!("Packages     {}", count);
    out!("Size         {}", human(size));
    if !python.exists() {
        out!();
        out!("The interpreter is missing -- this environment is broken. Try: vs-core doctor {}",
             e.name);
    }
    0
}

fn activate(args: &ActivateArgs) -> i32 {
    let e = find(&args.env);
    let guess = if env::WINDOWS {
        if env::var("PSModulePath").is_some() { "powershell" } else { "cmd" }.to_string()
    } else {
        let shell = env::var("SHELL").unwrap_or_default();
        let name = shell.rsplit('/').next().unwrap_or("");
        if ["zsh", "fish", "nu"].contains(&name) { name.to_string() } else { "bash".into() }
    };
    let shell = if args.shell.is_empty() { &guess } else { &args.shell };
    let (script, before) = match shell.as_str() {
        "bash" | "zsh" => ("activate", "source "),
        "fish" => ("activate.fish", "source "),
        "powershell" => ("Activate.ps1", ""),
        "cmd" => ("activate.bat", ""),
        "nu" => ("activate.nu", "overlay use "),
        other => {
            eprintln!("Error: unknown shell '{other}'. \
                       One of: bash, cmd, fish, nu, powershell, zsh");
            return 2;
        }
    };
    let path = env::bin_dir(&e.path).join(script).display().to_string();
    out!("{}{}", before, shell_path(&path, shell));
    0
}

/// The path as one word of the shell; untouched when it already is one.
fn shell_path(path: &str, shell: &str) -> String {
    if path.chars().all(|c| c.is_alphanumeric() || "_@+=:,./\\~-".contains(c)) {
        return path.to_string();
    }
    match shell {
        "cmd" | "nu" => format!("\"{path}\""),
        "powershell" => format!("& '{}'", path.replace('\'', "''")),
        "fish" => format!("'{}'", path.replace('\\', "\\\\").replace('\'', "\\'")),
        _ => format!("'{}'", path.replace('\'', "'\"'\"'")),
    }
}

fn run(args: &RunArgs) -> i32 {
    let e = find(&args.env);
    let words = if args.cmd[0] == "--" { &args.cmd[1..] } else { &args.cmd[..] };
    let Some((program, rest)) = words.split_first() else {
        eprintln!("Error: no command given. Example: vs-core run ml python -V");
        return 2;
    };
    let bin = env::bin_dir(&e.path);
    let mut path = vec![bin];
    path.extend(machine::path_dirs());
    // Looked up here: the search for a child's program uses this process's
    // PATH on some systems, and that is the wrong one.
    let has_dir = program.contains('/') || (env::WINDOWS && program.contains('\\'));
    let found = if has_dir { Some(PathBuf::from(program)) }
                else { machine::which_in(program, path.clone()) };
    let Some(found) = found else {
        eprintln!("Error: '{program}' not found in environment '{}'.", e.name);
        eprintln!("Try: vs-core install {} <package>", e.name);
        return 127;
    };
    let status = std::process::Command::new(found).args(rest)
        .env("VIRTUAL_ENV", env::root(&e.path))
        .env("PATH", std::env::join_paths(path).unwrap_or_default())
        .env_remove("PYTHONHOME").status();
    match status {
        Ok(status) => status.code().unwrap_or(130),
        Err(err) => {
            eprintln!("Error: '{program}': {err}");
            127
        }
    }
}

fn packages(args: &OneJson) -> i32 {
    let found = env::packages(&find(&args.env).path);
    if args.json {
        return print_json(found.values()
            .map(|p| json!({"name": p.name, "version": p.version})).collect());
    }
    if found.is_empty() {
        out!("(no packages)");
    }
    for p in found.values() {
        out!("{}=={}", p.name, p.version);
    }
    0
}

fn has_pip(env: &Env) -> bool {
    env::packages(&env.path).contains_key("pip")
}

/// `pip ARGS` for this environment: its own pip, or uv for one without.
pub(crate) fn pip(env: &Env, args: &[&str]) -> Option<std::process::Command> {
    let python = env::interpreter(&env.path);
    let uv = machine::find_tool("uv");
    if !has_pip(env) || (env.kind == "uv" && uv.is_some()) {
        let mut c = command(&uv?);
        c.arg("pip").args(args).arg("--python").arg(python);
        return Some(c);
    }
    let mut c = command(&python);
    c.args(["-m", "pip"]).args(args);
    Some(c)
}

pub(crate) fn no_installer(env: &Env) -> i32 {
    eprintln!("Error: '{}' has no pip, and uv is not installed. \
               Install uv from https://docs.astral.sh/uv/", env.name);
    1
}

/// What is installed, as pip writes it.
pub(crate) fn freeze_text(e: &Env, verb: &str) -> Option<String> {
    if e.kind == "conda" {
        eprintln!("Error: a conda environment is described by conda, not by pip. \
                   Use: vs {verb} {}", e.name);
        return None;
    }
    // pip first: it knows editable installs and direct URLs.
    if has_pip(e) {
        let done = command(&env::interpreter(&e.path)).args(["-m", "pip", "freeze", "--all"])
            .stdin(Stdio::null()).output();
        if let Ok(done) = done {
            if done.status.success() {
                return Some(String::from_utf8_lossy(&done.stdout).trim().to_string());
            }
        }
    }
    Some(env::packages(&e.path).values().map(|p| format!("{}=={}", p.name, p.version))
         .collect::<Vec<_>>().join("\n"))
}

fn freeze(args: &One) -> i32 {
    let Some(text) = freeze_text(&find(&args.env), "freeze") else { return 1 };
    if !text.is_empty() {
        out!("{}", text);
    }
    0
}

fn outdated_in(e: &Env) -> Result<Vec<Value>, String> {
    let mut asked = pip(e, &["list", "--outdated", "--format=json"])
        .ok_or("no pip here, and uv is not installed")?;
    let done = asked.stdin(Stdio::null()).output().map_err(|e| e.to_string())?;
    if !done.status.success() {
        return Err(String::from_utf8_lossy(&done.stderr).trim().to_string());
    }
    let rows: Vec<Value> = serde_json::from_slice(&done.stdout).map_err(|e| e.to_string())?;
    Ok(rows.iter().map(|r| json!({
        "name": r["name"], "version": r["version"], "latest": r["latest_version"],
    })).collect())
}

fn outdated(args: &OneJson) -> i32 {
    let e = find(&args.env);
    let rows = match outdated_in(&e) {
        Ok(rows) => rows,
        Err(why) => {
            eprintln!("Error: {why}");
            return 1;
        }
    };
    if args.json {
        return print_json(rows.into());
    }
    if rows.is_empty() {
        out!("Everything is up to date.");
        return 0;
    }
    let s = |r: &Value, k: &str| r[k].as_str().unwrap_or("").to_string();
    let w = rows.iter().map(|r| s(r, "name").len()).max().unwrap_or(0).max(7) + 2;
    out!("{:<w$}{:<14}LATEST", "PACKAGE", "INSTALLED");
    for r in &rows {
        out!("{:<w$}{:<14}{}", s(r, "name"), s(r, "version"), s(r, "latest"));
    }
    out!();
    out!("{} package(s) can be upgraded. Try: vs-core upgrade {} --all", rows.len(), e.name);
    0
}

fn doctor(data: &Data, args: &DoctorArgs) -> i32 {
    let targets = match &args.env {
        Some(name) => vec![find(name)],
        None => env::list(),
    };
    if targets.is_empty() {
        out!("No environments found.");
        return 0;
    }
    let mut problems = 0;
    for e in &targets {
        out!("{}", e.name);
        let python = env::interpreter(&e.path);
        if !python.exists() {
            problems += 1;
            out!("  interpreter   MISSING -- the environment was moved or partly deleted.");
            out!();
            continue;
        }
        let version = python_of(e);
        out!("  interpreter   OK  {}", python.display());
        out!("  python        OK  {}", version);
        let names: Vec<String> = env::packages(&e.path).into_values().map(|p| p.name).collect();
        out!("  packages      OK  {} installed", names.len());
        let report = conflict::check_static(data, &names, &version, &e.kind);
        if !report.blocks.is_empty() {
            problems += 1;
            out!("  conflicts     {} package(s) cannot work here:", report.blocks.len());
            for finding in &report.blocks {
                out!("                {}: {}", finding.name, finding.reasons[0]);
            }
        } else if !report.warnings.is_empty() {
            out!("  conflicts     {} warning(s) -- vs-core check --env {}",
                 report.warnings.len(), e.name);
        } else {
            out!("  conflicts     OK  none");
        }
        out!();
    }
    if problems > 0 {
        out!("{} problem(s) found.", problems);
        return 1;
    }
    out!("No problems found.");
    0
}

fn pythons(args: &Json) -> i32 {
    let found = machine::pythons();
    if args.json {
        return print_json(found.iter().map(|(v, p)| json!({"version": v, "path": p})).collect());
    }
    if found.is_empty() {
        out!("No Python installations found. vs-core create NAME will use uv to get one.");
        return 1;
    }
    let w = width(found.iter().map(|(v, _)| v.as_str()));
    for (version, path) in &found {
        out!("{:<w$}{}", version, path.display());
    }
    0
}

fn tools(args: &ToolsArgs) -> i32 {
    let rows: Vec<(&str, Option<PathBuf>, String)> = machine::TOOLS.iter().map(|tool| {
        let path = machine::find_tool(tool);
        let version = match &path {
            Some(p) if !args.fast => machine::version_number(&machine::answer(p, &["--version"])),
            _ => String::new(),
        };
        (*tool, path, version)
    }).collect();
    if args.json {
        return print_json(rows.iter().map(|(tool, path, version)| json!({
            "tool": tool, "path": path.as_ref().map(|p| p.display().to_string()).unwrap_or_default(),
            "version": version, "installed": path.is_some(),
        })).collect());
    }
    out!("{:<12}{:<26}PATH", "TOOL", "VERSION");
    for (tool, path, version) in &rows {
        out!("{:<12}{:<26}{}", tool, if version.is_empty() { "-" } else { version },
             path.as_ref().map_or("(not installed)".into(), |p| p.display().to_string()));
    }
    0
}

// ── the commands that change something ─────────────────────────────────

/// Yes, unless a person is there to say no.
pub(crate) fn confirm(question: &str) -> bool {
    if !std::io::stdin().is_terminal() {
        eprintln!("Refused: nothing confirmed this and stdin is not a terminal. Pass -y.");
        return false;
    }
    print!("{question} [y/N] ");
    let _ = std::io::stdout().flush();
    let mut reply = String::new();
    let _ = std::io::stdin().lock().read_line(&mut reply);
    ["y", "yes", "e", "evet"].contains(&reply.trim().to_lowercase().as_str())
}

/// Seconds since 1970 as 2026-12-23T15:57:41+00:00, which is what Python's
/// datetime.fromisoformat reads. (Days to a date: Howard Hinnant's method.)
fn timestamp() -> String {
    let now = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH)
        .map(|d| d.as_secs()).unwrap_or(0);
    let z = now / 86400 + 719_468;
    let era = z / 146_097;
    let doe = z % 146_097;
    let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146_096) / 365;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let (day, month) = (doy - (153 * mp + 2) / 5 + 1, if mp < 10 { mp + 3 } else { mp - 9 });
    let year = yoe + era * 400 + u64::from(month <= 2);
    let s = now % 86400;
    format!("{year:04}-{month:02}-{day:02}T{:02}:{:02}:{:02}+00:00", s / 3600, s / 60 % 60, s % 60)
}

fn ok(mut c: std::process::Command) -> Result<(), String> {
    match c.stdin(Stdio::null()).output() {
        Ok(done) if done.status.success() => Ok(()),
        Ok(done) => {
            let (err, out) = (String::from_utf8_lossy(&done.stderr),
                              String::from_utf8_lossy(&done.stdout));
            Err(format!("{}\n{}", err.trim(), out.trim()).trim().to_string())
        }
        Err(e) => Err(e.to_string()),
    }
}

/// The name becomes a directory, and nothing but one.
pub(crate) fn bad_name(name: &str) -> bool {
    let bad = name.is_empty() || name.starts_with(['.', '-', ' '])
        || name.ends_with(['.', ' '])
        || name.contains(['/', '\\', ':', '*', '?', '"', '<', '>', '|'])
        || name.contains(|c: char| c < ' ');
    if bad {
        eprintln!("Error: '{name}' cannot be the name of an environment.");
    }
    bad
}

impl CreateArgs {
    /// For a copy: this kind of environment, on this Python.
    pub(crate) fn like(name: &str, kind: &str, python: Option<&Path>) -> Self {
        CreateArgs {
            name: name.into(),
            kind: kind.into(),
            python: python.map(|p| p.display().to_string()).unwrap_or_default(),
            no_pip: false,
        }
    }
}

pub(crate) fn create(args: &CreateArgs) -> i32 {
    if bad_name(&args.name) {
        return 2;
    }
    let base = env::base_dir(&env::settings());
    let path = base.join(&args.name);
    if path.exists() || env::list().iter().any(|e| e.name == args.name) {
        eprintln!("Error: environment '{}' already exists.", args.name);
        return 1;
    }
    let version = args.python.starts_with(|c: char| c.is_ascii_digit())
        && args.python.chars().all(|c| c.is_ascii_digit() || c == '.');
    let python = if version && args.kind != "uv" {
        // "3.12" is a version, not a file. uv takes it as it is.
        let within = format!("{}.", args.python);
        let found = machine::pythons().into_iter()
            .find(|(v, _)| *v == args.python || v.starts_with(&within)).map(|(_, p)| p);
        if found.is_none() {
            eprintln!("Error: there is no Python {0} here. See: vs-core pythons, or let uv get \
                       it: vs-core create {1} -t uv --python {0}", args.python, args.name);
            return 1;
        }
        found
    } else if !args.python.is_empty() {
        Some(PathBuf::from(&args.python))
    } else {
        machine::pythons().into_iter().next().map(|(_, p)| p)
    };
    let kind = match args.kind.as_str() {
        "" if python.is_none() => "uv",
        "" | "venv" => "venv",
        "uv" => "uv",
        other => {
            eprintln!("Error: this binary makes venv and uv environments. \
                       For {other}: vs create {} -t {other}", args.name);
            return 2;
        }
    };
    env::drop_entry(&path);
    if let Err(e) = fs::create_dir_all(&base) {
        eprintln!("Error: {}: {e}", base.display());
        return 1;
    }

    let made = if kind == "uv" {
        let Some(uv) = machine::find_tool("uv") else {
            eprintln!("Error: uv is not installed{}. Get it from https://docs.astral.sh/uv/",
                      if python.is_none() { ", and there is no Python here either" } else { "" });
            return 1;
        };
        let mut c = command(&uv);
        c.arg("venv").arg(&path);
        if !args.python.is_empty() {
            c.args(["--python", &args.python]);
        }
        ok(c)
    } else {
        let Some(python) = python else {
            eprintln!("Error: there is no Python here. Try: vs-core create {} -t uv", args.name);
            return 1;
        };
        let mut c = command(&python);
        c.args(["-m", "venv"]);
        if args.no_pip {
            c.arg("--without-pip");
        }
        c.arg(&path);
        ok(c)
    };
    if let Err(why) = made {
        // Half an environment is worse than none: it is listed, and it is
        // in the way of the next attempt.
        let _ = fs::remove_dir_all(&path);
        eprintln!("Error: could not create '{}':\n{why}", args.name);
        return 1;
    }
    let (file, body) = if kind == "uv" {
        (".venvstudio_env", json!({"type": "uv", "name": args.name, "created": timestamp()}))
    } else {
        (".venvstudio_meta.json", json!({"created": timestamp(), "created_by": "VenvStudio"}))
    };
    let _ = fs::write(path.join(file), serde_json::to_string_pretty(&body).unwrap_or_default());
    out!("Environment '{}' created at {}", args.name, path.display());
    0
}

/// Only what is a plain environment is changed here. Poetry, PDM, pixi and
/// conda keep a manifest beside theirs, which pip would leave wrong (B298).
pub(crate) fn plain(e: &Env, verb: &str) -> bool {
    if ["venv", "uv"].contains(&e.kind.as_str()) {
        return true;
    }
    eprintln!("Error: '{}' belongs to {}, which keeps its own record of it. \
               Use: vs {verb} {}", e.name, e.kind, e.name);
    false
}

fn delete(args: &DeleteArgs) -> i32 {
    let e = find(&args.name);
    if !plain(&e, "delete") {
        return 1;
    }
    if !e.path.join("pyvenv.cfg").is_file() {
        eprintln!("Error: {} does not look like an environment; nothing was deleted.",
                  e.path.display());
        return 1;
    }
    if !args.yes && !confirm(&format!("Delete environment '{}' at {}?", e.name, e.path.display())) {
        out!("Aborted.");
        return 1;
    }
    env::drop_entry(&e.path);
    if let Err(why) = fs::remove_dir_all(&e.path) {
        eprintln!("Error: {}: {why}", e.path.display());
        return 1;
    }
    out!("Environment '{}' deleted.", e.name);
    0
}

/// Run pip with its output going straight to the terminal.
fn change(e: &Env, args: &[&str]) -> i32 {
    let Some(mut c) = pip(e, args) else { return no_installer(e) };
    let status = c.status();
    env::forget(&e.path);
    match status {
        Ok(status) if status.success() => {
            out!("OK");
            0
        }
        Ok(_) => {
            out!("FAILED");
            1
        }
        Err(why) => {
            eprintln!("Error: {why}");
            1
        }
    }
}

/// The conflict check in front of every install.
fn refused(data: &Data, e: &Env, packages: &[String], force: bool) -> bool {
    let report = conflict::check_static(data, packages, &python_of(e), &e.kind);
    if report.is_empty() {
        return false;
    }
    let mut all = report.blocks.clone();
    all.extend(report.warnings.clone());
    out!("{}", conflict::render(&all));
    out!();
    if !report.blocks.is_empty() && !force {
        out!("Refused. Pass --force to install anyway.");
        return true;
    }
    false
}

fn requirement_words<'a>(first: &[&'a str], packages: &'a [String]) -> Option<Vec<&'a str>> {
    // A package is a name. "-r file" or "--index-url" here would be an
    // option for pip that nobody checked.
    if let Some(bad) = packages.iter().find(|p| p.starts_with('-')) {
        eprintln!("Error: '{bad}' is not a package.");
        return None;
    }
    Some(first.iter().copied().chain(packages.iter().map(String::as_str)).collect())
}

fn install(data: &Data, args: &ChangeArgs) -> i32 {
    let e = find(&args.env);
    if !plain(&e, "install") {
        return 1;
    }
    let Some(words) = requirement_words(&["install"], &args.packages) else { return 2 };
    if refused(data, &e, &args.packages, args.force) {
        return EXIT_REFUSED;
    }
    change(&e, &words)
}

fn upgrade(data: &Data, args: &UpgradeArgs) -> i32 {
    let e = find(&args.env);
    if !plain(&e, "upgrade") {
        return 1;
    }
    let mut packages = args.packages.clone();
    if args.all {
        match outdated_in(&e) {
            Ok(rows) => packages = rows.iter().filter_map(|r| r["name"].as_str())
                .map(str::to_string).collect(),
            Err(why) => {
                eprintln!("Error: {why}");
                return 1;
            }
        }
        if packages.is_empty() {
            out!("Everything is up to date.");
            return 0;
        }
    }
    if packages.is_empty() {
        eprintln!("Error: name a package, or pass --all.");
        return 2;
    }
    let Some(words) = requirement_words(&["install", "--upgrade"], &packages) else { return 2 };
    if refused(data, &e, &packages, args.force) {
        return EXIT_REFUSED;
    }
    change(&e, &words)
}

fn uninstall(args: &RemoveArgs) -> i32 {
    let e = find(&args.env);
    if !plain(&e, "uninstall") {
        return 1;
    }
    let first: &[&str] = if !has_pip(&e) || (e.kind == "uv" && machine::find_tool("uv").is_some()) {
        &["uninstall"] // uv asks nothing and refuses -y
    } else {
        &["uninstall", "-y"]
    };
    let Some(words) = requirement_words(first, &args.packages) else { return 2 };
    let broken = env::dependents(&e.path, &args.packages);
    for (package, needed_by) in &broken {
        let more = needed_by.len().saturating_sub(10);
        out!("{}: {} installed package(s) need it -- {}{}", package, needed_by.len(),
             needed_by.iter().take(10).cloned().collect::<Vec<_>>().join(", "),
             if more > 0 { format!(" (+{more} more)") } else { String::new() });
    }
    if !broken.is_empty() && !args.yes && !confirm("Remove anyway?") {
        out!("Aborted.");
        return EXIT_REFUSED;
    }
    change(&e, &words)
}

/// Which environments hold a package: the `installed` of `show --json`.
pub fn holders(package: &str) -> Vec<Value> {
    let key = env::canon(package);
    env::list().iter().filter_map(|e| {
        env::packages(&e.path).get(&key).map(|p| json!({"env": e.name, "version": p.version}))
    }).collect()
}

fn print_path(path: &Path) -> i32 {
    out!("{}", path.display());
    0
}

pub fn dispatch(data: &Data, cmd: &EnvCommand) -> i32 {
    match cmd {
        EnvCommand::List(a) => list(a),
        EnvCommand::Info(a) => info(a),
        EnvCommand::Path(a) => print_path(&find(&a.env).path),
        EnvCommand::Python(a) => print_path(&env::interpreter(&find(&a.env).path)),
        EnvCommand::Activate(a) => activate(a),
        EnvCommand::Run(a) => run(a),
        EnvCommand::Packages(a) => packages(a),
        EnvCommand::Freeze(a) => freeze(a),
        EnvCommand::Outdated(a) => outdated(a),
        EnvCommand::Doctor(a) => doctor(data, a),
        EnvCommand::Pythons(a) => pythons(a),
        EnvCommand::Tools(a) => tools(a),
        EnvCommand::Create(a) => create(a),
        EnvCommand::Delete(a) => delete(a),
        EnvCommand::Clone(a) => copies::clone(a),
        EnvCommand::Rename(a) => copies::rename(a),
        EnvCommand::Export(a) => copies::export(a),
        EnvCommand::Cache(a) => caches::cache(a),
        EnvCommand::Install(a) => install(data, a),
        EnvCommand::Uninstall(a) => uninstall(a),
        EnvCommand::Upgrade(a) => upgrade(data, a),
    }
}
