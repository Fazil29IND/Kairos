//! Deterministic scoring and replay for controlled demonstrations.
pub mod aggregation;
pub mod canonical;
pub mod claims;
pub mod evaluator;
pub mod injection;
mod router;
pub mod rubric;
pub use router::router;
pub type Result<T> = std::result::Result<T, &'static str>;
