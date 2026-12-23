use crate::Result;
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::collections::{BTreeMap, HashSet};

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Evidence {
    pub kind: String,
    #[serde(rename = "where")]
    pub location: String,
    pub text: String,
}
impl Evidence {
    pub fn primary(&self) -> bool {
        matches!(self.kind.as_str(), "slide" | "transcript" | "readme")
    }
    pub fn usable(&self) -> bool {
        let text = self
            .text
            .trim_matches(|c| " []()*_-.<>!?".contains(c))
            .to_lowercase();
        !matches!(
            text.as_str(),
            "removed"
                | "masked"
                | "redacted"
                | "unknown"
                | "not available"
                | "no data"
                | "none"
                | "n/a"
                | "missing"
                | "empty"
                | ""
        ) && text.chars().any(char::is_alphanumeric)
    }
}
pub type Registry = BTreeMap<String, Evidence>;

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Claim {
    pub source: String,
    pub quote: String,
    pub checks: BTreeMap<String, String>,
}
#[derive(Serialize)]
pub struct Finding<'a> {
    #[serde(flatten)]
    pub claim: &'a Claim,
    pub status: &'static str,
    pub demo_support: bool,
    pub review: bool,
    pub locators: BTreeMap<&'a str, &'a str>,
}
pub fn compare<'a>(claims: &'a [Claim], ev: &'a Registry) -> Result<Vec<Finding<'a>>> {
    let mut seen = HashSet::new();
    claims
        .iter()
        .map(|c| {
            let origin = ev.get(&c.source).ok_or("Unknown source")?;
            if !origin.primary() || c.quote.trim().is_empty() || !origin.text.contains(&c.quote) {
                return Err("Claim must be an exact source excerpt");
            }
            if !seen.insert((&c.source, &c.quote)) {
                return Err("Combine checks for the same quote");
            }
            let (mut yes, mut no, mut demo) = (false, false, false);
            let mut locators = BTreeMap::from([(c.source.as_str(), origin.location.as_str())]);
            for (key, label) in &c.checks {
                let item = ev.get(key).ok_or("Unknown observation")?;
                if !matches!(item.kind.as_str(), "test" | "code" | "demo") {
                    return Err("Check must be independent");
                }
                locators.insert(key.as_str(), item.location.as_str());
                match label.as_str() {
                    "supports" => {
                        yes = true;
                        demo |= item.kind == "demo"
                    }
                    "contradicts" => no = true,
                    "inconclusive" => (),
                    _ => return Err("Unknown relation"),
                }
            }
            let status = match (yes, no) {
                (true, true) => "conflicting",
                (false, true) => "contradicted",
                (true, false) => "supported",
                _ => "unverified",
            };
            Ok(Finding {
                claim: c,
                status,
                demo_support: demo,
                review: status != "supported" || !demo,
                locators,
            })
        })
        .collect()
}

pub fn coverage(ev: &Registry, rows: &[Finding]) -> Value {
    let mut pending = vec![];
    for (key, item) in ev.iter().filter(|(_, e)| e.primary()) {
        let mut masked: Vec<char> = item.text.chars().collect();
        for row in rows.iter().filter(|r| r.claim.source == *key) {
            for (i, q) in item.text.match_indices(&row.claim.quote) {
                let offset = item.text[..i].chars().count();
                masked[offset..offset + q.chars().count()].fill('\0');
            }
        }
        let mut start = 0;
        for (i, &c) in masked.iter().enumerate() {
            let boundary = c == '\0'
                || i + 1 == masked.len()
                || (".!?".contains(c) && (masked[i + 1] == '\0' || masked[i + 1].is_whitespace()));
            if boundary {
                let end = if c == '\0' { i } else { i + 1 };
                let part: String = masked[start..end].iter().collect();
                let phrase = part.trim();
                if phrase.chars().any(char::is_alphanumeric) {
                    let offset = start + part.chars().take_while(|c| c.is_whitespace()).count();
                    pending.push(
                        json!({"source":key,"where":item.location,"offset":offset,"quote":phrase}),
                    );
                }
                start = i + 1;
            }
        }
    }
    let unresolved:Vec<_>=rows.iter().filter(|r|r.review).map(|r|
        json!({"source":r.claim.source,"quote":r.claim.quote,"where":ev[&r.claim.source].location})).collect();
    json!({"checked":rows,"unlinked_spans":pending,"unresolved":unresolved,
        "requires_review":!pending.is_empty()||!unresolved.is_empty()||rows.is_empty()})
}
