use serde_json::Value;
use std::sync::LazyLock;
pub const SOURCE: &str = include_str!("../../../web-data/rubric.json");
pub static RUBRIC: LazyLock<Value> = LazyLock::new(|| serde_json::from_str(SOURCE).unwrap());
