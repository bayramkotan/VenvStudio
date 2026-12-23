//! What the core must do, checked against the real data tables.
//!
//! These are deliberately NOT a restatement of the Python tests. The
//! Python suite already pins the data (B275) and tools/check_rust_parity.py
//! already proves the two implementations agree across the whole table.
//! What is left for here is the behaviour that is specific to this side:
//! that the compiled-in data is the real data, that the B263 rule holds,
//! and that name handling survives the shapes a requirement string comes
//! in.

use venvstudio_core::conflict::{check_static, normalise, py_tuple, rule_for};
use venvstudio_core::data::Data;

fn data() -> Data {
    Data::load()
}

// ── the compiled-in data is the real data ──────────────────────────────

#[test]
fn the_tables_are_the_size_they_should_be() {
    let d = data();
    assert_eq!(d.rules.len(), 218);
    assert_eq!(d.aliases.len(), 19);
    assert_eq!(d.categories.len(), 39);
    assert_eq!(d.applications.len(), 45);
    let packages: usize = d.categories.iter().map(|(_, c)| c.packages.len()).sum();
    assert_eq!(packages, 535);
}

#[test]
fn the_rules_keep_the_order_they_were_written_in() {
    // Not cosmetic: the Conflict Manager lists them in file order, and
    // serde_json sorts object keys unless preserve_order is on. Without
    // that feature this test is what notices.
    let d = data();
    assert_eq!(d.rules[0].0, "pyqtwebengine");
    assert_eq!(d.rules[1].0, "tensorflow");
    let keys: Vec<&str> = d.rules.iter().map(|(k, _)| k.as_str()).collect();
    let mut sorted = keys.clone();
    sorted.sort();
    assert_ne!(keys, sorted, "the rules came back alphabetised");
}

#[test]
fn every_alias_points_at_a_real_rule() {
    let d = data();
    let missing: Vec<&str> = d
        .aliases
        .iter()
        .filter(|(_, to)| d.rule(to).is_none())
        .map(|(from, _)| from.as_str())
        .collect();
    assert!(missing.is_empty(), "dangling aliases: {:?}", missing);
}

#[test]
fn the_editor_fields_are_carried_but_not_required() {
    let d = data();
    let sections = d
        .rules
        .iter()
        .filter(|(_, r)| r.section.is_some())
        .count();
    assert_eq!(sections, 32);
    let with_history = d.rules.iter().filter(|(_, r)| !r.history.is_empty()).count();
    assert!(with_history >= 2, "the B235 paragraphs are gone");
}

// ── name handling ──────────────────────────────────────────────────────

#[test]
fn a_requirement_string_reduces_to_its_name() {
    assert_eq!(normalise("numpy>=1.26"), "numpy");
    assert_eq!(normalise("requests==2.31.0"), "requests");
    assert_eq!(normalise("rich[jupyter]"), "rich");
    assert_eq!(normalise("django;python_version<'3.13'"), "django");
    assert_eq!(normalise("  PyQt5  "), "pyqt5");
    assert_eq!(normalise("tensorflow_gpu"), "tensorflow-gpu");
    assert_eq!(normalise("pkg @ https://example.invalid/x.whl"), "pkg");
}

#[test]
fn the_longer_separator_wins() {
    // ">=" must be tried before ">", or numpy>=1.26 splits at ">" and
    // leaves "=1.26" behind.
    assert_eq!(normalise("numpy>=1.26"), "numpy");
    assert_eq!(normalise("numpy<=1.26"), "numpy");
    assert_eq!(normalise("numpy~=1.26"), "numpy");
    assert_eq!(normalise("numpy!=1.26"), "numpy");
}

#[test]
fn a_name_reaches_its_rule_however_it_is_spelt() {
    let d = data();
    for spelling in ["PyQt5", "pyqt5", "PYQT5", "pyqt5==5.15.11"] {
        assert!(rule_for(&d, spelling).is_some(), "missed {}", spelling);
    }
    let a = rule_for(&d, "tensorflow_gpu").expect("tensorflow_gpu");
    let b = rule_for(&d, "tensorflow-gpu").expect("tensorflow-gpu");
    assert_eq!(a.max_python, b.max_python);
}

#[test]
fn an_unreadable_version_is_no_version() {
    assert_eq!(py_tuple("3.13.2"), Some((3, 13)));
    assert_eq!(py_tuple("3"), Some((3, 0)));
    assert_eq!(py_tuple(""), None);
    assert_eq!(py_tuple("not a version"), None);
    assert_eq!(py_tuple("3.x"), None);
}

