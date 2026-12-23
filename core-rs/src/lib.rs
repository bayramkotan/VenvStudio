//! VenvStudio's core as a library, so the binary, the tests and the parity
//! harness all run the same code rather than copies of it.

pub mod conflict;
pub mod data;
pub mod env;
pub mod machine;
