//! The data tables, read from the same JSON the Python side reads.
//!
//! B276. The files live at `src/utils/*.json` and are compiled in with
//! `include_str!`, not read from disk at run time. Two reasons:
//!
//! 1. The whole point of a Rust core is a binary that works on a machine
//!    with no Python and nothing installed. A binary that needs three
//!    files beside it to answer `vs-core check` is not that.
//! 2. `include_str!` makes cargo rebuild when the JSON changes, so the
//!    compiled copy cannot quietly fall behind the file.
//!
//! This is still one source: both implementations read the same bytes,
//! Python at run time and Rust at build time. What must never happen is a
//! second copy of the data written out in Rust, which is the mistake
//! B235, B273, B274 and v1.6.132 were each a version of.
//!
//! The `_`-prefixed keys in those files are for whoever edits them --
//! `_section` groups the rules, `_history` records why a rule reads the
//! way it does. They are deserialised here only so the parity harness can
//! check them; nothing else reads them.

use serde::Deserialize;
use serde_json::Map;

/// One conflict rule. Every field is optional in the file, because most
/// rules carry only some of them.
#[derive(Debug, Clone, Deserialize)]
pub struct Rule {
    #[serde(default)]
    pub category: String,
    #[serde(default)]
    pub alternative: String,
    #[serde(default)]
    pub max_python: Option<String>,
    #[serde(default)]
    pub min_python: Option<String>,
    /// Never blocks, whatever `severity` says: the current release needs
    /// this, and below it pip quietly resolves to an older one.
    #[serde(default)]
    pub latest_python: Option<String>,
    #[serde(default)]
    pub blocked_envs: Vec<String>,
    #[serde(default)]
    pub note: String,
    #[serde(default)]
    pub severity: Option<String>,

    /// Editor-only. See the module comment.
    #[serde(default, rename = "_section")]
    pub section: Option<String>,
    #[serde(default, rename = "_history")]
    pub history: Vec<String>,

    /// The record exactly as written, minus the editor-only keys.
    ///
    /// B277. `vs show --json` passes the stored rule straight through, so
    /// the keys it emits are the keys that rule happens to carry -- six
    /// for pandas, eight for tensorflow, because only some rules have an
    /// `alternative` or a `latest_python`. Rebuilding the object from the
    /// typed fields above produced a fixed key set instead, and the two
    /// commands disagreed for every rule that is missing a field. Passing
    /// the original through cannot drift.
    #[serde(skip)]
    pub raw: Map<String, serde_json::Value>,
}

impl Rule {
    /// "error" or "warning" -- the label on the rule, not what fired.
    pub fn severity(&self) -> &str {
        match self.severity.as_deref() {
            Some(s) if !s.is_empty() => s,
            _ => "warning",
        }
    }
}

#[derive(Debug, Deserialize)]
struct ConflictFile {
    aliases: Map<String, serde_json::Value>,
    rules: Map<String, serde_json::Value>,
}

#[derive(Debug, Clone, Deserialize)]
pub struct CatalogPackage {
    pub name: String,
    #[serde(default)]
    pub desc: String,
}

#[derive(Debug, Clone, Deserialize)]
pub struct Category {
    #[serde(default)]
    pub icon: String,
    #[serde(default)]
    pub packages: Vec<CatalogPackage>,
}

#[derive(Debug, Deserialize)]
struct CatalogFile {
    categories: Map<String, serde_json::Value>,
}

/// One launcher application. The CLI reads far fewer fields than the
/// window does; the rest are carried so that nothing is silently lost and
/// the parity harness can compare the whole record.
#[derive(Debug, Clone, Deserialize)]
pub struct Application {
    pub name: String,
    #[serde(default)]
    pub icon: String,
    #[serde(default)]
    pub icon_key: String,
    #[serde(default)]
    pub desc: String,
    #[serde(default)]
    pub note: Option<String>,
    #[serde(default)]
    pub env_types: Vec<String>,
    #[serde(default)]
    pub package: String,
    #[serde(default)]
    pub min_python: Option<String>,
    #[serde(default)]
    pub max_python: Option<String>,
    #[serde(default)]
    pub command: Vec<String>,
    #[serde(default)]
    pub workdir: Option<String>,
    #[serde(default)]
    pub needs_console: bool,
    #[serde(default)]
    pub open_browser: Option<String>,
    #[serde(default)]
    pub system_app: bool,
    #[serde(default)]
    pub download_url: Option<String>,
    #[serde(default, rename = "_history")]
    pub history: Vec<String>,
}

