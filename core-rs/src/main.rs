//! VenvStudio's core as a standalone binary.
//!
//! This file answers what the data tables know: the conflict check, the
//! package catalogue and the launcher's application table (B276).
//! commands.rs has everything that touches an environment.
//!
//! WHY THIS EXISTS. VenvStudio's job is managing Pythons, but it needs a
//! Python to run, so it cannot be the first thing installed on a clean
//! machine. This binary can. It also starts in about five milliseconds
//! rather than a quarter of a second, and it cannot be broken by the
//! user upgrading the interpreter it happens to be installed under.
//!
//! WHAT IT IS NOT: faster at the real work. Everything slow in VenvStudio
//! is a pip subprocess and the network, and no amount of Rust makes `pip
//! install torch` finish sooner. Anybody expecting that from this is
//! going to be disappointed, and should be told so rather than left to
//! find out.
//!
//! EXIT CODES, the same four the Python CLI documents, because a script
//! has to be able to tell these apart:
//!   0  done
//!   1  failed
//!   2  bad arguments  (clap's own, deliberately not changed)
//!   3  refused by the conflict check

/// Write one line, and treat a closed pipe as the end rather than a crash.
///
/// B277. `vs-core catalog | head` panicked: head takes its ten lines, closes
/// the pipe, and `println!` has nowhere to write, so the process died with
/// `failed printing to stdout: Broken pipe` and a note about RUST_BACKTRACE.
/// Piping output into head is completely ordinary use, and the right answer
/// to a reader that has stopped reading is to stop writing.
macro_rules! out {
    ($($arg:tt)*) => {{
        use std::io::Write;
        let stdout = std::io::stdout();
        let mut lock = stdout.lock();
        if let Err(e) = writeln!(lock, $($arg)*) {
            if e.kind() == std::io::ErrorKind::BrokenPipe {
                std::process::exit(0);
            }
            eprintln!("vs-core: could not write to stdout: {}", e);
            std::process::exit(1);
        }
    }};
}

mod caches;
mod commands;
mod copies;

use venvstudio_core::{conflict, data};

use clap::{Args, Parser, Subcommand};
use data::Data;
use serde_json::json;

/// Refused by the conflict check -- separate from 1 so a script can tell
/// "this would break your environment" from "pip fell over".
pub(crate) const EXIT_REFUSED: i32 = 3;

#[derive(Parser)]
#[command(
    name = "vs-core",
    about = "VenvStudio's core: environments, the conflict check and the \
             catalogue, with no Python needed",
    long_about = None,
    version,
    after_help = "\
Exit codes:
  0  done
  1  failed
  2  bad arguments
  3  refused by the conflict check

Poetry, PDM, hatch, pixi, conda and pipx environments are listed and read
here and changed with vs, the Python command."
)]
struct Cli {
    #[command(subcommand)]
    command: Command,
}

#[derive(Subcommand)]
enum Command {
    /// Would these packages work on this Python, in this kind of environment
    Check(CheckArgs),
    /// Find a package in the catalogue
    Search(SearchArgs),
    /// The package catalogue
    Catalog(CatalogArgs),
    /// Everything known about one package
    Show(ShowArgs),
    /// The applications the launcher can start
    Apps(AppsArgs),
    /// Where the data came from, and how much of it there is
    Data(DataArgs),
    #[command(flatten)]
    Env(commands::EnvCommand),
}

#[derive(Args)]
struct CheckArgs {
    /// Packages to check. A requirement specifier is fine: numpy>=1.26
    #[arg(required_unless_present = "env")]
    packages: Vec<String>,
    /// Check against this environment; with no packages, what it holds
    #[arg(short, long, default_value = "")]
    env: String,
    /// The Python version to check against, as X.Y
    #[arg(short, long, default_value = "")]
    python: String,
    /// venv, uv, poetry, hatch, pdm, pixi, conda or pipx
    #[arg(short = 't', long = "env-type", default_value = "venv")]
    env_type: String,
    #[arg(long)]
    json: bool,
}

