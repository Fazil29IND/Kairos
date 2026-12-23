use axum::{
    extract::Request,
    http::{HeaderName, HeaderValue},
    middleware::{self, Next},
    response::Response,
};
use std::path::PathBuf;
use tower_http::{
    services::{ServeDir, ServeFile},
    set_header::SetResponseHeaderLayer,
};

async fn framing(req: Request, next: Next) -> Response {
    let deck = req.uri().path() == "/demo/deck.pdf";
    let mut response = next.run(req).await;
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
    response
}

#[tokio::main]
async fn main() -> std::io::Result<()> {
    let addr = "127.0.0.1:3001";
    let listener = tokio::net::TcpListener::bind(addr).await?;
    let portable = std::env::current_exe()?.with_file_name("web").join("dist");
    let root = if portable.join("index.html").is_file() {
        portable
    } else {
        PathBuf::from("web/dist")
    };
    let files = ServeDir::new(&root).fallback(ServeFile::new(root.join("index.html")));
    let mut app = kairos_core::router()
        .fallback_service(files)
        .layer(middleware::from_fn(framing));
    for (name, value) in [
        ("x-content-type-options", "nosniff"),
        ("referrer-policy", "no-referrer"),
    ] {
        app = app.layer(SetResponseHeaderLayer::if_not_present(
            HeaderName::from_static(name),
            HeaderValue::from_static(value),
        ));
    }
    println!("Kairos • HOLD • http://{addr}");
    axum::serve(listener, app).await
}