// ── the check itself ───────────────────────────────────────────────────

fn names(v: &[venvstudio_core::conflict::Finding]) -> Vec<&str> {
    v.iter().map(|f| f.name.as_str()).collect()
}

#[test]
fn a_ceiling_blocks_above_it() {
    let d = data();
    let r = check_static(&d, &["pyside2".into()], "3.12", "venv");
    assert_eq!(names(&r.blocks), ["pyside2"]);
    assert!(r.warnings.is_empty());
}

#[test]
fn a_ceiling_does_not_block_at_or_below_it() {
    let d = data();
    assert!(check_static(&d, &["pyside2".into()], "3.10", "venv").is_empty());
}

#[test]
fn a_floor_warns_rather_than_blocks() {
    // B274: the card used to say "pip installs an older one" while the
    // install path returned without asking. A floor asks; it does not
    // refuse.
    let d = data();
    let r = check_static(&d, &["pandas".into()], "3.10", "venv");
    assert!(r.blocks.is_empty(), "a floor must not block");
    assert_eq!(names(&r.warnings), ["pandas"]);
}

#[test]
fn latest_python_never_blocks_whatever_the_severity_says() {
    // B263, and the one rule in here most likely to be broken by a
    // well-meaning edit. 72 of 218 rules carry latest_python, and some
    // of those rules are marked "error" for other reasons.
    let d = data();
    let marked_error: Vec<&str> = d
        .rules
        .iter()
        .filter(|(_, r)| r.severity() == "error" && r.latest_python.is_some())
        .map(|(k, _)| k.as_str())
        .collect();
    assert!(!marked_error.is_empty(), "nothing left to check");

    for name in marked_error {
        let rule = d.rule(name).unwrap();
        let latest = py_tuple(rule.latest_python.as_deref().unwrap()).unwrap();
        // A Python below `latest` but above any floor and below any
        // ceiling: only the soft reason can fire.
        let floor = rule.min_python.as_deref().and_then(py_tuple);
        let probe = match floor {
            Some((_, f)) if f + 1 < latest.1 => format!("3.{}", f + 1),
            Some(_) => continue,
            None => format!("3.{}", latest.1.saturating_sub(1)),
        };
        let r = check_static(&d, &[name.to_string()], &probe, "venv");
        for f in r.blocks.iter().chain(r.warnings.iter()) {
            let only_soft = f
                .reasons
                .iter()
                .all(|why| why.contains("the current release needs Python"));
            if only_soft {
                assert_eq!(
                    f.severity, "warning",
                    "{} blocked on {} with nothing but the soft reason",
                    name, probe
                );
            }
        }
    }
}

#[test]
fn the_alternative_is_withheld_when_only_the_soft_reason_fired() {
    // "Use torch instead" is bad advice when the one finding is that pip
    // would pick an older TensorFlow.
    let d = data();
    let r = check_static(&d, &["tensorflow".into()], "3.9", "venv");
    assert!(r.blocks.is_empty());
    let f = &r.warnings[0];
    assert!(f.reasons.iter().any(|w| w.contains("the current release needs")));
    assert_eq!(f.alternative, "", "an alternative was offered anyway");
}

#[test]
fn a_blocked_environment_blocks() {
    let d = data();
    let r = check_static(&d, &["orange3".into()], "3.12", "pipx");
    assert_eq!(names(&r.blocks), ["orange3"]);
    assert!(check_static(&d, &["orange3".into()], "3.12", "venv")
        .blocks
        .is_empty());
}

#[test]
fn the_environment_type_is_matched_without_regard_to_case() {
    let d = data();
    let lower = check_static(&d, &["orange3".into()], "3.12", "pipx");
    let upper = check_static(&d, &["orange3".into()], "3.12", "PIPX");
    assert_eq!(names(&lower.blocks), names(&upper.blocks));
}

#[test]
fn an_unknown_package_is_not_a_finding() {
    let d = data();
    assert!(check_static(&d, &["definitely-not-a-package".into()], "3.12", "venv")
        .is_empty());
}

#[test]
fn no_python_version_means_no_version_gate() {
    // vs-core check with no --python can still report a blocked
    // environment, but it must not invent a version comparison.
    let d = data();
    let r = check_static(&d, &["pyside2".into()], "", "venv");
    assert!(r.is_empty());
    let r = check_static(&d, &["orange3".into()], "", "pipx");
    assert_eq!(names(&r.blocks), ["orange3"]);
}

