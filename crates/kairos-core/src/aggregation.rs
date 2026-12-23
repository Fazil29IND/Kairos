use crate::{Result, canonical::digest};
use num_rational::BigRational as Ratio;
use num_traits::ToPrimitive;
use serde::Deserialize;
use serde_json::{Value, json};
use std::collections::{BTreeMap, BTreeSet};

pub const AREAS: [&str; 7] = [
    "codebase",
    "architecture",
    "security",
    "performance",
    "design",
    "idea",
    "pitch",
];
pub type Row = BTreeMap<String, f64>;
pub type Matrix = BTreeMap<String, Row>;
type Panel = BTreeMap<String, BTreeMap<String, BTreeMap<String, u8>>>;
type Reasons = BTreeMap<String, BTreeMap<String, BTreeMap<String, String>>>;

fn decimal(n: f64) -> Ratio {
    let text = n.to_string();
    let places = text.split_once('.').map_or(0, |(_, f)| f.len());
    Ratio::new(
        text.replace('.', "").parse().unwrap(),
        format!("1{}", "0".repeat(places)).parse().unwrap(),
    )
}
fn integer(n: usize) -> Ratio {
    Ratio::from_integer(n.into())
}
fn float(n: Ratio) -> f64 {
    n.to_f64().unwrap()
}
fn blind(s: &str, prefix: &str) -> bool {
    s.strip_prefix(prefix)
        .is_some_and(|id| id.len() == 3 && id.bytes().all(|b| b.is_ascii_digit()))
}
fn check_weights(w: &Row) -> Result<()> {
    if w.len() != 7
        || AREAS
            .iter()
            .any(|&a| w.get(a).is_none_or(|x| !(0.0..=100.).contains(x)))
        || w.values().map(|&x| decimal(x)).sum::<Ratio>() != integer(100)
    {
        return Err("Provide all seven weights summing to 100");
    }
    Ok(())
}
fn validate(m: &Matrix, w: &Row) -> Result<()> {
    check_weights(w)?;
    if m.is_empty() || m.len() > 500 {
        return Err("Provide 1 to 500 projects");
    }
    for (t, row) in m {
        if !blind(t, "Team #") {
            return Err("Use Team #NNN");
        }
        if row.len() != 7
            || AREAS
                .iter()
                .any(|&a| row.get(a).is_none_or(|v| !(1.0..=5.).contains(v)))
        {
            return Err("All seven modules need scores from 1 to 5. No imputation.");
        }
    }
    Ok(())
}
fn ranks<T: PartialOrd>(values: &[T]) -> Vec<Ratio> {
    let mut idx: Vec<_> = (0..values.len()).collect();
    idx.sort_by(|&a, &b| values[a].partial_cmp(&values[b]).unwrap());
    let mut result = vec![integer(0); idx.len()];
    let mut start = 0;
    while start < idx.len() {
        let mut end = start + 1;
        while end < idx.len() && values[idx[start]] == values[idx[end]] {
            end += 1;
        }
        for &index in &idx[start..end] {
            result[index] = Ratio::new((start + 1 + end).into(), 2.into());
        }
        start = end;
    }
    result
}
pub fn normalize(m: &Matrix, w: &Row) -> Result<Value> {
    validate(m, w)?;
    let mut output = json!({});
    let mut totals = vec![integer(0); m.len()];
    for area in AREAS {
        let column: Vec<_> = m.values().map(|r| r[area]).collect();
        for (i, (team, r)) in m.keys().zip(ranks(&column)).enumerate() {
            let pct = (r - Ratio::new(1.into(), 2.into())) * integer(100) / integer(m.len());
            totals[i] += decimal(w[area]) * &pct;
            output[team]["percentiles"][area] = json!(float(pct));
        }
    }
    for (team, total) in m.keys().zip(totals) {
        output[team]["total"] = json!(float(total / integer(100)));
    }
    Ok(output)
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Ballot {
    pub team: String,
    pub judge: String,
    pub pitch: u8,
    pub delivery: u8,
    pub timestamp: String,
    pub justification: String,
    pub reason: String,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Live {
    pub record: Ballot,
    pub ai_pitch: f64,
    pub gap_limit: f64,
}
fn check_gap(ai: f64, human: u8, limit: f64, reason: &str) -> Result<f64> {
    if !(0.0..=4.).contains(&limit) {
        return Err("Provide a gap limit from 0 to 4");
    }
    if !(1.0..=5.).contains(&ai) || !(1..=5).contains(&human) {
        return Err("Invalid rating");
    }
    let gap = (ai - human as f64).abs();
    if gap > limit && reason.trim().is_empty() {
        return Err("A written reason is required for this gap");
    }
    Ok(gap)
}
pub fn validate_live(live: Live) -> Result<Value> {
    let b = live.record;
    if !blind(&b.team, "Team #") || !blind(&b.judge, "J") {
        return Err("Use Team #NNN and JNNN");
    }
    if !(1..=5).contains(&b.delivery) {
        return Err("Check delivery");
    }
    if !matches!(
        b.timestamp.as_bytes(),
        [b'0'..=b'9', b'0'..=b'9', b':', b'0'..=b'5', b'0'..=b'9']
    ) {
        return Err("Use MM:SS for the live observation");
    }
    if b.justification.trim().is_empty() {
        return Err("Explain the observed evidence");
    }
    let gap = check_gap(live.ai_pitch, b.pitch, live.gap_limit, &b.reason)?;
    Ok(json!({"valid":true,"gap":gap,"event_status":"HOLD","saved":false}))
}

fn blend(ai: f64, judges: f64, percent: f64) -> Result<f64> {
    if [ai, judges, percent]
        .iter()
        .any(|v| !(0.0..=100.).contains(v))
    {
        return Err("Use percentages from 0 to 100");
    }
    Ok((percent * ai + (100. - percent) * judges) / 100.)
}
fn spearman<T: PartialOrd>(x: &[T], y: &[T]) -> Option<f64> {
    let centered = |v: &[T]| {
        ranks(v)
            .into_iter()
            .map(|r| float(r) - (v.len() + 1) as f64 / 2.)
            .collect::<Vec<_>>()
    };
    let (a, b) = (centered(x), centered(y));
    let dot = |x: &[f64], y: &[f64]| x.iter().zip(y).map(|(s, t)| s * t).sum::<f64>();
    let denom = (dot(&a, &a) * dot(&b, &b)).sqrt();
    (denom != 0.).then(|| (dot(&a, &b) / denom * 1e12).round_ties_even() / 1e12)
}
fn mae(x: &[f64], y: &[f64]) -> f64 {
    x.iter().zip(y).map(|(a, b)| (a - b).abs()).sum::<f64>() / x.len() as f64
}

fn panel(ai: &Matrix, votes: &Panel, gold: bool) -> Result<Matrix> {
    if !ai.keys().eq(votes.keys()) {
        return Err("AI and judge rosters must match");
    }
    let mut judges = BTreeSet::new();
    let mut human = Matrix::new();
    for (t, by_judge) in votes {
        if by_judge.is_empty() || gold && !(3..=5).contains(&by_judge.len()) {
            return Err("Check panel size (3–5 for calibration)");
        }
        for (j, row) in by_judge {
            judges.insert(j);
            if !blind(j, "J")
                || row.len() != 7
                || AREAS
                    .iter()
                    .any(|&a| row.get(a).is_none_or(|v| !(1..=5).contains(v)))
            {
                return Err("Each JNNN needs seven integer ratings from 1 to 5");
            }
        }
        for a in AREAS {
            let mut v: Vec<_> = by_judge.values().map(|r| r[a]).collect();
            v.sort_unstable();
            let median = (v[v.len() / 2] + v[(v.len() - 1) / 2]) as f64 / 2.;
            human
                .entry(t.clone())
                .or_default()
                .insert(a.to_string(), median);
        }
    }
    if gold && (ai.len() != 10 || !(3..=5).contains(&judges.len())) {
        return Err("Need 10 matched projects and 3–5 judges");
    }
    Ok(human)
}
fn combine(
    ai: &Matrix,
    votes: &Panel,
    reasons: &Reasons,
    weights: &Row,
    ai_percent: f64,
    gap_limit: f64,
) -> Result<Value> {
    validate(ai, weights)?;
    let human = panel(ai, votes, false)?;
    for (t, by_judge) in votes {
        for (j, row) in by_judge {
            for (a, &v) in row {
                let reason = reasons
                    .get(t)
                    .and_then(|r| r.get(j))
                    .and_then(|r| r.get(a))
                    .map_or("", String::as_str);
                check_gap(ai[t][a], v, gap_limit, reason)?;
            }
        }
    }
    let (l, r) = (normalize(ai, weights)?, normalize(&human, weights)?);
    let mut out = json!({});
    for t in ai.keys() {
        let (x, y) = (
            l[t]["total"].as_f64().unwrap(),
            r[t]["total"].as_f64().unwrap(),
        );
        out[t] = json!({"ai":x,"judges":y,"blended":blend(x,y,ai_percent)?});
    }
    Ok(out)
}
fn calibrate(ai: &Matrix, judges: &Panel, w: &Row) -> Result<Value> {
    validate(ai, w)?;
    let human = panel(ai, judges, true)?;
    let mut criteria = json!({});
    let mut error = json!({});
    let mut review = vec![];
    for area in AREAS {
        let col = |m: &Matrix| m.values().map(|r| r[area]).collect::<Vec<_>>();
        let (x, y) = (col(ai), col(&human));
        let rho = spearman(&x, &y);
        criteria[area] = json!(rho);
        error[area] = json!(mae(&x, &y));
        if rho.is_none_or(|v| v < 0.5) {
            review.push(area)
        }
    }
    let sums = |m: &Matrix| {
        m.values()
            .map(|r| {
                AREAS
                    .iter()
                    .map(|&a| decimal(w[a]) * decimal(r[a]))
                    .sum::<Ratio>()
            })
            .collect::<Vec<_>>()
    };
    let overall = spearman(&sums(ai), &sums(&human));
    Ok(
        json!({"overall":overall,"criteria":criteria,"mean_absolute_error":error,"review":review,
        "meets_q2":overall.is_some_and(|x|x>=0.7)&&review.is_empty()}),
    )
}

#[derive(Deserialize)]
#[serde(tag = "operation", rename_all = "snake_case", deny_unknown_fields)]
pub enum Simulation {
    Normalize {
        matrix: Matrix,
        weights: Row,
    },
    Blend {
        ai: f64,
        judges: f64,
        ai_percent: f64,
    },
    Correlation {
        x: Vec<f64>,
        y: Vec<f64>,
    },
    Combine {
        ai: Matrix,
        votes: Panel,
        #[serde(default)]
        reasons: Reasons,
        weights: Row,
        ai_percent: f64,
        gap_limit: f64,
    },
    Calibrate {
        ai: Matrix,
        judges: Panel,
        weights: Row,
    },
}
pub fn simulate(req: Simulation) -> Result<Value> {
    let result = match req {
        Simulation::Normalize { matrix, weights } => normalize(&matrix, &weights)?,
        Simulation::Blend {
            ai,
            judges,
            ai_percent,
        } => json!({"blended":blend(ai,judges,ai_percent)?}),
        Simulation::Correlation { x, y } => {
            if x.len() < 2
                || x.len() != y.len()
                || x.len() > 500
                || x.iter().chain(&y).any(|n| !(1.0..=5.).contains(n))
            {
                return Err("Use 2–500 matched ratings from 1 to 5");
            }
            json!({"spearman":spearman(&x,&y),"mae":mae(&x,&y)})
        }
        Simulation::Combine {
            ai,
            votes,
            reasons,
            weights,
            ai_percent,
            gap_limit,
        } => combine(&ai, &votes, &reasons, &weights, ai_percent, gap_limit)?,
        Simulation::Calibrate {
            ai,
            judges,
            weights,
        } => calibrate(&ai, &judges, &weights)?,
    };
    Ok(json!({"event_status":"HOLD","event_ranking":null,"result":result}))
}

/// The limit adds an escalation. It never clears existing review flags.
pub fn review_queue(decisions: &[Value], limit: Option<f64>) -> Result<Value> {
    if limit.is_some_and(|v| !(0.0..=4.).contains(&v)) {
        return Err("Limit must be between 0 and 4");
    }
    let mut seen = BTreeSet::new();
    let mut queue = vec![];
    let mut above = 0;
    for row in decisions {
        let team = row["team"].as_str().ok_or("Need team")?;
        let area = row["area"].as_str().ok_or("Need area")?;
        if !blind(team, "Team #") || !AREAS.contains(&area) || !seen.insert((team, area)) {
            return Err("Invalid or duplicate area");
        }
        let gap = row["model_gap"].as_f64();
        if !row["model_gap"].is_null() && gap.is_none_or(|g| !(0.0..=4.).contains(&g)) {
            return Err("Invalid gap");
        }
        let exceeds = gap.zip(limit).map(|(g, l)| g > l);
        let mut flags: BTreeSet<_> = row["flags"]
            .as_array()
            .into_iter()
            .flatten()
            .filter_map(Value::as_str)
            .collect();
        if exceeds == Some(true) {
            above += 1;
            flags.insert("model_disagreement");
        }
        if gap.is_some_and(|g| g > 0.) {
            flags.insert("different_model_medians");
        }
        if row["score"].is_null() {
            flags.insert("missing_score");
        }
        if !flags.is_empty() || row["status"] == "review" {
            queue.push(
                json!({"team":team,"area":area,"gap":gap,"flags":flags,"exceeds_limit":exceeds,
                "score":row["score"],"reason":row["justification"],"status":"review",
                "citations":row.get("citations").cloned().unwrap_or(json!([]))}),
            );
        }
    }
    Ok(
        json!({"disagreement_limit":limit,"items":queue.len(),"rows":queue,"input_digest":digest(&json!(decisions)),
        "above_threshold":limit.map(|_|above)}),
    )
}
