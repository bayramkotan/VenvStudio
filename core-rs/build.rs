//! Where the data tables are.
//!
//! In the repository they are src/utils/*.json, the files the Python side
//! reads. A published crate cannot reach outside itself, so
//! tools/package_crate.py puts copies of those files in data/.

use std::path::Path;

fn main() {
    let here = std::env::var("CARGO_MANIFEST_DIR").expect("cargo sets this");
    let shared = Path::new(&here).join("..").join("src").join("utils");
    // constants.py as well: a stranger's ../src/utils is not ours.
    let dir = if shared.join("conflict_rules.json").exists() && shared.join("constants.py").exists() {
        shared
    } else {
        Path::new(&here).join("data")
    };
    for name in ["conflict_rules", "package_catalog", "applications"] {
        println!("cargo:rerun-if-changed={}", dir.join(format!("{name}.json")).display());
    }
    println!("cargo:rustc-env=VS_DATA={}", dir.display());
}