#[test]
fn blank_entries_are_skipped_rather_than_matched() {
    let d = data();
    let r = check_static(
        &d,
        &["".into(), "   ".into(), "pyside2".into()],
        "3.12",
        "venv",
    );
    assert_eq!(names(&r.blocks), ["pyside2"]);
}

#[test]
fn findings_come_back_in_the_order_they_were_asked_about() {
    let d = data();
    let r = check_static(
        &d,
        &["pyside2".into(), "pygame".into()],
        "3.14",
        "venv",
    );
    assert_eq!(names(&r.blocks), ["pyside2", "pygame"]);
}

// ── the application table ──────────────────────────────────────────────

#[test]
fn the_launcher_table_is_readable_from_here() {
    // The whole reason the table moved out of launcher_ui.py: a
    // command-line tool cannot import a GUI method body to learn that
    // JupyterLab starts with -m jupyter lab.
    let d = data();
    let jupyter = d
        .applications
        .iter()
        .find(|a| a.package == "jupyterlab")
        .expect("JupyterLab");
    assert_eq!(jupyter.command, ["-m", "jupyter", "lab"]);
    assert_eq!(jupyter.min_python.as_deref(), Some("3.10"));
    assert!(jupyter.needs_console);
}

#[test]
fn every_application_can_be_started_or_says_why_not() {
    let d = data();
    for app in &d.applications {
        assert!(!app.name.is_empty());
        assert!(!app.icon_key.is_empty(), "{} has no icon_key", app.name);
        assert!(
            !app.command.is_empty() || app.system_app,
            "{} has neither a command nor system_app",
            app.name
        );
    }
}

#[test]
fn no_application_declares_an_impossible_version_window() {
    let d = data();
    for app in &d.applications {
        if let (Some(lo), Some(hi)) = (
            app.min_python.as_deref().and_then(py_tuple),
            app.max_python.as_deref().and_then(py_tuple),
        ) {
            assert!(lo <= hi, "{} asks for {:?}..{:?}", app.name, lo, hi);
        }
    }
}

// ── environments, where Python has nothing to compare with ─────────────

#[test]
fn poetry_directory_names_lose_their_hash_and_others_do_not() {
    use venvstudio_core::env::poetry_name;
    for (dir, name) in [
        ("pppp-InEhWoJ9-py3.14", "pppp"),
        ("pppp-GwxGrfX--py3.14", "pppp"),
        ("my-shop-InEhWoJ9-py3.12", "my-shop"),
        ("tuhaf-bir-ad", "tuhaf-bir-ad"),
        ("çok-InEhWoJ9-py3.12", "çok"),
        ("x-py3.12", "x-py3.12"),
        ("-py3.12", "-py3.12"),
    ] {
        assert_eq!(poetry_name(dir), name);
    }
}

#[test]
fn versions_are_read_out_of_whatever_a_tool_says() {
    use venvstudio_core::machine::version_number;
    for (said, number) in [
        ("uv 0.11.32 (x86_64-unknown-linux-gnu)", "0.11.32"),
        ("Poetry (version 2.4.3)", "2.4.3"),
        ("PDM, version 2.30.0", "2.30.0"),
        ("1.4.3\nsecond line 9.9", "1.4.3"),
        ("", ""),
    ] {
        assert_eq!(version_number(said), number);
    }
}

#[test]
fn removing_names_who_is_left_needing_it() {
    use std::fs;
    use venvstudio_core::env::{count_packages, dependents, packages};
    let dir = std::env::temp_dir().join(format!("vs-core-deps-{}", std::process::id()));
    let site = dir.join("Lib").join("site-packages");
    for (name, needs) in [("numpy", ""), ("pandas", "Requires-Dist: numpy>=1.26\n"),
                          ("dask", "Requires-Dist: numpy; extra == 'array'\n")] {
        let info = site.join(format!("{name}-1.0.dist-info"));
        fs::create_dir_all(&info).unwrap();
        fs::write(info.join("METADATA"),
                  format!("Name: {name}\nVersion: 1.0\n{needs}\nName: body\n")).unwrap();
    }
    assert_eq!(count_packages(&dir), 3);
    assert_eq!(packages(&dir)["pandas"].version, "1.0");
    // pandas needs it; dask only for an extra nobody has to have asked for.
    assert_eq!(dependents(&dir, &["NumPy>=1".into()]),
               vec![("NumPy>=1".to_string(), vec!["pandas".to_string()])]);
    // Both going at once: nobody is left.
    assert!(dependents(&dir, &["numpy".into(), "pandas".into()]).is_empty());
    fs::remove_dir_all(dir).unwrap();
}