#[derive(Args)]
struct SearchArgs {
    /// Matched against package names and descriptions, case-insensitively
    query: String,
    #[arg(long)]
    json: bool,
}

#[derive(Args)]
struct CatalogArgs {
    /// List the categories rather than every package in them
    #[arg(long)]
    categories: bool,
    /// Only this category
    #[arg(short, long, default_value = "")]
    category: String,
    #[arg(long)]
    json: bool,
}

#[derive(Args)]
struct ShowArgs {
    package: String,
    #[arg(long)]
    json: bool,
}

#[derive(Args)]
struct AppsArgs {
    /// Only applications that run in this kind of environment
    #[arg(short = 't', long = "env-type", default_value = "")]
    env_type: String,
    /// Include the ones installed from outside pip (VS Code, Git, RStudio)
    #[arg(long)]
    system: bool,
    #[arg(long)]
    json: bool,
}

#[derive(Args)]
struct DataArgs {
    #[arg(long)]
    json: bool,
}

pub(crate) fn exit(code: i32) -> ! {
    std::process::exit(code)
}

pub(crate) fn print_json(value: serde_json::Value) -> i32 {
    match serde_json::to_string_pretty(&value) {
        Ok(text) => {
            out!("{}", text);
            0
        }
        Err(e) => {
            eprintln!("vs-core: could not write JSON: {}", e);
            1
        }
    }
}

fn cmd_check(data: &Data, args: &CheckArgs) -> i32 {
    let mut packages = args.packages.clone();
    let (mut python, mut env_type) = (args.python.clone(), args.env_type.clone());
    let mut checked = "requested";
    if !args.env.is_empty() {
        let env = commands::find(&args.env);
        python = commands::python_of(&env);
        env_type = env.kind.clone();
        if packages.is_empty() {
            checked = "installed";
            packages = venvstudio_core::env::packages(&env.path)
                .into_values().map(|p| p.name).collect();
        }
    }
    let report = conflict::check_static(data, &packages, &python, &env_type);

    if args.json {
        return print_json(json!({
            "python": python,
            "env_type": env_type,
            "checked": checked,
            "count": packages.len(),
            "blocks": report.blocks,
            "warnings": report.warnings,
        }));
    }

    out!(
        "{} {} package(s), Python {}, {}",
        packages.len(),
        checked,
        if python.is_empty() { "?" } else { &python },
        env_type
    );
    if report.is_empty() {
        out!("No conflicts found.");
        return 0;
    }
    out!();
    let mut all = report.blocks.clone();
    all.extend(report.warnings.clone());
    out!("{}", conflict::render(&all));
    if report.blocks.is_empty() {
        0
    } else {
        EXIT_REFUSED
    }
}

/// `[(category, package, description)]` over the whole catalogue.
///
/// One function, because three commands read it and the Python side had
/// the shape wrong in one of them: read as `{category: {name: desc}}`,
/// every description came back as a list and `vs search` raised
/// AttributeError. The category name carries its own emoji, which is why
/// the `icon` key is not used for display.
fn catalog_rows(data: &Data) -> Vec<(&str, &str, &str)> {
    let mut rows = Vec::new();
    for (category, entry) in &data.categories {
        for pkg in &entry.packages {
            rows.push((category.as_str(), pkg.name.as_str(), pkg.desc.as_str()));
        }
    }
    rows
}

fn cmd_search(data: &Data, args: &SearchArgs) -> i32 {
    let needle = args.query.to_lowercase();
    let hits: Vec<(&str, &str, &str)> = catalog_rows(data)
        .into_iter()
        .filter(|(_, name, desc)| {
            name.to_lowercase().contains(&needle) || desc.to_lowercase().contains(&needle)
        })
        .collect();

    if args.json {
        // B277: a bare list, because that is what `vs search --json`
        // emits. The shape of --json is a contract a script reads, and
        // two commands with the same name returning different shapes is
        // the drift this whole exercise exists to prevent. The first
        // version of this wrapped the list in {query, count, results},
        // which was nicer and wrong.
        return print_json(serde_json::Value::Array(
            hits.iter()
                .map(|(c, n, d)| json!({
                    "category": c, "name": n, "description": d,
                }))
                .collect(),
        ));
    }

    if hits.is_empty() {
        out!("Nothing in the catalogue matches {:?}.", args.query);
        return 0;
    }
    let width = hits.iter().map(|(_, n, _)| n.len()).max().unwrap_or(0);
    for (category, name, desc) in &hits {
        out!("{:<width$}  {}", name, desc, width = width);
        out!("{:<width$}  {}", "", category, width = width);
    }
    out!();
    out!("{} package(s)", hits.len());
    0
}

