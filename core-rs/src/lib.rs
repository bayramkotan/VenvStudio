//! VenvStudio's core as a library, so the binary and the parity harness
//! read the same code.
//!
//! `tests/parity.rs` runs this against the Python implementation and
//! requires the findings to match, which only works if the test can call
//! the real functions rather than a copy of them. That is the whole
//! reason there is a lib target here and not just a bin.

pub mod conflict;
pub mod data;
