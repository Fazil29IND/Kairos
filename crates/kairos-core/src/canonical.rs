use serde_json::{Value, json};
use sha2::{Digest, Sha256};

pub const LOCK: &str = include_str!("../../../archive/reports/pilot.lock.json");
pub const LOG: &str = include_str!("../../../archive/reports/audit.jsonl");
pub const SUMMARY: &str = include_str!("../../../archive/reports/summary.json");

pub fn sha256(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

// Python json.dumps uses the shortest decimal, with a signed, padded exponent.
pub fn canonical(value: &Value) -> String {
    match value {
        Value::Object(map) => {
            let mut keys: Vec<_> = map.keys().collect();
            keys.sort_unstable();
            let items = keys
                .into_iter()
                .map(|k| format!("{}:{}", json!(k), canonical(&map[k])))
                .collect::<Vec<_>>();
            format!("{{{}}}", items.join(","))
        }
        Value::Array(arr) => format!(
            "[{}]",
            arr.iter().map(canonical).collect::<Vec<_>>().join(",")
        ),
        Value::Number(n) if n.is_f64() => {
            let decimal = format!("{:?}", n.as_f64().unwrap());
            if let Some((base, exponent)) = decimal.split_once('e') {
                format!("{base}e{:+03}", exponent.parse::<i32>().unwrap())
            } else {
                decimal
            }
        }
        _ => value.to_string(),
    }
}
pub fn digest(value: &Value) -> String {
    sha256(canonical(value).as_bytes())
}

pub fn verify_audit_chain(log: &str) -> Value {
    let summary: Value = serde_json::from_str(SUMMARY).unwrap();
    let freeze = digest(&serde_json::from_str(LOCK).unwrap());
    let mut previous = "0".repeat(64);
    let mut checks = Vec::new();
    let mut failure = None;
    if freeze != summary["freeze"] {
        failure = Some((0, "lock digest mismatch"));
    }
    for (index, line) in log.lines().enumerate() {
        if failure.is_some() {
            break;
        }
        let seq = index + 1;
        let Ok(mut record) = serde_json::from_str::<Value>(line) else {
            failure = Some((seq, "invalid JSON"));
            break;
        };
        let signature = record
            .as_object_mut()
            .and_then(|o| o.shift_remove("hash"))
            .unwrap_or_default();
        let actual = digest(&record);
        let error = if record["seq"] != seq {
            Some("sequence mismatch")
        } else if record["lock"] != freeze {
            Some("lock mismatch")
        } else if record["previous"] != previous {
            Some("previous hash mismatch")
        } else if signature != actual {
            Some("hash mismatch")
        } else {
            None
        };
        checks.push(json!({"seq":seq,"event":record["event"],"expected":signature,"actual":actual,"valid":error.is_none()}));
        failure = error.map(|e| (seq, e));
        previous = actual;
    }
    if failure.is_none()
        && (checks.is_empty()
            || previous != summary["head"]
            || summary["verified_records"] != checks.len())
    {
        failure = Some((checks.len() + 1, "incomplete or changed head"));
    }
    json!({"valid":failure.is_none(),"failed_seq":failure.map(|f|f.0),"error":failure.map(|f|f.1),
        "freeze":freeze,"head":summary["head"],"checks":checks})
}