fn cmd_catalog(data: &Data, args: &CatalogArgs) -> i32 {
    if args.categories {
        if args.json {
            // {category name: how many packages}, which is what
            // `vs catalog --categories --json` emits.
            let mut map = serde_json::Map::new();
            for (name, cat) in &data.categories {
                map.insert(name.clone(), json!(cat.packages.len()));
            }
            return print_json(serde_json::Value::Object(map));
        }
        let width = data
            .categories
            .iter()
            .map(|(n, _)| n.chars().count())
            .max()
            .unwrap_or(0);
        for (name, cat) in &data.categories {
            let pad = width - name.chars().count();
            out!("{}{}  {}", name, " ".repeat(pad), cat.packages.len());
        }
        out!();
        out!(
            "{} categories, {} packages",
            data.categories.len(),
            catalog_rows(data).len()
        );
        return 0;
    }

    let wanted = args.category.to_lowercase();
    let rows: Vec<(&str, &str, &str)> = catalog_rows(data)
        .into_iter()
        .filter(|(c, _, _)| wanted.is_empty() || c.to_lowercase().contains(&wanted))
        .collect();

    if !wanted.is_empty() && rows.is_empty() {
        eprintln!("No category matches {:?}.", args.category);
        return 1;
    }

    if args.json {
        return print_json(serde_json::Value::Array(
            rows.iter()
                .map(|(c, n, d)| json!({
                    "category": c, "name": n, "description": d,
                }))
                .collect(),
        ));
    }

    let mut current = "";
    for (category, name, desc) in &rows {
        if *category != current {
            if !current.is_empty() {
                out!();
            }
            out!("{}", category);
            current = category;
        }
        out!("  {:<24}  {}", name, desc);
    }
    out!();
    out!("{} package(s)", rows.len());
    0
}

fn cmd_show(data: &Data, args: &ShowArgs) -> i32 {
    let key = conflict::normalise(&args.package);
    let catalogue = catalog_rows(data)
        .into_iter()
        .find(|(_, name, _)| conflict::normalise(name) == key);
    let rule = conflict::rule_for(data, &args.package);
    let launches: Vec<&data::Application> = data
        .applications
        .iter()
        .filter(|a| conflict::normalise(&a.package) == key)
        .collect();

    let held = commands::holders(&key);
    if catalogue.is_none() && rule.is_none() && launches.is_empty() && held.is_empty() {
        eprintln!("Nothing known about {:?}.", args.package);
        return 1;
    }

    if args.json {
        // The keys `vs show --json` emits, in that order.
        return print_json(json!({
            "name": key,
            "catalog": catalogue.map(|(c, _, d)| vec![json!({
                "category": c, "description": d,
            })]).unwrap_or_default(),
            // The stored record, passed through. Rebuilding it from the
            // typed fields gave every rule the same eight keys, where
            // `vs show --json` emits the six or eight that rule actually
            // carries.
            "rule": rule.map(|r| serde_json::Value::Object(r.raw.clone())),
            "installed": held,
        }));
        // No `launches_as` here, though the human-readable output below
        // prints it. `vs show --json` does not emit that key, and an
        // extra key is drift in the same way a missing one is: the
        // contract is Python's shape, not Python's shape plus whatever
        // else this side happens to know.
    }

    out!("{}", key);
    if let Some((category, _, desc)) = catalogue {
        out!("  category     {}", category);
        out!("  description  {}", desc);
    }
    if let Some(rule) = rule {
        if !rule.category.is_empty() {
            out!("  rule         {}", rule.category);
        }
        if let Some(v) = &rule.max_python {
            out!("  max_python   {}  (blocks above this)", v);
        }
        if let Some(v) = &rule.min_python {
            out!("  min_python   {}  (asks below this)", v);
        }
        if let Some(v) = &rule.latest_python {
            out!("  latest       {}  (never blocks; below it pip picks an older release)", v);
        }
        if !rule.blocked_envs.is_empty() {
            out!("  blocked in   {}", rule.blocked_envs.join(", "));
        }
        if !rule.note.is_empty() {
            out!("  note         {}", rule.note);
        }
        if !rule.alternative.is_empty() {
            out!("  alternative  {}", rule.alternative);
        }
    }
    if !launches.is_empty() {
        let names: Vec<&str> = launches.iter().map(|a| a.name.as_str()).collect();
        out!("  launches as  {}", names.join(", "));
    }
    for held in &held {
        out!("  installed    {} {}", held["env"].as_str().unwrap_or(""),
             held["version"].as_str().unwrap_or(""));
    }
    0
}

