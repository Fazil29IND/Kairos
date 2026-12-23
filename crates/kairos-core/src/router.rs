use crate::{aggregation, canonical, evaluator, injection, rubric};
use axum::{
    Json, Router,
    extract::{
        DefaultBodyLimit, Query,
        rejection::{JsonRejection, QueryRejection},
    },
    http::{HeaderName, HeaderValue, Method, StatusCode},
    routing::{get, post},
};
use serde::Deserialize;
use serde_json::{Value, json};
use tower_http::{cors::CorsLayer, set_header::SetResponseHeaderLayer};

const PILOT: &str = include_str!("../../../web-data/pilot.json");
const PROBE: &str = include_str!("../../../web-data/v1_probe.json");
const BENCH: &str = include_str!("../../../web-data/benchmarks.json");
const COHORT: &str = include_str!("../../../web-data/cohort_comparison.json");
const MODE: &str = "replay-and-deterministic";
const GATES: [&str; 5] = [
    "T8.5 / Q2 · 10 matched projects and 3–5 blind judges",
    "Organizer approval of weights, blend and thresholds",
    "Bias review and independent sign-off",
    "WS1–WS6 and WS9 integration",
    "Event load, recovery, week-later rerun and judge rehearsal",
];

type Input<T> = Result<Json<T>, JsonRejection>;
type Error = (StatusCode, Json<Value>);
type Output = Result<Json<Value>, Error>;
fn error(status: StatusCode, message: &str) -> Error {
    (
        status,
        Json(json!({"event_status":"HOLD","error":message,"result":null})),
    )
}
fn hold(message: &str) -> Error {
    error(StatusCode::UNPROCESSABLE_ENTITY, message)
}
fn body<T>(req: Input<T>) -> Result<T, Error> {
    req.map(|Json(v)| v).map_err(|e| {
        error(
            e.status(),
            match e.status() {
                StatusCode::PAYLOAD_TOO_LARGE => "Request exceeds 256 KiB",
                StatusCode::UNSUPPORTED_MEDIA_TYPE => "Use application/json",
                _ => "Invalid JSON or fields. Supply all required values.",
            },
        )
    })
}
fn data(raw: &str) -> Value {
    serde_json::from_str(raw).expect("checked presentation export")
}
async fn health() -> Json<Value> {
    let mut digests = json!({});
    for (key, raw) in [
        ("pilot", PILOT),
        ("probe", PROBE),
        ("benchmarks", BENCH),
        ("cohort", COHORT),
        ("rubric", rubric::SOURCE),
        ("audit", canonical::LOG),
        ("lock", canonical::LOCK),
        ("summary", canonical::SUMMARY),
    ] {
        digests[key] = json!(canonical::sha256(raw.as_bytes()));
    }
    Json(json!({"event_status":"HOLD","mode":MODE,"status":"ok","digests":digests}))
}
async fn overview() -> Json<Value> {
    let b = data(BENCH);
    Json(
        json!({"event_status":"HOLD","event_ranking":null,"mode":MODE,
        "gates":GATES,"cohort":b["cohort"],"checks":b["checks"],"stats":data(COHORT)["stats"],
        "probe":data(PROBE).as_array().unwrap().iter().filter(|v|v["condition"]=="intact"&&v["area"]=="pitch").collect::<Vec<_>>()}),
    )
}
#[derive(Deserialize)]
struct Limit {
    limit: Option<f64>,
}
async fn cohort(q: Result<Query<Limit>, QueryRejection>) -> Output {
    let limit = q.map_err(|_| hold("Invalid disagreement limit"))?.limit;
    let mut result = data(COHORT);
    for version in ["v2", "v25", "v3"] {
        let decisions: Vec<_> = result["rows"]
            .as_array()
            .unwrap()
            .iter()
            .map(|row| {
                let mut d = row[version].clone();
                d["team"] = row["team"].clone();
                d["area"] = row["area"].clone();
                d
            })
            .collect();
        let queue = aggregation::review_queue(&decisions, limit).map_err(hold)?;
        result["sweep"][version] =
            json!({"above":queue["above_threshold"],"review":queue["items"]});
    }
    result["limit"] = json!(limit);
    Ok(Json(result))
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Log {
    audit: String,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Text {
    text: String,
}
async fn screen(req: Input<Text>) -> Output {
    let s = body(req)?.text;
    if s.trim().is_empty() {
        return Err(hold("Enter text to screen"));
    }
    let hit = injection::screen(&s);
    Ok(Json(
        json!({"quarantined":hit,"flags":if hit{vec!["suspected_injection","quarantined"]}else{vec![]}}),
    ))
}

pub fn valid_allowed_origin(raw: &str) -> Option<String> {
    let trimmed = raw.trim().trim_end_matches('/');
    let rest = trimmed.strip_prefix("https://")?;
    if rest.is_empty()
        || rest.contains('/')
        || rest.contains('?')
        || rest.contains('#')
        || rest.contains('@')
        || rest.chars().any(char::is_whitespace)
    {
        return None;
    }
    Some(trimmed.to_owned())
}

pub fn router() -> Router {
    // Same-origin only unless a single explicit HTTPS origin is configured.
    let mut cors = CorsLayer::new();
    if let Ok(origin) = std::env::var("ALLOWED_ORIGIN")
        && let Some(clean) = valid_allowed_origin(&origin)
        && let Ok(value) = clean.parse::<HeaderValue>()
    {
        cors = cors
            .allow_origin(value)
            .allow_methods([Method::GET, Method::POST])
            .allow_headers([axum::http::header::CONTENT_TYPE]);
    }
    let mut api = Router::new()
        .route("/health", get(health))
        .route("/overview", get(overview))
        .route("/rubric", get(|| async { Json(rubric::RUBRIC.clone()) }))
        .route("/pilot", get(|| async { Json(data(PILOT)) }))
        .route("/v1-probe", get(|| async { Json(data(PROBE)) }))
        .route("/benchmarks", get(|| async { Json(data(BENCH)) }))
        .route("/cohort", get(cohort))
        .route(
            "/audit/verify",
            get(|| async {
                let mut result = canonical::verify_audit_chain(canonical::LOG);
                result["audit"] = json!(canonical::LOG);
                Json(result)
            })
            .post(|r: Input<Log>| async move {
                Ok::<_, Error>(Json(canonical::verify_audit_chain(&body(r)?.audit)))
            }),
        )
        .route("/sandbox/screen", post(screen))
        .route(
            "/sandbox/evaluate",
            post(|r: Input<evaluator::Request>| async move {
                evaluator::evaluate_roles(body(r)?).map(Json).map_err(hold)
            }),
        )
        .route(
            "/ws8/simulate",
            post(|r: Input<aggregation::Simulation>| async move {
                aggregation::simulate(body(r)?).map(Json).map_err(hold)
            }),
        )
        .route(
            "/judge/validate",
            post(|r: Input<aggregation::Live>| async move {
                aggregation::validate_live(body(r)?).map(Json).map_err(hold)
            }),
        )
        .fallback(|| async { error(StatusCode::NOT_FOUND, "Unknown endpoint") })
        .method_not_allowed_fallback(|| async {
            error(StatusCode::METHOD_NOT_ALLOWED, "Unsupported method")
        })
        .layer(DefaultBodyLimit::max(256 * 1024))
        .layer(cors);
    for (name, value) in [
        ("x-content-type-options", "nosniff"),
        ("x-frame-options", "DENY"),
        ("referrer-policy", "no-referrer"),
        (
            "content-security-policy",
            "default-src 'none'; frame-ancestors 'none'",
        ),
        ("cache-control", "no-store"),
        ("x-kairos-event-status", "HOLD"),
    ] {
        api = api.layer(SetResponseHeaderLayer::overriding(
            HeaderName::from_static(name),
            HeaderValue::from_static(value),
        ));
    }
    Router::new().nest("/api", api)
}