#[derive(Debug, Deserialize)]
struct ApplicationFile {
    applications: Vec<Application>,
}

const CONFLICT_JSON: &str = include_str!(concat!(env!("VS_DATA"), "/conflict_rules.json"));
const CATALOG_JSON: &str = include_str!(concat!(env!("VS_DATA"), "/package_catalog.json"));
const APPLICATIONS_JSON: &str = include_str!(concat!(env!("VS_DATA"), "/applications.json"));

/// Everything the three files hold, in the order they were written.
///
/// Order is not cosmetic: the Conflict Manager lists the rules in file
/// order and `vs catalog` lists the categories in file order, so sorting
/// them here would make the two implementations disagree about something
/// a reader sees.
pub struct Data {
    pub rules: Vec<(String, Rule)>,
    pub aliases: Vec<(String, String)>,
    pub categories: Vec<(String, Category)>,
    pub applications: Vec<Application>,
}

/// A data file that will not parse is a bug in the build, not something
/// to paper over: a rules table that loads as empty is not a program with
/// no conflicts to report, it is a program that reports none.
fn fail(file: &str, err: impl std::fmt::Display) -> ! {
    eprintln!("vs-core: {} is not readable: {}", file, err);
    eprintln!("vs-core: this binary was built against a broken data file.");
    std::process::exit(1)
}

impl Data {
    pub fn load() -> Data {
        let conflicts: ConflictFile = serde_json::from_str(CONFLICT_JSON)
            .unwrap_or_else(|e| fail("conflict_rules.json", e));
        let catalog: CatalogFile = serde_json::from_str(CATALOG_JSON)
            .unwrap_or_else(|e| fail("package_catalog.json", e));
        let apps: ApplicationFile = serde_json::from_str(APPLICATIONS_JSON)
            .unwrap_or_else(|e| fail("applications.json", e));

        let mut rules = Vec::with_capacity(conflicts.rules.len());
        for (name, value) in conflicts.rules {
            // Keep the record as written, without the editor-only keys,
            // before the typed view consumes it.
            let raw: Map<String, serde_json::Value> = match value.as_object() {
                Some(obj) => obj
                    .iter()
                    .filter(|(k, _)| !k.starts_with('_'))
                    .map(|(k, v)| (k.clone(), v.clone()))
                    .collect(),
                None => fail("conflict_rules.json",
                             format!("rule {} is not an object", name)),
            };
            match serde_json::from_value::<Rule>(value) {
                Ok(mut rule) => {
                    rule.raw = raw;
                    rules.push((name, rule))
                }
                Err(e) => fail("conflict_rules.json", format!("rule {}: {}", name, e)),
            }
        }

        let mut aliases = Vec::with_capacity(conflicts.aliases.len());
        for (from, value) in conflicts.aliases {
            match value.as_str() {
                Some(to) => aliases.push((from, to.to_string())),
                None => fail("conflict_rules.json", format!("alias {} is not a name", from)),
            }
        }

        let mut categories = Vec::with_capacity(catalog.categories.len());
        for (name, value) in catalog.categories {
            match serde_json::from_value::<Category>(value) {
                Ok(cat) => categories.push((name, cat)),
                Err(e) => fail("package_catalog.json", format!("category {}: {}", name, e)),
            }
        }

        if rules.is_empty() || categories.is_empty() || apps.applications.is_empty() {
            fail("the data files", "one of the tables is empty");
        }

        Data {
            rules,
            aliases,
            categories,
            applications: apps.applications,
        }
    }

    pub fn rule(&self, key: &str) -> Option<&Rule> {
        self.rules.iter().find(|(k, _)| k == key).map(|(_, r)| r)
    }

    pub fn alias(&self, from: &str) -> Option<&str> {
        self.aliases
            .iter()
            .find(|(k, _)| k == from)
            .map(|(_, v)| v.as_str())
    }
}
