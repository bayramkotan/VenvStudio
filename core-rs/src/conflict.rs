//! check_static, ported from src/core/conflict_resolver.py.
//!
//! This is the one piece that had to be right before anything else was
//! worth writing. It is the layer the whole program is built on: every
//! install and every removal goes through it, and v1.6.132 existed
//! because the Python CLI went round it. A Rust core that answers this
//! question differently from the window would be the same fault again,
//! in a new language.
//!
//! So it is a port, not a reimplementation. Every rule below mirrors a
//! named behaviour on the Python side, and tests/parity.rs runs both
//! against all 218 rules across a grid of Python versions and
//! environment types and requires the findings to match exactly.
//!
//! Layers 2 and 3 (pip's own resolver via --dry-run, and the reverse
//! dependency scan for removals) are not here: both need to run a Python
//! interpreter inside the target environment, which is environment
//! discovery, which is its own piece of work.

use crate::data::{Data, Rule};
use serde::Serialize;

/// A package name in the form the rule keys are written in.
///
/// PEP 503 says `_` and `-` are the same character in a project name, and
/// the table is lowercase. The specifier is stripped first, so
/// `numpy>=1.26`, `rich[jupyter]` and `django;python_version<'3.13'` all
/// reduce to the name PyPI knows.
pub fn normalise(name: &str) -> String {
    let mut n = name.trim().to_string();
    // The order matters: "==" and ">=" must be tried before ">" and "<",
    // or `numpy>=1.26` would split at ">" and leave "=1.26" behind.
    for sep in ["==", ">=", "<=", "~=", "!=", ">", "<", "[", ";", "@"] {
        if let Some(at) = n.find(sep) {
            n = n[..at].trim().to_string();
        }
    }
    n.to_lowercase().replace('_', "-")
}

/// The rule for this package, or none.
///
/// The name is tried as written and then normalised, through the alias
/// table both times: `PyQt5`, `pyqt5`, `tensorflow_gpu` and `tf` all have
/// to land on the same rule, and the alias table is keyed inconsistently
/// because it grew by hand.
pub fn rule_for<'a>(data: &'a Data, name: &str) -> Option<&'a Rule> {
    let raw = name.trim();
    let key = normalise(raw);
    for probe in [raw, key.as_str()] {
        if let Some(target) = data.alias(probe) {
            if let Some(rule) = data.rule(target) {
                return Some(rule);
            }
        }
    }
    data.rule(&key)
}

/// `"3.13.2"` -> `(3, 13)`. None for anything unreadable.
///
/// Only major.minor matters: every rule is written to a minor version,
/// because that is the granularity wheels are built for. Deliberately not
/// a PEP 440 crate -- this is a comparison of two integers, and pulling
/// in uv-pep440 for it would be carrying a version resolver to compare
/// 3 and 13.
pub fn py_tuple(v: &str) -> Option<(u32, u32)> {
    let v = v.trim();
    if v.is_empty() {
        return None;
    }
    let mut parts = v.split('.');
    let major: u32 = parts.next()?.parse().ok()?;
    let minor: u32 = match parts.next() {
        Some(p) => p.parse().ok()?,
        None => 0,
    };
    Some((major, minor))
}

/// One package's finding. The field names and their order are the ones
/// the Python side emits, because `--json` output is compared between the
/// two and a renamed field is a difference.
#[derive(Debug, Clone, Serialize, PartialEq, Eq)]
pub struct Finding {
    pub name: String,
    /// What the table says about the package in general. Kept apart from
    /// `reasons` on purpose: they are often different things.
    pub note: String,
    /// What fired, here and now.
    pub reasons: Vec<String>,
    pub severity: String,
    pub category: String,
    /// Only offered when something really is wrong with this package
    /// here. "Use torch instead" is bad advice when the one finding is
    /// that pip would pick an older TensorFlow.
    pub alternative: String,
}

#[derive(Debug, Default, Serialize)]
pub struct Report {
    pub blocks: Vec<Finding>,
    pub warnings: Vec<Finding>,
}

impl Report {
    pub fn is_empty(&self) -> bool {
        self.blocks.is_empty() && self.warnings.is_empty()
    }
}

