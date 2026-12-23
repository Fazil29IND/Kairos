mod llm;

use axum::{
    Json,
    extract::Request,
    http::{HeaderName, HeaderValue, StatusCode, header},
    middleware::{self, Next},
    response::{IntoResponse, Response},
};
use serde_json::json;
use std::{net::SocketAddr, path::PathBuf, sync::Arc};
use tower_http::{
    services::{ServeDir, ServeFile},
    set_header::SetResponseHeaderLayer,
};

fn is_loopback_authority(raw: &str) -> bool {
    if raw.contains('@') || raw.contains('?') || raw.contains('#') || raw.chars().any(char::is_whitespace) {
        return false;
    }
    let host = if let Some(rest) = raw.strip_prefix('[') {
        rest.split(']').next().unwrap_or("")
    } else {
        raw.split(':').next().unwrap_or("")
    };
    matches!(host, "127.0.0.1" | "localhost" | "::1")
}

/// Prevent DNS-rebinding and cross-site POSTs against localhost LLM endpoints.
async fn loopback_guard(req: Request, next: Next) -> Response {
    if req.uri().path().starts_with("/api/llm") {
        let host_ok = req
            .headers()
            .get(header::HOST)
            .and_then(|v| v.to_str().ok())
            .is_some_and(is_loopback_authority);
        let origin_ok = match req.headers().get(header::ORIGIN) {
            None => true,
            Some(v) => v.to_str().ok().is_some_and(|o| {
                o.strip_prefix("http://")
                    .or_else(|| o.strip_prefix("https://"))
                    .is_some_and(|rest| {
                        let authority = rest.split('/').next().unwrap_or("");
                        is_loopback_authority(authority)
                    })
            }),
        };
        if !host_ok || !origin_ok {
            return (
                StatusCode::FORBIDDEN,
                Json(json!({
                    "event_status": "HOLD",
                    "error": "Loopback Host/Origin required for /api/llm",
                    "result": null
                })),
            )
                .into_response();
        }
    }
    next.run(req).await
}

async fn framing_and_cache(req: Request, next: Next) -> Response {
    let path = req.uri().path().to_owned();
    let deck = path == "/demo/deck.pdf";
    let is_api = path.starts_with("/api/");
    let mut response = next.run(req).await;
    let status = response.status();
    let headers = response.headers_mut();
    // Only the synthetic deck needs to appear in an iframe.
    headers
        .entry("x-frame-options")
        .or_insert(HeaderValue::from_static(if deck {
            "SAMEORIGIN"
        } else {
            "DENY"
        }));
    headers.entry("content-security-policy").or_insert(HeaderValue::from_static(
        if deck { "default-src 'none'; frame-ancestors 'self'" }
        else { "default-src 'self'; object-src 'none'; frame-src 'self'; frame-ancestors 'none'; base-uri 'none'; style-src 'self' 'unsafe-inline'; form-action 'none'" }
    ));
    if !is_api {
        let content_type = headers
            .get(header::CONTENT_TYPE)
            .and_then(|v| v.to_str().ok())
            .unwrap_or("");
        if path.starts_with("/assets/")
            && status == StatusCode::OK
            && !content_type.contains("text/html")
        {
            headers
                .entry(header::CACHE_CONTROL)
                .or_insert(HeaderValue::from_static("public, max-age=31536000, immutable"));
        } else if content_type.contains("text/html") {
            headers
                .entry(header::CACHE_CONTROL)
                .or_insert(HeaderValue::from_static("no-cache"));
        }
    }
    response
}

async fn shutdown_signal() {
    let _ = tokio::signal::ctrl_c().await;
    println!("\nKairos • shutting down cleanly");
}

#[tokio::main]
async fn main() -> std::io::Result<()> {
    #[cfg(feature = "tls-ring")]
    {
        // Use ring so default Windows MSVC builds need no perl/CMake aws-lc-rs setup.
        // Build with `--no-default-features --features tls-aws-lc` for post-quantum TLS.
        #[allow(deprecated)]
        let _ = rustls::crypto::ring::default_provider().install_default();
    }
    let exe_root = std::env::current_exe()?
        .parent()
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("."));
    let cwd = std::env::current_dir().unwrap_or_else(|_| PathBuf::from("."));
    let project_root = if cwd.join("web/dist/index.html").is_file() || cwd.join("Cargo.toml").is_file() {
        cwd
    } else {
        exe_root.clone()
    };
    let env_map = llm::load_env_map(&project_root);

    let host = llm::get_env(&env_map, "KAIROS_HOST").unwrap_or_else(|| "127.0.0.1".to_owned());
    let port: u16 = llm::get_env(&env_map, "KAIROS_PORT")
        .and_then(|s| s.parse().ok())
        .unwrap_or(3001);
    let addr: SocketAddr = format!("{host}:{port}")
        .parse()
        .map_err(|e| std::io::Error::new(std::io::ErrorKind::InvalidInput, e))?;
    if !addr.ip().is_loopback() {
        eprintln!(
            "WARNING: KAIROS_HOST={host} is non-loopback. Kairos has no authentication; use 127.0.0.1 for local use."
        );
    }

    let listener = tokio::net::TcpListener::bind(addr).await?;
    let portable = exe_root.join("web").join("dist");
    let root = if portable.join("index.html").is_file() {
        portable
    } else {
        project_root.join("web/dist")
    };
    let files = ServeDir::new(&root).fallback(ServeFile::new(root.join("index.html")));
    let llm_state = Arc::new(llm::LlmState::new(llm::Config::from_env(
        project_root,
        &env_map,
    )));
    let mut app = kairos_core::router()
        .merge(llm::router(llm_state.clone()))
        .fallback_service(files)
        .layer(middleware::from_fn(loopback_guard))
        .layer(middleware::from_fn(framing_and_cache));
    for (name, value) in [
        ("x-content-type-options", "nosniff"),
        ("referrer-policy", "no-referrer"),
    ] {
        app = app.layer(SetResponseHeaderLayer::if_not_present(
            HeaderName::from_static(name),
            HeaderValue::from_static(value),
        ));
    }
    println!(
        "Kairos • HOLD • http://{addr} • mode={} • external_api={}",
        llm_state.cfg.default_mode, llm_state.cfg.allow_external_api
    );
    axum::serve(listener, app)
        .with_graceful_shutdown(shutdown_signal())
        .await
}
