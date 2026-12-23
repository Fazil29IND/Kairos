use crate::{
    Result,
    claims::{Claim, Registry, compare, coverage},
    injection::screen,
    rubric::RUBRIC,
};
use regex::Regex;
use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet},
    sync::LazyLock,
};

const ROLES: [&str; 4] = ["problem", "action", "outcome", "slogan"];
static ID: LazyLock<Regex> = LazyLock::new(|| Regex::new("^[A-Z][A-Z0-9]*$").unwrap());
static BUZZ: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"(?i)\b(AI|blockchain)\b").unwrap());
static POSITION: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"[0-9]+(?:\.[0-9]+)?").unwrap());

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Request {
    pub area: String,
    pub evidence: Registry,
    pub claims: Vec<Claim>,
    pub readings: BTreeMap<String, BTreeMap<String, f64>>,
    #[serde(default)]
    pub verified: BTreeMap<String, String>,
}

fn abstain(flag: &str) -> Value {
    json!({"abstain":true,"eligible_score":null,"score":null,"basis":{},"citations":[],
        "flags":[flag,"synthetic_only"],"justification":"There is insufficient eligible evidence for a score."})
}

/// Evaluate supplied role vectors. No model call or inferred evidence links.
pub fn evaluate_roles(req: Request) -> Result<Value> {
    let ev = &req.evidence;
    let pitch = req.area == "pitch";
    if !pitch && req.area != "idea" {
        return Err("Only idea and pitch can be scored");
    }
    if ev.len() > 128
        || req.claims.len() > 128
        || ev.iter().any(|(k, v)| {
            !ID.is_match(k)
                || k.len() > 40
                || v.text.trim().is_empty()
                || v.location.trim().is_empty()
                || v.kind.trim().is_empty()
                || v.location.len() > 160
                || v.text.len() > 8192
        })
    {
        return Err("Invalid evidence registry");
    }
    if screen(
        &ev.values()
            .map(|v| v.text.as_str())
            .collect::<Vec<_>>()
            .join(" "),
    ) {
        let mut hold = abstain("quarantined");
        hold["flags"] = json!(["suspected_injection", "quarantined"]);
        return Ok(hold);
    }
    let mut checks = compare(&req.claims, ev)?;
    let inventory = coverage(ev, &checks);
    checks.retain(|c| !pitch || ev[&c.claim.source].kind != "readme");
    let primary: BTreeSet<_> = ev
        .iter()
        .filter(|(_, e)| e.usable() && e.primary() && (!pitch || e.kind != "readme"))
        .map(|(k, _)| k.as_str())
        .collect();
    let independent: BTreeSet<_> = ev
        .iter()
        .filter(|(_, e)| {
            e.usable() && (e.kind == "demo" || !pitch && matches!(e.kind.as_str(), "test" | "code"))
        })
        .map(|(k, _)| k.as_str())
        .collect();
    let verified = &req.verified;
    let mut auxiliary = BTreeSet::new();
    for (label, key) in verified {
        let v = ev.get(key).ok_or("Unknown finding")?;
        if !v.usable()
            || !matches!(
                (label.as_str(), v.kind.as_str()),
                ("limit", "slide" | "transcript")
                    | ("baseline" | "replication", "test")
                    | ("exception", "demo")
            )
        {
            return Err("Invalid trusted finding");
        }
        if label == "limit" {
            auxiliary.insert(key.as_str());
            continue;
        }
        let mut supported = false;
        for c in &checks {
            if c.claim.checks.get(key).is_some_and(|s| s == "supports") {
                auxiliary.insert(c.claim.source.as_str());
                supported |= c.status == "supported";
            }
        }
        if (label == "exception" || label == "baseline" && !pitch) && !supported {
            return Err("Finding lacks a support link");
        }
    }
    if let Some(rep) = verified.get("replication")
        && verified
            .get("baseline")
            .is_none_or(|b| ev[b].location == ev[rep].location)
    {
        return Err("Replication needs an independent run");
    }
    if primary.is_empty() || independent.is_empty() {
        return Ok(abstain("insufficient_evidence"));
    }
    if checks.is_empty() {
        return Ok(abstain("claims_not_checked"));
    }
    let readings = &req.readings;
    if !primary
        .iter()
        .copied()
        .eq(readings.keys().map(String::as_str))
    {
        return Err("Incomplete role vectors");
    }
    let mut flags = BTreeSet::from(["synthetic_only", "disagreement_policy_pending"]);
    if checks.iter().any(|c| c.review) {
        flags.insert("claim_review");
    }
    let mut parts: BTreeMap<_, Vec<&str>> = ROLES.into_iter().map(|r| (r, vec![])).collect();
    for (key, row) in readings {
        if row.len() != 4
            || ROLES.iter().any(|&r| {
                row.get(r)
                    .is_none_or(|v| !v.is_finite() || v.abs() > 1.000001)
            })
        {
            return Err("Invalid role similarity");
        }
        if BUZZ.is_match(&ev[key].text)
            && !checks.iter().any(|c| {
                c.claim.source == *key && c.status == "supported" && BUZZ.is_match(&c.claim.quote)
            })
        {
            flags.insert("check_buzzword");
            continue;
        }
        if auxiliary.contains(key.as_str())
            || checks
                .iter()
                .any(|c| c.claim.source == *key && c.status != "supported")
        {
            continue;
        }
        let max = row.values().copied().fold(0., f64::max);
        if max > 0. && row.values().filter(|&&v| v == max).count() == 1 {
            let r = ROLES.into_iter().find(|&r| row[r] == max).unwrap();
            parts.get_mut(r).unwrap().push(key);
        }
    }
    let mut basis = serde_json::Map::new();
    for role in ROLES {
        if role == "slogan" && !basis.is_empty() {
            break;
        }
        if let Some(&k) = parts[role].iter().min_by(|&&a, &&b| {
            readings[b][role]
                .total_cmp(&readings[a][role])
                .then(ev[a].location.cmp(&ev[b].location))
                .then(ev[a].text.cmp(&ev[b].text))
        }) {
            basis.insert(role.into(), json!(k));
        }
    }
    if basis.is_empty() {
        return Ok(abstain("model_abstained"));
    }
    let mut direct = vec![];
    let mut relevant = BTreeSet::new();
    for c in &checks {
        for (key, status) in &c.claim.checks {
            if independent.contains(key.as_str()) {
                relevant.insert(key);
                if readings.contains_key(&c.claim.source)
                    && c.status == "supported"
                    && status == "supports"
                {
                    direct.push((&c.claim.source, key));
                }
            }
        }
    }
    direct.sort_by_key(|(s, k)| (&ev[*s].location, &ev[*k].location));
    if let Some((s, k)) = direct.first() {
        basis.insert("claim".into(), json!(s));
        basis.insert("observation".into(), json!(k));
    } else if let Some(k) = relevant.first() {
        basis.insert("observation".into(), json!(k));
    } else {
        return Ok(abstain("model_abstained"));
    }
    if let Some(c) = checks
        .iter()
        .find(|c| c.review && readings.contains_key(&c.claim.source))
    {
        basis.insert("unresolved".into(), json!(c.claim.source));
    }
    let problem = basis.contains_key("problem");
    let action = basis.contains_key("action");
    let mut level = if problem || action || !direct.is_empty() {
        2
    } else {
        1
    };
    let mut ordered = false;
    if problem && action && !direct.is_empty() {
        level = 3;
        if pitch {
            let positions: BTreeMap<_, _> = ev
                .iter()
                .map(|(k, e)| {
                    (
                        k.as_str(),
                        POSITION
                            .find_iter(&e.location)
                            .filter_map(|m| m.as_str().parse::<f64>().ok())
                            .collect::<Vec<_>>(),
                    )
                })
                .collect();
            let mut pairs = vec![];
            for &p in &parts["problem"] {
                for &a in &parts["action"] {
                    if ev[p].kind == ev[a].kind
                        && !positions[p].is_empty()
                        && positions[p] < positions[a]
                    {
                        pairs.push((readings[p]["problem"] + readings[a]["action"], p, a));
                    }
                }
            }
            if let Some((_, p, a)) = pairs.iter().min_by(|x, y| {
                y.0.total_cmp(&x.0)
                    .then(ev[x.1].location.cmp(&ev[y.1].location))
                    .then(ev[x.2].location.cmp(&ev[y.2].location))
            }) {
                ordered = true;
                basis.insert("problem".into(), json!(p));
                basis.insert("action".into(), json!(a));
            } else {
                flags.insert("review_narrative_sequence");
            }
            if let Some(limit) = verified.get("limit")
                && checks.iter().all(|c| !c.review)
            {
                level = 4;
                basis.insert("limit".into(), json!(limit));
                if let Some(ex) = verified.get("exception")
                    && direct.iter().any(|(_, k)| *k != ex)
                {
                    level = 5;
                    basis.insert("exception".into(), json!(ex));
                }
            }
        } else if let Some(baseline) = verified.get("baseline") {
            level = 4;
            basis.insert("baseline".into(), json!(baseline));
            if let (Some(r), Some(l)) = (verified.get("replication"), verified.get("limit")) {
                level = 5;
                basis.insert("replication".into(), json!(r));
                basis.insert("limit".into(), json!(l));
            }
        }
    }
    for label in ["baseline", "exception"] {
        if let Some(k) = basis.get(label).and_then(Value::as_str) {
            let c = checks
                .iter()
                .find(|c| c.claim.checks.get(k).is_some_and(|v| v == "supports"))
                .ok_or("Missing support")?;
            basis.insert(format!("{label}_claim"), json!(c.claim.source));
        }
    }
    if pitch && level >= 4 {
        for (i, c) in checks.iter().enumerate() {
            basis.insert(format!("source{i}"), json!(c.claim.source));
            let demo = c
                .claim
                .checks
                .iter()
                .find(|(k, s)| ev[*k].kind == "demo" && *s == "supports")
                .ok_or("Missing demo")?
                .0;
            basis.insert(format!("demo{i}"), json!(demo));
        }
    }
    let mut citations = vec![];
    let mut descriptors = vec![];
    for (label, key) in &basis {
        if !citations.contains(key) {
            citations.push(key.clone())
        }
        if matches!(
            label.as_str(),
            "problem"
                | "action"
                | "outcome"
                | "slogan"
                | "observation"
                | "unresolved"
                | "replication"
                | "limit"
                | "baseline"
                | "exception"
        ) {
            descriptors.push(format!("{label} [{}]", key.as_str().unwrap()));
        }
    }
    let mut why = RUBRIC[&req.area][level - 1][0].as_str().unwrap().to_owned();
    if level == 2 {
        let mut absent = vec![];
        if !problem {
            absent.push("a clear need")
        }
        if !action {
            absent.push("a concrete action")
        }
        if direct.is_empty() {
            absent.push("an independently supported result")
        }
        why = format!(
            "The evidence reader could not establish {}.",
            absent.join(", ")
        );
    }
    if pitch && level >= 3 {
        why.push_str(if ordered {
            " The problem precedes an action in the cited material."
        } else {
            " Check the sequence across sources."
        });
    }
    why.push_str(&format!(" Evidence used for {}.", descriptors.join(", ")));
    if basis.contains_key("unresolved") {
        why.push_str(" The unresolved claim received no credit.")
    }
    let low = direct.is_empty() || basis.contains_key("unresolved");
    if low {
        flags.insert("low_confidence");
    }
    if level <= 2 && (verified.contains_key("baseline") || verified.contains_key("exception")) {
        flags.insert("review_missing_role_against_verified_finding");
    }
    Ok(
        json!({"score":level,"eligible_score":null,"justification":why,"basis":basis,"citations":citations,
        "flags":flags,"confidence":if low{"low"}else{"medium"},"auxiliary":auxiliary,"coverage":inventory}),
    )
}