/// The rules, applied once, in one place.
///
/// Costs nothing and needs no network, so it runs before pip is started
/// at all. It can only judge the names it was given: `pip install
/// pandas_ta` broke on numba, which the user never typed, and that is
/// what the dynamic layer on the Python side is for.
pub fn check_static(
    data: &Data,
    packages: &[String],
    python_version: &str,
    env_type: &str,
) -> Report {
    let mut report = Report::default();
    let py = py_tuple(python_version);
    let env = env_type.trim().to_lowercase();

    for spec in packages {
        if spec.trim().is_empty() {
            continue;
        }
        let Some(rule) = rule_for(data, spec) else {
            continue;
        };
        let name = normalise(spec);
        let mut hits: Vec<String> = Vec::new();

        let max = rule.max_python.as_deref().and_then(py_tuple);
        if let (Some(py), Some(max)) = (py, max) {
            if py > max {
                hits.push(format!(
                    "needs Python {} or older; this environment is {}",
                    rule.max_python.as_deref().unwrap_or(""),
                    python_version
                ));
            }
        }

        let min = rule.min_python.as_deref().and_then(py_tuple);
        if let (Some(py), Some(min)) = (py, min) {
            if py < min {
                hits.push(format!(
                    "needs Python {} or newer; this environment is {}",
                    rule.min_python.as_deref().unwrap_or(""),
                    python_version
                ));
            }
        }

        if !env.is_empty()
            && rule
                .blocked_envs
                .iter()
                .any(|e| e.to_lowercase() == env)
        {
            hits.push(format!("cannot be installed into a {} environment", env));
        }

        // B263: the CURRENT release needs a newer Python than min_python.
        // Not a failure -- pip quietly resolves to an older release and
        // the install succeeds -- and that silence is the problem: the
        // user asks for pandas and gets a two-year-old pandas with no
        // word said. 72 of 218 rules sat in this state, because a package
        // raising its floor leaves the rule untouched.
        //
        // It can never block, whatever the rule's severity says. A rule
        // marked "error" firing on nothing but this would otherwise stop
        // an install that works.
        let mut soft: Vec<String> = Vec::new();
        let latest = rule.latest_python.as_deref().and_then(py_tuple);
        if let (Some(py), Some(latest)) = (py, latest) {
            let below_floor = matches!(min, Some(min) if py < min);
            if py < latest && !below_floor {
                soft.push(format!(
                    "the current release needs Python {}; on {} pip will \
                     install an older version of {} instead",
                    rule.latest_python.as_deref().unwrap_or(""),
                    python_version,
                    name
                ));
            }
        }

        if hits.is_empty() && soft.is_empty() {
            continue;
        }

        // Severity follows what actually fired, not the rule's label.
        let severity = if hits.is_empty() {
            "warning"
        } else {
            rule.severity()
        };
        let alternative = if hits.is_empty() {
            String::new()
        } else {
            rule.alternative.clone()
        };

        let mut reasons = hits;
        let blocked = severity == "error";
        reasons.extend(soft);

        let finding = Finding {
            name,
            note: rule.note.clone(),
            reasons,
            severity: severity.to_string(),
            category: rule.category.clone(),
            alternative,
        };
        if blocked {
            report.blocks.push(finding);
        } else {
            report.warnings.push(finding);
        }
    }

    report
}

/// The findings as prose, one paragraph each.
///
/// The reason that fired leads and the table's note follows as context --
/// the same order the window uses, because a package must not be
/// described one way in a dialog and another in a terminal.
pub fn render(findings: &[Finding]) -> String {
    let mut out: Vec<String> = Vec::new();
    for f in findings {
        let mark = if f.severity == "error" { "BLOCKED" } else { "WARNING" };
        let mut para = format!("{} {}", mark, f.name);
        if !f.category.is_empty() {
            para.push_str(&format!("  [{}]", f.category));
        }
        for reason in &f.reasons {
            para.push_str(&format!("\n  - {}", reason));
        }
        if !f.note.is_empty() {
            para.push_str(&format!("\n  {}", f.note));
        }
        if !f.alternative.is_empty() {
            para.push_str(&format!("\n  Consider {} instead.", f.alternative));
        }
        out.push(para);
    }
    out.join("\n\n")
}