fn cmd_apps(data: &Data, args: &AppsArgs) -> i32 {
    let wanted = args.env_type.trim().to_lowercase();
    let apps: Vec<&data::Application> = data
        .applications
        .iter()
        .filter(|a| args.system || !a.system_app)
        .filter(|a| {
            wanted.is_empty()
                || a.env_types.iter().any(|e| e.to_lowercase() == wanted)
        })
        .collect();

    if args.json {
        return print_json(json!({
            "count": apps.len(),
            "applications": apps.iter().map(|a| json!({
                "name": a.name,
                "package": a.package,
                "description": a.desc,
                "env_types": a.env_types,
                "min_python": a.min_python,
                "max_python": a.max_python,
                "command": a.command,
                "needs_console": a.needs_console,
                "open_browser": a.open_browser,
                "system_app": a.system_app,
            })).collect::<Vec<_>>(),
        }));
    }

    if apps.is_empty() {
        out!("No applications match.");
        return 0;
    }
    let width = apps.iter().map(|a| a.name.chars().count()).max().unwrap_or(0);
    for app in &apps {
        let pad = width - app.name.chars().count();
        out!("{}{}  {}", app.name, " ".repeat(pad), app.desc);
        let how = if app.system_app {
            "installed from outside pip".to_string()
        } else if app.command.is_empty() {
            format!("pip install {}", app.package)
        } else {
            format!("python -m {}", app.command.join(" ").trim_start_matches("-m "))
        };
        out!("{}  {}", " ".repeat(width), how);
    }
    out!();
    out!("{} application(s)", apps.len());
    0
}

fn cmd_data(data: &Data, args: &DataArgs) -> i32 {
    let packages = catalog_rows(data).len();
    if args.json {
        return print_json(json!({
            "rules": data.rules.len(),
            "aliases": data.aliases.len(),
            "categories": data.categories.len(),
            "packages": packages,
            "applications": data.applications.len(),
        }));
    }
    out!("Compiled in from src/utils/*.json at build time:");
    out!("  conflict rules   {}", data.rules.len());
    out!("  aliases          {}", data.aliases.len());
    out!("  categories       {}", data.categories.len());
    out!("  packages         {}", packages);
    out!("  applications     {}", data.applications.len());
    out!();
    out!("The same files the Python side reads at run time.");
    0
}

fn main() {
    let cli = Cli::parse();
    let data = Data::load();
    let code = match &cli.command {
        Command::Check(args) => cmd_check(&data, args),
        Command::Search(args) => cmd_search(&data, args),
        Command::Catalog(args) => cmd_catalog(&data, args),
        Command::Show(args) => cmd_show(&data, args),
        Command::Apps(args) => cmd_apps(&data, args),
        Command::Data(args) => cmd_data(&data, args),
        Command::Env(cmd) => commands::dispatch(&data, cmd),
    };
    std::process::exit(code);
}
